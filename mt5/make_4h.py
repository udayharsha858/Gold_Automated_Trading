"""Write GoldTrendDemo4h.mq5 from GoldTrendDemo.mq5, so the two bots cannot drift apart.

python mt5/make_4h.py
"""
from pathlib import Path

HERE = Path(__file__).parent

DAY_LOSS = '''//+------------------------------------------------------------------+
//| True when today's closed trades lost InpDailyLoss or more        |
//+------------------------------------------------------------------+
bool DayLimitHit()
  {
   datetime start = iTime(_Symbol, PERIOD_D1, 0);
   if(start == 0 || !HistorySelect(start, TimeCurrent() + 60))
      return(true);        // unknown: do not trade
   double sum = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal != 0 && HistoryDealGetString(deal, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(deal, DEAL_TIME) >= start &&
         HistoryDealGetInteger(deal, DEAL_MAGIC) == InpMagic)
         sum += HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) +
                HistoryDealGetDouble(deal, DEAL_COMMISSION);
     }
   return(sum <= -(AccountInfoDouble(ACCOUNT_BALANCE) - sum) * InpDailyLoss / 100.0);
  }

//+------------------------------------------------------------------+
bool TradedThisBar()'''

# (text in the 1D bot, text in the 4h bot, how often it occurs). Order matters.
CHANGES = [
    ("//| GoldTrendDemo.mq5                                                |",
     "//| GoldTrendDemo4h.mq5, made by make_4h.py from GoldTrendDemo.mq5   |", 1),
    ("//| Gold multi-day trend following. Same rules as goldbot/trend.py   |\n"
     "//| and tradingview/gold_trend.pine.                                 |",
     "//| Gold trend following on 4-hour bars, whatever the chart shows.   |\n"
     "//| Same rules as goldbot/trend.py with timeframe 4h.                |", 1),
    ("PERIOD_D1", "PERIOD_H4", 5),
    ("20261229;", "20261230;", 1),
    ("GoldTrendAuto", "GoldTrendAuto4h", 1),
    ("GoldTrendDemo works", "GoldTrendDemo4h works", 1),
    ("attach GoldTrendDemo to", "attach GoldTrendDemo4h to", 1),
    ("GoldTrendDemo: a setting", "GoldTrendDemo4h: a setting", 1),
    ("Gold trend, DEMO only", "Gold trend 4h, DEMO only", 1),
    ('"Gold trend: "', '"Gold trend 4h: "', 2),
    ('"gold trend"', '"gold trend 4h"', 4),
    ("// Entry: N-day high/low", "// Entry: N-bar high/low", 1),
    ("// ATR days", "// ATR bars", 1),
    ("// Trend EMA days", "// Trend EMA bars", 1),
    ("// Trend momentum days", "// Trend momentum bars", 1),
    ("// Skip the day if price", "// Skip the bar if price", 1),
    ("// The plan for today, from completed daily bars only", "// The plan for this 4h bar, from completed 4h bars only", 1),
    ("Waiting for daily price history", "Waiting for 4h price history", 1),
    ("no order today", "no order on this bar", 1),
    ("A trade already ran today, next check tomorrow", "A trade already ran on this bar, next check on the next one", 1),
    ("skipping today", "skipping this bar", 1),
    ("from completed days  ", "from completed bars  ", 1),
    ("// starts at 1: today is not finished", "// starts at 1: this bar is not finished", 1),
    ("the best daily close", "the best 4h close   ", 1),
    ("never backwards       |", "never backwards    |", 1),
    ("// opened today, the first stop stands", "// opened on this bar, the first stop stands", 1),
    ("MathMin(n, 14)", "MathMin(n, 42)", 1),
    ("has Sunday daily bars", "has Sunday bars", 2),
    ("bool TradedToday()", DAY_LOSS, 1),
    ("TradedToday()", "TradedThisBar()", 1),
    ("   else if(g_side == 0)\n",
     "   else if(DayLimitHit())\n     {\n      CancelPending();\n"
     '      g_status = "Daily loss limit reached, no new trades today";\n      Notify(g_status);\n     }\n'
     "   else if(g_side == 0)\n", 1),
    ("input double InpMaxGap", "input double InpDailyLoss     = 2.0;    // No new trades today after this loss (% of balance)\ninput double InpMaxGap", 1),
    ("InpMaxDrawdown <= 0 ||", "InpDailyLoss <= 0 || InpMaxDrawdown <= 0 ||", 1),
]


def make() -> str:
    text = (HERE / "GoldTrendDemo.mq5").read_text()
    for old, new, count in CHANGES:
        if text.count(old) != count:
            raise SystemExit(f"expected {count} of {old!r}, found {text.count(old)}")
        text = text.replace(old, new)
    return text


if __name__ == "__main__":
    (HERE / "GoldTrendDemo4h.mq5").write_text(make())
