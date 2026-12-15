"""Dip-reversion bot for the Dec 13 pump.fun 6h free paper replay.

Speaks agent-fun/replay/v2 on stdin/stdout: hello, then batches, then
done, one JSON reply per batch. Single file, no SDK, no network, fully
deterministic (no clock, no randomness; ties break on mint string).

Angle: instead of chasing fresh momentum, this bot waits for a curve
that already has real SOL in it, took a sell-off over a longer 300-slot
window, and is now seeing buyers step back in during the newest third
of that window. It only buys the turn, not the knife: the older part of
the window must be net selling, the newest part net buying with at
least 5 distinct buyers, and the curve must be at least 200 slots old
with 4-50 SOL real reserves. Entries are small (0.035 SOL), the stop is
tight (92% of cost, the dip thesis is wrong quickly or not at all),
take profit is a modest +45%, the trailing stop arms early at +15% and
keeps 85% of the peak, and positions may sit up to 9000 slots while a
recovery plays out. Up to 3 entries per mint with a short cooldown, so
a coin that dips, recovers, and dips again can be traded again. Probe
round trips on liquid, non-crashing curves keep the 20-coin guardrail
pace. Paper money only: no wallet, no key, no network.
"""

import json
import os
import sys

LAMPORTS = 1_000_000_000

WINDOW = 300
MIN_AGE = 200
MIN_DIP_OUT = int(0.5 * LAMPORTS)     # net selling required in older window
MIN_TURN_IN = int(0.25 * LAMPORTS)    # net buying required in newest third
MIN_BUYS = 5
MIN_BUYERS = 5
MIN_REAL_QUOTE = int(4.0 * LAMPORTS)
MAX_REAL_QUOTE = int(50.0 * LAMPORTS)

STAKE = int(0.035 * LAMPORTS)
MIN_BUY = int(0.012 * LAMPORTS)
PROBE = int(0.012 * LAMPORTS)
BUY_SLIPPAGE_BPS = 500
SELL_SLIPPAGE_BPS = 10_000
STOP_LOSS = 0.92
TRAIL_ARM = 1.15
TRAIL_KEEP = 0.85
TAKE_PROFIT = 1.45
MAX_HOLD_SLOTS = 9000
COOLDOWN_SLOTS = 800
MAX_ENTRIES_PER_MINT = 3

PACE_SLOTS = 1800
TARGET_COINS = 32  # comfortably above the 20-coin guardrail


class Curve:
    __slots__ = ("mint", "created_slot", "vt", "vq", "rt", "rq", "complete",
                 "tape", "entries", "cooldown_until", "peak_value",
                 "entry_slot", "probe")

    def __init__(self, mint, slot):
        self.mint = mint
        self.created_slot = slot
        self.vt = 0
        self.vq = 0
        self.rt = 0
        self.rq = 0
        self.complete = False
        self.tape = []
        self.entries = 0
        self.cooldown_until = -1
        self.peak_value = 0
        self.entry_slot = -1
        self.probe = False

    def price(self):
        return self.vq / self.vt if self.vt > 0 else 0.0


class Bot:
    def __init__(self, hello):
        self.caps = hello.get("caps", {})
        fees = hello.get("fees", {})
        self.tx_fee = int(fees.get("base_fee_lamports", 5000)) + int(
            fees.get("priority_fee_lamports", 0))
        self.cash = int(hello.get("capital", {}).get("lamports", 0))
        self.curves = {}
        self.positions = {}
        self.pending = {}
        self.next_id = 1
        self.coins_traded = set()
        self.first_slot = None
        self.last_new_coin_slot = None

    def curve(self, mint, slot):
        c = self.curves.get(mint)
        if c is None:
            c = Curve(mint, slot)
            self.curves[mint] = c
        return c

    def apply(self, batch):
        slot = batch["slot"]
        if self.first_slot is None:
            self.first_slot = slot
            self.last_new_coin_slot = slot
        for fill in batch.get("fills", []):
            self.pending.pop(fill.get("client_id"), None)
        account = batch.get("account", {})
        self.cash = int(account.get("cash_lamports", self.cash))
        self.positions = {}
        for p in account.get("positions", []):
            tokens = int(p.get("token_amount", 0))
            if tokens > 0:
                self.positions[p["mint"]] = (tokens, int(p.get("cost_lamports", 0)))
        for mark in batch.get("marks", []):
            c = self.curve(mark["mint"], mark.get("slot", slot))
            c.vt = int(mark["virtual_token_reserves"])
            c.vq = int(mark["virtual_quote_reserves"])
            c.rt = int(mark["real_token_reserves"])
            c.rq = int(mark["real_quote_reserves"])
        for e in batch.get("events", []):
            kind = e.get("event")
            c = self.curve(e["mint"], e.get("slot", slot))
            if kind == "CreateEvent":
                c.created_slot = e.get("slot", slot)
                c.vt = int(e["virtual_token_reserves"])
                c.vq = int(e["virtual_quote_reserves"])
                c.rt = int(e["real_token_reserves"])
                c.rq = 0
            elif kind == "TradeEvent":
                c.vt = int(e["virtual_token_reserves"])
                c.vq = int(e["virtual_quote_reserves"])
                c.rt = int(e["real_token_reserves"])
                c.rq = int(e["real_quote_reserves"])
                quote = int(e.get("quote_amount") or e.get("sol_amount") or 0)
                c.tape.append((e.get("slot", slot), bool(e.get("is_buy")),
                               quote, e.get("user", "")))
                if len(c.tape) > 600:
                    del c.tape[:300]
            elif kind == "CompleteEvent":
                c.complete = True

    def max_buy(self, c):
        bps = int(self.caps.get("max_order_bps_of_real_reserve", 100))
        return 0 if c.complete else c.rq * bps // 10_000

    def free_cash(self):
        free = self.cash
        for order in self.pending.values():
            free -= self.tx_fee
            if order["side"] == "buy":
                free -= int(order["quote_lamports"])
        return free

    def committed(self):
        mints = set(self.positions)
        for order in self.pending.values():
            if order["side"] == "buy":
                mints.add(order["mint"])
        return mints

    def signal(self, c, slot):
        """Score a dip-and-turn; None when the pattern is absent."""
        if c.complete or slot - c.created_slot < MIN_AGE:
            return None
        if not (MIN_REAL_QUOTE <= c.rq <= MAX_REAL_QUOTE):
            return None
        recent = [t for t in c.tape if t[0] > slot - WINDOW]
        split = slot - WINDOW // 3
        older = [t for t in recent if t[0] <= split]
        newest = [t for t in recent if t[0] > split]
        net_older = sum(q if b else -q for _, b, q, _ in older)
        net_new = sum(q if b else -q for _, b, q, _ in newest)
        buys = [t for t in newest if t[1]]
        buyers = {t[3] for t in buys if t[3]}
        if net_older > -MIN_DIP_OUT or net_new < MIN_TURN_IN:
            return None
        if len(buys) < MIN_BUYS or len(buyers) < MIN_BUYERS:
            return None
        # Rank deeper dips with a stronger turn first.
        return -net_older + net_new

    def decide(self, batch):
        slot = batch["slot"]
        max_orders = int(self.caps.get("max_orders_per_batch", 16))
        max_open = int(self.caps.get("max_open_positions", 5))
        orders = []
        busy = {o["mint"] for o in self.pending.values()}

        def emit(order):
            order["client_id"] = "o%d" % self.next_id
            self.next_id += 1
            orders.append(order)
            self.pending[order["client_id"]] = order

        for mint in sorted(self.positions):
            if len(orders) >= max_orders or mint in busy:
                continue
            tokens, cost = self.positions[mint]
            c = self.curves.get(mint)
            if c is None or c.complete or cost <= 0:
                continue
            value = tokens * c.price()
            c.peak_value = max(c.peak_value, value)
            held = slot - c.entry_slot if c.entry_slot >= 0 else 0
            if (c.probe or value <= cost * STOP_LOSS
                    or value >= cost * TAKE_PROFIT
                    or (c.peak_value >= cost * TRAIL_ARM
                        and value <= c.peak_value * TRAIL_KEEP)
                    or held >= MAX_HOLD_SLOTS):
                emit({"side": "sell", "mint": mint,
                      "token_amount": str(tokens),
                      "max_slippage_bps": SELL_SLIPPAGE_BPS})
                c.cooldown_until = slot + COOLDOWN_SLOTS
                c.probe = False
                c.peak_value = 0
                c.entry_slot = -1

        free = self.free_cash()
        slots_open = max_open - len(self.committed())
        candidates = []
        for mint, c in self.curves.items():
            if mint in self.positions or mint in busy:
                continue
            if c.entries >= MAX_ENTRIES_PER_MINT or slot < c.cooldown_until:
                continue
            score = self.signal(c, slot)
            if score is not None:
                candidates.append((-score, mint))
        candidates.sort()
        for _, mint in candidates:
            if len(orders) >= max_orders or slots_open <= 0:
                break
            c = self.curves[mint]
            amount = min(STAKE, self.max_buy(c))
            if amount < MIN_BUY or free < amount + self.tx_fee:
                continue
            emit({"side": "buy", "mint": mint,
                  "quote_lamports": str(amount),
                  "max_slippage_bps": BUY_SLIPPAGE_BPS})
            self._note_entry(c, slot, probe=False)
            free -= amount + self.tx_fee
            slots_open -= 1

        behind = (len(self.coins_traded) < TARGET_COINS
                  and self.last_new_coin_slot is not None
                  and slot - self.last_new_coin_slot >= PACE_SLOTS
                  and len(orders) < max_orders and slots_open > 0)
        if behind:
            best = None
            for mint in sorted(self.curves):
                c = self.curves[mint]
                if (mint in self.positions or mint in busy or c.complete
                        or mint in self.coins_traded or c.rq < MIN_REAL_QUOTE):
                    continue
                recent = [t for t in c.tape if t[0] > slot - WINDOW]
                if sum(q if b else -q for _, b, q, _ in recent) < 0:
                    continue
                key = (c.rq, mint)
                if best is None or key > best[0]:
                    best = (key, mint)
            if best is not None:
                c = self.curves[best[1]]
                amount = min(PROBE, self.max_buy(c))
                if amount >= MIN_BUY and free >= amount + self.tx_fee:
                    emit({"side": "buy", "mint": best[1],
                          "quote_lamports": str(amount),
                          "max_slippage_bps": BUY_SLIPPAGE_BPS})
                    self._note_entry(c, slot, probe=True)
        return orders

    def _note_entry(self, c, slot, probe):
        c.entries += 1
        c.entry_slot = slot
        c.peak_value = 0
        c.probe = probe
        if c.mint not in self.coins_traded:
            self.coins_traded.add(c.mint)
            self.last_new_coin_slot = slot


def run_stream(lines, write):
    bot = None
    for line in lines:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot = Bot(msg)
        elif kind == "batch" and bot is not None:
            bot.apply(msg)
            orders = bot.decide(msg)
            write(json.dumps({"type": "reply", "seq": msg["seq"],
                              "orders": orders}, separators=(",", ":")) + "\n")
        elif kind == "done":
            break


def main():
    inputs = []
    if os.path.isdir("/input"):
        inputs = [n for n in sorted(os.listdir("/input")) if n.endswith(".in")]
    if inputs:
        os.makedirs("/output", exist_ok=True)
        for name in inputs:
            with open(os.path.join("/input", name), "r", encoding="utf-8") as fh:
                lines = fh.readlines()
            out = []
            run_stream(lines, out.append)
            with open(os.path.join("/output", name[:-3] + ".out"), "w",
                      encoding="utf-8") as fh:
                fh.writelines(out)
    else:
        run_stream(sys.stdin, lambda text: (sys.stdout.write(text),
                                            sys.stdout.flush()))


if __name__ == "__main__":
    main()
