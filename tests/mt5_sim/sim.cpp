// Runs an mt5/*.mq5 bot against a small simulated MT5, so its trades can be compared with
// goldbot/trend.py. It checks the logic only; it is not a substitute for compiling in MetaEditor.
// With -DSCALP the bars are 1-minute bars, every timeframe is built from them, and signal_bars.csv is not read.
// Usage: sim bars.csv signal_bars.csv spread demo(0|1) tester(0|1) balance first_trade_time [auto_off]
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
using std::string;
typedef unsigned long ulong;
typedef long datetime;
struct MqlRates { datetime time; double open, high, low, close; };
struct MqlDateTime { int day_of_week, mon, day, hour; };
struct Deal { long time, entry; double price, lots, profit; int side; long id, reason; string note; long magic; double sl = 0; };

std::vector<MqlRates> days;
int today = 0;
long nowT = 0;
double bid = 0, ask = 0, balance = 0;
bool demoAccount = true, testerMode = true;
struct { bool on = false; int side; double level, sl, lots; bool limit = false; string note; long magic = 0; } ord;
struct Position { int side; double entry, sl, tp, lots; long time, id, magic; };
std::vector<Position> positions;
Position position;          // the selected one
long tradeMagic = 0;
std::vector<Deal> deals;
std::map<string, double> globals;
const string _Symbol = "XAUUSD";
const int _Digits = 3;
const double _Point = 0.001;
const double OZ = 100;      // ounces in one lot

enum ENUM_TIMEFRAMES { PERIOD_D1, PERIOD_H4, PERIOD_M5, PERIOD_M15, PERIOD_M30, PERIOD_H1, PERIOD_M1 };
enum { ACCOUNT_COMPANY = 1000, ACCOUNT_SERVER, DEAL_PROFIT, DEAL_SWAP, DEAL_COMMISSION, MQL_TESTER, MQL_TRADE_ALLOWED, TERMINAL_TRADE_ALLOWED, TERMINAL_CONNECTED, ACCOUNT_TRADE_MODE, ACCOUNT_LOGIN,
       ACCOUNT_BALANCE, ACCOUNT_EQUITY, POSITION_TP, POSITION_VOLUME, POSITION_SWAP, ACCOUNT_MARGIN_FREE, SYMBOL_ASK, SYMBOL_BID, SYMBOL_TRADE_STOPS_LEVEL, SYMBOL_VOLUME_STEP,
       SYMBOL_VOLUME_MIN, SYMBOL_VOLUME_MAX, SYMBOL_TRADE_TICK_SIZE, POSITION_TYPE, POSITION_PRICE_OPEN, POSITION_SL,
       POSITION_TIME, POSITION_SYMBOL, POSITION_MAGIC, ORDER_SYMBOL, ORDER_MAGIC, ORDER_TYPE, ORDER_PRICE_OPEN, ORDER_SL, ORDER_VOLUME_CURRENT,
       DEAL_SYMBOL, DEAL_TIME, DEAL_MAGIC, DEAL_ENTRY, OBJ_BUTTON, OBJPROP_XDISTANCE, OBJPROP_YDISTANCE, OBJPROP_XSIZE,
       OBJPROP_YSIZE, OBJPROP_COLOR, OBJPROP_TEXT, OBJPROP_BGCOLOR, OBJPROP_STATE, clrWhite, clrGreen, clrFireBrick,
       CHARTEVENT_OBJECT_CLICK, DEAL_POSITION_ID, DEAL_REASON, DEAL_PRICE, POSITION_IDENTIFIER,
       DEAL_REASON_SL, DEAL_REASON_TP, DEAL_REASON_EXPERT, DEAL_REASON_SO, DEAL_COMMENT, ACCOUNT_MARGIN_MODE, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING, DEAL_TYPE, DEAL_VOLUME };
enum { DEAL_TYPE_BUY = 0, DEAL_TYPE_SELL = 1, DEAL_TYPE_BALANCE = 2, FILE_READ = 1, FILE_WRITE = 2, FILE_TXT = 4, FILE_ANSI = 8, INVALID_HANDLE = -1 };
long positionId = 0;
enum { ACCOUNT_TRADE_MODE_DEMO = 0, POSITION_TYPE_BUY = 0, POSITION_TYPE_SELL = 1, DEAL_ENTRY_IN = 0, DEAL_ENTRY_OUT = 1 };
enum { INIT_SUCCEEDED = 0, INIT_FAILED = 1, INIT_PARAMETERS_INCORRECT = 2, ORDER_TIME_GTC = 0 };
enum ENUM_ORDER_TYPE { ORDER_TYPE_BUY = 0, ORDER_TYPE_SELL = 1, ORDER_TYPE_BUY_LIMIT = 2, ORDER_TYPE_SELL_LIMIT = 3, ORDER_TYPE_BUY_STOP = 4, ORDER_TYPE_SELL_STOP = 5 };
extern long InpMagic;

double MathMax(double a, double b) { return std::max(a, b); }
double MathMin(double a, double b) { return std::min(a, b); }
double MathAbs(double a) { return std::fabs(a); }
double MathFloor(double a) { return std::floor(a); }
double MathRound(double a) { return std::round(a); }
double NormalizeDouble(double v, int d) { double p = std::pow(10, d); return std::round(v * p) / p; }
string DoubleToString(double v, int d) { char b[64]; snprintf(b, 64, "%.*f", d, v); return b; }
string IntegerToString(long v) { return std::to_string(v); }
void StringToUpper(string &s) { for (auto &c : s) c = toupper(c); }
int StringFind(const string &a, const string &b) { auto p = a.find(b); return p == string::npos ? -1 : (int)p; }
const char *raw(const string &s) { return s.c_str(); }
template <class T> T raw(T v) { return v; }
template <class... A> string StringFormat(const char *f, const A &...a) { char b[512]; snprintf(b, 512, f, raw(a)...); return b; }
template <class... A> void Print(const A &...a) { (std::cerr << ... << a) << "\n"; }
template <class... A> void Alert(const A &...a) { std::cerr << "ALERT "; (std::cerr << ... << a) << "\n"; }
template <class... A> void Comment(const A &...a) { if (getenv("SHOW")) { std::cerr << "SHOW "; (std::cerr << ... << a) << "\n"; } }
FILE *record = nullptr;      // the file named in RECORD stands in for MQL5/Files
int FileOpen(const string &, int) { const char *p = getenv("RECORD"); record = p ? fopen(p, "a+") : nullptr; return record ? 1 : INVALID_HANDLE; }
void FileSeek(int, long, int) { fseek(record, 0, SEEK_END); }
long FileSize(int) { fseek(record, 0, SEEK_END); return ftell(record); }
void FileWriteString(int, const string &s) { fputs(s.c_str(), record); }
void FileClose(int) { fclose(record); }
void StringReplace(string &s, const string &a, const string &b) { for (size_t i = 0; (i = s.find(a, i)) != string::npos; i += b.size()) s.replace(i, a.size(), b); }
string TimeToString(datetime t) { char b[32]; time_t x = t; strftime(b, 32, "%Y.%m.%d %H:%M", gmtime(&x)); return b; }
void SendNotification(const string &) {}
void EventSetTimer(int) {}
void EventKillTimer() {}
void ChartRedraw() {}
void ObjectDelete(long, const string &) {}
int ObjectFind(long, const string &) { return -1; }
void ObjectCreate(long, const string &, int, int, int, int) {}
void ObjectSetInteger(long, const string &, int, long) {}
void ObjectSetString(long, const string &, int, const string &) {}
bool GlobalVariableCheck(const string &n) { return globals.count(n); }
void GlobalVariableSet(const string &n, double v) { globals[n] = v; }
double GlobalVariableGet(const string &n) { return globals[n]; }
bool GlobalVariableSetOnCondition(const string &n, double v, double was) { if (globals[n] != was) return false; globals[n] = v; return true; }
long MQLInfoInteger(int p) { return p == MQL_TESTER ? testerMode : 1; }
long TerminalInfoInteger(int) { return 1; }
long AccountInfoInteger(int p) { return p == ACCOUNT_MARGIN_MODE ? (getenv("NETTING") ? 0 : ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) : p == ACCOUNT_TRADE_MODE ? (demoAccount ? 0 : 2) : 1; }
double AccountInfoDouble(int p) {
    double v = balance;
    if (p == ACCOUNT_EQUITY) for (auto &q : positions) v += ((q.side > 0 ? bid : ask) - q.entry) * q.side * q.lots * OZ;
    return v;
}
datetime TimeCurrent() { return nowT; }
void TimeToStruct(datetime t, MqlDateTime &m) { m.day_of_week = (t / 86400 + 4) % 7; time_t x = t; tm g = *gmtime(&x); m.mon = g.tm_mon + 1; m.day = g.tm_mday; m.hour = g.tm_hour; }
datetime iTime(const string &, int period, int i) {
    if (period == PERIOD_D1 && i == 0) return nowT / 86400 * 86400;
    return today - i >= 0 ? days[today - i].time : 0;
}
double iClose(const string &, int, int i) { return today - i >= 0 ? days[today - i].close : 0; }
int iBarShift(const string &, int, datetime t) { int i = today; while (i > 0 && days[i].time > t) i--; return today - i; }
#ifdef SCALP
ENUM_TIMEFRAMES _Period = PERIOD_M5;
string company = "Test";
string AccountInfoString(int) { return company; }
int PeriodSeconds(ENUM_TIMEFRAMES p) { return p == PERIOD_D1 ? 86400 : p == PERIOD_H4 ? 14400 : p == PERIOD_H1 ? 3600 : p == PERIOD_M30 ? 1800 : p == PERIOD_M15 ? 900 : p == PERIOD_M1 ? 60 : 300; }
std::map<int, std::vector<MqlRates>> built;
void grow(const MqlRates &b) {
    for (auto p : {PERIOD_D1, PERIOD_H1, PERIOD_M30, PERIOD_M15, PERIOD_M5, PERIOD_M1}) {
        auto &v = built[p]; long t = b.time / PeriodSeconds(p) * PeriodSeconds(p);
        if (v.empty() || v.back().time != t) v.push_back({t, b.open, b.open, b.open, b.open});
        auto &x = v.back(); x.high = std::max(x.high, b.high); x.low = std::min(x.low, b.low); x.close = b.close;
    }
}
int CopyRates(const string &, ENUM_TIMEFRAMES p, int, int count, std::vector<MqlRates> &out) {   // oldest first, as in MT5
    auto &v = built[p]; int n = std::min<int>(count, v.size());
    out.assign(v.end() - n, v.end()); return n;
}
#endif
void ArraySetAsSeries(std::vector<MqlRates> &, bool) {}
int CopyRates(const string &, int, int from, int count, std::vector<MqlRates> &out) {
    out.clear();
    for (int i = from; i < from + count && today - i >= 0; i++) out.push_back(days[today - i]);
    return out.size();
}
double SymbolInfoDouble(const string &, int p) {
    switch (p) { case SYMBOL_ASK: return ask; case SYMBOL_BID: return bid; case SYMBOL_VOLUME_MAX: return 1000;
                 case SYMBOL_TRADE_TICK_SIZE: return 0.001; default: return 0.01; }
}
long SymbolInfoInteger(const string &, int) { return 0; }
bool OrderCalcProfit(ENUM_ORDER_TYPE t, const string &, double lots, double a, double b, double &out) {
    out = (b - a) * (t == ORDER_TYPE_BUY ? 1 : -1) * lots * OZ; return true;
}
bool OrderCalcMargin(ENUM_ORDER_TYPE, const string &, double lots, double p, double &out) { out = lots * OZ * p / 100; return true; }
int PositionsTotal() { return positions.size(); }
ulong PositionGetTicket(int i) { position = positions[i]; return position.id; }
bool PositionSelectByTicket(ulong t) { for (auto &q : positions) if (q.id == (long)t) { position = q; return true; } return false; }
string PositionGetString(int) { return _Symbol; }
long PositionGetInteger(int p) { return p == POSITION_TYPE ? (position.side > 0 ? 0 : 1) : p == POSITION_TIME ? position.time : p == POSITION_IDENTIFIER ? position.id : position.magic; }
double PositionGetDouble(int p) {
    return p == POSITION_SL ? position.sl : p == POSITION_TP ? position.tp : p == POSITION_VOLUME ? position.lots : p == POSITION_SWAP ? 0 : position.entry;
}
int OrdersTotal() { return ord.on; }
ulong OrderGetTicket(int) { return 9; }
bool OrderSelect(ulong) { return ord.on; }
string OrderGetString(int) { return _Symbol; }
long OrderGetInteger(int p) { return p == ORDER_TYPE && ord.limit ? (ord.side > 0 ? ORDER_TYPE_BUY_LIMIT : ORDER_TYPE_SELL_LIMIT) : p == ORDER_TYPE ? (ord.side > 0 ? ORDER_TYPE_BUY_STOP : ORDER_TYPE_SELL_STOP) : ord.magic; }
double OrderGetDouble(int p) { return p == ORDER_VOLUME_CURRENT ? ord.lots : p == ORDER_SL ? ord.sl : ord.level; }
bool HistorySelect(datetime, datetime) { return true; }
int HistoryDealsTotal() { return deals.size(); }
ulong HistoryDealGetTicket(int i) { return i + 1; }
string HistoryDealGetString(ulong t, int p) { return p == DEAL_COMMENT ? deals[t - 1].note : _Symbol; }
long HistoryDealGetInteger(ulong t, int p) { return p == DEAL_TIME ? deals[t - 1].time : p == DEAL_ENTRY ? deals[t - 1].entry : p == DEAL_POSITION_ID ? deals[t - 1].id : p == DEAL_REASON ? deals[t - 1].reason : p == DEAL_TYPE && !deals[t - 1].side ? DEAL_TYPE_BALANCE : p == DEAL_TYPE ? (deals[t - 1].side * (deals[t - 1].entry ? -1 : 1) > 0 ? DEAL_TYPE_BUY : DEAL_TYPE_SELL) : deals[t - 1].magic; }

double HistoryDealGetDouble(ulong t, int p) { return p == DEAL_PROFIT ? deals[t - 1].profit : p == DEAL_PRICE ? deals[t - 1].price : p == DEAL_VOLUME ? deals[t - 1].lots : 0; }

void openAt(int side, double price, double sl, double lots, const string &note, long magic) {
    positions.push_back({side, price, sl, 0, lots, nowT, ++positionId, magic});
    deals.push_back({nowT, DEAL_ENTRY_IN, price, lots, 0, side, positionId, 0, note, magic, sl});
}
void closeAt(size_t i, double price, long reason) {
    Position q = positions[i];
    double profit = (price - q.entry) * q.side * q.lots * OZ;
    balance += profit; positions.erase(positions.begin() + i);
    deals.push_back({nowT, DEAL_ENTRY_OUT, price, q.lots, profit, q.side, q.id, reason, "", q.magic});
}
void sent() { if (getenv("LOG")) std::cerr << "SENT " << nowT << "\n"; }     // each thing the bot asks of the broker
struct CTrade {
    void SetExpertMagicNumber(ulong m) { tradeMagic = m; }
    void SetTypeFillingBySymbol(const string &) {}
    string ResultRetcodeDescription() { return "simulated refusal"; }
    bool put(int s, double lots, double level, double sl) { sent(); ord.on = true; ord.side = s; ord.level = level; ord.sl = sl; ord.lots = lots; ord.limit = false; ord.note = ""; ord.magic = tradeMagic; return true; }
    bool rest(int s, double lots, double level, double sl, const string &note) { put(s, lots, level, sl); ord.limit = true; ord.note = note; return true; }
    bool BuyLimit(double l, double p, const string &, double sl, double, int, int, const string &note) { return p < ask && rest(1, l, p, sl, note); }
    bool SellLimit(double l, double p, const string &, double sl, double, int, int, const string &note) { return p > bid && rest(-1, l, p, sl, note); }
    bool BuyStop(double l, double p, const string &, double sl, double, int, int, const char *) { return p > ask && put(1, l, p, sl); }
    bool SellStop(double l, double p, const string &, double sl, double, int, int, const char *) { return p < bid && put(-1, l, p, sl); }
    bool Buy(double l, const string &, double, double sl, double, const string &note) { sent(); openAt(1, ask, sl, l, note, tradeMagic); return true; }
    bool Sell(double l, const string &, double, double sl, double, const string &note) { sent(); openAt(-1, bid, sl, l, note, tradeMagic); return true; }
    bool OrderDelete(ulong) { sent(); ord.on = false; return true; }
    int find(ulong t) { for (size_t i = 0; i < positions.size(); i++) if (positions[i].id == (long)t) return i; std::cerr << "no such position\n"; exit(3); }
    bool PositionClose(ulong t) { sent(); int i = find(t); closeAt(i, positions[i].side > 0 ? bid : ask, DEAL_REASON_EXPERT); return true; }
    bool PositionModify(ulong t, double sl, double tp) {sent(); 
        auto &q = positions[find(t)];
        if (q.sl > 0 && (sl - q.sl) * q.side < 0) { std::cerr << "stop moved backwards\n"; exit(3); }
        q.sl = sl; q.tp = tp; return true;
    }
};

// The economic calendar: NEWS names a file with lines "time,importance,code" or "time,importance,code,currency". NEWS=none is a calendar that cannot be read
enum { CALENDAR_TIMEMODE_DATETIME, CALENDAR_TIMEMODE_DATE, CALENDAR_TIMEMODE_NOTIME, CALENDAR_TYPE_EVENT, CALENDAR_TYPE_HOLIDAY,
       CALENDAR_IMPORTANCE_NONE = 0, CALENDAR_IMPORTANCE_LOW, CALENDAR_IMPORTANCE_MODERATE, CALENDAR_IMPORTANCE_HIGH };
struct MqlCalendarValue { ulong event_id; datetime time; };
struct MqlCalendarEvent { int type = CALENDAR_TYPE_EVENT, time_mode = CALENDAR_TIMEMODE_DATETIME, importance; string event_code, name; };
struct Release { long time; int importance; string code, currency = "USD"; };
std::vector<Release> releases;
int lastError = 0;
ulong GetTickCount64() { return nowT * 1000; }
datetime TimeTradeServer() { return nowT; }
datetime TimeGMT() { return nowT - (getenv("AHEAD") ? atol(getenv("AHEAD")) * 3600 : 0); }      // the bars are AHEAD hours ahead of UTC
void ResetLastError() { lastError = 0; }
int GetLastError() { return lastError; }
void StringToLower(string &s) { for (auto &c : s) c = tolower(c); }
int StringSplit(const string &s, char by, std::vector<string> &out) { out.clear(); std::stringstream in(s); string part; while (getline(in, part, by)) out.push_back(part); return out.size(); }
void StringTrimLeft(string &s) { s.erase(0, s.find_first_not_of(" ")); }
void StringTrimRight(string &s) { s.erase(s.find_last_not_of(" ") + 1); }
template <class T> int ArraySize(const std::vector<T> &v) { return v.size(); }
template <class T> int ArrayResize(std::vector<T> &v, int n) { v.resize(n); return n; }
int CalendarValueHistory(std::vector<MqlCalendarValue> &out, datetime from, datetime to, const char *, const string &money) {
    if (releases.empty()) { lastError = 5401; return -1; }
    for (size_t i = 0; i < releases.size(); i++) if (releases[i].time >= from && releases[i].time <= to && (money == "" || money == releases[i].currency)) out.push_back({i, releases[i].time});
    return out.size();
}
bool CalendarEventById(ulong id, MqlCalendarEvent &e) { e.importance = releases[id].importance; e.event_code = e.name = releases[id].code; return true; }

#include "bot.inc"

bool explain = getenv("WHY");
void tick(double price, double spread, bool gap) {
    bid = price; ask = price + spread;
    if (ord.on) {
        double p = ord.side > 0 ? ask : bid;
        if ((p - ord.level) * ord.side * (ord.limit ? -1 : 1) >= 0) { ord.on = false; openAt(ord.side, gap ? p : ord.level, ord.sl, ord.lots, ord.note, ord.magic); }
    }
    for (size_t i = positions.size(); i-- > 0;) {
        Position q = positions[i];
        double p = q.side > 0 ? bid : ask;
        if (q.sl > 0 && (p - q.sl) * q.side <= 0) closeAt(i, gap ? p : q.sl, DEAL_REASON_SL);
        else if (q.tp > 0 && (p - q.tp) * q.side >= 0) closeAt(i, gap ? p : q.tp, DEAL_REASON_TP);
    }
}

void why(size_t &seen) {      // the close reason the bot would show, one line per closed trade
    if (explain && deals.size() > seen && deals.back().entry == DEAL_ENTRY_OUT) { ulong deal; std::cerr << "WHY " << LastExit(deal) << "\n"; }
    seen = deals.size();
}

int main(int c, char **v) {
    std::ifstream fb(v[1]), fd(v[2]);
    double spread = atof(v[3]); demoAccount = atoi(v[4]); testerMode = atoi(v[5]); balance = atof(v[6]); long first = atol(v[7]);
    string line; char x;
    while (getline(fd, line)) { MqlRates r; std::stringstream(line) >> r.time >> x >> r.open >> x >> r.high >> x >> r.low >> x >> r.close; days.push_back(r); }
#ifdef SCALP
    if (getenv("M15")) _Period = PERIOD_M15;
    if (getenv("COMPANY")) company = getenv("COMPANY");
#endif
    if (getenv("NEWS")) { std::ifstream f(getenv("NEWS")); while (getline(f, line)) { Release r; std::stringstream(line) >> r.time >> x >> r.importance >> x >> r.code; if (size_t cut = r.code.find(","); cut != string::npos) { r.currency = r.code.substr(cut + 1); r.code.resize(cut); } releases.push_back(r); } }
    int code = OnInit();
    if (code) return code;
    if (c > 8 && g_auto) return 4;       // outside the tester, auto must start OFF
    std::map<long, int> other;           // OTHER: lines "minute,1" and "minute,-1" when another bot's trade opens and has closed. 2: it first takes the waiting order away. 3 and 4: the other bot, or a stranger, has a far order waiting
    if (getenv("OTHER")) { std::ifstream f(getenv("OTHER")); while (getline(f, line)) { long at; int what; std::stringstream(line) >> at >> x >> what; other[at] = what; } }
    size_t seen = 0;
    while (getline(fb, line)) {
        MqlRates b; std::stringstream(line) >> b.time >> x >> b.open >> x >> b.high >> x >> b.low >> x >> b.close;
        while (today + 1 < (int)days.size() && days[today + 1].time <= b.time) today++;
        nowT = b.time;
#ifdef SCALP
        grow({b.time, b.open, b.open, b.open, b.open});
#endif
#ifdef SCALP
        if (b.time < first) { grow(b); continue; }
#endif
        if (b.time < first) continue;
        // A new day: the broker processes the opening price before the bot can react.
        if (other.count(nowT) && other[nowT] == 2 && ord.on) { globals["GOLDAWAY_1_" + std::to_string(ord.magic)] = 1; ord.on = false; }
        if (other.count(nowT) && other[nowT] >= 3) { ord.on = ord.limit = true; ord.side = 1; ord.level = 1; ord.lots = 0.01; ord.magic = 888; if (other[nowT] == 3) globals["GOLDSTOP_1_888"] = 0.5; }
        else if (other.count(nowT) && other[nowT] > 0) openAt(1, b.open + spread, 0, 0.01, "another bot", 777);
        if (other.count(nowT) && other[nowT] < 0) for (size_t i = positions.size(); i-- > 0;) if (positions[i].magic == 777) closeAt(i, b.open, DEAL_REASON_EXPERT);
        tick(b.open, spread, true); why(seen); OnTick(); why(seen);
        if (getenv("PAYOUT") && positions.empty() && !deals.empty() && nowT - deals.back().time > 7 * 86400 && balance > 1e7) { deals.push_back({nowT, DEAL_ENTRY_IN, 0, 0, 1e7 - balance, 0, 0, 0, "", 0}); balance = 1e7; }
#ifdef SCALP
        if (getenv("RESTART") && nowT % 86400 % 25200 == 0) { OnDeinit(0); if (OnInit()) return 5; }
#endif
        double balance0 = balance, equity0 = AccountInfoDouble(ACCOUNT_EQUITY); size_t open0 = positions.size();     // what the bot saw at this price
        (void)balance0; (void)equity0; (void)open0;
        bool up = b.high - b.open < b.open - b.low;
        double path[3] = {up ? b.high : b.low, up ? b.low : b.high, b.close};
        for (double p : path) { tick(p, spread, false); why(seen); }
#ifdef LIMITS
        if (getenv("LIMITS")) printf("L,%ld,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%zu\n", nowT, balance0, equity0, DailyFloor(false), DailyFloor(true), TotalFloor(false), TotalFloor(true), open0);
#endif
#ifdef SCALP
        grow(b);
#else
        OnTick();
#endif
        why(seen);
    }
    for (auto &d : deals) printf("%ld,%ld,%d,%.4f,%.2f,%.4f%s%s\n", d.time, d.entry, d.side, d.price, d.lots, d.profit, getenv("NOTES") ? "," : "", getenv("NOTES") ? (d.note + (getenv("STOPS") ? "," + std::to_string(d.sl) : "")).c_str() : "");
    return 0;
}
