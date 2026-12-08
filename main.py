# BTC Ledger bot v2: BTC is home; small trend positions in ETH/SOL/RAY only on strong, confirmed
# moves of their BTC price; one cheap qualifying round trip if nothing has traded.
# Protocol: one JSON candle per stdin line -> one JSON decision per stdout line (buy/sell/hold, pct).
# The bot keeps an exact mirror of the house ledger (fills at the next candle's open, 0.3% fee,
# integer pBTC), so it always knows its BTC balance, its positions and its total holdings.
# Deterministic: no clock, no randomness.
import json
import sys

STEP = 900_000
FEE_KEEP = 9970
QTY = 10 ** 12

P = {
    'fast': 12, 'slow': 48,      # EMA lengths of the asset's BTC price (candles)
    'look': 16,                  # breakout lookback (candles)
    'entry_ret': 0.04,           # return over `look` candles needed to buy
    'pct': 100,                  # position size, percent of total holdings (all in on a strong trend)
    'max_pos': 1,                # positions held at once
    'trail': 0.02,               # trailing stop from the best close since the buy
    'stop': 0.015,               # hard stop below the fill price
    'qualify_from': 200,         # step from which a bot with no trade looks for its qualifying round trip
    'qualify_last': 270,         # last step that may start it (the sell must fill before step 287)
    'qual_look': 4,              # candles of the dip the qualifying buy waits for
    'qual_drop': 0.01,           # size of that dip
    'qual_assets': ('SOL',),     # SOL/BTC mean-reverts most over 4 candles (history: corr -0.05)
    'qual_hold': 0,              # candles to keep the qualifying position after its fill
}

HOLD = '{"action":"hold"}'


def buy(pct):
    return '{"action":"buy","pct":%d}' % pct


def sell(pct):
    return '{"action":"sell","pct":%d}' % pct


class Ledger:
    """Mirror of the house ledger, fed the same lines the bot answers."""

    def __init__(self):
        self.btc = 10 ** 12
        self.qty = {}
        self.latest = {}
        self.pending = []   # (side, asset, amount, decided_t)
        self.trades = 0
        self.step_t = None
        self.carry = []

    def equity(self):
        e = self.btc
        for a, q in self.qty.items():
            if q > 0:
                e += q * self.latest[a] // QTY
        return e

    def on_line(self, a, t, o, c):
        """Called before deciding on a line. Fills orders when a new step starts."""
        if t != self.step_t:
            # A new step: orders whose asset has a line at this step fill at its open; the step's
            # other lines are not known yet, so fills are applied lazily per asset below.
            self.step_t = t
            self.carry = self.pending
            self.pending = []
            self.carry = [p for p in self.carry if p[3] + STEP == t]   # anything older missed its candle
        # Fill this asset's carried orders, in decision order, at this line's open.
        keep = []
        for p in self.carry:
            side, pa, amt, _ = p
            if pa != a:
                keep.append(p)
                continue
            if side == 'buy':
                q = amt * FEE_KEEP // 10000 * QTY // o
                if q > 0:
                    self.btc -= amt
                    self.qty[a] = self.qty.get(a, 0) + q
                    self.trades += 1
            else:
                self.btc += (amt * o // QTY) * FEE_KEEP // 10000
                self.qty[a] -= amt
                self.trades += 1
        self.carry = keep
        self.latest[a] = c

    def order(self, side, a, pct, t, c):
        """Mirrors decideOne: returns True when the house would accept the order."""
        want = self.equity() * pct // 100
        if side == 'buy':
            waiting = sum(p[2] for p in self.pending if p[0] == 'buy')
            if want > self.btc - waiting:
                return False
            self.pending.append(('buy', a, want, t))
            return True
        selling = sum(p[2] for p in self.pending if p[0] == 'sell' and p[1] == a)
        left = self.qty.get(a, 0) - selling
        if left <= 0:
            return False
        q = want * QTY // c
        if q == 0:
            return False
        self.pending.append(('sell', a, left if q >= left else q, t))
        return True


class Bot:
    def __init__(self, p=None):
        self.p = dict(P, **(p or {}))
        self.L = Ledger()
        self.s = {}
        self.t0 = None
        self.qual = None   # asset of the qualifying round trip in flight

    def st(self, a):
        s = self.s.get(a)
        if s is None:
            s = self.s[a] = {'c': [], 'ef': None, 'es': None, 'best': 0.0, 'entry': 0.0}
        return s

    def decide(self, x):
        a, t = x['asset'], x['t']
        o, c = int(x['open']), int(x['close'])
        L, p = self.L, self.p
        held_before = L.qty.get(a, 0)
        L.on_line(a, t, o, c)
        if self.t0 is None:
            self.t0 = t
        step = (t - self.t0) // STEP
        s = self.st(a)
        px = float(c)
        if L.qty.get(a, 0) > 0 and held_before == 0:
            s['best'] = s['entry'] = float(o)
            s['since'] = (t - self.t0) // STEP if self.t0 is not None else 0
        s['c'].append(px)
        s['ef'] = px if s['ef'] is None else s['ef'] + (px - s['ef']) * 2 / (p['fast'] + 1)
        s['es'] = px if s['es'] is None else s['es'] + (px - s['es']) * 2 / (p['slow'] + 1)
        if self.qual is not None and L.qty.get(self.qual, 0) == 0 and not any(q[1] == self.qual for q in L.pending) \
                and not any(q[1] == self.qual for q in L.carry):
            self.qual = None   # its buy never filled (no candle next step): look again
        if step >= 287:
            return HOLD
        held = L.qty.get(a, 0) > 0
        busy = any(q[1] == a for q in L.pending)
        if busy:
            return HOLD
        if held:
            if self.qual == a:
                # Hold the qualifying position qual_hold candles (it filled at this line's open when
                # qual_hold is 0), leaving it early only on a stop or near the end.
                if step - s.get('since', step) >= p['qual_hold'] or px < s['entry'] * (1 - p['stop']) or step >= 284:
                    self.qual = None
                    return sell(100) if L.order('sell', a, 100, t, c) else HOLD
                return HOLD
            s['best'] = max(s['best'], px)
            if px < s['es'] or px < s['best'] * (1 - p['trail']) or px < s['entry'] * (1 - p['stop']) or step >= 284:
                return sell(100) if L.order('sell', a, 100, t, c) else HOLD
            return HOLD
        n_pos = sum(1 for aa, q in L.qty.items() if q > 0) + sum(1 for q in L.pending if q[0] == 'buy')
        cl = s['c']
        if n_pos < p['max_pos'] and len(cl) > max(p['slow'], p['look']) and step < 260:
            ret = cl[-1] / cl[-1 - p['look']] - 1
            if s['ef'] > s['es'] and ret > p['entry_ret'] and px >= max(cl[-p['look']:]) * 0.998:
                return buy(p['pct']) if L.order('buy', a, p['pct'], t, c) else HOLD
        # Qualifying round trip: prefer a line whose BTC price just dropped (short-term mean reversion
        # makes the 1-candle hold slightly cheaper on average); fall back to any line late in the window.
        dip = len(cl) > p['qual_look'] and cl[-1] / cl[-1 - p['qual_look']] - 1 < -p['qual_drop'] \
            and a in p['qual_assets']
        late = step >= p['qualify_last'] - 10
        if L.trades == 0 and not L.pending and self.qual is None and n_pos == 0 \
                and p['qualify_from'] <= step <= p['qualify_last'] and (dip or late):
            if L.order('buy', a, 20, t, c):
                self.qual = a
                return buy(20)
        return HOLD


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        try:
            ans = bot.decide(json.loads(line))
        except Exception:
            ans = HOLD
        out.write(ans + '\n')
        out.flush()


if __name__ == '__main__':
    main()
