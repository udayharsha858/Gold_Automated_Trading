//+------------------------------------------------------------------+
//| GoldScalpSl1Demo.mq5                                             |
//| Uday's SL1 pattern on 15m gold. Same rules as the "di" entry and |
//| "tp2" exit in goldbot/levels_filter.py and                       |
//| tradingview/gold_scalp_sl1.pine.                                 |
//| D = 2.5 x ATR(200), fixed when the signal candle closes. A limit |
//| order waits 1 D away (SL1), the stop is 2.1 D away (just beyond  |
//| SL2), profit at 2 D on the other side (TP2). The order is        |
//| cancelled when price reaches TP1 first.                          |
//| No order waits while ADX and the DI lines are against the trade. |
//| If price touches SL1 then, the signal is dropped.                |
//| While the 30m and 1h trend are both against the trade, the order |
//| has half the size. A setting can skip these trades instead.      |
//| A signal is skipped when costs are over 8% of the stop distance. |
//| No new order is placed while any gold trade is open. An order    |
//| that waits already stays.                                        |
//| From 5 minutes before to 5 minutes after high impact US news no  |
//| order is placed and no trade is changed. An order that waits     |
//| already stays and may fill. A setting can take it away instead.  |
//|                                                                  |
//| DEMO ACCOUNTS ONLY, unless InpAccount names the account.         |
//| No profitable edge has been proven.                              |
//| A prop firm's evaluation account can look like a demo account to |
//| MT5, so accounts of known prop firms get signals only.            |
//| Never put passwords here.                                        |
//+------------------------------------------------------------------+
#property copyright "Gold Automated Trading"
#property version   "1.90"

#include <Trade/Trade.mqh>

enum ENUM_AGAINST
  {
   AGAINST_HALF,   // Half the risk
   AGAINST_SKIP,   // Skip them
   AGAINST_FULL    // Full risk
  };

enum ENUM_FIRST_STOP
  {
   STOP_START,     // Real stop from the start (safest)
   STOP_WIDE,      // Wide emergency stop first, real stop after the minimum duration
   STOP_NONE       // No stop until the minimum duration. NO PROTECTION if MT5 disconnects
  };

enum ENUM_NEWS_LEVEL
  {
   NEWS_HIGH,      // High impact only (red folder)
   NEWS_MEDIUM,    // High and medium impact
   NEWS_ALL        // All news
  };
enum ENUM_NEWS_NEW
  {
   NEW_BLOCK,      // No new trades
   NEW_ALLOW       // Trade as usual
  };
enum ENUM_NEWS_OPEN
  {
   OPEN_LEAVE,     // No changes, stop and target stay at the broker
   OPEN_MANAGE,    // Manage as usual
   OPEN_CLOSE      // Close before the news
  };
enum ENUM_NEWS_ORDER
  {
   ORDER_LEAVE,    // Leave it, it may fill
   ORDER_REMOVE    // Remove it and put it back afterwards
  };
enum ENUM_NEWS_UNKNOWN
  {
   UNKNOWN_TRADE,  // Trade as usual, with a warning
   UNKNOWN_BLOCK   // No new trades and no waiting orders
  };

enum ENUM_CONSISTENCY_WAY
  {
   CONSISTENCY_TARGET,   // Fixed: profit target x consistency %
   CONSISTENCY_BEST_DAY  // Payout plan: no day above the best day so far, goal = best day / consistency %
  };
enum ENUM_CLOCK
  {
   CLOCK_BROKER,   // Broker time, as set here
   CLOCK_UTC       // UTC. The bot works out the broker's clock from this computer's clock
  };
enum ENUM_DAY_FROM
  {
   DAY_HIGHER,     // The higher of balance and equity
   DAY_BALANCE,    // Balance
   DAY_EQUITY      // Equity
  };
enum ENUM_DAY_SIZE
  {
   SIZE_START,     // % of the starting balance
   SIZE_DAY        // % of the amount at the start of the day
  };
enum ENUM_TOTAL_TYPE
  {
   TOTAL_FIXED,         // Fixed, from the starting balance
   TOTAL_TRAIL_BALANCE, // Trailing, from the highest balance at the end of a day
   TOTAL_TRAIL_EQUITY   // Trailing, from the highest equity at any moment
  };

input group "PROP FIRM RULES: copy these from your firm (now: BrightFunded 2-Step Bright)"
input double InpStartBalance  = 0;      // Starting balance of the account ($, 0 = the balance when the bot first runs)
input double InpDailyLimit    = 4.0;    // Firm's daily loss limit (%, 0 = none)
input ENUM_DAY_FROM InpDailyFrom = DAY_HIGHER;    // Daily limit is counted from this, at the start of the day
input ENUM_DAY_SIZE InpDailyOf   = SIZE_START;    // Size of the daily limit
input ENUM_CLOCK InpClock     = CLOCK_BROKER; // The hour below is in
input int    InpResetHour     = 1;      // Firm's new day starts at this hour
input int    InpResetMinute   = 0;      // and this minute
input double InpTotalLimit    = 8.0;    // Firm's total loss limit (%, 0 = none)
input ENUM_TOTAL_TYPE InpTotalType = TOTAL_FIXED; // Total limit: fixed or trailing
input bool   InpTrailStops    = false;  // A trailing limit stops rising at the starting balance
input double InpHighest       = 0;      // Trailing: highest balance or equity so far ($, 0 = the bot keeps track)
input double InpSafety        = 25.0;   // Safety margin: stop this much before each limit (% of the limit)
input double InpDailyProfit   = 3.0;    // Close the day at this profit (% of the day's starting equity, 0 = off)
input double InpProfitTarget  = 8.0;    // Firm's profit target (% of the starting balance), for the consistency rule
input double InpConsistency   = 0;      // Consistency rule: most profit in one day (% of the profit target, 0 = off)
input ENUM_CONSISTENCY_WAY InpConsistencyWay = CONSISTENCY_TARGET; // How the consistency rule limits a day
input double InpCapBelow      = 0;      // Payout plan: most profit in a day while below the starting balance ($, 0 = off)
input double InpPayoutLeast   = 150;    // Payout plan: smallest payout ($ above the starting balance)
input int    InpPayoutDays    = 6;      // Payout plan: trading days needed for a payout
input double InpRiskPercent   = 0.5;    // Risk per trade (% of balance), at most 1
input double InpRiskAbove     = 0;      // Risk per trade once the balance is at the starting balance or above (%, 0 = the same), at most 1
input int    InpHoldSeconds   = 60;     // Minimum trade duration (seconds). Only the stop loss or the loss limits close sooner
input ENUM_FIRST_STOP InpFirstStop = STOP_START; // Stop loss during the minimum duration. The target always waits for it
input double InpWideStop      = 3.0;    // Emergency stop: this many times the real stop distance (1.5 to 10)
input double InpWideMost      = 0;      // Emergency stop: nearer when it could lose more than this (% of the starting balance, 0 = off)
input bool   InpNoHedge       = false;  // No hedging: a waiting order is taken away while another gold trade is open
input int    InpReopenSeconds = 0;      // No new trade this many seconds after a gold trade closed (0 = off, at most 60)

input group "TRADING RULES"
input bool   InpOneTrade      = true;   // No new trade while any gold trade is open on the account
input double InpExtraCost     = 0.28;   // Commission and slippage per ounce, for the lot size ($)
input double InpMaxCost       = 8.0;    // Skip a trade whose costs are more than this share of its stop (%, 0 = off)
input double InpStretch       = 1.17;   // Signal: distance from the 7-candle average (ATR 14)
input double InpLevelAtr      = 2.5;    // D, the distance from the signal to SL1 (x ATR 200)
input double InpStopAt        = 2.1;    // Stop loss (x D, SL2 is 2)
input bool   InpUseDi         = true;   // No trade when ADX and the DI lines are against it at SL1
input double InpAdxLevel      = 25.0;   // ADX level from which the DI lines count
input ENUM_AGAINST InpAgainst = AGAINST_HALF; // Trades against the 30m and 1h trend
input bool   InpWithTrend     = false;  // Only signals with the 30m and 1h trend
input int    InpMostCandles   = 460;    // Give up after this many 15m candles (460 = five trading days)
input bool   InpSameDay       = false;  // Close trades at 16:30 New York time and place no order until 18:00, so that no trade goes into the next day
input int    InpServerAhead   = 7;      // Hours the broker's clock is ahead of New York, for the setting above (not used when InpClock is UTC)

input group "NEWS (from the MT5 calendar)"
input bool   InpNewsPause     = true;   // News pause ON or OFF
input ENUM_NEWS_LEVEL InpNewsLevel = NEWS_HIGH;   // Which news counts
input string InpNewsCurrencies = "USD"; // Currencies, separated by commas (ALL = every currency)
input int    InpNewsBefore    = 5;      // Pause starts this many minutes before the news (0 to 120)
input int    InpNewsAfter     = 5;      // Pause ends this many minutes after the news (0 to 120)
input ENUM_NEWS_NEW InpNewsNew = NEW_BLOCK;       // New trades during the pause
input ENUM_NEWS_OPEN InpNewsOpen = OPEN_LEAVE;    // Open trades during the pause
input ENUM_NEWS_ORDER InpNewsOrder = ORDER_LEAVE; // Waiting limit order during the pause (only the 15m bot has one)
input ENUM_NEWS_UNKNOWN InpNewsUnknown = UNKNOWN_TRADE; // If the MT5 calendar cannot be read

input group "BOT"
input long   InpAccount       = 0;      // Trade only on this account number, also if it is no demo account (0 = any demo account)
input bool   InpAutoAtStart   = true;   // Start with auto trading ON
input bool   InpResetSafety   = false;  // Forget the saved starting balance and highest value and start again from today's balance
input bool   InpPhoneAlerts   = false;  // Send alerts to the MT5 phone app
input long   InpMagic         = 20261232; // Bot id

CTrade   g_trade;
bool     g_auto = false;
bool     g_tester = false;
bool     g_signalOnly = false;
bool     g_clockKnown = false;
double   g_bestDay = 0;                   // payout plan: most profit in one day since the last payout
int      g_tradedDays = 0;
double   g_planBalance = -1;
long     g_ahead = 0;                     // seconds the broker's clock is ahead of UTC
string   g_baseName;
string   g_dayName;
string   g_startName;
string   g_peakName;
string   g_fromName;
string   g_sizeName;
string   g_timeName;
string   g_spreadName;
string   g_sideName;                     // side of the waiting signal, 0 for none
string   g_noteName;
string   g_weightName;                   // risk with which the waiting order was sent
string   g_sentName;                     // 1 once the order of the waiting signal was sent
ulong    g_lastExit = 0;
double   g_lastEquity = 0;
double   g_lastBalance = 0;
string   g_status = "";
string   g_lastAlert = "";
string   g_trendText = "";
string   g_costText = "";
string   g_levelText = "";
string   g_closeWhy = "";
string   g_record = "";
datetime g_lastLook = 0;
datetime g_supportEnd = 0;
int      g_support = 0;
int      g_trend = 0;                    // side of the 30m and 1h trend, 0 when they do not agree
datetime g_nextSync = 0;
datetime g_doneCandle = 0;
bool     g_wasBusy = false;

datetime g_newsTime[];                   // news from the MT5 calendar, oldest first
string   g_newsName[];
datetime g_newsRead = 0;                 // when the calendar was last read well, 0 for never
ulong    g_newsNext = 0;                 // when to read it again, in seconds of the computer's own clock
ulong    g_newsStart = 0;                // when the bot first tried
bool     g_newsWarned = false;

const string BUTTON = "GoldScalpSl1Auto";
const bool LIMIT_ORDERS = true;        // whether this bot uses waiting limit orders
const int NEWS_DAYS = 8;                 // days of news read ahead
const int NEWS_LEAD = 15;                // seconds the pause starts early, so that a waiting order is gone in time
const int LATE = 120;                    // a signal older than this many seconds is skipped
const int HISTORY = 2000;                // chart candles read, enough for the slow averages to settle

// What the last finished chart candle says
struct ChartState
  {
   datetime ended;
   double   close, away, awayBefore, size;             // size is D
   int      support;                                   // side that ADX and the DI lines support, 0 for none
  };

//+------------------------------------------------------------------+
int OnInit()
  {
   g_tester = (MQLInfoInteger(MQL_TESTER) != 0);
   if(!IsDemo())
     {
      Alert(InpAccount != 0 ? "GoldScalpSl1Demo: the number in InpAccount is not the number of this account." : "GoldScalpSl1Demo works on DEMO accounts only. This account is not a demo account.");
      return(INIT_FAILED);
     }
   string name = _Symbol;
   StringToUpper(name);
   if(StringFind(name, "XAU") < 0 && StringFind(name, "GOLD") < 0)
     {
      Alert("Please attach GoldScalpSl1Demo to a gold chart, for example XAUUSD.");
      return(INIT_FAILED);
     }
   if(_Period != PERIOD_M15)
     {
      Alert("Please use GoldScalpSl1Demo on a 15 minute chart.");
      return(INIT_FAILED);
     }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
     {
      Alert("GoldScalpSl1Demo needs a hedging account, so that its trade stays separate from other trades.");
      return(INIT_FAILED);
     }
   if(InpRiskPercent <= 0 || InpRiskPercent > 1 || InpRiskAbove < 0 || InpRiskAbove > 1 || InpWideMost < 0 || InpExtraCost < 0 || InpMaxCost < 0 || InpDailyProfit < 0 || InpStartBalance < 0 || InpHighest < 0 ||
      InpDailyLimit < 0 || InpDailyLimit >= 100 || InpTotalLimit < 0 || InpTotalLimit >= 100 || InpSafety < 0 || InpSafety >= 100 ||
      InpResetHour < 0 || InpResetHour > 23 || InpResetMinute < 0 || InpResetMinute > 59 ||
      InpStretch <= 0 || InpAdxLevel < 0 || InpLevelAtr <= 0 || InpStopAt <= 1 || InpMostCandles < 1 || InpMostCandles > 1000 || InpServerAhead < 0 || InpServerAhead > 14 || InpHoldSeconds < 0 || InpReopenSeconds < 0 || InpReopenSeconds > 60 ||
      InpNewsBefore < 0 || InpNewsBefore > 120 || InpNewsAfter < 0 || InpNewsAfter > 120)
     {
      Alert("GoldScalpSl1Demo: a setting is out of range.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpWideStop < 1.5 || InpWideStop > 10)
     {
      Alert("GoldScalpSl1Demo: InpWideStop must be from 1.5 to 10.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpProfitTarget < 0 || InpProfitTarget > 100 || InpConsistency < 0 || InpConsistency > 100 || InpCapBelow < 0 || InpPayoutLeast < 0 || InpPayoutDays < 0 ||
      (InpConsistencyWay == CONSISTENCY_BEST_DAY && InpConsistency <= 0) || (InpConsistency > 0 && InpProfitTarget <= 0))
     {
      Alert("GoldScalpSl1Demo: InpProfitTarget and InpConsistency are percentages from 0 to 100, and the consistency rule needs a profit target. The payout plan needs InpConsistency.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_signalOnly = PropAccount();
   g_trade.SetExpertMagicNumber((ulong)InpMagic);
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_auto = !g_signalOnly && (g_tester || InpAutoAtStart);
   g_baseName = "GSL_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(InpMagic);
   g_dayName = g_baseName + "_day";
   g_startName = g_baseName + "_start";
   g_peakName = g_baseName + "_peak";
   g_fromName = g_baseName + "_from";
   g_sizeName = g_baseName + "_size";
   g_timeName = g_baseName + "_time";
   g_spreadName = g_baseName + "_spread";
   g_sideName = g_baseName + "_side";
   g_noteName = g_baseName + "_trend";
   g_sentName = g_baseName + "_sent";
   g_weightName = g_baseName + "_weight";
   if(InpResetSafety && AccountInfoDouble(ACCOUNT_BALANCE) > 0)
     {
      GlobalVariableSet(g_baseName, AccountInfoDouble(ACCOUNT_BALANCE));
      GlobalVariableSet(g_peakName, MathMax(StartBalance(), InpHighest));
      GlobalVariableSet(g_dayName, 0);
     }
   if(!g_tester)
     {
      DrawButton();
      EventSetTimer(1);
     }
   return(INIT_SUCCEEDED);
  }

bool IsDemo()
  {
   if(InpAccount != 0 && !g_tester)
      return(AccountInfoInteger(ACCOUNT_LOGIN) == InpAccount);
   return(g_tester || AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO);
  }

void OnDeinit(const int reason)
  {
   if(g_tester)
      return;
   EventKillTimer();
   ObjectDelete(0, BUTTON);
   Comment("");
   ulong order = FindOrder();
   if(order != 0)
      if(g_trade.OrderDelete(order))                   // no waiting order without the bot to watch it
         GlobalVariableSet(g_sentName, 0);             // it comes back after a restart if price has not touched SL1
   // The stop loss of an open trade stays at the broker.
  }

void OnTick()  { Sync(); }
void OnTimer() { Sync(); }

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
  {
   if(id != CHARTEVENT_OBJECT_CLICK || sparam != BUTTON)
      return;
   if(g_signalOnly)
      Alert("Gold SL1: this looks like a prop account, so the bot only shows signals here. To trade, type the account number in InpAccount.");
   else
      g_auto = !g_auto;          // an open trade is still managed when auto is OFF
   DrawButton();
   g_nextSync = 0;
   Sync();
  }

//+------------------------------------------------------------------+
void Sync()
  {
   datetime now = TimeCurrent();
   if(!ReadClock())
     {
      Show();
      return;                                          // the firm's day is not known yet
     }
   TrackDay(now);
   ReadNews(now);
   if(now < g_nextSync || !IsDemo())
      return;
   g_nextSync = now + 1;
   ReadPlan();
   ulong ticket = FindPosition();
   if(LimitReached() && (ticket != 0 || FindOrder() != 0 || Waiting() != 0))
     {
      g_closeWhy = "loss limit too close";
      if(ticket != 0 && !TooYoung(ticket, now) && !g_trade.PositionClose(ticket))
         g_status = "Change refused: " + g_trade.ResultRetcodeDescription();
      ulong order = FindOrder();
      if(order != 0)
         g_trade.OrderDelete(order);
      GlobalVariableSet(g_sideName, 0);
      ticket = FindPosition();
     }
   if(GoalReached())
     {
      ulong order = FindOrder();
      if(order == 0 || g_trade.OrderDelete(order))
         GlobalVariableSet(g_sideName, 0);
      g_doneCandle = LastEnd(now);
      g_status = GoalText();
      Notify(g_status);
      g_wasBusy = false;
      Show();
      return;
     }
   if(ticket != 0)
      Manage(ticket, now);
   else if(FindOrder() != 0 || Waiting() != 0)
     {
      if(NewsNow(now) == "" || InpNewsOrder == ORDER_REMOVE || InpNewsNew == NEW_ALLOW || !g_auto || DayProfitHit() || (InpNoHedge && GoldTradeOpen()))
         Watch(now);
      else
         g_status = (FindOrder() != 0) ? "NEWS PAUSE: the waiting order stays as it is" : "NEWS PAUSE: no order is placed now";
     }
   if(FindPosition() == 0 && Waiting() == 0)
     {
      if(g_wasBusy && StringFind(g_status, "HOLD") == 0)
         g_status = "No trade open, waiting for the next signal";
      LookForEntry(now);
     }
   g_wasBusy = (FindPosition() != 0 || Waiting() != 0);
   Show();
  }

//+------------------------------------------------------------------+
//| The broker's clock. CLOCK_BROKER: the settings say it. CLOCK_UTC:|
//| it is worked out from the clock of this computer                 |
//+------------------------------------------------------------------+
bool ReadClock()
  {
   if(InpClock == CLOCK_BROKER)
      return(true);
   if(!TerminalInfoInteger(TERMINAL_CONNECTED))
      return(g_clockKnown);
   datetime broker = TimeTradeServer(), utc = TimeGMT();
   if(broker <= 0 || utc <= 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0)
      return(g_clockKnown);
   long ahead = (long)MathRound((double)(broker - utc) / 1800.0) * 1800;
   if(ahead < -12 * 3600 || ahead > 14 * 3600)
      return(g_clockKnown);                            // not connected yet
   g_ahead = ahead;
   g_clockKnown = true;
   return(true);
  }

// Seconds after midnight, broker time, at which the firm's day starts
long ResetAt()
  {
   return(InpResetHour * 3600 + InpResetMinute * 60 + (InpClock == CLOCK_UTC ? g_ahead : 0));
  }

string ClockText()
  {
   if(InpClock == CLOCK_BROKER)
      return("");
   if(!g_clockKnown)
      return("\nWaiting for the broker's clock");
   long at = (ResetAt() + 2 * 86400) % 86400;
   return(StringFormat("\nBroker clock is UTC %+.1f hours. The firm's day starts at %02d:%02d broker time", g_ahead / 3600.0, (int)(at / 3600), (int)(at % 3600 / 60)));
  }

//+------------------------------------------------------------------+
//| A firm that forbids hedging and quick re-entries                 |
//+------------------------------------------------------------------+
string AwayName(const long magic)                      // 1 when another bot took this bot's waiting order away
  {
   return("GOLDAWAY_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(magic));
  }

// The bots run side by side, so only one of them may send an order within three seconds: the other one must see that trade first
bool TakeTurn()
  {
   string name = "GOLDTURN_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   if(!GlobalVariableCheck(name))
      GlobalVariableSet(name, 0);
   double last = GlobalVariableGet(name), clock = (double)GetTickCount64() / 1000.0;
   if(last > 0 && clock >= last && clock - last < 3.0)
      return(false);
   return(GlobalVariableSetOnCondition(name, clock, last));
  }

// Whether a gold trade on the account closed less than InpReopenSeconds ago
bool JustClosed(const datetime now)
  {
   if(InpReopenSeconds <= 0 || !HistorySelect(now - 86400, now + 60))
      return(false);
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0 || HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
         continue;
      string name = HistoryDealGetString(deal, DEAL_SYMBOL);
      StringToUpper(name);
      if((StringFind(name, "XAU") >= 0 || StringFind(name, "GOLD") >= 0) && now - HistoryDealGetInteger(deal, DEAL_TIME) < InpReopenSeconds)
         return(true);
     }
   return(false);
  }

//+------------------------------------------------------------------+
//| Remember balance and equity at the start of each firm day, and   |
//| the highest value for a trailing limit                           |
//+------------------------------------------------------------------+
void TrackDay(const datetime now)
  {
   double equity = AccountInfoDouble(ACCOUNT_EQUITY), balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(balance <= 0)
      return;                                          // not connected yet
   if(!GlobalVariableCheck(g_baseName))
      GlobalVariableSet(g_baseName, balance);
   if(!GlobalVariableCheck(g_peakName))
      GlobalVariableSet(g_peakName, MathMax(StartBalance(), MathMax(balance, InpHighest)));
   datetime started = now - (now - ResetAt()) % 86400;
   if(!GlobalVariableCheck(g_dayName) || GlobalVariableGet(g_dayName) != (double)started)
     {
      double before = balance - ResultSince(started, now);        // right also if MT5 was closed at the start of the day
      double floating = (g_lastEquity > 0) ? g_lastEquity - g_lastBalance : equity - balance;
      GlobalVariableSet(g_dayName, (double)started);
      GlobalVariableSet(g_dayName + "_balance", before);
      GlobalVariableSet(g_startName, before + floating);
      if(InpTotalType == TOTAL_TRAIL_BALANCE)
         GlobalVariableSet(g_peakName, MathMax(GlobalVariableGet(g_peakName), before));
     }
   if(InpTotalType == TOTAL_TRAIL_EQUITY)
      GlobalVariableSet(g_peakName, MathMax(GlobalVariableGet(g_peakName), equity));
   g_lastEquity = equity;
   g_lastBalance = balance;
  }

// What every trade on the account has added to the balance since then, costs included
double ResultSince(const datetime from, const datetime now)
  {
   double sum = 0;
   if(!HistorySelect(from, now + 60))
      return(0);
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0 || HistoryDealGetInteger(deal, DEAL_TIME) < from)
         continue;
      long type = HistoryDealGetInteger(deal, DEAL_TYPE);
      if(type == DEAL_TYPE_BUY || type == DEAL_TYPE_SELL)
         sum += HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
     }
   return(sum);
  }

double StartBalance()
  {
   return(InpStartBalance > 0 ? InpStartBalance : GlobalVariableGet(g_baseName));
  }

// Risk of a trade in %, before the 15m bot halves it against the trend
double BaseRisk()
  {
   return(InpRiskAbove > 0 && AccountInfoDouble(ACCOUNT_BALANCE) >= StartBalance() ? InpRiskAbove : InpRiskPercent);
  }

//+------------------------------------------------------------------+
//| Equity at which the account breaks the firm's limit, and the     |
//| higher one at which the bot stops: with_margin = true            |
//+------------------------------------------------------------------+
double DailyFloor(const bool with_margin)
  {
   if(InpDailyLimit <= 0)
      return(0);
   double balance = GlobalVariableGet(g_dayName + "_balance"), equity = GlobalVariableGet(g_startName);
   double from = (InpDailyFrom == DAY_BALANCE) ? balance : (InpDailyFrom == DAY_EQUITY) ? equity : MathMax(balance, equity);
   double room = (InpDailyOf == SIZE_START ? StartBalance() : from) * InpDailyLimit / 100.0;
   return(from - room * (with_margin ? 1.0 - InpSafety / 100.0 : 1.0));
  }

double TotalFloor(const bool with_margin)
  {
   if(InpTotalLimit <= 0)
      return(0);
   double start = StartBalance(), room = start * InpTotalLimit / 100.0;
   double level = start - room;
   if(InpTotalType != TOTAL_FIXED)
     {
      level = MathMax(GlobalVariableGet(g_peakName), InpHighest) - room;
      if(InpTrailStops)
         level = MathMin(level, start);
     }
   return(level + (with_margin ? room * InpSafety / 100.0 : 0));
  }

double SafetyFloor()
  {
   return(MathMax(DailyFloor(true), TotalFloor(true)));
  }

// Whether the account is at the safety floor now, with the open profit and loss of every trade on it
bool LimitReached()
  {
   return(AccountInfoDouble(ACCOUNT_BALANCE) > 0 && AccountInfoDouble(ACCOUNT_EQUITY) <= SafetyFloor());
  }

string LimitText()
  {
   string daily = (InpDailyLimit > 0) ? StringFormat("%.2f today (firm %.2f)", DailyFloor(true), DailyFloor(false)) : "no daily limit";
   string total = (InpTotalLimit > 0) ? StringFormat("%.2f in total (firm %.2f)", TotalFloor(true), TotalFloor(false)) : "no total limit";
   return(StringFormat("Risk %.2f%% a trade. Equity %.2f. Bot stops at ", BaseRisk(), AccountInfoDouble(ACCOUNT_EQUITY)) + daily + ", " + total);
  }

// Prop accounts often look like demo accounts to MT5
bool PropAccount()
  {
   string firm = AccountInfoString(ACCOUNT_COMPANY) + " " + AccountInfoString(ACCOUNT_SERVER);
   if(InpAccount != 0 && AccountInfoInteger(ACCOUNT_LOGIN) == InpAccount)
      return(false);                                   // the user named this account
   string words[9] = {"BRIGHT", "FUNDYOUR", "FUNDED", "FUNDING", "PROP", "FTMO", "5ERS", "CHALLENGE", "EVALUATION"};
   StringToUpper(firm);
   for(int i = 0; i < 9; i++)
      if(StringFind(firm, words[i]) >= 0)
         return(true);
   return(false);
  }

//+------------------------------------------------------------------+
//| Payout plan (InpConsistencyWay = best day): what the account's   |
//| history says since the last payout                               |
//+------------------------------------------------------------------+
void ReadPlan()
  {
   g_planBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(InpConsistencyWay != CONSISTENCY_BEST_DAY || !HistorySelect(0, TimeCurrent() + 60))
      return;
   double best = 0, sum = 0;
   long day = -1, entered = -1;
   int count = HistoryDealsTotal(), traded = 0;
   for(int i = 0; i < count; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      long type = HistoryDealGetInteger(deal, DEAL_TYPE);
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      if(type == DEAL_TYPE_BALANCE && result < 0)
        {
         best = 0;                                     // a payout: everything is counted from here
         sum = 0;
         day = -1;
         entered = -1;
         traded = 0;
        }
      if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL)
         continue;
      long at = (HistoryDealGetInteger(deal, DEAL_TIME) - ResetAt()) / 86400;
      if(HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN && at != entered)
        {
         entered = at;
         traded++;
        }
      if(at != day)
        {
         best = MathMax(best, sum);
         sum = 0;
         day = at;
        }
      sum += result;
     }
   g_bestDay = MathMax(best, sum);
   g_tradedDays = traded;
  }

// Balance at which a payout fits the rule
double PayoutGoal()
  {
   return(StartBalance() + MathMax(InpPayoutLeast, g_bestDay * 100.0 / InpConsistency));
  }

// The payout can be asked for: no new trades until the money is out
bool GoalReached()
  {
   return(InpConsistencyWay == CONSISTENCY_BEST_DAY && AccountInfoDouble(ACCOUNT_BALANCE) > 0 && PositionsTotal() == 0 &&
          g_tradedDays >= InpPayoutDays && AccountInfoDouble(ACCOUNT_BALANCE) >= PayoutGoal());
  }

string GoalText()
  {
   return(StringFormat("PAYOUT GOAL REACHED: balance %.2f, best day %.2f, %d trading days. Ask the firm for the payout. No new trades until then", AccountInfoDouble(ACCOUNT_BALANCE), g_bestDay, g_tradedDays));
  }

// Most profit the consistency rule allows in one day, in money. 0 means the rule is off
double DayCap()
  {
   if(InpConsistencyWay == CONSISTENCY_BEST_DAY)
     {
      if(AccountInfoDouble(ACCOUNT_BALANCE) != g_planBalance)
         ReadPlan();
      if(AccountInfoDouble(ACCOUNT_BALANCE) < StartBalance() || g_bestDay <= 0)
         return(InpCapBelow);
      return(MathMax(g_bestDay, InpPayoutLeast * InpConsistency / 100.0));
     }
   return(StartBalance() * InpProfitTarget / 100.0 * InpConsistency / 100.0);
  }

// Balance at which the day ends: the daily profit or the consistency rule, whichever comes first. 0 means none
double DayLimit()
  {
   double target = (InpDailyProfit > 0) ? GlobalVariableGet(g_startName) * (1.0 + InpDailyProfit / 100.0) : 0;
   if(DayCap() > 0)
     {
      double most = GlobalVariableGet(g_dayName + "_balance") + DayCap();
      target = (target > 0) ? MathMin(target, most) : most;
     }
   return(target);
  }

// Where an open trade takes its profit: the day's limit or the payout goal, whichever comes first. A little past the goal, so that cents cannot miss it
double DayTarget()
  {
   double target = DayLimit();
   if(InpConsistencyWay == CONSISTENCY_BEST_DAY && g_tradedDays >= InpPayoutDays && AccountInfoDouble(ACCOUNT_BALANCE) < PayoutGoal() + 5.0 &&
      PayoutGoal() <= GlobalVariableGet(g_dayName + "_balance") + g_bestDay)   // otherwise today becomes the best day and moves the goal
      target = (target > 0) ? MathMin(target, PayoutGoal() + 5.0) : PayoutGoal() + 5.0;
   return(target);
  }

bool DayProfitHit()
  {
   // A hair of tolerance, because the last fill can be a few cents off
   double limit = DayLimit();
   return(limit > 0 && AccountInfoDouble(ACCOUNT_BALANCE) >= limit - MathMin(limit * 0.0005, MathAbs(limit - GlobalVariableGet(g_dayName + "_balance")) * 0.1));
  }

// The open profit of several trades together can reach the day's target before any of them does alone
bool TogetherAtTarget()
  {
   return(DayTarget() > 0 && PositionsTotal() > 1 && AccountInfoDouble(ACCOUNT_EQUITY) >= DayTarget());
  }

string DayDone()
  {
   return(StringFormat("Day's profit limit reached (%.2f), done for today", DayLimit() - GlobalVariableGet(g_dayName + "_balance")));
  }

//+------------------------------------------------------------------+
//| Consistency rule: today's limit, and the best day so far against |
//| the total profit, from every closed trade on the account         |
//+------------------------------------------------------------------+
string ConsistencyText()
  {
   if(InpConsistencyWay == CONSISTENCY_BEST_DAY)
     {
      double most = DayCap();
      return(StringFormat("Payout plan: best day %.2f, goal %.2f (balance %.2f), trading days %d of %d. Today %.2f, ", g_bestDay, PayoutGoal(), AccountInfoDouble(ACCOUNT_BALANCE), g_tradedDays, InpPayoutDays,
                          AccountInfoDouble(ACCOUNT_BALANCE) - GlobalVariableGet(g_dayName + "_balance")) + (most > 0 ? StringFormat("at most %.2f", most) : "no limit from the plan yet"));
     }
   if(DayCap() <= 0)
      return("Consistency rule OFF");
   string text = StringFormat("Consistency %.0f%% of a %.2f target: at most %.2f a day, today %.2f", InpConsistency, StartBalance() * InpProfitTarget / 100.0, DayCap(),
                              AccountInfoDouble(ACCOUNT_BALANCE) - GlobalVariableGet(g_dayName + "_balance"));
   if(!HistorySelect(0, TimeCurrent() + 60))
      return(text);
   double total = 0, sum = 0, best = 0;
   long day = -1;
   int count = HistoryDealsTotal();
   for(int i = 0; i < count; i++)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0)
         continue;
      long type = HistoryDealGetInteger(deal, DEAL_TYPE);
      if(type != DEAL_TYPE_BUY && type != DEAL_TYPE_SELL)
         continue;
      long at = (HistoryDealGetInteger(deal, DEAL_TIME) - ResetAt()) / 86400;
      if(at != day)
         sum = 0;
      day = at;
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      sum += result;
      total += result;
      best = MathMax(best, sum);                       // a day's highest point, so never too low
     }
   text += StringFormat("\nBest day %.2f, total profit %.2f", best, total);
   if(total > 0)
      text += StringFormat(", so the best day is %.0f%% of it", 100.0 * best / total);
   if(best > total * InpConsistency / 100.0)
      text += StringFormat(". The total must reach %.2f", MathMax(best * 100.0 / InpConsistency, StartBalance() * InpProfitTarget / 100.0));
   return(text);
  }

//+------------------------------------------------------------------+
//| Price at which the selected position brings the day to its target|
//| It is sent to the broker as the take profit. 0 means none.       |
//+------------------------------------------------------------------+
double DayTargetPrice(const int side, const double entry)
  {
   double gain = 0;
   ENUM_ORDER_TYPE type = (side > 0) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(DayTarget() <= 0 ||
      !OrderCalcProfit(type, _Symbol, PositionGetDouble(POSITION_VOLUME), entry, entry + side, gain) || gain <= 0)
      return(0);
   double need = DayTarget() - AccountInfoDouble(ACCOUNT_BALANCE) - PositionGetDouble(POSITION_SWAP);
   return(RoundPrice(entry + side * need / gain));
  }

//+------------------------------------------------------------------+
//| Broker time shifted so that the day starts at 17:00 New York     |
//+------------------------------------------------------------------+
datetime DayTime(const datetime broker)
  {
   if(InpClock == CLOCK_BROKER)
      return(broker + (7 - InpServerAhead) * 3600);
   datetime utc = broker - g_ahead;
   return(utc + (SummerTime(utc) ? 3 : 2) * 3600);     // New York is 4 hours behind UTC in summer and 5 in winter
  }

// US summer time: from the second Sunday of March to the first Sunday of November, 2 am in New York
bool SummerTime(const datetime utc)
  {
   MqlDateTime d;
   TimeToStruct(utc, d);
   if(d.mon != 3 && d.mon != 11)
      return(d.mon > 3 && d.mon < 11);
   int first = 1 + (7 - (d.day_of_week - (d.day - 1) % 7 + 7) % 7) % 7;       // first Sunday of this month
   int change = (d.mon == 3) ? first + 7 : first, hour = (d.mon == 3) ? 7 : 6;
   bool after = (d.day > change || (d.day == change && d.hour >= hour));
   return(d.mon == 3 ? after : !after);
  }

// Whether no trade may stay open or begin, because the firm's day ends
bool DayOver(const datetime now)
  {
   int minute = (int)((DayTime(now) % 86400) / 60);
   return(InpSameDay && (minute >= 1410 || minute < 60));
  }

//+------------------------------------------------------------------+
int Waiting()
  {
   return(GlobalVariableCheck(g_sideName) ? (int)GlobalVariableGet(g_sideName) : 0);
  }

// End of the 15m candle that finished last
datetime LastEnd(const datetime now)
  {
   MqlRates d[];
   int n = CopyRates(_Symbol, _Period, 0, 3, d);       // oldest first
   while(n > 0 && d[n - 1].time + PeriodSeconds(_Period) > now)
      n--;
   return(n > 0 ? d[n - 1].time + PeriodSeconds(_Period) : 0);
  }

// Whether the signal is older than InpMostCandles candles
bool TooOld(const datetime signal)
  {
   MqlRates d[];
   int n = CopyRates(_Symbol, _Period, 0, InpMostCandles + 1, d);
   return(n > InpMostCandles && d[0].time >= signal);
  }

//+------------------------------------------------------------------+
//| A signal is waiting for SL1. It ends when TP1 comes first, when  |
//| SL1 is touched without an order, or when it is too old. The order|
//| is taken away while ADX and DI, or the trend, are against it.    |
//+------------------------------------------------------------------+
void Watch(const datetime now)
  {
   ulong order = FindOrder();
   int side = Waiting();
   double from = GlobalVariableGet(g_fromName), size = GlobalVariableGet(g_sizeName);
   double tp1 = from + side * size, sl1 = from - side * size;
   datetime signal = (datetime)GlobalVariableGet(g_timeName), ended = LastEnd(now);
   datetime look = (g_lastLook > signal) ? g_lastLook : signal;
   MqlRates d[];
   int n = CopyRates(_Symbol, PERIOD_M1, 0, (int)MathMin((now - look) / 60 + 2, 10000), d);
   string why = (side == 0) ? "old order cancelled" : "";
   if(order == 0 && GlobalVariableGet(g_sentName) == 1 && GlobalVariableCheck(AwayName(InpMagic)) && GlobalVariableGet(AwayName(InpMagic)) == 1)
      GlobalVariableSet(g_sentName, 0);                // the other bot took it away for its own trade, it may come back
   if(order == 0 && GlobalVariableGet(g_sentName) == 1)
      why = "Order filled or removed, waiting for the next signal";      // never send a second order for the same signal
   for(int i = 0; i < n && why == ""; i++)
     {
      if(d[i].time < signal)
         continue;
      if(order == 0 && d[i].time + 60 <= now && ((side > 0) ? sl1 - d[i].low : d[i].high - sl1) >= 0)
         why = "SL1 touched while no order was allowed, skipped";
      else if(((side > 0) ? d[i].high - tp1 : tp1 - d[i].low) >= 0)
         why = "TP1 came before SL1, cancelled";
     }
   if(why == "" && TooOld(signal))
      why = "SL1 not touched in time, cancelled";
   if(!g_auto)
      why = "AUTO is OFF, order cancelled";
   if(why == "" && ended != g_supportEnd)
     {
      ChartState c;
      if(!ReadChart(now, 0, c) || !ReadTrend(c.ended))
         return;
      g_support = c.support;
      GlobalVariableSet(g_noteName, g_trend * side);
      g_supportEnd = c.ended;
     }
   string reason = Against(side);
   if(reason == "" && InpNoHedge && order != 0 && GoldTradeOpen())
      reason = "another gold trade is open";
   bool against = (reason != "");
   // The trend changed for or against the trade: send the order again with the right size
   double sent = GlobalVariableCheck(g_weightName) ? GlobalVariableGet(g_weightName) : BaseRisk();
   bool resize = (order != 0 && why == "" && !against && MathAbs(sent - RiskNow(side)) > 0.000001);
   if(order != 0 && (why != "" || against || resize) && !g_trade.OrderDelete(order))
     {
      g_status = "Change refused: " + g_trade.ResultRetcodeDescription();
      g_nextSync = now + 5;
      return;                                          // look at everything again
     }
   if(order != 0 && (against || resize))
      GlobalVariableSet(g_sentName, 0);                // taken away by the bot itself, it may come back
   g_lastLook = now;
   if(why != "")
     {
      GlobalVariableSet(g_sideName, 0);
      g_status = why;
      return;
     }
   g_doneCandle = ended;                               // one signal at a time
   if(against || ((order == 0 || (resize && InpNoHedge)) && TradeBlocks(side)))
     {
      double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if((price - sl1) * side <= 0)
         GlobalVariableSet(g_sideName, 0);
      if(against)
         g_status = StringFormat("WAIT, no %s order now: ", side > 0 ? "BUY" : "SELL") + reason;
      return;
     }
   if(order == 0 || resize)
      Place(side);
   else
      g_status = StringFormat("WAITING to %s at SL1, ", side > 0 ? "BUY" : "SELL") + RiskText(side);
  }

//+------------------------------------------------------------------+
//| Open trade: the stop is at the broker. Place the target after the|
//| shortest hold time, and close when the trade is too old          |
//+------------------------------------------------------------------+
void Manage(const ulong ticket, const datetime now)
  {
   if(!PositionSelectByTicket(ticket))
      return;
   g_doneCandle = LastEnd(now);                        // one signal at a time
   GlobalVariableSet(g_sideName, 0);
   int side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   double entry = PositionGetDouble(POSITION_PRICE_OPEN);
   double stop = PositionGetDouble(POSITION_SL), target = PositionGetDouble(POSITION_TP);
   datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
   datetime signal = opened;
   double size = MathAbs(entry - PlannedStop(InpMagic, entry, stop)) / (InpStopAt - 1.0), from = entry + side * size, spread = 0;
   if(GlobalVariableCheck(g_sizeName))
     {
      size = GlobalVariableGet(g_sizeName);
      from = GlobalVariableGet(g_fromName);
      signal = (datetime)GlobalVariableGet(g_timeName);
      spread = GlobalVariableGet(g_spreadName);
     }
   // A sell closes at the ask, so its target is one spread higher
   double goal = RoundPrice(from + side * 2.0 * size + (side < 0 ? spread : 0));
   g_status = StringFormat("HOLD %s from %s, stop %s, TP2 %s", side > 0 ? "BUY" : "SELL",
                           DoubleToString(entry, _Digits), StopText(stop), DoubleToString(goal, _Digits));
   if(now - opened < InpHoldSeconds)
     {
      if(InpFirstStop != STOP_START)
         g_status += StringFormat(". The real stop comes after %d seconds", InpHoldSeconds);
      return;
     }
   if(!RealStop(ticket, side, InpMagic, stop, target))      // before the news rule: a trade is not left without its stop
     {
      g_closeWhy = "past its stop when the minimum duration ended";
      if(!g_trade.PositionClose(ticket))
         g_status = "Change refused: " + g_trade.ResultRetcodeDescription();
      return;
     }
   if(InpNewsOpen == OPEN_LEAVE && NewsNow(now) != "")
     {
      g_status = "NEWS PAUSE: the open trade stays as it is, stop and target work at the broker";
      return;
     }
   double cap = DayTargetPrice(side, entry);
   if(cap > 0 && (goal - cap) * side > 0)
      goal = cap;
   double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double gap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   string why = "";
   if(TooOld(signal))
      why = "five trading days are over";
   else if(DayOver(now))
      why = "end of the day";
   else if((price - goal) * side >= 0)
      why = "target reached";
   else if(TogetherAtTarget())
      why = "day's profit limit reached with all open trades";
   else if(CloseForNews(now))
      why = "closed before the news";
   bool ok = true;
   if(why != "")
     {
      g_closeWhy = why;
      ok = g_trade.PositionClose(ticket);
     }
   else if((goal - price) * side > gap && MathAbs(goal - target) >= _Point)
      ok = g_trade.PositionModify(ticket, stop, goal);
   if(!ok)
     {
      g_status = "Change refused: " + g_trade.ResultRetcodeDescription();
      g_nextSync = now + 5;
     }
  }

//+------------------------------------------------------------------+
//| What the finished 15m candles say: the entry distance and D.     |
//| False when there is nothing newer than `after` or too few candles|
//+------------------------------------------------------------------+
bool ReadChart(const datetime now, const datetime after, ChartState &out)
  {
   MqlRates d[];
   int size = PeriodSeconds(_Period);
   int n = CopyRates(_Symbol, _Period, 0, HISTORY, d);     // oldest first
   while(n > 0 && d[n - 1].time + size > now)
      n--;                                                  // leave out the candle that is still open
   if(n < 600 || d[n - 1].time + size == after)
      return(false);
   double mean = d[0].close, fast = 0, slow = 0, away = 0, plus = 0, minus = 0, dxSum = 0;
   double dxs[14];
   for(int i = 1; i < n; i++)
     {
      double c = d[i].close;
      double tr = MathMax(d[i].high, d[i - 1].close) - MathMin(d[i].low, d[i - 1].close);
      fast = (i == 1) ? tr : fast + (tr - fast) / 14.0;
      slow = (i == 1) ? tr : slow + (tr - slow) / 200.0;
      mean += (c - mean) / 4.0;                             // 7-candle average
      out.awayBefore = away;
      away = (fast > 0) ? (c - mean) / fast : 0;
      // ADX and DI as in "ADX and DI for v4": the ADX is a 14-candle simple average
      double up = d[i].high - d[i - 1].high, down = d[i - 1].low - d[i].low;
      double rise = (up > down && up > 0) ? up : 0, fall = (down > up && down > 0) ? down : 0;
      plus = (i == 1) ? rise : plus + (rise - plus) / 14.0;
      minus = (i == 1) ? fall : minus + (fall - minus) / 14.0;
      double dx = (plus + minus > 0) ? 100.0 * MathAbs(plus - minus) / (plus + minus) : 0;
      if(i > 14)
         dxSum -= dxs[i % 14];
      dxs[i % 14] = dx;
      dxSum += dx;
     }
   out.ended = d[n - 1].time + size;
   out.close = d[n - 1].close;
   out.away = away;
   out.size = InpLevelAtr * slow;
   out.support = (dxSum / 14.0 < InpAdxLevel) ? 0 : (plus > minus) ? 1 : -1;
   return(true);
  }

//+------------------------------------------------------------------+
//| Direction of the last finished 30m or 1h candle                  |
//+------------------------------------------------------------------+
bool BigTrend(const ENUM_TIMEFRAMES period, const datetime at, int &side)
  {
   MqlRates d[];
   int n = CopyRates(_Symbol, period, 0, 1000, d);     // oldest first
   while(n > 0 && d[n - 1].time + PeriodSeconds(period) > at)
      n--;                                             // leave out the candle that is still open
   if(n < 300)
      return(false);
   double ema = d[0].close, k = 2.0 / 51.0, level = 0, atrSum = 0;
   double ranges[20];
   int way = 0;
   for(int i = 1; i < n; i++)
     {
      double c = d[i].close;
      ema += k * (c - ema);
      double tr = MathMax(d[i].high, d[i - 1].close) - MathMin(d[i].low, d[i - 1].close);
      int slot = i % 20;
      if(i > 20)
         atrSum -= ranges[slot];
      ranges[slot] = tr;
      atrSum += tr;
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
   return(true);
  }

//+------------------------------------------------------------------+
//| Once for each finished chart candle                              |
//+------------------------------------------------------------------+
void LookForEntry(const datetime now)
  {
   ChartState c;
   if(!ReadChart(now, g_doneCandle, c))
     {
      if(g_doneCandle == 0)
         g_status = "Waiting for price history";
      return;
     }
   if(!ReadTrend(c.ended))
     {
      g_status = "Waiting for 30m and 1h price history";
      return;
     }
   g_doneCandle = c.ended;
   bool costly = TooCostly((InpStopAt - 1.0) * c.size);
   int trend = g_trend;
   int side = (c.away < -InpStretch && c.awayBefore >= -InpStretch) ? 1 : (c.away > InpStretch && c.awayBefore <= InpStretch) ? -1 : 0;
   if(side == 0)
     {
      g_status = "WAIT for a signal";
      return;
     }
   g_levelText = StringFormat("Latest signal %s at %s, D %.2f. SL1 %s, SL2 %s, TP1 %s, TP2 %s", side > 0 ? "BUY" : "SELL", DoubleToString(c.close, _Digits), c.size,
                              DoubleToString(c.close - side * c.size, _Digits), DoubleToString(c.close - side * 2 * c.size, _Digits),
                              DoubleToString(c.close + side * c.size, _Digits), DoubleToString(c.close + side * 2 * c.size, _Digits));
   if(InpWithTrend && trend != side)
     {
      g_status = "Signal is not with the 30m and 1h trend, skipped";
      return;
     }
   if(costly)
     {
      g_status = "Signal skipped. " + g_costText;
      Print(TimeToString(c.ended), " ", g_status);
      return;
     }
   if(now - c.ended > LATE)
     {
      g_status = "Signal is too old, skipped";
      return;
     }
   if(DayProfitHit())
     {
      g_status = DayDone();
      Notify(g_status);
      return;
     }
   Enter(side, c, trend == side ? "with" : trend == -side ? "against" : "unclear");
  }

//+------------------------------------------------------------------+
//| Whether spread, commission and slippage take too much of a stop  |
//| this far away. Uses the broker's spread at this moment           |
//+------------------------------------------------------------------+
bool TooCostly(const double distance)
  {
   double cost = SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID) + InpExtraCost;
   double share = (distance > 0) ? 100.0 * cost / distance : 100.0;
   g_costText = StringFormat("Cost %.2f is %.1f%% of a %.2f stop", cost, share, distance);
   if(InpMaxCost > 0)
      g_costText += StringFormat(", limit %.1f%%", InpMaxCost);
   return(InpMaxCost > 0 && share > InpMaxCost);
  }

bool ReadTrend(const datetime at)
  {
   int side30 = 0, side60 = 0;
   if(!BigTrend(PERIOD_M30, at, side30) || !BigTrend(PERIOD_H1, at, side60))
      return(false);
   g_trend = (side30 == side60) ? side30 : 0;
   g_trendText = "30m " + Word(side30) + ", 1h " + Word(side60);
   return(true);
  }

string Word(const int side)
  {
   return(side > 0 ? "up" : side < 0 ? "down" : "unclear");
  }

//+------------------------------------------------------------------+
//| For firms that fail an account when a trade closes too soon: the |
//| real stop can wait for the minimum duration. It is kept in a     |
//| global variable that every bot in this MT5 can read.             |
//+------------------------------------------------------------------+
string StopName(const long magic)
  {
   return("GOLDSTOP_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(magic));
  }

// The stop that is sent with the order, 0 for none
double FirstStop(const int side, const double from, const double stop, const double risk)
  {
   if(InpFirstStop == STOP_NONE && InpHoldSeconds > 0)
      return(0);
   if(InpFirstStop == STOP_WIDE && InpHoldSeconds > 0)
     {
      double times = InpWideStop;
      if(InpWideMost > 0)
         times = MathMax(1.0, MathMin(times, StartBalance() * InpWideMost / (AccountInfoDouble(ACCOUNT_BALANCE) * risk)));
      return(RoundPrice(from - side * MathAbs(from - stop) * times));
     }
   return(stop);
  }

// The stop a trade or order is planned with, for the account's open risk
double PlannedStop(const long magic, const double entry, const double stop)
  {
   string name = StopName(magic);
   double real = GlobalVariableCheck(name) ? GlobalVariableGet(name) : 0;
   if(real <= 0 || (stop > 0 && (InpFirstStop == STOP_START || MathAbs(entry - stop) <= MathAbs(entry - real))))
      return(stop);                                    // also when it was moved closer since
   return(real);
  }

// After the minimum duration: put the real stop in place. False when price is already past it, so the trade must close
bool RealStop(const ulong ticket, const int side, const long magic, double &stop, const double target)
  {
   string name = StopName(magic);
   double real = GlobalVariableCheck(name) ? GlobalVariableGet(name) : 0;
   if(real <= 0 || (stop > 0 && (InpFirstStop == STOP_START || (real - stop) * side < _Point / 2.0)))
      return(true);                                    // it is there already, or moved closer since
   double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if((price - real) * side <= 0)
      return(false);
   if((price - real) * side > SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point && g_trade.PositionModify(ticket, real, target))
      stop = real;
   return(true);                                       // if the broker refuses, the next second tries again
  }

// A trade that is too young to close at the bot's own loss level waits, unless half the safety margin is used up
bool TooYoung(const ulong ticket, const datetime now)
  {
   if(InpFirstStop == STOP_START || !PositionSelectByTicket(ticket) || now - (datetime)PositionGetInteger(POSITION_TIME) >= InpHoldSeconds)
      return(false);
   return(AccountInfoDouble(ACCOUNT_EQUITY) > (MathMax(DailyFloor(false), TotalFloor(false)) + SafetyFloor()) / 2.0);
  }

string StopText(const double stop)
  {
   return(stop > 0 ? DoubleToString(stop, _Digits) : "NONE yet");
  }

//+------------------------------------------------------------------+
//| News: MT5's own economic calendar, in the broker's time. MT5's   |
//| high impact list is longer than Forex Factory's red folder. The  |
//| FOMC minutes and speeches of the Fed chair are added, because    |
//| they are red there.                                              |
//| The strategy tester has no calendar, so there is no pause there. |
//+------------------------------------------------------------------+
void ReadNews(const datetime now)
  {
   if(!InpNewsPause || g_tester)
      return;
   ulong clock = GetTickCount64() / 1000;              // also runs while the market is closed
   if(now == 0 || clock < g_newsNext)
      return;
   if(g_newsStart == 0)
      g_newsStart = clock;
   g_newsNext = clock + 15;                            // after a failure, try again soon
   if(!NewsKnown(now))
      g_nextSync = 0;                                  // keep the chart text up to date
   if(!NewsKnown(now) && !NewsLoading() && !g_newsWarned)
     {
      g_newsWarned = true;
      Notify(InpNewsUnknown == UNKNOWN_BLOCK ? "the news calendar cannot be read, so no new trade opens" : "the news calendar cannot be read, so trades are not paused for news");
     }
   MqlCalendarValue values[];
   string parts[];
   int lists = StringSplit(InpNewsCurrencies, ',', parts);
   for(int p = 0; p < lists; p++)
     {
      string money = parts[p];
      StringTrimLeft(money);
      StringTrimRight(money);
      StringToUpper(money);
      if(money == "")
         continue;
      MqlCalendarValue some[];
      ResetLastError();
      if(CalendarValueHistory(some, now - 3 * 3600, now + NEWS_DAYS * 86400, NULL, money == "ALL" ? "" : money) < 0 || GetLastError() != 0)
         return;                                       // keep what was read before
      int had = ArraySize(values), extra = ArraySize(some);
      ArrayResize(values, had + extra);
      for(int i = 0; i < extra; i++)
         values[had + i] = some[i];
     }
   int n = ArraySize(values);
   if(n == 0)
      return;                                          // there is always some news in eight days
   datetime times[];
   string names[];
   int count = 0;
   for(int i = 0; i < n; i++)
     {
      MqlCalendarEvent e;
      if(!CalendarEventById(values[i].event_id, e))
         return;
      if(e.time_mode == CALENDAR_TIMEMODE_DATE || e.time_mode == CALENDAR_TIMEMODE_NOTIME || e.type == CALENDAR_TYPE_HOLIDAY)
         continue;                                     // no hour is known
      string code = e.event_code;
      StringToLower(code);
      bool counts = (e.importance == CALENDAR_IMPORTANCE_HIGH || InpNewsLevel == NEWS_ALL || (InpNewsLevel == NEWS_MEDIUM && e.importance == CALENDAR_IMPORTANCE_MODERATE));
      if(!counts && StringFind(code, "fomc-minutes") < 0 && StringFind(code, "fed-chair") < 0)
         continue;
      ArrayResize(times, count + 1);
      ArrayResize(names, count + 1);
      int k = count++;
      for(; k > 0 && times[k - 1] > values[i].time; k--)
        {
         times[k] = times[k - 1];
         names[k] = names[k - 1];
        }
      times[k] = values[i].time;
      names[k] = e.name;
     }
   ArrayResize(g_newsTime, count);
   ArrayResize(g_newsName, count);
   for(int i = 0; i < count; i++)
     {
      g_newsTime[i] = times[i];
      g_newsName[i] = names[i];
     }
   g_newsRead = now;
   g_newsNext = clock + 1800;
   g_newsWarned = false;
  }

// Whether the calendar is known for the coming days
bool NewsKnown(const datetime now)
  {
   return(g_newsRead > 0 && now - g_newsRead < (NEWS_DAYS - 1) * 86400);
  }

// The calendar needs a moment after the start. No trade opens until then
bool NewsLoading()
  {
   return(g_newsStart == 0 || GetTickCount64() / 1000 - g_newsStart < 60);
  }

// Why no trade may open now because of news, empty when it may
string NewsBlocks(const datetime now)
  {
   if(!InpNewsPause || g_tester)
      return("");
   if(!NewsKnown(now) && NewsLoading())
      return("reading the news calendar");
   if(!NewsKnown(now))
      return(InpNewsUnknown == UNKNOWN_BLOCK ? "the news calendar cannot be read" : "");
   return(InpNewsNew == NEW_BLOCK || (LIMIT_ORDERS && InpNewsOrder == ORDER_REMOVE) ? NewsNow(now) : "");
  }

// Whether an open trade should close now, before the news. One that opened after the news stays
bool CloseForNews(const datetime now)
  {
   if(InpNewsOpen != OPEN_CLOSE || NewsNow(now) == "")
      return(false);
   for(int i = 0; i < ArraySize(g_newsTime); i++)
      if(now < g_newsTime[i] && now >= g_newsTime[i] - InpNewsBefore * 60 - NEWS_LEAD)
         return(true);
   return(false);
  }

// The news whose pause is on now, empty for none
string NewsNow(const datetime now)
  {
   if(!InpNewsPause || g_tester || !NewsKnown(now))
      return("");
   for(int i = 0; i < ArraySize(g_newsTime); i++)
      if(now >= g_newsTime[i] - InpNewsBefore * 60 - NEWS_LEAD && now < g_newsTime[i] + InpNewsAfter * 60)
         return("NEWS PAUSE for " + g_newsName[i]);
   return("");
  }

string NewsText(const datetime now)
  {
   if(!InpNewsPause)
      return("News pause OFF");
   if(!NewsKnown(now))
      return(NewsLoading() ? "News: reading the calendar" : InpNewsUnknown == UNKNOWN_BLOCK ? "NEWS CALENDAR CANNOT BE READ (check InpNewsCurrencies). No new trades" :
             "NEWS CALENDAR CANNOT BE READ (check InpNewsCurrencies). Trades are NOT paused for news");
   int count = ArraySize(g_newsTime);
   for(int i = 0; i < count; i++)
     {
      if(now >= g_newsTime[i] + InpNewsAfter * 60)
         continue;
      int more = 0;
      while(i + more + 1 < count && g_newsTime[i + more + 1] == g_newsTime[i])
         more++;
      int left = (int)(g_newsTime[i] - now) / 60;
      string text = (NewsNow(now) != "") ? "NEWS PAUSE now: " : "Next news: ";
      text += g_newsName[i] + (more > 0 ? StringFormat(" and %d more", more) : "") + " at " + TimeToString(g_newsTime[i]) + " broker time";
      if(left > 0 && TimeTradeServer() - now < 300)    // not while the market is closed
         text += StringFormat(", in %d h %02d min", left / 60, left % 60);
      return(text + StringFormat(". Pause %d min before to %d min after, new trades ", InpNewsBefore, InpNewsAfter) + (InpNewsNew == NEW_BLOCK ? "blocked" : "allowed"));
     }
   return(StringFormat("News: nothing that counts in the next %d days", NEWS_DAYS));
  }

//+------------------------------------------------------------------+
void Enter(const int side, const ChartState &c, const string trend)
  {
   GlobalVariableSet(g_fromName, c.close);
   GlobalVariableSet(g_sizeName, c.size);
   GlobalVariableSet(g_timeName, (double)c.ended);
   GlobalVariableSet(g_noteName, trend == "with" ? 1 : trend == "against" ? -1 : 0);
   g_support = c.support;
   g_supportEnd = c.ended;
   g_lastLook = 0;
   GlobalVariableSet(g_sentName, 0);
   if(g_auto)
      GlobalVariableSet(g_sideName, side);
   string reason = Against(side);
   if(reason != "")
     {
      g_status = StringFormat("%s signal, no order now: ", side > 0 ? "BUY" : "SELL") + reason;
      Notify(g_status);
      return;
     }
   if(TradeBlocks(side))
      return;
   Place(side);
  }

// Risk of a trade opened now, in % of the balance
double RiskNow(const int side)
  {
   return(InpAgainst == AGAINST_HALF && g_trend == -side ? BaseRisk() / 2.0 : BaseRisk());
  }

string RiskText(const int side)
  {
   return(StringFormat("risk %.2f%%", RiskNow(side)) + (g_trend == -side ? ", against the trend" : ""));
  }

// Why no order may wait now, empty when it may
string Against(const int side)
  {
   if(DayProfitHit())
      return("the day's profit limit is reached, done until tomorrow");      // a fill could take the day past it
   if(DayOver(TimeCurrent()))
      return("the day ends, orders are possible again from 18:00 New York time");
   string news = NewsBlocks(TimeCurrent());
   if(news != "")
      return(news);
   if(InpAgainst == AGAINST_SKIP && g_trend == -side)
      return("the 30m and 1h trend are against it");
   if(InpUseDi && g_support == -side)
      return("ADX and DI are against it");
   return("");
  }

// While another gold trade is open the signal waits without an order
bool TradeBlocks(const int side)
  {
   string why = "";
   if((InpOneTrade || InpNoHedge) && GoldTradeOpen())
      why = "a gold trade is open";
   else if(JustClosed(TimeCurrent()))
      why = StringFormat("a gold trade closed less than %d seconds ago", InpReopenSeconds);
   else if(InpNoHedge && g_auto && !TakeTurn())
      why = "the other bot has just sent an order";
   if(why == "")
      return(false);
   g_status = "WAIT: " + why + StringFormat(", no %s order now", side > 0 ? "BUY" : "SELL");
   return(true);
  }

//+------------------------------------------------------------------+
//| Send the limit order at SL1. A refused signal is dropped         |
//+------------------------------------------------------------------+
void Place(const int side)
  {
   int waiting = Waiting();
   GlobalVariableSet(g_sideName, 0);
   GlobalVariableSet(g_sentName, 0);
   double from = GlobalVariableGet(g_fromName), size = GlobalVariableGet(g_sizeName), kind = GlobalVariableGet(g_noteName);
   string trend = (kind > 0) ? "with" : (kind < 0) ? "against" : "unclear";
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0)
      return;
   if(DayProfitHit())
     {
      g_status = DayDone();
      Notify(g_status);
      return;
     }
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double after = balance * (1.0 - RiskNow(side) / 100.0) - OpenRisk();
   if(after < SafetyFloor())
     {
      g_status = "SAFETY STOP: the loss limit is too close, no new trade";
      Notify(g_status);
      return;
     }
   // The levels are bid prices, as on the chart. A buy fills at the ask and a sell closes at the ask, so those move by one spread.
   double spread = ask - bid;
   double price = RoundPrice(from - side * size + (side > 0 ? spread : 0));
   double stop = RoundPrice(from - side * InpStopAt * size + (side < 0 ? spread : 0));
   string plan = StringFormat("%s at SL1 %s, stop %s, TP2 %s, cancel if TP1 %s comes first, trend %s", side > 0 ? "BUY" : "SELL", DoubleToString(price, _Digits),
                              DoubleToString(stop, _Digits), DoubleToString(from + side * 2 * size, _Digits), DoubleToString(from + side * size, _Digits), trend);
   string why = "";
   double lots = Lots(side, price, stop, why);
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
   GlobalVariableSet(g_spreadName, spread);
   g_closeWhy = "";
   GlobalVariableSet(StopName(InpMagic), stop);
   GlobalVariableSet(AwayName(InpMagic), 0);
   double first = FirstStop(side, price, stop, RiskNow(side));
   string note = "sl1: " + trend;                      // stays in the account history, so every trade keeps its trend
   bool ok;
   if((side > 0 ? ask - price : price - bid) <= 0)     // price is already past SL1
      ok = (side > 0) ? g_trade.Buy(lots, _Symbol, 0, first, 0, note) : g_trade.Sell(lots, _Symbol, 0, first, 0, note);
   else
      ok = (side > 0) ? g_trade.BuyLimit(lots, price, _Symbol, first, 0, ORDER_TIME_GTC, 0, note) : g_trade.SellLimit(lots, price, _Symbol, first, 0, ORDER_TIME_GTC, 0, note);
   if(ok && waiting != 0)
     {
      GlobalVariableSet(g_sideName, side);
      GlobalVariableSet(g_sentName, 1);
      GlobalVariableSet(g_weightName, RiskNow(side));
     }
   if(ok)
      g_status = "AUTO: " + plan + StringFormat(", %.2f lots, ", lots) + RiskText(side);
   else
      g_status = "Order refused: " + g_trade.ResultRetcodeDescription();
   Notify(g_status);
  }

//+------------------------------------------------------------------+
//| Money that every open trade and waiting order on the account     |
//| could still lose, whichever bot or person placed it              |
//+------------------------------------------------------------------+
double OpenRisk()
  {
   double sum = 0, loss = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0)
         continue;
      double stop = PlannedStop(PositionGetInteger(POSITION_MAGIC), PositionGetDouble(POSITION_PRICE_OPEN), PositionGetDouble(POSITION_SL));
      if(stop <= 0)
         continue;
      ENUM_ORDER_TYPE type = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      if(OrderCalcProfit(type, PositionGetString(POSITION_SYMBOL), PositionGetDouble(POSITION_VOLUME), PositionGetDouble(POSITION_PRICE_OPEN), stop, loss) && loss < 0)
         sum -= loss;
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      if(OrderGetTicket(i) == 0)
         continue;
      double stop = PlannedStop(OrderGetInteger(ORDER_MAGIC), OrderGetDouble(ORDER_PRICE_OPEN), OrderGetDouble(ORDER_SL));
      if(stop <= 0)
         continue;
      long kind = OrderGetInteger(ORDER_TYPE);
      ENUM_ORDER_TYPE type = (kind == ORDER_TYPE_BUY_LIMIT || kind == ORDER_TYPE_BUY_STOP) ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      if(OrderCalcProfit(type, OrderGetString(ORDER_SYMBOL), OrderGetDouble(ORDER_VOLUME_CURRENT), OrderGetDouble(ORDER_PRICE_OPEN), stop, loss) && loss < 0)
         sum -= loss;
     }
   return(sum);
  }

//+------------------------------------------------------------------+
//| Size so that a stop-out, costs included, loses the planned risk  |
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
   double money = AccountInfoDouble(ACCOUNT_BALANCE) * RiskNow(side) / 100.0;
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
//| Whether a gold trade is open on the account, whichever bot or    |
//| person opened it. A waiting order is not an open trade           |
//+------------------------------------------------------------------+
bool GoldTradeOpen()
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0)
         continue;
      string name = PositionGetString(POSITION_SYMBOL);
      StringToUpper(name);
      if(StringFind(name, "XAU") >= 0 || StringFind(name, "GOLD") >= 0)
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

ulong FindOrder()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong ticket = OrderGetTicket(i);
      if(ticket != 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagic)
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
   Alert("Gold SL1: ", text);
   if(InpPhoneAlerts)
      SendNotification("Gold SL1: " + text);
  }

//+------------------------------------------------------------------+
//| Why a trade closed, from the account history                     |
//+------------------------------------------------------------------+
string CloseWhy(const ulong deal)
  {
   long reason = HistoryDealGetInteger(deal, DEAL_REASON);
   string why = "closed by hand";
   if(reason == DEAL_REASON_SL)
      why = "stop loss hit, beyond SL2";
   else if(reason == DEAL_REASON_TP)
      why = "TP2 or the daily profit reached";
   else if(reason == DEAL_REASON_EXPERT)
      why = (g_closeWhy != "" && TimeCurrent() - HistoryDealGetInteger(deal, DEAL_TIME) < 300) ? g_closeWhy : "closed by the bot";
   else if(reason == DEAL_REASON_SO)
      why = "closed by the broker, not enough margin";
   return(why);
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
      string why = CloseWhy(deal);
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      return(StringFormat("Last trade closed at %s, %s %.2f. Why: %s",
                          DoubleToString(HistoryDealGetDouble(deal, DEAL_PRICE), _Digits), result >= 0 ? "profit" : "loss", MathAbs(result), why));
     }
   return("");
  }

//+------------------------------------------------------------------+
//| Won and closed trades with the 30m and 1h trend, and without     |
//+------------------------------------------------------------------+
string Record()
  {
   double sum = 0;
   int won[2], all[2];
   int early = 0;
   won[0] = 0;
   won[1] = 0;
   all[0] = 0;
   all[1] = 0;
   if(!HistorySelect(TimeCurrent() - 365 * 86400, TimeCurrent() + 60))
      return("");
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong start = HistoryDealGetTicket(i);
      if(start == 0 || HistoryDealGetInteger(start, DEAL_ENTRY) != DEAL_ENTRY_IN || HistoryDealGetInteger(start, DEAL_MAGIC) != InpMagic ||
         HistoryDealGetString(start, DEAL_SYMBOL) != _Symbol)
         continue;
      string note = HistoryDealGetString(start, DEAL_COMMENT);
      if(StringFind(note, "sl1:") < 0)
         continue;                                     // the broker changed the note
      int kind = (StringFind(note, "with") >= 0) ? 0 : 1;
      long id = HistoryDealGetInteger(start, DEAL_POSITION_ID);
      for(int k = i + 1; k < total; k++)
        {
         ulong end = HistoryDealGetTicket(k);
         if(end == 0 || HistoryDealGetInteger(end, DEAL_POSITION_ID) != id || HistoryDealGetInteger(end, DEAL_ENTRY) != DEAL_ENTRY_OUT)
            continue;
         double result = HistoryDealGetDouble(end, DEAL_PROFIT) + HistoryDealGetDouble(end, DEAL_SWAP) +
                         HistoryDealGetDouble(end, DEAL_COMMISSION) + HistoryDealGetDouble(start, DEAL_COMMISSION);
         all[kind]++;
         sum += result;
         if(HistoryDealGetInteger(end, DEAL_TIME) - HistoryDealGetInteger(start, DEAL_TIME) < InpHoldSeconds)
            early++;
         if(result > 0)
            won[kind]++;
         break;
        }
     }
   return(StringFormat("Won with the trend %d of %d, not with it %d of %d. Total %.2f", won[0], all[0], won[1], all[1], sum) +
          StringFormat("\nClosed before %d seconds: %d", InpHoldSeconds, early));
  }

//+------------------------------------------------------------------+
//| Write each newly closed trade to a file that opens in Excel or   |
//| Numbers: File > Open Data Folder > MQL5 > Files                  |
//+------------------------------------------------------------------+
void SaveRecord()
  {
   if(!HistorySelect(TimeCurrent() - 365 * 86400, TimeCurrent() + 60))
      return;
   string savedName = g_baseName + "_saved";
   double saved = GlobalVariableCheck(savedName) ? GlobalVariableGet(savedName) : 0;
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong end = HistoryDealGetTicket(i);
      if(end == 0 || (double)end <= saved || HistoryDealGetString(end, DEAL_SYMBOL) != _Symbol || HistoryDealGetInteger(end, DEAL_ENTRY) != DEAL_ENTRY_OUT)
         continue;
      ulong start = 0;
      for(int k = i - 1; k >= 0 && start == 0; k--)
        {
         ulong deal = HistoryDealGetTicket(k);
         if(deal != 0 && HistoryDealGetInteger(deal, DEAL_POSITION_ID) == HistoryDealGetInteger(end, DEAL_POSITION_ID) &&
            HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN && HistoryDealGetInteger(deal, DEAL_MAGIC) == InpMagic)
            start = deal;
        }
      if(start == 0)
         continue;
      int file = FileOpen("GoldScalpSl1Demo_trades.csv", FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI);
      if(file == INVALID_HANDLE)
         return;                                       // open in another program: try again later
      if(FileSize(file) == 0)
         FileWriteString(file, "Rule,Opened (broker time),Closed (broker time),Side,Lots,Entry,Exit,Result with costs,Note at entry,Why it closed,Seconds held,Closed before the minimum\r\n");
      FileSeek(file, 0, SEEK_END);
      double result = HistoryDealGetDouble(end, DEAL_PROFIT) + HistoryDealGetDouble(end, DEAL_SWAP) +
                      HistoryDealGetDouble(end, DEAL_COMMISSION) + HistoryDealGetDouble(start, DEAL_COMMISSION);
      string note = HistoryDealGetString(start, DEAL_COMMENT), why = CloseWhy(end);
      int held = (int)(HistoryDealGetInteger(end, DEAL_TIME) - HistoryDealGetInteger(start, DEAL_TIME));
      StringReplace(note, ",", " ");
      StringReplace(why, ",", " ");
      FileWriteString(file, StringFormat("SL1 touch,%s,%s,%s,%.2f,%s,%s,%.2f,%s,%s,%d,%s\r\n",
                                         TimeToString((datetime)HistoryDealGetInteger(start, DEAL_TIME)), TimeToString((datetime)HistoryDealGetInteger(end, DEAL_TIME)),
                                         HistoryDealGetInteger(start, DEAL_TYPE) == DEAL_TYPE_BUY ? "BUY" : "SELL", HistoryDealGetDouble(end, DEAL_VOLUME),
                                         DoubleToString(HistoryDealGetDouble(start, DEAL_PRICE), _Digits), DoubleToString(HistoryDealGetDouble(end, DEAL_PRICE), _Digits),
                                         result, note, why, held, held < InpHoldSeconds ? "YES" : "no"));
      FileClose(file);
      GlobalVariableSet(savedName, (double)end);
     }
  }

void Show()
  {
   if(g_tester)
      return;
   string warn = "";
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED))
      warn = "\nTurn on Algo Trading in MT5, otherwise no order can be sent.";
   if(g_signalOnly)
      warn += "\nProp account: signals only. To trade here, type the account number in InpAccount.";
   ulong deal = 0;
   string last = LastExit(deal);
   if(deal != g_lastExit)
      SaveRecord();
   if(deal != 0 && deal != g_lastExit && TimeCurrent() - HistoryDealGetInteger(deal, DEAL_TIME) < 300)
      Notify(last);                                   // only for a fresh close, not after a restart
   if(deal != g_lastExit || g_record == "")
      g_record = Record();
   g_lastExit = deal;
   Comment("\n\n\n\nGold SL1 touch, not proven\nTrend: ", g_trendText, "\n", LimitText(), ClockText(), "\n", ConsistencyText(), "\n", NewsText(TimeCurrent()), "\n", g_costText, "\n", g_status, g_levelText == "" ? "" : "\n" + g_levelText,
           last == "" ? "" : "\n" + last, "\n", g_record, warn);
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
