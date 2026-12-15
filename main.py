#!/usr/bin/env python3
# Dip buyer for the pump.fun replay (agent-fun/replay/v2).
#
# Wire format: the harness writes hello, a stream of batch objects
# (seq, slot, events, marks, fills, account) and finally done, one
# JSON object per line on stdin. Each batch gets exactly one reply
# line on stdout carrying an orders array.
#
# Strategy in one breath: ignore newborn coins entirely. Wait for a
# mint with a real trading history and a fat real reserve, let panic
# knock it well under its own rolling average, and only step in once
# the fall stops making fresh lows and buyers reappear. Sell into
# the snap back toward that average, or cut quickly if the low
# breaks. Small fixed tickets and a short leash keep the book
# turning over, which is how the twenty-coin round-trip guardrail
# gets satisfied without concentrating risk anywhere.

import json
import math
import sys

SOL = 10 ** 9
WINDOW = 36                 # observations kept per mint
MIN_HISTORY = 25            # observations before a dip is trusted
MIN_RESERVE = 5 * SOL       # real quote reserve, lamports
DIP_MIN, DIP_MAX = 0.12, 0.45   # how far under the average we buy
Z_LIMIT = -1.15             # and how unusual that must be
TARGET_GAIN = 0.22          # take the snap-back here
STOP_LOSS = 0.86            # or admit the dip was a collapse
MAX_HOLD_SLOTS = 750
REST_SLOTS = 900            # no re-buying a mint we just left
ORDER_TTL = 30              # slots before a pending order is forgotten


def fresh_record():
    # [prices, recent sides, real reserve, last slot, trades]
    return [[], [], 0, 0, 0]


def curve_price(v_quote, v_token):
    if v_quote <= 0 or v_token <= 0:
        return None
    return v_quote / v_token


def note_trade(book, ev, slot):
    mint = ev["mint"]
    rec = book.get(mint)
    if rec is None:
        rec = book[mint] = fresh_record()
    price = curve_price(int(ev.get("virtual_quote_reserves") or 0),
                        int(ev.get("virtual_token_reserves") or 0))
    if price is not None:
        rec[0].append(price)
        del rec[0][:-WINDOW]
    rec[1].append(1 if ev.get("is_buy") else -1)
    del rec[1][:-10]
    rec[2] = int(ev.get("real_quote_reserves") or 0)
    rec[3] = slot
    rec[4] += 1


def note_mark(book, mark):
    rec = book.get(mark["mint"])
    if rec is None:
        return
    price = curve_price(int(mark.get("virtual_quote_reserves") or 0),
                        int(mark.get("virtual_token_reserves") or 0))
    if price is not None:
        rec[0].append(price)
        del rec[0][:-WINDOW]
    rec[2] = int(mark.get("real_quote_reserves") or rec[2])


def rolling_stats(prices):
    n = len(prices)
    mean = sum(prices) / n
    var = sum((p - mean) ** 2 for p in prices) / n
    return mean, math.sqrt(var)


def dip_signal(rec, slot, desperate):
    """Return (depth, mean) if this mint is a buyable dip, else None."""
    prices, sides, reserve, last_slot, trades = rec
    if len(prices) < MIN_HISTORY or trades < MIN_HISTORY:
        return None
    if reserve < MIN_RESERVE or slot - last_slot > 90:
        return None
    now = prices[-1]
    mean, sd = rolling_stats(prices[:-1])
    if mean <= 0 or sd <= 0:
        return None
    depth = 1.0 - now / mean
    zed = (now - mean) / sd
    floor = DIP_MIN - (0.05 if desperate else 0.0)
    if not (floor <= depth <= DIP_MAX) or zed > Z_LIMIT:
        return None
    # The fall must have stopped: no fresh low in the last three
    # prints, and the latest print is off the window low.
    window_low = min(prices)
    if min(prices[-3:]) <= window_low * 1.001 and now <= prices[-2]:
        return None
    if now < window_low * 1.02:
        return None
    # Somebody besides us has to be buying the dip already.
    if sum(1 for s in sides[-6:] if s > 0) < 2:
        return None
    return depth, mean


def run():
    book = {}          # mint -> record list
    held = {}          # mint -> token amount (from account snapshots)
    basis = {}         # mint -> (entry price, entry slot, target price)
    pending = {}       # mint -> slot the order went out
    resting = {}       # mint -> slot when re-entry is allowed again
    finished = set()   # mints with a completed round trip
    cash = 10 * SOL
    counter = [0]
    batch_count = [0]

    def order_id(prefix):
        counter[0] += 1
        return "%s-%d" % (prefix, counter[0])

    def decide(msg):
        slot = int(msg.get("slot") or 0)
        account = msg.get("account") or {}
        nonlocal_cash = int(account.get("cash_lamports") or 0)
        held.clear()
        for pos in account.get("positions", []):
            amount = int(pos.get("token_amount") or 0)
            if amount > 0:
                held[pos["mint"]] = amount
        for fill in msg.get("fills", []):
            pending.pop(fill.get("mint"), None)
            if fill.get("status") == "filled" and fill.get("side") == "sell":
                finished.add(fill["mint"])
                resting[fill["mint"]] = slot + REST_SLOTS
                basis.pop(fill["mint"], None)
        for ev in msg.get("events", []):
            if ev.get("event") == "TradeEvent" and ev.get("mint"):
                note_trade(book, ev, int(ev.get("slot") or slot))
        for mark in msg.get("marks", []):
            note_mark(book, mark)
        for mint in [m for m, r in book.items()
                     if slot - r[3] > 8000 and m not in held]:
            del book[mint]

        def waiting(mint):
            sent = pending.get(mint)
            return sent is not None and slot - sent < ORDER_TTL

        orders = []
        # Exits first: snap-back target, broken low, or time's up.
        for mint, amount in list(held.items()):
            if waiting(mint):
                continue
            rec = book.get(mint)
            price = rec[0][-1] if rec and rec[0] else None
            entry_price, entry_slot, target = basis.get(
                mint, (price, slot, None))
            if mint not in basis and price:
                basis[mint] = (price, slot, price * (1 + TARGET_GAIN))
            leave = slot - entry_slot >= MAX_HOLD_SLOTS
            if price and entry_price:
                leave = leave or price <= entry_price * STOP_LOSS
                leave = leave or price >= entry_price * (1 + TARGET_GAIN)
                leave = leave or (target is not None and price >= target)
            if leave:
                orders.append({
                    "side": "sell",
                    "client_id": order_id("snap"),
                    "mint": mint,
                    "token_amount": str(amount),
                    "max_slippage_bps": 800,
                })
                pending[mint] = slot

        # Entries: rank dips by depth, fill whatever room is free.
        leaving = {o["mint"] for o in orders}
        room = 5 - len(held) + len(leaving)
        desperate = len(finished) < 20 and batch_count[0] > 450
        candidates = []
        if room > 0:
            for mint, rec in book.items():
                if mint in held or waiting(mint):
                    continue
                if slot < resting.get(mint, 0):
                    continue
                signal = dip_signal(rec, slot, desperate)
                if signal is not None:
                    candidates.append((signal[0], mint, rec, signal[1]))
            candidates.sort(key=lambda row: (-row[0], row[1]))

        spendable = nonlocal_cash - SOL // 4
        for depth, mint, rec, mean in candidates[:max(room, 0)]:
            # Deeper dips get a little more, never much: 0.02-0.055 SOL,
            # and always inside 0.6% of the real reserve (cap is 1%).
            ticket = int((0.02 + depth * 0.08) * SOL)
            ticket = min(ticket, int(rec[2] * 0.006), 55_000_000)
            if ticket < 15_000_000 or ticket > spendable:
                continue
            spendable -= ticket
            orders.append({
                "side": "buy",
                "client_id": order_id("dip"),
                "mint": mint,
                "quote_lamports": str(ticket),
                "max_slippage_bps": 600,
            })
            pending[mint] = slot
            basis[mint] = (rec[0][-1], slot, mean * 0.94)
        return orders[:16]

    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            continue
        kind = msg.get("type")
        if kind == "hello":
            capital = (msg.get("capital") or {}).get("lamports")
            if capital:
                cash = int(capital)
        elif kind == "batch":
            batch_count[0] += 1
            reply = {"type": "reply", "seq": msg.get("seq", 0),
                     "orders": decide(msg)}
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
        elif kind == "done":
            return


if __name__ == "__main__":
    run()
