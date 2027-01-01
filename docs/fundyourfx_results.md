# FundYourFX Instant Classic, $50,000: both bots on past prices

Run: `python -m goldbot.fundyourfx`. One account starts each month from January 2022 to December 2025 (48) and runs for a year. Rules from the firm's help pages, read 1 Jan 2027: 4% a day, 6% in total (static), no trade
opened around red news, no hedging, six trading days and $150 for a payout. The bots stop a quarter earlier, at 3% and 4.5%.

```
bots as they are: 10 times both bots have a trade open, 6 of them in opposite directions; 898 trades since 2022
waiting order removed while a trade is open and in the news pause: 888 trades; held under 60 s by the minute prices: 2
 risk_%                              rules  accounts  broke the firm's limit  bot stopped  alive  no payout  payouts a year  profit paid, median $  average $  lowest balance
   0.50                static, no 25% rule        48                       0           36     12         13             2.6                    916       1894           47781
   0.50                   static, 25% rule        48                       0           29     19         36             0.2                      0        926           47752
   0.50 static, 25% rule, day closes at 2R        48                       0           24     24         35             0.3                      0       1008           47752
   0.50      static, 25% rule, $1,500 kept        48                       0           24     24         47             0.0                      0         60           47752
   0.50                 trailing, 25% rule        48                       0           41      7         37             0.2                      0        829           47795
   0.25                static, no 25% rule        48                       0           10     38          7             3.6                   1161       1361           47786
   0.25                   static, 25% rule        48                       0            3     45         38             0.2                      0        337           47789
   0.25 static, 25% rule, day closes at 2R        48                       0            3     45         35             0.3                      0        501           47775
   0.25      static, 25% rule, $1,500 kept        48                       0            2     46         48             0.0                      0          0           47789
   0.25                 trailing, 25% rule        48                       0           20     28         38             0.2                      0        337           47796
0.5 by calendar year, 25% rule: [(2022, 'alive', 0, 0, 1686), (2023, 'alive', 0, 0, -960), (2024, 'bot stopped', 0, 0, -2165), (2025, 'bot stopped', 0, 0, -2165), (2026, 'bot stopped', 0, 0, -2229)]
0.25 by calendar year, 25% rule: [(2022, 'alive', 0, 0, 855), (2023, 'alive', 0, 0, -470), (2024, 'alive', 0, 0, 1833), (2025, 'alive', 0, 0, -848), (2026, 'alive', 0, 0, 2906)]
```

* No account broke the firm's limit, because the bots stop before it. "bot stopped" = the bot no longer trades at the end, because one more loss could take it past -4.5%.
* 0.25% risk: 3 of 48 accounts stopped. 0.5%: 29 of 48.
* The 25% best-day rule is known from review sites only. With it 38 of 48 accounts at 0.25% get no payout within a year, without it 7.
* A 6% limit that trails (one review says the firm's trading rules describe it so) stops 20 of 48 at 0.25%.
* As they are, the bots can hedge: a waiting SL1 order may fill against an open Trend trade, 6 times since 2022. The firm forbids it "under any circumstances". The test assumes the order is taken away while
  a trade is open and during news. v1.70 can do the second (`InpNewsOrder`), not the first.
* Assumed: the firm's gold spread and commission are not published, so $0.28 an ounce together and $0.10 slippage a fill; a payout takes the whole profit and the $47,000 floor stays; weekly payouts; amounts are before the
  profit split, which starts at 50%. Accounts overlap, so they are not 48 separate proofs. The stop is at the broker from the start. Past prices, no guarantee.
