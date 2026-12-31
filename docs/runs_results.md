# Months and winning or losing runs

Asked by Uday, 31 Dec 2026: the yearly result is the net of wins and losses, so could a run of wins reach +8% in a month? Run: `python -m goldbot.runs`.
Both demo bots with the one-trade rule, BrightFunded costs, no compounding, trades counted on the day they close. The bots' own stops and the 3% daily cap are not included. Prices end 13 Nov 2026.

| 2026 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov 1-13 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.5% risk | -4.5 | +4.8 | +1.9 | -3.0 | +6.7 | -1.9 | -2.7 | +0.6 | +6.3 | +9.3 | -1.7 |
| 1% risk | -8.9 | +9.7 | +3.8 | -6.0 | +13.4 | -3.7 | -5.5 | +1.1 | +12.7 | +18.6 | -3.4 |

- 2026 at 0.5%: wins +100.4%, losses -84.5%, net +15.9%.
- 2022-2026, 58 months: 26 up. Best October 2026, worst September 2025 (-4.8% at 0.5%, -9.5% at 1%). Months at +8% or more: 1 at 0.5%, 7 at 1%.
- Longest winning run: 10 trades, 5-13 March 2026, +6.0% at 0.5%. Longest losing run: 15 trades, 13 Dec 2024 to 21 Jan 2025, -7.5% at 0.5%.

## Can a good run be told in advance?

Not from what came before. After an up month the next was up 10 of 26 times, after a down month 15 of 31. The correlation between one month and the next is 0.01.
A trade after a win won 42% of the time, the same as all trades. After four wins it was 56%, but that happened only 34 times, and part of it is that the Trend bot wins more often than the SL1 bot.
