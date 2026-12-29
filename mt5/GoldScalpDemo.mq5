//+------------------------------------------------------------------+
//| GoldScalpDemo.mq5                                                |
//| Gold scalping on 5m or 15m with 30m and 1h confirmation.         |
//| Same rules as "strong_break" with the "wide" exit in             |
//| goldbot/confluence.py and tradingview/gold_scalp_mtf.pine.       |
//|                                                                  |
//| DEMO ACCOUNTS ONLY. No profitable edge has been proven.          |
//| A prop firm's evaluation account can look like a demo account to |
//| MT5, so accounts with "bright" in their name get signals only.   |
//| Never put passwords here.                                        |
//+------------------------------------------------------------------+
#property copyright "Gold Automated Trading"
#property version   "1.00"

#include <Trade/Trade.mqh>

input double InpRiskPercent   = 0.25;   // Risk per trade (% of balance), at most 1
input double InpExtraCost     = 0.28;   // Commission and slippage per ounce, for the lot size ($)
input double InpDailyProfit   = 3.0;    // Close the day at this profit (% of the day's starting equity, 0 = off)
input double InpDailyLoss     = 3.0;    // No new trade if the day could lose this much (%)
input double InpTotalLoss     = 6.0;    // No new trade if the account could lose this much from its start (%)
input double InpStopPart      = 0.25;   // Stop (part of the average daily range)
input double InpTargetPart    = 0.50;   // Target (part of the average daily range)
input double InpAdxLevel      = 22.0;   // ADX needed on 30m and 1h (0 = off)
input int    InpHoldSeconds   = 60;     // No target or rule exit before this many seconds
input int    InpServerAhead   = 7;      // Hours the broker's clock is ahead of New York
input bool   InpAutoAtStart   = false;  // Start with auto trading ON
input bool   InpResetSafety   = false;  // Count the total loss from today's balance
input bool   InpPhoneAlerts   = false;  // Send alerts to the MT5 phone app
input long   InpMagic         = 20261230; // Bot id

CTrade   g_trade;
bool     g_auto = false;
bool     g_tester = false;
bool     g_signalOnly = false;
string   g_baseName;
string   g_dayName;
string   g_startName;
string   g_goalName;
ulong    g_lastExit = 0;
double   g_lastEquity = 0;
string   g_status = "";
string   g_lastAlert = "";
string   g_trendText = "";
datetime g_nextSync = 0;
datetime g_doneCandle = 0;
bool     g_wasOpen = false;

const string BUTTON = "GoldScalpAuto";
const int LATE = 120;                    // a signal older than this many seconds is skipped
const int DAY = 86400;

//+------------------------------------------------------------------+
int OnInit()
  {
   g_tester = (MQLInfoInteger(MQL_TESTER) != 0);
   if(!IsDemo())
     {
      Alert("GoldScalpDemo works on DEMO accounts only. This account is not a demo account.");
      return(INIT_FAILED);
     }
   string name = _Symbol;
   StringToUpper(name);
   if(StringFind(name, "XAU") < 0 && StringFind(name, "GOLD") < 0)
     {
      Alert("Please attach GoldScalpDemo to a gold chart, for example XAUUSD.");
      return(INIT_FAILED);
     }
   if(_Period != PERIOD_M5 && _Period != PERIOD_M15)
     {
      Alert("Please use GoldScalpDemo on a 5 minute or 15 minute chart.");
      return(INIT_FAILED);
     }
   if(InpRiskPercent <= 0 || InpRiskPercent > 1 || InpExtraCost < 0 || InpDailyProfit < 0 || InpDailyLoss <= 0 || InpTotalLoss <= 0 ||
      InpStopPart <= 0 || InpTargetPart <= 0 || InpAdxLevel < 0 || InpHoldSeconds < 0 || InpServerAhead < 0 || InpServerAhead > 14)
     {
      Alert("GoldScalpDemo: a setting is out of range.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   string firm = AccountInfoString(ACCOUNT_COMPANY) + " " + AccountInfoString(ACCOUNT_SERVER);
   StringToUpper(firm);
   g_signalOnly = (StringFind(firm, "BRIGHT") >= 0);
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_auto = !g_signalOnly && (g_tester || InpAutoAtStart);
   g_baseName = "GSD_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(InpMagic);
   g_dayName = g_baseName + "_day";
   g_startName = g_baseName + "_start";
   g_goalName = g_baseName + "_goal";
   if(InpResetSafety || !GlobalVariableCheck(g_baseName))
      GlobalVariableSet(g_baseName, AccountInfoDouble(ACCOUNT_BALANCE));
   if(!g_tester)
     {
      DrawButton();
      EventSetTimer(1);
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
   // The stop loss stays at the broker, so closing the terminal does not remove it.
  }

void OnTick()  { Sync(); }
void OnTimer() { Sync(); }

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
  {
   if(id != CHARTEVENT_OBJECT_CLICK || sparam != BUTTON)
      return;
   if(g_signalOnly)
      Alert("Gold scalp: this looks like a prop account, so the bot only shows signals here.");
   else
      g_auto = !g_auto;          // an open trade is still managed when auto is OFF
   DrawButton();
   g_nextSync = 0;
   Sync();
  }

//+------------------------------------------------------------------+
//| Broker time shifted so that the day starts at 17:00 New York     |
//+------------------------------------------------------------------+
datetime DayTime(const datetime broker)
  {
   return(broker + (7 - InpServerAhead) * 3600);
  }

int MinuteOfDay(const datetime broker)
  {
   return((int)((DayTime(broker) % DAY) / 60));
  }

// 1 or 2 for a candle that ends in 03:00-06:00 or 08:00-12:00 New York
int Window(const int minute)
  {
   if(minute > 600 && minute <= 780)
      return(1);
   if(minute > 900 && minute <= 1140)
      return(2);
   return(0);
  }

//+------------------------------------------------------------------+
void Sync()
  {
   datetime now = TimeCurrent();
   TrackDay(now);
   if(now < g_nextSync || !IsDemo())
      return;
   g_nextSync = now + 1;
   ulong ticket = FindPosition();
   if(ticket != 0)
      Manage(ticket, now);
   else
     {
      if(g_wasOpen)
         g_status = "No trade open, waiting for the next candle";
      LookForEntry(now);
     }
   g_wasOpen = (ticket != 0);
   Show();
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
//| Open trade: put the target in place after the hold time, close   |
//| at the end of the day                                            |
//+------------------------------------------------------------------+
void Manage(const ulong ticket, const datetime now)
  {
   if(!PositionSelectByTicket(ticket))
      return;
   int side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   double entry = PositionGetDouble(POSITION_PRICE_OPEN);
   double stop = PositionGetDouble(POSITION_SL);
   datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
   g_status = StringFormat("%s open from %s, stop %s", side > 0 ? "BUY" : "SELL", DoubleToString(entry, _Digits), DoubleToString(stop, _Digits));
   if(now - opened < InpHoldSeconds)
     {
      g_status += ", target after the hold time";
      return;                                          // the stop loss is already at the broker
     }
   double target = GlobalVariableCheck(g_goalName) ? GlobalVariableGet(g_goalName) : 0;
   if(target <= 0 || (target - entry) * side <= 0)
      target = entry + (entry - stop) * InpTargetPart / InpStopPart;
   double cap = DayTargetPrice(side, entry);
   if(cap > 0 && (cap - target) * side < 0)
      target = cap;
   target = RoundPrice(target);
   double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   bool over = (MinuteOfDay(now) >= 1410 || DayTime(now) / DAY != DayTime(opened) / DAY);
   bool ok = true;
   if(over || (price - target) * side >= 0)
      ok = g_trade.PositionClose(ticket);
   else if(MathAbs(target - PositionGetDouble(POSITION_TP)) >= _Point)
     {
      double gap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
      if((target - price) * side <= gap)
         return;                                       // too close to place, it closes when price gets there
      ok = g_trade.PositionModify(ticket, stop, target);
     }
   g_status += ", target " + DoubleToString(target, _Digits);
   if(!ok)
     {
      g_status = "Change refused: " + g_trade.ResultRetcodeDescription();
      g_nextSync = now + 5;
     }
  }

//+------------------------------------------------------------------+
//| Direction of the last finished 30m or 1h candle                  |
//+------------------------------------------------------------------+
bool BigTrend(const ENUM_TIMEFRAMES period, const datetime at, int &side, double &strength)
  {
   MqlRates d[];
   int n = CopyRates(_Symbol, period, 0, 1000, d);     // oldest first
   while(n > 0 && d[n - 1].time + PeriodSeconds(period) > at)
      n--;                                             // leave out the candle that is still open
   if(n < 300)
      return(false);
   double ema = d[0].close, k = 2.0 / 51.0, level = 0, atrSum = 0;
   double tr = 0, plus = 0, minus = 0, trS = 0, plusS = 0, minusS = 0, adx = 0;
   double ranges[20];
   int way = 0, dxCount = 0;
   for(int i = 1; i < n; i++)
     {
      double c = d[i].close;
      ema += k * (c - ema);
      tr = MathMax(d[i].high, d[i - 1].close) - MathMin(d[i].low, d[i - 1].close);
      int slot = i % 20;
      if(i > 20)
         atrSum -= ranges[slot];
      ranges[slot] = tr;
      atrSum += tr;
      double up = d[i].high - d[i - 1].high, down = d[i - 1].low - d[i].low;
      plus = (up > down && up > 0) ? up : 0;
      minus = (down > up && down > 0) ? down : 0;
      if(i == 1)
        {
         trS = tr;
         plusS = plus;
         minusS = minus;
        }
      else
        {
         trS += (tr - trS) / 14.0;
         plusS += (plus - plusS) / 14.0;
         minusS += (minus - minusS) / 14.0;
        }
      if(i >= 14 && plusS + minusS > 0)
        {
         double dx = 100.0 * MathAbs(plusS - minusS) / (plusS + minusS);
         adx = (dxCount == 0) ? dx : adx + (dx - adx) / 14.0;
         dxCount++;
        }
      if(i < 20)
         continue;
      double room = 3.0 * atrSum / 20.0;
      if(way == 0)
        {
         way = 1;
         level = c - room;
        }
      else if((c - level) * way < 0)
        {
         way = -way;
         level = c - way * room;
        }
      else
         level = (way == 1) ? MathMax(level, c - room) : MathMin(level, c + room);
     }
   double last = d[n - 1].close;
   side = (way == 1 && last > ema) ? 1 : (way == -1 && last < ema) ? -1 : 0;
   strength = adx;
   return(true);
  }

//+------------------------------------------------------------------+
//| Average true range of the last 20 finished days                  |
//+------------------------------------------------------------------+
double DailyRange(const datetime now)
  {
   MqlRates d[];
   int n = CopyRates(_Symbol, PERIOD_D1, 0, 30, d);
   while(n > 0 && DayTime(d[n - 1].time) / DAY >= DayTime(now) / DAY)
      n--;
   if(n < 21)
      return(0);
   double sum = 0;
   for(int i = n - 20; i < n; i++)
      sum += MathMax(d[i].high, d[i - 1].close) - MathMin(d[i].low, d[i - 1].close);
   return(sum / 20.0);
  }

//+------------------------------------------------------------------+
//| Once for each finished chart candle                              |
//+------------------------------------------------------------------+
void LookForEntry(const datetime now)
  {
   MqlRates c[];
   int size = PeriodSeconds(_Period);
   int n = CopyRates(_Symbol, _Period, 0, DAY / size + 5, c);
   while(n > 0 && c[n - 1].time + size > now)
      n--;
   if(n < 3)
     {
      g_status = "Waiting for price history";
      return;
     }
   datetime ended = c[n - 1].time + size;
   if(ended == g_doneCandle)
      return;
   int side30 = 0, side60 = 0;
   double adx30 = 0, adx60 = 0;
   double range = DailyRange(now);
   if(range <= 0 || !BigTrend(PERIOD_M30, ended, side30, adx30) || !BigTrend(PERIOD_H1, ended, side60, adx60))
     {
      g_status = "Waiting for 30m, 1h and daily price history";
      return;
     }
   g_doneCandle = ended;
   g_trendText = StringFormat("30m %s (ADX %.0f), 1h %s (ADX %.0f)", Word(side30), adx30, Word(side60), adx60);
   int side = (side30 == side60 && adx30 >= InpAdxLevel && adx60 >= InpAdxLevel) ? side30 : 0;
   int window = Window(MinuteOfDay(ended));
   long today = DayTime(c[n - 1].time) / DAY;
   double top = 0, bottom = 0;
   for(int i = n - 2; i >= 0 && DayTime(c[i].time) / DAY == today; i--)
     {
      top = (top == 0) ? c[i].high : MathMax(top, c[i].high);
      bottom = (bottom == 0) ? c[i].low : MathMin(bottom, c[i].low);
     }
   if(side == 0)
     {
      g_status = "WAIT: 30m and 1h do not agree, or ADX is below the level";
      return;
     }
   if(window == 0)
     {
      g_status = "WAIT: outside 3-6 am and 8 am-12 pm New York";
      return;
     }
   if(top == 0 || (side > 0 ? c[n - 1].close <= top : c[n - 1].close >= bottom))
     {
      g_status = StringFormat("WAIT for %s: needs a close %s %s", side > 0 ? "BUY" : "SELL", side > 0 ? "above" : "below",
                              DoubleToString(side > 0 ? MathMax(top, c[n - 1].high) : MathMin(bottom, c[n - 1].low), _Digits));
      return;
     }
   if(now - ended > LATE)
     {
      g_status = "Signal is too old, skipped";
      return;
     }
   if(TradedInWindow(ended, window))
     {
      g_status = "A trade already ran in these hours";
      return;
     }
   if(DayProfitHit())
     {
      g_status = StringFormat("Daily profit of %.1f%% reached, done for today", InpDailyProfit);
      Notify(g_status);
      return;
     }
   Enter(side, InpStopPart * range, now);
  }

string Word(const int side)
  {
   return(side > 0 ? "up" : side < 0 ? "down" : "unclear");
  }

//+------------------------------------------------------------------+
void Enter(const int side, const double risk, const datetime now)
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0)
      return;
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double after = balance * (1.0 - InpRiskPercent / 100.0);
   if(after < GlobalVariableGet(g_startName) * (1.0 - InpDailyLoss / 100.0) || after < GlobalVariableGet(g_baseName) * (1.0 - InpTotalLoss / 100.0))
     {
      g_status = "SAFETY STOP: the loss limit is too close, no new trade";
      Notify(g_status);
      return;
     }
   // A buy closes at the bid and a sell at the ask, so the levels are measured from those
   double from = (side > 0) ? bid : ask;
   double stop = RoundPrice(from - side * risk);
   double target = RoundPrice(from + side * risk * InpTargetPart / InpStopPart);
   string plan = StringFormat("%s now, stop %s, target %s", side > 0 ? "BUY" : "SELL", DoubleToString(stop, _Digits), DoubleToString(target, _Digits));
   string why = "";
   double lots = Lots(side, side > 0 ? ask : bid, stop, why);
   if(lots <= 0)
     {
      g_status = "No order: " + why;
      Notify(g_status);
      return;
     }
   if(!g_auto)
     {
      g_status = "Signal only: " + plan + StringFormat(", %.2f lots", lots);
      Notify(g_status);
      return;
     }
   GlobalVariableSet(g_goalName, target);
   bool ok = (side > 0) ? g_trade.Buy(lots, _Symbol, 0, stop, 0, "gold scalp") : g_trade.Sell(lots, _Symbol, 0, stop, 0, "gold scalp");
   if(ok)
      g_status = "AUTO: " + plan + StringFormat(", %.2f lots", lots);
   else
      g_status = "Order refused: " + g_trade.ResultRetcodeDescription();
   Notify(g_status);
  }

//+------------------------------------------------------------------+
//| Size so that a stop-out, costs included, loses InpRiskPercent    |
//+------------------------------------------------------------------+
double Lots(const int side, const double entry, const double stop, string &why)
  {
   ENUM_ORDER_TYPE type = (side > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   double loss = 0, margin = 0;
   if(!OrderCalcProfit(type, _Symbol, 1.0, entry, stop - side * InpExtraCost, loss) || loss >= 0)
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
      why = StringFormat("account too small. The smallest size risks %.2f, the limit is %.2f", -loss * least, money);
      return(0);
     }
   if(!OrderCalcMargin(type, _Symbol, lots, entry, margin) || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
     {
      why = "not enough free margin";
      return(0);
     }
   return(NormalizeDouble(lots, 8));
  }

//+------------------------------------------------------------------+
//| One trade in each window, read from the account's own history    |
//+------------------------------------------------------------------+
bool TradedInWindow(const datetime ended, const int window)
  {
   datetime dayStart = ended - (datetime)(DayTime(ended) % DAY);
   int from = (window == 1) ? 600 : 900;
   datetime begin = dayStart + from * 60;
   if(!HistorySelect(dayStart, TimeCurrent() + 60))
      return(true);        // unknown: do not trade
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal != 0 && HistoryDealGetString(deal, DEAL_SYMBOL) == _Symbol && HistoryDealGetInteger(deal, DEAL_MAGIC) == InpMagic &&
         HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN && HistoryDealGetInteger(deal, DEAL_TIME) > begin)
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
   Alert("Gold scalp: ", text);
   if(InpPhoneAlerts)
      SendNotification("Gold scalp: " + text);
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
      string why = "closed by hand";
      if(reason == DEAL_REASON_SL)
         why = "stop loss hit";
      else if(reason == DEAL_REASON_TP)
         why = "target reached";
      else if(reason == DEAL_REASON_EXPERT)
         why = "closed by the bot: end of day, or price already past the target";
      else if(reason == DEAL_REASON_SO)
         why = "closed by the broker, not enough margin";
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      return(StringFormat("Last trade closed at %s, %s %.2f. Why: %s",
                          DoubleToString(HistoryDealGetDouble(deal, DEAL_PRICE), _Digits), result >= 0 ? "profit" : "loss", MathAbs(result), why));
     }
   return("");
  }

void Show()
  {
   if(g_tester)
      return;
   string warn = "";
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
      warn = "\nTurn on Algo Trading in MT5, otherwise no order can be sent.";
   if(g_signalOnly)
      warn += "\nProp account: signals only, the bot will not trade here.";
   ulong deal = 0;
   string last = LastExit(deal);
   if(deal != 0 && deal != g_lastExit && TimeCurrent() - HistoryDealGetInteger(deal, DEAL_TIME) < 300)
      Notify(last);                                   // only for a fresh close, not after a restart
   g_lastExit = deal;
   Comment("\n\n\n\nGold scalp, DEMO only, not proven\nTrend: ", g_trendText, "\n", g_status, last == "" ? "" : "\n" + last,
           "\nCheck: New York time now should be ", StringFormat("%02d:%02d", (int)(((DayTime(TimeCurrent()) + DAY - 7 * 3600) % DAY) / 3600), (int)((TimeCurrent() % 3600) / 60)), warn);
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
