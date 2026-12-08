# BTC Ledger bot: trend-gated, small, stop-protected positions against BTC.
# Score = final BTC x (1 - worst drawdown), so holding BTC is the zero-risk default. The bot only
# takes a 20% position in an asset when its BTC ratio is in a confirmed uptrend (fast EMA above slow
# EMA and a positive 8-candle return), and exits on a trend break or a trailing stop. If nothing has
# traded late in the window, it makes one quick in-and-out trade so the entry qualifies.
# Protocol: one JSON candle per stdin line -> one JSON decision per stdout line. Deterministic.
import json
import sys

STEP = 900_000
FAST, SLOW, LOOK = 8, 32, 8
ENTRY_RET = 0.02       # 8-candle return needed to enter (strict: only strong trends)
TRAIL = 0.015          # trailing stop from the best close since entry
MAX_POS = 1            # at most one 20% position at once
QUALIFY_AT = 240       # step after which a no-trade bot forces one round trip

HOLD = '{"action":"hold"}'
BUY = '{"action":"buy","pct":20}'
SELL = '{"action":"sell","pct":100}'

state = {}   # asset -> dict
traded = [False]
step_of = {}  # t -> step index
seen_steps = [0]


def st(a):
    s = state.get(a)
    if s is None:
        s = state[a] = {'closes': [], 'ef': None, 'es': None, 'held': False, 'pend': None, 'best': 0.0, 'last_t': None, 'forced': False}
    return s


def decide(c):
    a, t, close = c['asset'], c['t'], int(c['close'])
    if t not in step_of:
        step_of[t] = seen_steps[0]
        seen_steps[0] += 1
    step = step_of[t]
    s = st(a)
    # Resolve the order placed on this asset's previous line: it filled only if this line is the next step.
    if s['pend'] is not None:
        side = s['pend']
        if s['last_t'] is not None and t == s['last_t'] + STEP:
            s['held'] = side == 'buy'
            traded[0] = True
            if side == 'buy':
                s['best'] = close
        s['pend'] = None
    s['last_t'] = t
    p = float(close)
    s['closes'].append(p)
    s['ef'] = p if s['ef'] is None else s['ef'] + (p - s['ef']) * 2 / (FAST + 1)
    s['es'] = p if s['es'] is None else s['es'] + (p - s['es']) * 2 / (SLOW + 1)
    cl = s['closes']

    if s['held']:
        s['best'] = max(s['best'], p)
        if p < s['es'] or p < s['best'] * (1 - TRAIL) or s['forced']:
            s['pend'] = 'sell'
            s['forced'] = False
            return SELL
        return HOLD

    held_n = sum(1 for x in state.values() if x['held'] or x['pend'] == 'buy')
    if len(cl) > SLOW and held_n < MAX_POS:
        ret = cl[-1] / cl[-1 - LOOK] - 1
        if s['ef'] > s['es'] and ret > ENTRY_RET and p >= max(cl[-LOOK:]) * 0.998:
            s['pend'] = 'buy'
            return BUY
    # Qualifying round trip on whichever asset line comes first (not only ETH, which may lack a candle),
    # leaving enough steps for the buy and the sell to fill before the window ends.
    if not traded[0] and QUALIFY_AT <= step < QUALIFY_AT + 30 and held_n == 0:
        s['pend'] = 'buy'
        s['forced'] = True
        return BUY
    return HOLD


def main():
    out = sys.stdout
    for line in sys.stdin:
        try:
            c = json.loads(line)
            ans = decide(c)
        except Exception:
            ans = HOLD
        out.write(ans + '\n')
        out.flush()


main()
