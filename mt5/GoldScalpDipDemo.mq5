//+------------------------------------------------------------------+
//| GoldScalpDipDemo.mq5                                             |
//| Gold scalping on 5m (or 15m) with the 30m and 1h trend.          |
//| Same rules as the "dip" entry with the "move" exit in            |
//| goldbot/luxlayout.py and tradingview/gold_scalp_dip.pine.        |
//|                                                                  |
//| Two rules, each with one trade at a time and its own bot id:     |
//|   trend: signals with the 30m and 1h trend                       |
//|   other: all other signals. Off unless InpAllSignals is true.    |
//| A signal is skipped when costs are over 8% of the stop distance, |
//| or while any gold trade is open on the account, or from 5 minutes|
//| before to 5 minutes after high impact US news. An open trade is  |
//| not changed then either; its stop stays at the broker.           |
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
input bool   InpAllSignals    = false;  // Also trade signals that are not with the 30m and 1h trend (they lost more in our test)
input double InpStretch       = 1.17;   // Entry: distance from the 7-candle average (ATR 14)
input double InpStopAtr       = 2.5;    // Stop loss (x ATR 200)
input double InpCover         = 0.50;   // Profit per ounce that pays for the costs of a trade ($)
input int    InpPerDay        = 5;      // Most trades a day, for each rule
input int    InpServerAhead   = 7;      // Hours the broker's clock is ahead of New York (not used when InpClock is UTC)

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
input long   InpMagic         = 20261231; // Bot id of the trend rule, the other rule has 10 more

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
string   g_riskName;
ulong    g_lastExit = 0;
double   g_lastEquity = 0;
double   g_lastBalance = 0;
string   g_status[2];
string   g_lastAlert = "";
string   g_trendText = "";
string   g_costText = "";
string   g_signText = "";
string   g_closeWhy[2];
string   g_record = "";
datetime g_doneManage[2];
datetime g_nextSync = 0;
datetime g_doneCandle[2];
bool     g_wasOpen[2];
int      g_rule = 0;                     // the rule being handled: 0 trend, 1 other
int      g_rules = 1;

datetime g_newsTime[];                   // news from the MT5 calendar, oldest first
string   g_newsName[];
datetime g_newsRead = 0;                 // when the calendar was last read well, 0 for never
ulong    g_newsNext = 0;                 // when to read it again, in seconds of the computer's own clock
ulong    g_newsStart = 0;                // when the bot first tried
bool     g_newsWarned = false;

const string BUTTON = "GoldScalpDipAuto";
const bool LIMIT_ORDERS = false;        // whether this bot uses waiting limit orders
const int NEWS_DAYS = 8;                 // days of news read ahead
const int NEWS_LEAD = 15;                // seconds the pause starts early, so that a waiting order is gone in time
const int LATE = 120;                    // a signal older than this many seconds is skipped
const int DAY = 86400;
const int HISTORY = 2000;                // chart candles read, enough for the slow averages to settle
const int SIGN_BARS = 24;                // a sign counts for this many candles

// What the last finished chart candle says
struct ChartState
  {
   datetime ended;
   double   close, away, awayBefore, risk, rsi, step, strongest, weakest;   // strongest and weakest RSI since the trade opened
   bool     sweepUp, sweepDown, turnUp, turnDown, breakUp, breakDown;
  };

//+------------------------------------------------------------------+
int OnInit()
  {
   g_tester = (MQLInfoInteger(MQL_TESTER) != 0);
   if(!IsDemo())
     {
      Alert(InpAccount != 0 ? "GoldScalpDipDemo: the number in InpAccount is not the number of this account." : "GoldScalpDipDemo works on DEMO accounts only. This account is not a demo account.");
      return(INIT_FAILED);
     }
   string name = _Symbol;
   StringToUpper(name);
   if(StringFind(name, "XAU") < 0 && StringFind(name, "GOLD") < 0)
     {
      Alert("Please attach GoldScalpDipDemo to a gold chart, for example XAUUSD.");
      return(INIT_FAILED);
     }
   if(_Period != PERIOD_M5 && _Period != PERIOD_M15)
     {
      Alert("Please use GoldScalpDipDemo on a 5 minute or 15 minute chart.");
      return(INIT_FAILED);
     }
   if(InpRiskPercent <= 0 || InpRiskPercent > 1 || InpRiskAbove < 0 || InpRiskAbove > 1 || InpWideMost < 0 || InpExtraCost < 0 || InpMaxCost < 0 || InpDailyProfit < 0 || InpStartBalance < 0 || InpHighest < 0 ||
      InpDailyLimit < 0 || InpDailyLimit >= 100 || InpTotalLimit < 0 || InpTotalLimit >= 100 || InpSafety < 0 || InpSafety >= 100 ||
      InpResetHour < 0 || InpResetHour > 23 || InpResetMinute < 0 || InpResetMinute > 59 ||
      InpStretch <= 0 || InpStopAtr <= 0 || InpCover < 0 || InpPerDay < 1 || InpHoldSeconds < 0 || InpReopenSeconds < 0 || InpReopenSeconds > 60 || InpServerAhead < 0 || InpServerAhead > 14 ||
      InpNewsBefore < 0 || InpNewsBefore > 120 || InpNewsAfter < 0 || InpNewsAfter > 120)
     {
      Alert("GoldScalpDipDemo: a setting is out of range.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpWideStop < 1.5 || InpWideStop > 10)
     {
      Alert("GoldScalpDipDemo: InpWideStop must be from 1.5 to 10.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpProfitTarget < 0 || InpProfitTarget > 100 || InpConsistency < 0 || InpConsistency > 100 || InpCapBelow < 0 || InpPayoutLeast < 0 || InpPayoutDays < 0 ||
      (InpConsistencyWay == CONSISTENCY_BEST_DAY && InpConsistency <= 0) || (InpConsistency > 0 && InpProfitTarget <= 0))
     {
      Alert("GoldScalpDipDemo: InpProfitTarget and InpConsistency are percentages from 0 to 100, and the consistency rule needs a profit target. The payout plan needs InpConsistency.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   g_signalOnly = PropAccount();
   for(int i = 0; i < 2; i++)
     {
      g_status[i] = "";
      g_closeWhy[i] = "";
      g_doneManage[i] = 0;
      g_doneCandle[i] = 0;
      g_wasOpen[i] = false;
     }
   bool hedging = (AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING);
   g_rules = (InpAllSignals && hedging) ? 2 : 1;
   if(InpAllSignals && !hedging)
      Alert("GoldScalpDipDemo: this account cannot hold two gold trades side by side, so only the trend rule runs.");
   g_trade.SetTypeFillingBySymbol(_Symbol);
   g_auto = !g_signalOnly && (g_tester || InpAutoAtStart);
   g_baseName = "GSP_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN)) + "_" + IntegerToString(InpMagic);
   g_dayName = g_baseName + "_day";
   g_startName = g_baseName + "_start";
   g_peakName = g_baseName + "_peak";
   g_riskName = g_baseName + "_risk";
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
   // The stop loss stays at the broker, so closing the terminal does not remove it.
  }

void OnTick()  { Sync(); }
void OnTimer() { Sync(); }

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
  {
   if(id != CHARTEVENT_OBJECT_CLICK || sparam != BUTTON)
      return;
   if(g_signalOnly)
      Alert("Gold scalp: this looks like a prop account, so the bot only shows signals here. To trade, type the account number in InpAccount.");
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

int MinuteOfDay(const datetime broker)
  {
   return((int)((DayTime(broker) % DAY) / 60));
  }

//+------------------------------------------------------------------+
long Magic(const int rule)
  {
   return(InpMagic + 10 * rule);
  }

int RuleOf(const ulong deal)
  {
   long magic = HistoryDealGetInteger(deal, DEAL_MAGIC);
   return(magic == Magic(0) ? 0 : magic == Magic(1) ? 1 : -1);
  }

string RuleName(const int rule)
  {
   return(rule == 0 ? "Trend" : "Other");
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
   for(g_rule = 0; g_rule < 2; g_rule++)
     {
      g_trade.SetExpertMagicNumber((ulong)Magic(g_rule));
      ulong ticket = FindPosition();
      if(ticket != 0 && LimitReached() && !TooYoung(ticket, now))
        {
         g_closeWhy[g_rule] = "loss limit too close";
         if(!g_trade.PositionClose(ticket))
            g_status[g_rule] = "Change refused: " + g_trade.ResultRetcodeDescription();
         ticket = FindPosition();
        }
      if(ticket != 0)
         Manage(ticket, now);
      if(g_rule < g_rules && FindPosition() == 0)      // also right after a close: the same candle may open the next trade
        {
         if(g_wasOpen[g_rule])
            g_status[g_rule] = "No trade open, waiting for the next candle";
         if(GoalReached())
           {
            g_status[g_rule] = GoalText();
            Notify(g_status[g_rule]);
           }
         else
            LookForEntry(now);
        }
      g_wasOpen[g_rule] = (FindPosition() != 0);
     }
   g_rule = 0;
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
//| Open trade: no fixed target. At each candle close, look whether  |
//| the movement is weak, or move the stop once it can pay the costs |
//+------------------------------------------------------------------+
void Manage(const ulong ticket, const datetime now)
  {
   if(!PositionSelectByTicket(ticket))
      return;
   int side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
   double entry = PositionGetDouble(POSITION_PRICE_OPEN);
   double stop = PositionGetDouble(POSITION_SL), target = PositionGetDouble(POSITION_TP);
   datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
   g_status[g_rule] = StringFormat("HOLD %s from %s, stop %s. Closes when the movement is weak", side > 0 ? "BUY" : "SELL",
                           DoubleToString(entry, _Digits), StopText(stop));
   if(now - opened < InpHoldSeconds)
     {
      if(InpFirstStop != STOP_START)
         g_status[g_rule] += StringFormat(". The real stop comes after %d seconds", InpHoldSeconds);
      return;
     }
   if(!RealStop(ticket, side, Magic(g_rule), stop, target))      // before the news rule: a trade is not left without its stop
     {
      g_closeWhy[g_rule] = "past its stop when the minimum duration ended";
      if(!g_trade.PositionClose(ticket))
         g_status[g_rule] = "Change refused: " + g_trade.ResultRetcodeDescription();
      return;
     }
   if(InpNewsOpen == OPEN_LEAVE && NewsNow(now) != "")
     {
      g_status[g_rule] = "NEWS PAUSE: the open trade stays as it is, stop and target work at the broker";
      return;
     }
   string why = "";
   double newStop = stop;
   if(MinuteOfDay(now) >= 1410 || DayTime(now) / DAY != DayTime(opened) / DAY)
      why = "end of day";
   else if(TogetherAtTarget())
      why = "day's profit limit reached with all open trades";
   else if(CloseForNews(now))
      why = "closed before the news";
   ChartState c;
   if(why == "" && ReadChart(now, opened, g_doneManage[g_rule], c))
     {
      g_doneManage[g_rule] = c.ended;
      g_doneCandle[g_rule] = c.ended;                          // no new entry from a candle that ended while a trade was open
      double gain = (c.close - entry) * side;
      double power = (side > 0) ? c.rsi : 100.0 - c.rsi;
      double best = (side > 0) ? c.strongest : 100.0 - c.weakest;
      double risk = GlobalVariableCheck(g_riskName + IntegerToString(g_rule)) ? GlobalVariableGet(g_riskName + IntegerToString(g_rule)) : 0;
      if(risk <= 0)
         risk = MathAbs(entry - stop);
      if(gain > InpCover && c.step * side < 0)
         why = "movement weak, trend line turned";
      else if(gain > InpCover && best >= 55 && power < 50)
         why = "movement weak, RSI back past 50";
      else if(gain >= risk && (entry + side * InpCover - stop) * side >= _Point)
         newStop = RoundPrice(entry + side * InpCover);
      if(why != "")
         g_doneCandle[g_rule] = 0;                             // the same candle may open the next trade
     }
   bool ok = true;
   if(why != "")
     {
      g_closeWhy[g_rule] = why;
      ok = g_trade.PositionClose(ticket);
     }
   else
     {
      double cap = DayTargetPrice(side, entry);
      double price = (side > 0) ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double gap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
      if(cap > 0 && (price - cap) * side >= 0)
        {
         g_closeWhy[g_rule] = "daily profit reached";
         ok = g_trade.PositionClose(ticket);
        }
      else
        {
         if(cap <= 0 || (cap - price) * side <= gap)
            cap = target;                              // none, or too close to place: it closes when price gets there
         if((price - newStop) * side <= gap)
            newStop = stop;
         if(MathAbs(cap - target) >= _Point || MathAbs(newStop - stop) >= _Point)
            ok = g_trade.PositionModify(ticket, newStop, cap);
        }
     }
   if(!ok)
     {
      g_status[g_rule] = "Change refused: " + g_trade.ResultRetcodeDescription();
      g_doneManage[g_rule] = 0;                                // look at this candle again
      g_nextSync = now + 5;
     }
  }

//+------------------------------------------------------------------+
//| Finished chart candles: entry distance, exit signals and signs.  |
//| False when there is nothing newer than `after` or too few candles|
//+------------------------------------------------------------------+
bool ReadChart(const datetime now, const datetime opened, const datetime after, ChartState &out)
  {
   MqlRates d[];
   int size = PeriodSeconds(_Period);
   int n = CopyRates(_Symbol, _Period, 0, HISTORY, d);     // oldest first
   while(n > 0 && d[n - 1].time + size > now)
      n--;                                                  // leave out the candle that is still open
   if(n < 600 || d[n - 1].time + size == after)
      return(false);
   double mean = d[0].close, fast = 0, slow = 0, gains = 0, losses = 0, line = d[0].close, away = 0;
   double trs[14], trSum = 0;
   // Signs. Index 0 looks for a buy; index 1 is the same with every price turned upside down.
   double level[2], before[2], oldTop[2], lineAt[2], slope[2], lastTop[2];
   bool hasLevel[2], hasBefore[2], hasLine[2], hasTop[2];
   int oldAt[2], lineFrom[2], sweepAt[2], turnAt[2], breakAt[2];
   int structure = 0;
   for(int s = 0; s < 2; s++)
     {
      level[s] = 0;
      before[s] = 0;
      oldTop[s] = 0;
      lineAt[s] = 0;
      slope[s] = 0;
      lastTop[s] = 0;
      hasLevel[s] = false;
      hasBefore[s] = false;
      hasLine[s] = false;
      hasTop[s] = false;
      oldAt[s] = -1;
      lineFrom[s] = 0;
      sweepAt[s] = -1000;
      turnAt[s] = -1000;
      breakAt[s] = -1000;
     }
   out.strongest = 0;
   out.weakest = 100;
   for(int i = 1; i < n; i++)
     {
      double c = d[i].close, change = c - d[i - 1].close;
      double tr = MathMax(d[i].high, d[i - 1].close) - MathMin(d[i].low, d[i - 1].close);
      double up = MathMax(change, 0), down = MathMax(-change, 0);
      fast = (i == 1) ? tr : fast + (tr - fast) / 14.0;
      slow = (i == 1) ? tr : slow + (tr - slow) / 200.0;
      gains = (i == 1) ? up : gains + (up - gains) / 14.0;
      losses = (i == 1) ? down : losses + (down - losses) / 14.0;
      mean += (c - mean) / 4.0;                             // 7-candle average
      out.awayBefore = away;
      away = (fast > 0) ? (c - mean) / fast : 0;
      double room = 1.75 * fast, was = line;
      if(c - line > room)
         line = c - room;
      else if(line - c > room)
         line = c + room;
      out.step = line - was;
      out.rsi = (gains + losses > 0) ? 100.0 * gains / (gains + losses) : 50.0;
      if(d[i].time + size > opened)
        {
         out.strongest = MathMax(out.strongest, out.rsi);
         out.weakest = MathMin(out.weakest, out.rsi);
        }
      int slot = i % 14;
      if(i > 14)
         trSum -= trs[slot];
      trs[slot] = tr;
      trSum += tr;
      if(i < 20)
         continue;
      for(int s = 0; s < 2; s++)
        {
         int way = (s == 0) ? 1 : -1;
         double close = c * way;
         double low = (s == 0) ? d[i].low : -d[i].high;
         // Two equal lows, then a candle that goes under them and closes back above
         if(hasLevel[s] && low < level[s])
           {
            if(close > level[s])
               sweepAt[s] = i;
            hasLevel[s] = false;
           }
         if(Pivot(d, i, 3, -way))
           {
            double found = (s == 0) ? d[i - 3].low : -d[i - 3].high;
            double lowest = low;
            for(int k = i - 2; k < i; k++)
               lowest = MathMin(lowest, (s == 0) ? d[k].low : -d[k].high);
            if(hasBefore[s] && MathAbs(found - before[s]) <= 0.1 * trSum / 14.0 && lowest >= MathMin(found, before[s]))
              {
               level[s] = MathMin(found, before[s]);
               hasLevel[s] = true;
              }
            before[s] = found;
            hasBefore[s] = true;
           }
         // The line through the last two falling swing highs, and the first close above it
         if(Pivot(d, i, 5, way))
           {
            double top = (s == 0) ? d[i - 5].high : -d[i - 5].low;
            hasLine[s] = (oldAt[s] >= 0 && top < oldTop[s]);
            if(hasLine[s])
              {
               lineAt[s] = top;
               lineFrom[s] = i - 5;
               slope[s] = (top - oldTop[s]) / (i - 5 - oldAt[s]);
              }
            oldTop[s] = top;
            oldAt[s] = i - 5;
           }
         if(hasLine[s] && close > lineAt[s] + slope[s] * (i - lineFrom[s]))
           {
            breakAt[s] = i;
            hasLine[s] = false;
           }
         if(Pivot(d, i, 8, way))
           {
            lastTop[s] = (s == 0) ? d[i - 8].high : -d[i - 8].low;
            hasTop[s] = true;
           }
        }
      // CHoCH: a close past the last swing, against the direction of the break before it
      int broke = (hasTop[0] && c > lastTop[0]) ? 1 : (hasTop[1] && -c > lastTop[1]) ? -1 : 0;
      if(broke != 0)
        {
         int s = (broke == 1) ? 0 : 1;
         if(structure == -broke)
            turnAt[s] = i;
         structure = broke;
         hasTop[s] = false;
        }
     }
   out.ended = d[n - 1].time + size;
   out.close = d[n - 1].close;
   out.away = away;
   out.risk = InpStopAtr * slow;
   int from = n - SIGN_BARS;
   out.sweepUp = (sweepAt[0] >= from);
   out.sweepDown = (sweepAt[1] >= from);
   out.turnUp = (turnAt[0] >= from);
   out.turnDown = (turnAt[1] >= from);
   out.breakUp = (breakAt[0] >= from);
   out.breakDown = (breakAt[1] >= from);
   return(true);
  }

// Whether the candle `part` back is the highest (way 1) or lowest (way -1) of the 2 x part + 1 around it
bool Pivot(const MqlRates &d[], const int i, const int part, const int way)
  {
   if(i < 2 * part)
      return(false);
   double middle = (way > 0) ? d[i - part].high : -d[i - part].low;
   for(int k = i - 2 * part; k <= i; k++)
      if(((way > 0) ? d[k].high : -d[k].low) > middle)
         return(false);
   return(true);
  }

string Signs(const ChartState &c, const int side)
  {
   string text = "";
   if(side > 0 ? c.sweepUp : c.sweepDown)
      text += " sweep";
   if(side > 0 ? c.turnUp : c.turnDown)
      text += " choch";
   if(side > 0 ? c.breakUp : c.breakDown)
      text += " line";
   return(text == "" ? " none" : text);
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
   if(JustClosed(now))
     {
      g_status[g_rule] = StringFormat("WAIT: a gold trade closed less than %d seconds ago", InpReopenSeconds);
      return;                                          // the candle is looked at afterwards
     }
   ChartState c;
   if(!ReadChart(now, now, g_doneCandle[g_rule], c))
     {
      if(g_doneCandle[g_rule] == 0)
         g_status[g_rule] = "Waiting for price history";
      return;
     }
   int side30 = 0, side60 = 0;
   if(!BigTrend(PERIOD_M30, c.ended, side30) || !BigTrend(PERIOD_H1, c.ended, side60))
     {
      g_status[g_rule] = "Waiting for 30m and 1h price history";
      return;
     }
   g_doneCandle[g_rule] = c.ended;
   bool costly = TooCostly(c.risk);
   g_trendText = "30m " + Word(side30) + ", 1h " + Word(side60);
   int trend = (side30 == side60) ? side30 : 0;
   g_signText = (trend == 0) ? "" : "Signs with the trend:" + Signs(c, trend);
   int minute = MinuteOfDay(c.ended);
   if(g_rule == 0 && trend == 0)
     {
      g_status[g_rule] = "WAIT: 30m and 1h do not agree";
      return;
     }
   if(minute < 600 || minute > 1140)
     {
      g_status[g_rule] = "WAIT: outside 3 am to 12 pm New York";
      return;
     }
   int signal = (c.away < -InpStretch && c.awayBefore >= -InpStretch) ? 1 : (c.away > InpStretch && c.awayBefore <= InpStretch) ? -1 : 0;
   int side = ((signal == trend) == (g_rule == 0)) ? signal : 0;      // each signal belongs to one rule
   if(side == 0)
     {
      g_status[g_rule] = (g_rule == 1) ? "WAIT for a signal" : (trend > 0) ? "WAIT for a BUY dip" : "WAIT for a SELL jump";
      return;
     }
   if(costly)
     {
      g_status[g_rule] = "Signal skipped. " + g_costText;
      Print(TimeToString(c.ended), " ", g_status[g_rule]);
      return;
     }
   if(now - c.ended > LATE)
     {
      g_status[g_rule] = "Signal is too old, skipped";
      return;
     }
   if(TradesToday(now) >= InpPerDay)
     {
      g_status[g_rule] = StringFormat("%d trades today, done until tomorrow", InpPerDay);
      return;
     }
   if(DayProfitHit())
     {
      g_status[g_rule] = DayDone();
      Notify(g_status[g_rule]);
      return;
     }
   if((InpOneTrade || InpNoHedge) && GoldTradeOpen())
     {
      g_status[g_rule] = StringFormat("%s signal skipped: a gold trade is already open", side > 0 ? "BUY" : "SELL");
      Print(TimeToString(c.ended), " ", g_status[g_rule]);
      return;
     }
   string news = NewsBlocks(now);
   if(news != "")
     {
      g_status[g_rule] = StringFormat("%s signal skipped: ", side > 0 ? "BUY" : "SELL") + news;
      Print(TimeToString(c.ended), " ", g_status[g_rule]);
      return;
     }
   Enter(side, c.risk, now, Signs(c, side));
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
void Enter(const int side, const double risk, const datetime now, const string signs)
  {
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask <= 0 || bid <= 0)
      return;
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   double after = balance * (1.0 - BaseRisk() / 100.0) - OpenRisk();
   if(after < SafetyFloor())
     {
      g_status[g_rule] = "SAFETY STOP: the loss limit is too close, no new trade";
      Notify(g_status[g_rule]);
      return;
     }
   // A buy closes at the bid and a sell at the ask, so the levels are measured from those
   double from = (side > 0) ? bid : ask;
   double stop = RoundPrice(from - side * risk);
   string plan = StringFormat("%s now, stop %s, signs:%s", side > 0 ? "BUY" : "SELL", DoubleToString(stop, _Digits), signs);
   string why = "";
   double lots = Lots(side, side > 0 ? ask : bid, stop, why);
   if(lots <= 0)
     {
      g_status[g_rule] = "No order: " + why;
      Notify(g_status[g_rule]);
      return;
     }
   if(!g_auto)
     {
      g_status[g_rule] = "Signal only: " + plan + StringFormat(", %.2f lots", lots);
      Notify(g_status[g_rule]);
      return;
     }
   if(!WayIsClear())
     {
      g_status[g_rule] = "WAIT: another gold order is in the way";
      g_doneCandle[g_rule] = 0;                        // look at this candle again, until the signal is too old
      return;
     }
   GlobalVariableSet(g_riskName + IntegerToString(g_rule), risk);
   g_closeWhy[g_rule] = "";
   string note = (g_rule == 0 ? "dip:" : "other:") + signs;                       // stays in the account history, so every trade keeps its signs
   GlobalVariableSet(StopName(Magic(g_rule)), stop);
   double first = FirstStop(side, from, stop, BaseRisk());
   bool ok = (side > 0) ? g_trade.Buy(lots, _Symbol, 0, first, 0, note) : g_trade.Sell(lots, _Symbol, 0, first, 0, note);
   if(ok)
      g_status[g_rule] = "AUTO: " + plan + StringFormat(", %.2f lots", lots);
   else
      g_status[g_rule] = "Order refused: " + g_trade.ResultRetcodeDescription();
   Notify(g_status[g_rule]);
  }

// Before a trade opens: take the other bot's waiting order away, so that it cannot fill against this trade. False means not now
bool WayIsClear()
  {
   if(!InpNoHedge)
      return(true);
   if(!TakeTurn())
      return(false);
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong order = OrderGetTicket(i);
      string name = OrderGetString(ORDER_SYMBOL);
      StringToUpper(name);
      if(order == 0 || (StringFind(name, "XAU") < 0 && StringFind(name, "GOLD") < 0))
         continue;
      long magic = OrderGetInteger(ORDER_MAGIC);
      if(!GlobalVariableCheck(StopName(magic)))
         return(false);                                // not an order of these bots
      GlobalVariableSet(AwayName(magic), 1);           // its bot puts it back after this trade
      if(!g_trade.OrderDelete(order))
        {
         GlobalVariableSet(AwayName(magic), 0);
         return(false);                                // it may just have filled
        }
     }
   return(!GoldTradeOpen());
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
   double money = AccountInfoDouble(ACCOUNT_BALANCE) * BaseRisk() / 100.0;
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
//| Trades opened today, read from the account's own history         |
//+------------------------------------------------------------------+
int TradesToday(const datetime now)
  {
   datetime dayStart = now - (datetime)(DayTime(now) % DAY);
   if(!HistorySelect(dayStart, now + 60))
      return(InpPerDay);   // unknown: do not trade
   int count = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong deal = HistoryDealGetTicket(i);
      if(deal != 0 && HistoryDealGetInteger(deal, DEAL_TIME) >= dayStart && HistoryDealGetString(deal, DEAL_SYMBOL) == _Symbol &&
         HistoryDealGetInteger(deal, DEAL_MAGIC) == Magic(g_rule) && HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN)
         count++;
     }
   return(count);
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
      if(ticket != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == Magic(g_rule))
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
//| Why a trade closed, from the account history                     |
//+------------------------------------------------------------------+
string CloseWhy(const ulong deal, const int rule)
  {
   long reason = HistoryDealGetInteger(deal, DEAL_REASON);
   string why = "closed by hand";
   if(reason == DEAL_REASON_SL)
      why = (HistoryDealGetDouble(deal, DEAL_PROFIT) > 0) ? "moved stop hit, costs covered" : "stop loss hit";
   else if(reason == DEAL_REASON_TP)
      why = "daily profit reached";
   else if(reason == DEAL_REASON_EXPERT)
      why = (g_closeWhy[rule] != "" && TimeCurrent() - HistoryDealGetInteger(deal, DEAL_TIME) < 300) ? g_closeWhy[rule] : "closed by the bot, movement weak or end of day";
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
      int rule = -1;           // a trade closed by hand has no magic number, so look at how it was opened
      for(int k = i - 1; k >= 0 && rule < 0; k--)
        {
         ulong start = HistoryDealGetTicket(k);
         if(start != 0 && HistoryDealGetInteger(start, DEAL_POSITION_ID) == id && HistoryDealGetInteger(start, DEAL_ENTRY) == DEAL_ENTRY_IN)
            rule = RuleOf(start);
        }
      if(rule < 0)
         continue;
      found = deal;
      string why = CloseWhy(deal, rule);
      double result = HistoryDealGetDouble(deal, DEAL_PROFIT) + HistoryDealGetDouble(deal, DEAL_SWAP) + HistoryDealGetDouble(deal, DEAL_COMMISSION);
      return(StringFormat("%s rule: last trade closed at %s, %s %.2f. Why: %s", RuleName(rule),
                          DoubleToString(HistoryDealGetDouble(deal, DEAL_PRICE), _Digits), result >= 0 ? "profit" : "loss", MathAbs(result), why));
     }
   return("");
  }

//+------------------------------------------------------------------+
//| Won and closed trades of each rule                               |
//+------------------------------------------------------------------+
string Record()
  {
   int won[2], all[2];
   double sum[2];
   int early = 0;
   for(int i = 0; i < 2; i++)
     {
      won[i] = 0;
      all[i] = 0;
      sum[i] = 0;
     }
   if(!HistorySelect(TimeCurrent() - 365 * 86400, TimeCurrent() + 60))
      return("");
   int total = HistoryDealsTotal();
   for(int i = 0; i < total; i++)
     {
      ulong start = HistoryDealGetTicket(i);
      if(start == 0 || HistoryDealGetInteger(start, DEAL_ENTRY) != DEAL_ENTRY_IN || RuleOf(start) < 0 ||
         HistoryDealGetString(start, DEAL_SYMBOL) != _Symbol)
         continue;
      int kind = RuleOf(start);
      long id = HistoryDealGetInteger(start, DEAL_POSITION_ID);
      for(int k = i + 1; k < total; k++)
        {
         ulong end = HistoryDealGetTicket(k);
         if(end == 0 || HistoryDealGetInteger(end, DEAL_POSITION_ID) != id || HistoryDealGetInteger(end, DEAL_ENTRY) != DEAL_ENTRY_OUT)
            continue;
         double result = HistoryDealGetDouble(end, DEAL_PROFIT) + HistoryDealGetDouble(end, DEAL_SWAP) +
                         HistoryDealGetDouble(end, DEAL_COMMISSION) + HistoryDealGetDouble(start, DEAL_COMMISSION);
         all[kind]++;
         sum[kind] += result;
         if(HistoryDealGetInteger(end, DEAL_TIME) - HistoryDealGetInteger(start, DEAL_TIME) < InpHoldSeconds)
            early++;
         if(result > 0)
            won[kind]++;
         break;
        }
     }
   return(StringFormat("Trend rule: won %d of %d, total %.2f\nOther rule: won %d of %d, total %.2f", won[0], all[0], sum[0], won[1], all[1], sum[1]) +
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
            HistoryDealGetInteger(deal, DEAL_ENTRY) == DEAL_ENTRY_IN && RuleOf(deal) >= 0)
            start = deal;
        }
      if(start == 0)
         continue;
      int file = FileOpen("GoldScalpDipDemo_trades.csv", FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI);
      if(file == INVALID_HANDLE)
         return;                                       // open in another program: try again later
      if(FileSize(file) == 0)
         FileWriteString(file, "Rule,Opened (broker time),Closed (broker time),Side,Lots,Entry,Exit,Result with costs,Note at entry,Why it closed,Seconds held,Closed before the minimum\r\n");
      FileSeek(file, 0, SEEK_END);
      double result = HistoryDealGetDouble(end, DEAL_PROFIT) + HistoryDealGetDouble(end, DEAL_SWAP) +
                      HistoryDealGetDouble(end, DEAL_COMMISSION) + HistoryDealGetDouble(start, DEAL_COMMISSION);
      string note = HistoryDealGetString(start, DEAL_COMMENT), why = CloseWhy(end, RuleOf(start));
      int held = (int)(HistoryDealGetInteger(end, DEAL_TIME) - HistoryDealGetInteger(start, DEAL_TIME));
      StringReplace(note, ",", " ");
      StringReplace(why, ",", " ");
      FileWriteString(file, StringFormat("%s,%s,%s,%s,%.2f,%s,%s,%.2f,%s,%s,%d,%s\r\n", RuleName(RuleOf(start)),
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
   Comment("\n\n\n\nGold scalp, not proven\nTrend: ", g_trendText, "\n", LimitText(), ClockText(), "\n", ConsistencyText(), "\n", NewsText(TimeCurrent()), "\n", g_costText, "\nTrend rule: ", g_status[0], "\nOther rule: ", g_rules == 2 ? g_status[1] : g_status[1] == "" ? "OFF" : "OFF. " + g_status[1], g_signText == "" ? "" : "\n" + g_signText, last == "" ? "" : "\n" + last,
           "\n", g_record,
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
