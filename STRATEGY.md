# Strategy (v2)

Score = final BTC × (1 − worst drawdown), every price quoted in BTC, 0.3% fee per trade, and the final
replays an unseen window (11–14 December 2026). So the bot is built for that unseen window, not for the
practice one.

**How it was chosen.** A replica of the house ledger (exact integers, same fills, fees and score, checked
equal to the server's practice score of v1) replayed the bot on 237 historical 3-day windows of ETH, SOL and
RAY against BTC (15-minute candles, March–December 2026). Short-horizon momentum and mean reversion of these
BTC ratios are tiny (correlations ±0.02–0.06), well under the 0.6% round-trip fee, so no small, frequent
trading survives. The prize goes to the top three of a large field, so the bot takes concentrated, rare
bets on strong trends and otherwise sits in BTC.

- **Home is BTC.** With no position the equity curve is flat: no drawdown.
- **Entry (buy 100%).** On an asset's line, when its 12-candle EMA is above its 48-candle EMA, its BTC price
  rose at least 4% over the last 16 candles, and the close is within 0.2% of the 16-candle high. At most one
  position at a time, none after step 260.
- **Exit (sell 100%).** Close below the 48-candle EMA, 2% under the best close since the fill, 1.5% under the
  fill price, or step 284 (so the sale fills before the end).
- **Qualifying trade.** An entry needs one filled trade. If none has happened by step 200, it buys 20% of
  SOL after a 1% dip over 4 candles (SOL/BTC mean-reverts slightly), or any asset from step 260, and sells
  on the next candle (about 0.12% of holdings in fees).
- **Exact bookkeeping.** The bot mirrors the house ledger (fills at the next open, 0.3% fee, integer pBTC),
  so it always knows its balance and positions. Deterministic: no clock, no randomness.

History (237 windows): mean 0.981, median 0.997, 4% of windows above 1.0, best 1.32. Practice window: 1.0061.
