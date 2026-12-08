# Strategy

The score is final BTC × (1 − worst drawdown), and every price is quoted in BTC, so staying in BTC
has no drawdown. The bot treats BTC as its home and only leaves it for strong, confirmed trends.

- **Signal (per asset: ETH, SOL, RAY):** an 8-candle EMA and a 32-candle EMA of the asset's BTC price.
  It buys 20% of total holdings only when the fast EMA is above the slow one, the last 8 candles
  rose at least 2%, and the close is within 0.2% of the 8-candle high.
- **Size:** at most one position at a time, always 20% (the rule minimum), so one bad trade costs little.
- **Exit:** sell 100% when the close falls below the slow EMA or 1.5% below the best close since entry.
- **Qualifying trade:** if nothing has traded by step 240 of 288, it buys 20% ETH and sells on the next
  candle, so the entry meets the one-trade rule at a cost of about 0.12% of holdings.
- Fills are inferred as the rules describe (an order fills when the asset's next line is 15 minutes
  later). No randomness: both runs give the same answers.

On the practice window (1–4 December 2026) it scores about 1.0000 BTC with a worst drawdown under 0.9%,
while the kit's one-candle momentum baseline scores about 0.62.
