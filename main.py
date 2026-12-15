"""Momentum rider for the pump.fun 6h paper replay.

Protocol: agent-fun/replay/v2 over stdin/stdout JSON lines.
The harness sends hello, then batch messages (each with a slot and
events), then done. We answer every batch with one reply line whose
orders list may hold buys and sells.

Idea: only chase coins that are already moving. A coin earns a buy
when its curve price has climbed over the last few observations,
buy-side SOL flow dominates sell-side flow, and several distinct
wallets are doing the buying. Positions leave on a trailing stop,
a hard stop, or a slot-based time stop, whichever fires first, so
capital keeps rotating through fresh names (the guardrail wants
round trips on at least twenty different coins).
"""

import json
import sys
from collections import deque
from dataclasses import dataclass, field

LAMPORTS = 1_000_000_000
MIN_TICKET = 15_000_000          # 0.015 SOL, above the 0.01 round-trip floor
MAX_TICKET = 110_000_000         # 0.11 SOL ceiling per entry
RESERVE_SHARE = 0.008            # stay under the 1%-of-real-reserve cap
MAX_SLOTS_HELD = 1100            # roughly seven minutes of chain time
TRAIL_GIVEBACK = 0.16            # exit after giving back 16% from the peak
HARD_STOP = 0.82                 # exit at -18% versus entry mark
TAKE_PROFIT = 1.85               # bank an 85% move without waiting
COOLDOWN_SLOTS = 700             # rest a mint after selling it
PENDING_SLOTS = 25               # assume an order resolves within this


@dataclass
class Trail:
    """Rolling picture of one mint, built only from TradeEvents."""

    marks: deque = field(default_factory=lambda: deque(maxlen=14))
    buyers: deque = field(default_factory=lambda: deque(maxlen=24))
    buy_flow: float = 0.0
    sell_flow: float = 0.0
    real_quote: int = 0
    last_slot: int = 0
    trades_seen: int = 0

    def observe(self, ev, slot):
        vq = int(ev.get("virtual_quote_reserves") or 0)
        vt = int(ev.get("virtual_token_reserves") or 0)
        if vq > 0 and vt > 0:
            self.marks.append(vq / vt)
        self.real_quote = int(ev.get("real_quote_reserves") or 0)
        self.last_slot = slot
        self.trades_seen += 1
        # Flow decays every observation so stale pressure fades out.
        self.buy_flow *= 0.86
        self.sell_flow *= 0.86
        amount = int(ev.get("sol_amount") or 0) / LAMPORTS
        if ev.get("is_buy"):
            self.buy_flow += amount
            self.buyers.append(ev.get("user", ""))
        else:
            self.sell_flow += amount

    @property
    def price(self):
        return self.marks[-1] if self.marks else 0.0

    def climb(self):
        """Fractional price change across the stored window."""
        if len(self.marks) < 5 or self.marks[0] <= 0:
            return 0.0
        return self.marks[-1] / self.marks[0] - 1.0

    def pressure(self):
        total = self.buy_flow + self.sell_flow
        if total <= 0:
            return 0.0
        return (self.buy_flow - self.sell_flow) / total

    def distinct_buyers(self):
        return len({b for b in self.buyers if b})


class Rider:
    def __init__(self):
        self.trails = {}
        self.entry_mark = {}      # mint -> price when our buy was sent
        self.entry_slot = {}
        self.peak = {}
        self.rest_until = {}      # mint -> slot when cooldown ends
        self.in_flight = {}       # mint -> slot the pending order was sent
        self.round_tripped = set()
        self.cash = 10 * LAMPORTS
        self.positions = {}
        self.serial = 0
        self.batches = 0

    # -- bookkeeping -------------------------------------------------
    def absorb(self, msg):
        slot = int(msg.get("slot") or 0)
        account = msg.get("account") or {}
        self.cash = int(account.get("cash_lamports") or self.cash)
        self.positions = {
            p["mint"]: int(p["token_amount"])
            for p in account.get("positions", [])
            if int(p.get("token_amount") or 0) > 0
        }
        for fill in msg.get("fills", []):
            mint = fill.get("mint")
            self.in_flight.pop(mint, None)
            if fill.get("status") == "filled" and fill.get("side") == "sell":
                self.round_tripped.add(mint)
                self.rest_until[mint] = slot + COOLDOWN_SLOTS
                self.entry_mark.pop(mint, None)
                self.peak.pop(mint, None)
        for ev in msg.get("events", []):
            if ev.get("event") != "TradeEvent":
                continue
            mint = ev.get("mint")
            if not mint:
                continue
            trail = self.trails.get(mint)
            if trail is None:
                trail = self.trails[mint] = Trail()
            trail.observe(ev, int(ev.get("slot") or slot))
        for mark in msg.get("marks", []):
            mint = mark.get("mint")
            trail = self.trails.get(mint)
            if trail is None:
                continue
            vq = int(mark.get("virtual_quote_reserves") or 0)
            vt = int(mark.get("virtual_token_reserves") or 0)
            if vq > 0 and vt > 0:
                trail.marks.append(vq / vt)
            trail.real_quote = int(mark.get("real_quote_reserves") or trail.real_quote)
        # Forget mints that went quiet long ago and hold nothing of ours.
        stale = [m for m, t in self.trails.items()
                 if slot - t.last_slot > 6000 and m not in self.positions]
        for mint in stale:
            del self.trails[mint]

    def busy(self, mint, slot):
        sent = self.in_flight.get(mint)
        return sent is not None and slot - sent < PENDING_SLOTS

    def next_id(self, tag):
        self.serial += 1
        return f"{tag}-{self.serial}"

    # -- decisions ---------------------------------------------------
    def exits(self, slot):
        orders = []
        for mint, tokens in list(self.positions.items()):
            if self.busy(mint, slot):
                continue
            trail = self.trails.get(mint)
            price = trail.price if trail else 0.0
            opened = self.entry_slot.setdefault(mint, slot)
            base = self.entry_mark.get(mint) or price
            if price > 0 and base > 0:
                self.peak[mint] = max(self.peak.get(mint, base), price)
            ratio = price / base if price > 0 and base > 0 else 1.0
            peak_ratio = self.peak.get(mint, base) / base if base > 0 else 1.0
            reason = (
                ratio >= TAKE_PROFIT
                or ratio <= HARD_STOP
                or (peak_ratio > 1.12 and ratio <= peak_ratio * (1 - TRAIL_GIVEBACK))
                or slot - opened >= MAX_SLOTS_HELD
            )
            if reason:
                orders.append({
                    "side": "sell",
                    "client_id": self.next_id("exit"),
                    "mint": mint,
                    "token_amount": str(tokens),
                    "max_slippage_bps": 900,
                })
                self.in_flight[mint] = slot
        return orders

    def entries(self, slot, room):
        if room <= 0:
            return []
        # Late in the run, if breadth is short of twenty coins, loosen up.
        hungry = len(self.round_tripped) < 20 and self.batches > 350
        climb_bar = 0.05 if hungry else 0.11
        pressure_bar = 0.2 if hungry else 0.35
        scored = []
        for mint, trail in self.trails.items():
            if mint in self.positions or self.busy(mint, slot):
                continue
            if slot < self.rest_until.get(mint, 0):
                continue
            if slot - trail.last_slot > 120:      # must be trading right now
                continue
            if trail.trades_seen < 6 or trail.real_quote < 2 * LAMPORTS:
                continue
            climb = trail.climb()
            pressure = trail.pressure()
            crowd = trail.distinct_buyers()
            if climb < climb_bar or pressure < pressure_bar or crowd < 4:
                continue
            if climb > 2.5:                       # already vertical; skip
                continue
            score = climb * 2.0 + pressure + min(crowd, 12) * 0.05
            scored.append((score, mint, trail))
        scored.sort(key=lambda row: (-row[0], row[1]))

        orders = []
        budget = self.cash - LAMPORTS // 2        # keep a cash cushion
        for score, mint, trail in scored[:room]:
            ticket = int(trail.real_quote * RESERVE_SHARE)
            ticket = max(MIN_TICKET, min(MAX_TICKET, ticket))
            if ticket > budget:
                continue
            budget -= ticket
            orders.append({
                "side": "buy",
                "client_id": self.next_id("ride"),
                "mint": mint,
                "quote_lamports": str(ticket),
                "max_slippage_bps": 700,
            })
            self.in_flight[mint] = slot
            self.entry_mark[mint] = trail.price
            self.entry_slot[mint] = slot
            self.peak[mint] = trail.price
        return orders

    def reply(self, msg):
        self.batches += 1
        slot = int(msg.get("slot") or 0)
        self.absorb(msg)
        orders = self.exits(slot)
        selling = {o["mint"] for o in orders}
        room = 5 - len(self.positions) + len(selling)
        orders.extend(self.entries(slot, room))
        return {"type": "reply", "seq": msg.get("seq", 0), "orders": orders[:16]}


def main():
    rider = Rider()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        kind = msg.get("type")
        if kind == "hello":
            capital = (msg.get("capital") or {}).get("lamports")
            if capital:
                rider.cash = int(capital)
        elif kind == "batch":
            out.write(json.dumps(rider.reply(msg)) + "\n")
            out.flush()
        elif kind == "done":
            break


if __name__ == "__main__":
    main()
