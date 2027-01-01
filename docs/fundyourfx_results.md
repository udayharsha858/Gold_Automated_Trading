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
  a trade is open and during news. v1.80 does both (`InpNoHedge`, `InpNewsOrder`).
* Assumed: the firm's gold spread and commission are not published, so $0.28 an ounce together and $0.10 slippage a fill; a payout takes the whole profit and the $47,000 floor stays; weekly payouts; amounts are before the
  profit split, which starts at 50%. Accounts overlap, so they are not 48 separate proofs. The stop is at the broker from the start. Past prices, no guarantee.

## From a balance of $48,385.45

Run: `python -m goldbot.fundyourfx now`. The limits still count from $50,000. One start each week of January 2022 to November 2025 (202, overlapping), each for a year: does the account get to $50,150, the first possible
payout, before the bot has to stop? No commission, as the account's history shows. Spread zero or $0.20, $0.10 slippage a fill. `InpSafety` 25 stops the bots at $47,750, 10 at $47,300.

```
          open trade at news  spread  bot stops at  risk_%  starts  back_%  bot stopped_%  firm limit_%  still open_%  days back, median  slowest quarter            back_% by start year
                  stays open     0.0         47750    0.50     202      31             69             0             0               18.0             48.0 2022:25 2023:38 2024:30 2025:31
                  stays open     0.0         47750    0.35     202      36             64             0             0               43.0             80.0 2022:29 2023:42 2024:36 2025:38
                  stays open     0.0         47750    0.25     202      39             61             0             0               95.0            165.0 2022:33 2023:52 2024:38 2025:33
                  stays open     0.0         47750    0.15     202      27             50             0            24              131.0            301.0  2022:27 2023:4 2024:47 2025:29
                  stays open     0.0         47750    0.10     202      20             29             0            51              229.0            265.0   2022:0 2023:0 2024:60 2025:18
                  stays open     0.0         47300    0.50     202      49             51             0             0               29.0             58.0 2022:40 2023:63 2024:47 2025:44
                  stays open     0.0         47300    0.35     202      50             50             0             0               60.0            107.0 2022:46 2023:63 2024:43 2025:44
                  stays open     0.0         47300    0.25     202      51             47             0             2              115.0            193.0 2022:46 2023:56 2024:47 2025:56
                  stays open     0.0         47300    0.15     202      39             20             0            41              183.0            297.0 2022:27 2023:12 2024:83 2025:33
                  stays open     0.0         47300    0.10     202      20              1             0            78              233.0            275.0   2022:0 2023:0 2024:62 2025:18
                      closes     0.0         47300    0.35     202      49             51             0             0               71.0            117.0 2022:44 2023:62 2024:47 2025:42
                      closes     0.0         47300    0.25     202      43             45             0            12              117.0            201.0 2022:54 2023:38 2024:47 2025:31
closes, 8:30 and 10:00 daily     0.0         47300    0.35     202      45             50             0             5               87.0            157.0 2022:90 2023:21 2024:34 2025:31
closes, 8:30 and 10:00 daily     0.0         47300    0.25     202      39             45             0            16              116.0            198.0  2022:75 2023:0 2024:43 2025:36
                  stays open     0.2         47750    0.50     202      22             78             0             0               40.0             64.0  2022:25 2023:0 2024:42 2025:20
                  stays open     0.2         47750    0.35     202      25             73             0             2               58.0             80.0  2022:37 2023:0 2024:43 2025:18
                  stays open     0.2         47750    0.25     202      22             69             0             9               80.0            101.0  2022:19 2023:0 2024:51 2025:18
                  stays open     0.2         47750    0.15     202      10             46             0            44              176.0            211.0    2022:0 2023:0 2024:40 2025:0
                  stays open     0.2         47750    0.10     202       0             26             0            73              295.0            295.0     2022:0 2023:0 2024:2 2025:0
                  stays open     0.2         47300    0.50     202      28             71             0             1               44.0             61.0  2022:37 2023:0 2024:45 2025:29
                  stays open     0.2         47300    0.35     202      33             61             0             6               66.0            103.0  2022:50 2023:0 2024:57 2025:22
                  stays open     0.2         47300    0.25     202      27             45             0            28               87.0            163.0  2022:19 2023:0 2024:62 2025:27
                  stays open     0.2         47300    0.15     202      11             15             0            73              183.0            221.0    2022:0 2023:0 2024:42 2025:2
                  stays open     0.2         47300    0.10     202       0              0             0           100              295.0            295.0     2022:0 2023:0 2024:2 2025:0
                      closes     0.2         47300    0.35     202      29             62             0             9               88.0            160.0  2022:46 2023:0 2024:51 2025:16
                      closes     0.2         47300    0.25     202      20             50             0            30              155.0            211.0  2022:12 2023:0 2024:53 2025:16
closes, 8:30 and 10:00 daily     0.2         47300    0.35     202      49             47             0             5              173.0            247.0 2022:73 2023:15 2024:74 2025:29
closes, 8:30 and 10:00 daily     0.2         47300    0.25     202      40             25             0            35              164.0            254.0  2022:35 2023:6 2024:85 2025:33
```

* The distance up is $1,765 and down to the bot's stop $635 (or $1,085 with `InpSafety` 10). Pure chance would give about 26% (38%).
* 0.25% risk with `InpSafety` 10: back in 51% of the starts at zero spread and 27% at $0.20. Less risk mostly means waiting longer, not getting back more often.
* **`InpStartBalance` must be 50000 in both bots here.** At 0 the bot counts from the balance at its first run: it would stop at about $46,208, below the firm's floor of $47,000.
* **0.35% risk, Uday's choice (1 Jan 2027), zero spread, stop at $47,300, trades closed before news: back in 49% of the starts, stopped in 51%, median 71 days.** With trades left open at news 50% and 60 days. With a
  close at 8:30 and 10:00 New York every day, which is more news than there is, 45%.
* "closes" = the trade is closed 7 minutes before news, as the firm's help article on stops during news asks. Signals the bots could take after such a close are left out of the test.
