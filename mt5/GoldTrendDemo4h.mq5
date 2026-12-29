//+------------------------------------------------------------------+
//| GoldTrendDemo4h.mq5, made by make_4h.py from GoldTrendDemo.mq5   |
//| Gold trend following on 4-hour bars, whatever the chart shows.   |
//| Same rules as goldbot/trend.py with timeframe 4h.                |
//|                                                                  |
//| DEMO ACCOUNTS ONLY: it refuses to start on a real account.       |
//| No profitable edge has been proven. Never put passwords here.    |
//+------------------------------------------------------------------+
#property copyright "Gold Automated Trading"
#property version   "1.00"

#include <Trade/Trade.mqh>

input int    InpChannelDays   = 20;     // Entry: N-bar high/low
input int    InpAtrDays       = 20;     // ATR bars
input double InpAtrMult       = 3.0;    // Stop distance (x ATR)
input int    InpEmaDays       = 50;     // Trend EMA bars
input int    InpMomentumDays  = 20;     // Trend momentum bars
input bool   InpAllowShort    = true;   // Allow sell trades
input double InpRiskPercent   = 0.5;    // Risk per trade (% of balance), at most 2
input double InpMaxDrawdown   = 10.0;   // Stop new trades after this fall from the peak (%)
input double InpDailyProfit   = 3.0;    // Close the day at this profit (% of the day's starting equity, 0 = off)
input double InpDailyLoss     = 2.0;    // No new trades today after this loss (% of balance)
input double InpMaxGap        = 0.25;   // Skip the bar if price is already this far past entry (x risk)
input bool   InpAutoAtStart   = false;  // Start with auto trading ON
input bool   InpResetSafety   = false;  // Reset the drawdown safety stop
input bool   InpPhoneAlerts   = false;  // Send alerts to the MT5 phone app
input long   InpMagic         = 20261230; // Bot id

CTrade   g_trade;
bool     g_auto = false;
bool     g_tester = false;
string   g_peakName;
string   g_dayName;
string   g_startName;
string   g_movedName;
ulong    g_lastExit = 0;
double   g_lastEquity = 0;
string   g_status = "";
string   g_lastAlert = "";
datetime g_nextSync = 0;

// The plan for this 4h bar, from completed 4h bars only
int      g_side = 0;       // +1 buy, -1 sell, 0 no trade
double   g_level = 0;
double   g_stop = 0;
double   g_atr = 0;
datetime g_planDay = 0;
datetime g_planTime = 0;
bool     g_sundayBars = false;

const string BUTTON = "GoldTrendAuto4h";

//+------------------------------------------------------------------+
int OnInit()
  {
   g_tester = (MQLInfoInteger(MQL_TESTER) != 0);
   if(!IsDemo())
     {
      Alert("GoldTrendDemo4h works on DEMO accounts only. This account is not a demo account.");
      return(INIT_FAILED);
     }
   string name = _Symbol;
   StringToUpper(name);
   if(StringFind(name, "XAU") < 0 && StringFind(name, "GOLD") < 0)
     {
      Alert("Please attach GoldTrendDemo4h to a gold chart, for example XAUUSD.");
      return(INIT_FAILED);
     }
   if(InpChannelDays < 2 || InpAtrDays < 2 || InpEmaDays < 2 || InpMomentumDays < 1 || InpAtrMult <= 0 ||
      InpRiskPercent <= 0 || InpRiskPercent > 2 || InpDailyProfit < 0 || InpDailyLoss <= 0 || InpMaxDrawdown <= 0 || InpMaxDrawdown >= 100)
     {
      Alert("GoldTrendDemo4h: a setting is out of range.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_auto = g_tester || InpAutoAtStart;
   g_peakName = "GTD_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(InpMagic);
   g_dayName = g_peakName + "_day";
   g_startName = g_peakName + "_start";
   g_movedName = g_peakName + "_moved";
   if(InpResetSafety || !GlobalVariableCheck(g_peakName))
      GlobalVariableSet(g_peakName, AccountInfoDouble(ACCOUNT_BALANCE));
   if(!g_tester)
     {
      DrawButton();
      EventSetTimer(5);
     }
   return(INIT_SUCCEEDED);
  }

bool IsDemo()
  {
   return(g_tester || AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO);
  }

void OnDeinit(const int reason)
  {
   if(g_tester)
      return;
   EventKillTimer();
   ObjectDelete(0, BUTTON);
   Comment("");
   // Orders and stops stay at the broker, so closing the terminal does not remove protection.
  }

void OnTick()  { Sync(); }
void OnTimer() { Sync(); }

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
  {
   if(id != CHARTEVENT_OBJECT_CLICK || sparam != BUTTON)
      return;
   g_auto = !g_auto;
   if(!g_auto)
      CancelPending();    // an open trade keeps its stop and is still managed
   DrawButton();
   g_nextSync = 0;
   Sync();
  }

//+------------------------------------------------------------------+
//| Compare what should exist with what does, and fix the difference.|
//| Nothing is remembered between calls, so a restart is safe.       |
//+------------------------------------------------------------------+
void Sync()
  {
   datetime now = TimeCurrent();
   TrackDay(now);
   if(now < g_nextSync)
      return;
   g_nextSync = now + (g_tester ? 60 : 1);
   if(!IsDemo())
      return;

   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double peak = MathMax(GlobalVariableGet(g_peakName), balance);
   GlobalVariableSet(g_peakName, peak);
   bool halted = (balance <= peak * (1.0 - InpMaxDrawdown / 100.0));

   if(!MakePlan())
     {
      g_status = "Waiting for 4h price history";
      Show(halted);
      return;
     }

   ulong ticket = FindPosition();
   if(ticket != 0)
     {
      CancelPending();
      TrailStop(ticket);
     }
   else if(halted)
     {
      CancelPending();
      g_status = "SAFETY STOP: drawdown limit reached, no new trades";
      Notify(g_status);
     }
   else if(DayLimitHit())
     {
      CancelPending();
      g_status = "Daily loss limit reached, no new trades today";
      Notify(g_status);
     }
   else if(DayProfitHit())
     {
      CancelPending();
      g_status = StringFormat("Daily profit of %.1f%% reached, done for today", InpDailyProfit);
      Notify(g_status);
     }
   else if(g_side == 0)
     {
      CancelPending();
      g_status = "No clear trend, no order on this bar";
     }
   else if(TradedThisBar())
     {
      CancelPending();
      g_status = "A trade already ran on this bar, next check on the next one";
     }
   else
     {
      string plan = StringFormat("%s at %s, stop %s", g_side > 0 ? "BUY" : "SELL",
                                 DoubleToString(g_level, _Digits), DoubleToString(g_stop, _Digits));
      if(g_auto)
         PlaceEntry(plan);
      else
        {
         g_status = "Signal only: " + plan;
         Notify(g_status);
        }
     }
   Show(halted);
  }

//+------------------------------------------------------------------+
//| Remember the account's equity at the start of each server day    |
//+------------------------------------------------------------------+
void TrackDay(const datetime now)
  {
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double midnight = (double)(now - now % 86400);
   if(!GlobalVariableCheck(g_dayName) || GlobalVariableGet(g_dayName) != midnight)
     {
      GlobalVariableSet(g_dayName, midnight);
      GlobalVariableSet(g_startName, g_lastEquity > 0 ? g_lastEquity : equity);
     }
   g_lastEquity = equity;
  }

double DayTarget()
  {
   return(GlobalVariableGet(g_startName) * (1.0 + InpDailyProfit / 100.0));
  }

bool DayProfitHit()
  {
   // A hair of tolerance, because the last fill can be a few cents off
   return(InpDailyProfit > 0 && AccountInfoDouble(ACCOUNT_BALANCE) >= DayTarget() * 0.9995);
  }

//+------------------------------------------------------------------+
//| Price at which the selected position brings the day to its target|
//| It is sent to the broker as the take profit. 0 means none.       |
//+------------------------------------------------------------------+
double DayTargetPrice(const int side, const double entry)
  {
   double gain = 0;
   ENUM_ORDER_TYPE type = (side > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(InpDailyProfit <= 0 ||
      !OrderCalcProfit(type, _Symbol, PositionGetDouble(POSITION_VOLUME), entry, entry + side, gain) || gain <= 0)
      return(0);
   double need = DayTarget() - AccountInfoDouble(ACCOUNT_BALANCE) - PositionGetDouble(POSITION_SWAP);
   return(RoundPrice(entry + side * need / gain));
  }

//+------------------------------------------------------------------+
//| Trend, entry level and stop from completed bars                  |
//+------------------------------------------------------------------+
bool MakePlan()
  {
   datetime today = iTime(_Symbol, PERIOD_H4, 0);
   if(today != 0 && today == g_planDay && TimeCurrent() - g_planTime < 600)
      return(true);
   g_planDay = 0;
   int need = MathMax(InpEmaDays * 5, MathMax(InpChannelDays, MathMax(InpAtrDays, InpMomentumDays)) + 2);
   MqlRates d[];
   ArraySetAsSeries(d, true);
   int n = CopyRates(_Symbol, PERIOD_H4, 1, need, d);   // starts at 1: this bar is not finished
   int least = MathMax(InpEmaDays, MathMax(InpChannelDays, MathMax(InpAtrDays, InpMomentumDays)) + 2);
   if(n < least)
      return(false);

   double k = 2.0 / (InpEmaDays + 1.0);
   double ema = d[n - 1].close;
   for(int i = n - 2; i >= 0; i--)
      ema += k * (d[i].close - ema);

   double sum = 0;
   for(int i = 0; i < InpAtrDays; i++)
      sum += MathMax(d[i].high, d[i + 1].close) - MathMin(d[i].low, d[i + 1].close);
   g_atr = sum / InpAtrDays;

   double top = d[0].high, bottom = d[0].low;
   for(int i = 1; i < InpChannelDays; i++)
     {
      top = MathMax(top, d[i].high);
      bottom = MathMin(bottom, d[i].low);
     }

   double last = d[0].close, past = d[InpMomentumDays].close;
   g_side = 0;
   if(last > ema && last > past)
      g_side = 1;
   if(last < ema && last < past && InpAllowShort)
      g_side = -1;
   g_level = RoundPrice(g_side >= 0 ? top : bottom);
   g_stop = RoundPrice(g_level - g_side * InpAtrMult * g_atr);

   g_sundayBars = false;
   for(int i = 0; i < MathMin(n, 42); i++)
     {
      MqlDateTime when;
      TimeToStruct(d[i].time, when);
      if(when.day_of_week == 0)
         g_sundayBars = true;
     }
   if(g_atr <= 0 || today == 0)
      return(false);
   if(g_sundayBars && g_planTime == 0)
      Print("This broker has Sunday bars, so results will differ from our backtest.");
   g_planDay = today;
   g_planTime = TimeCurrent();
   return(true);
  }

//+------------------------------------------------------------------+
void PlaceEntry(const string plan)
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0)
      return;
   double risk = MathAbs(g_level - g_stop);
   double price = (g_side > 0) ? ask : bid;
   double beyond = (price - g_level) * g_side;          // above zero: price is already past the entry
   double minGap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;

   ulong pending = FindPending();
   if(pending != 0)
     {
      if(OrderSelect(pending) && PendingMatches())
        {
         g_status = "AUTO: order waiting, " + plan;
         return;
        }
      if(!g_trade.OrderDelete(pending))
        {
         g_status = "Could not remove the old order: " + g_trade.ResultRetcodeDescription();
         return;
        }
     }

   if(beyond > InpMaxGap * risk)
     {
      g_status = "Price is already too far past the entry, skipping this bar";
      return;
     }
   string why = "";
   double lots = Lots(why);
   if(lots <= 0)
     {
      g_status = "No order: " + why;
      Notify(g_status);
      return;
     }

   bool ok;
   if(beyond >= 0)
      ok = (g_side > 0) ? g_trade.Buy(lots, _Symbol, 0, g_stop, 0, "gold trend 4h")
                        : g_trade.Sell(lots, _Symbol, 0, g_stop, 0, "gold trend 4h");
   else if(-beyond <= minGap)
     {
      g_status = "Price is very close to the entry, waiting";
      return;
     }
   else
      ok = (g_side > 0) ? g_trade.BuyStop(lots, g_level, _Symbol, g_stop, 0, ORDER_TIME_GTC, 0, "gold trend 4h")
                        : g_trade.SellStop(lots, g_level, _Symbol, g_stop, 0, ORDER_TIME_GTC, 0, "gold trend 4h");
   if(ok)
     {
      g_status = "AUTO: order sent, " + plan;
      Notify(g_status + StringFormat(", %.2f lots", lots));
     }
   else
     {
      g_status = "Order refused: " + g_trade.ResultRetcodeDescription();
      g_nextSync = TimeCurrent() + 30;   // the market may be closed, do not hammer the server
     }
  }

//+------------------------------------------------------------------+
//| Size so that a stop-out loses InpRiskPercent of the balance      |
//+------------------------------------------------------------------+
double Lots(string &why)
  {
   ENUM_ORDER_TYPE type = (g_side > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double spread = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double loss = 0, margin = 0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, g_level, g_stop - g_side * spread, loss) || loss >= 0)
     {
      why = "could not work out the risk";
      return(0);
     }
   double money = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPercent / 100.0;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double least = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double lots = MathFloor(money / -loss / step + 0.0000001) * step;
   lots = MathMin(lots, SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   if(lots < least)
     {
      why = StringFormat("account too small. The smallest size risks %.0f, the limit is %.0f", -loss * least, money);
      return(0);
     }
   if(!OrderCalcMargin(type, _Symbol, lots, g_level, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      why = "not enough free margin";
      return(0);
     }
   return(NormalizeDouble(lots, 8));
  }

//+------------------------------------------------------------------+
//| Move the stop behind the best 4h close   , never backwards    |
//| and keep the take profit at the daily profit target              |
//+------------------------------------------------------------------+
void TrailStop(const ulong ticket)
  {
   if(!PositionSelectByTicket(ticket))
      return;
   int side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   double entry = PositionGetDouble(POSITION_PRICE_OPEN);
   double current = PositionGetDouble(POSITION_SL);
   datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
   g_status = StringFormat("%s open from %s, stop %s", side > 0 ? "BUY" : "SELL",
                           DoubleToString(entry, _Digits), DoubleToString(current, _Digits));

   int days = iBarShift(_Symbol, PERIOD_H4, opened);
   double best = entry;
   for(int i = 1; i <= days; i++)
     {
      double c = iClose(_Symbol, PERIOD_H4, i);
      if(c > 0 && (c - best) * side > 0)
         best = c;
     }
   double wanted = RoundPrice(best - side * InpAtrMult * g_atr);
   if(current > 0 && (days < 1 || (wanted - current) * side < _Point))
      wanted = current;    // opened on this bar, or no better than the stop in place
   double target = DayTargetPrice(side, entry);
   if(MathAbs(wanted - current) < _Point && MathAbs(target - PositionGetDouble(POSITION_TP)) < _Point)
      return;

   double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double minGap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   bool ok;
   if((price - wanted) * side <= 0 || (target > 0 && (price - target) * side >= 0))
      ok = g_trade.PositionClose(ticket);           // price is already through the new stop or the day's target
   else if((price - wanted) * side <= minGap || (target > 0 && (target - price) * side <= minGap))
      return;
   else
     {
      ok = g_trade.PositionModify(ticket, wanted, target);
      if(ok && MathAbs(wanted - current) >= _Point)
         GlobalVariableSet(g_movedName, (double)PositionGetInteger(POSITION_IDENTIFIER));   // for the close reason
     }
   if(!ok)
     {
      g_status = "Stop change refused: " + g_trade.ResultRetcodeDescription();
      g_nextSync = TimeCurrent() + 30;
     }
  }

//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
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
bool TradedThisBar()
  {
   datetime start = iTime(_Symbol, PERIOD_H4, 0);
   if(start == 0 || !HistorySelect(start, TimeCurrent() + 60))
      return(true);        // unknown: do not trade
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal != 0 && HistoryDealGetString(deal, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(deal, DEAL_TIME) >= start &&
         (HistoryDealGetInteger(deal, DEAL_MAGIC) == InpMagic || HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_OUT))
         return(true);
     }
   return(false);
  }

ulong FindPosition()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagic)
         return(ticket);
     }
   return(0);
  }

ulong FindPending()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong ticket = OrderGetTicket(i);
      if(ticket != 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic)
         return(ticket);
     }
   return(0);
  }

bool PendingMatches()
  {
   long type = OrderGetInteger(ORDER_TYPE);
   return(type == (g_side > 0 ? ORDER_TYPE_BUY_STOP : ORDER_TYPE_SELL_STOP) &&
          MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - g_level) < _Point &&
          MathAbs(OrderGetDouble(ORDER_SL) - g_stop) < _Point);
  }

void CancelPending()
  {
   ulong ticket = FindPending();
   if(ticket != 0 && !g_trade.OrderDelete(ticket))
      Print("Could not cancel the order: ", g_trade.ResultRetcodeDescription());
  }

double RoundPrice(const double price)
  {
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick <= 0)
      tick = _Point;
   return(NormalizeDouble(MathRound(price / tick) * tick, _Digits));
  }

//+------------------------------------------------------------------+
void Notify(const string text)
  {
   if(g_tester || text == g_lastAlert)
      return;
   g_lastAlert = text;
   Alert("Gold trend 4h: ", text);
   if(InpPhoneAlerts)
      SendNotification("Gold trend 4h: " + text);
  }

//+------------------------------------------------------------------+
//| Last closed trade of this bot and why it closed                  |
//+------------------------------------------------------------------+
string LastExit(ulong &found)
  {
   found = 0;
   if(!HistorySelect(TimeCurrent() - 365 * 86400, TimeCurrent() + 60))
      return("");
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0 || HistoryDealGetString(deal, DEAL_SYMBOL) != _Symbol || HistoryDealGetInteger(deal, DEAL_ENTRY) != DEAL_ENTRY_OUT)
         continue;
      long id = HistoryDealGetInteger(deal, DEAL_POSITION_ID);
      bool ours = false;       // a trade closed by hand has no magic number, so look at how it was opened
      for(int k = i - 1; k >= 0 && !ours; k--)
        {
         ulong start = HistoryDealGetTicket(k);
         ours = (start != 0 && HistoryDealGetInteger(start, DEAL_POSITION_ID) == id &&
                 HistoryDealGetInteger(start, DEAL_ENTRY) == DEAL_ENTRY_IN && HistoryDealGetInteger(start, DEAL_MAGIC) == InpMagic);
        }
      if(!ours)
         continue;
      found = deal;
      long reason = HistoryDealGetInteger(deal, DEAL_REASON);
      bool moved = (GlobalVariableCheck(g_movedName) && GlobalVariableGet(g_movedName) == (double)id);
      string why = "closed by hand";
      if(reason == DEAL_REASON_SL)
         why = moved ? "moved stop hit, trend pulled back" : "stop loss hit";
      else if(reason == DEAL_REASON_TP)
         why = "day profit limit reached";
      else if(reason == DEAL_REASON_EXPERT)
         why = "closed by the bot, price was already past the stop or the day's profit limit";
      else if(reason == DEAL_REASON_SO)
         why = "closed by the broker, not enough margin";
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      return(StringFormat("Last trade closed at %s, %s %.2f. Why: %s",
                          DoubleToString(HistoryDealGetDouble(deal, DEAL_PRICE), _Digits), result >= 0 ? "profit" : "loss", MathAbs(result), why));
     }
   return("");
  }

void Show(const bool halted)
  {
   if(g_tester)
      return;
   string trend = (g_side > 0) ? "UP" : (g_side < 0) ? "DOWN" : "UNCLEAR";
   string warn = "";
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
      warn = "\nTurn on Algo Trading in MT5, otherwise no order can be sent.";
   if(g_sundayBars)
      warn += "\nThis broker has Sunday bars, so results will differ from our backtest.";
   ulong deal = 0;
   string last = LastExit(deal);
   if(deal != g_lastExit && TimeCurrent() - HistoryDealGetInteger(deal, DEAL_TIME) < 300)
      Notify(last);                                   // only for a fresh close, not after a restart
   g_lastExit = deal;
   Comment("\n\n\n\nGold trend 4h, DEMO only\nTrend: ", trend, "\n", g_status, last == "" ? "" : "\n" + last,
           halted ? "\nSafety stop is active" : "", warn);
  }

void DrawButton()
  {
   if(ObjectFind(0, BUTTON) < 0)
     {
      ObjectCreate(0, BUTTON, OBJ_BUTTON, 0, 0, 0);
      ObjectSetInteger(0, BUTTON, OBJPROP_XDISTANCE, 10);
      ObjectSetInteger(0, BUTTON, OBJPROP_YDISTANCE, 25);
      ObjectSetInteger(0, BUTTON, OBJPROP_XSIZE, 130);
      ObjectSetInteger(0, BUTTON, OBJPROP_YSIZE, 28);
      ObjectSetInteger(0, BUTTON, OBJPROP_COLOR, clrWhite);
     }
   ObjectSetString(0, BUTTON, OBJPROP_TEXT, g_auto ? "AUTO: ON" : "AUTO: OFF");
   ObjectSetInteger(0, BUTTON, OBJPROP_BGCOLOR, g_auto ? clrGreen : clrFireBrick);
   ObjectSetInteger(0, BUTTON, OBJPROP_STATE, false);
   ChartRedraw();
  }
//+------------------------------------------------------------------+
