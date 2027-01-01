"""Settings files for a FundYourFX Instant Classic account: python mt5/make_set.py <folder>. Every input is written, from the defaults in the bot's own source.
InpAccount stays 0: the user types the account number in MT5. Without it the bots only show signals on that firm's server."""
import re
import sys
from pathlib import Path

FIRM = {"InpStartBalance": "50000", "InpDailyLimit": "4.0", "InpDailyFrom": "DAY_BALANCE", "InpDailyOf": "SIZE_DAY", "InpClock": "CLOCK_UTC", "InpResetHour": "22", "InpResetMinute": "0",
        "InpTotalLimit": "6.0", "InpTotalType": "TOTAL_FIXED", "InpSafety": "10.0", "InpConsistency": "25", "InpConsistencyWay": "CONSISTENCY_BEST_DAY", "InpCapBelow": "1000", "InpPayoutLeast": "150", "InpPayoutDays": "6", "InpRiskPercent": "0.35", "InpRiskAbove": "0.5", "InpWideMost": "0.9", "InpHoldSeconds": "65", "InpFirstStop": "STOP_WIDE", "InpWideStop": "2.5",
        "InpNoHedge": "true", "InpReopenSeconds": "20", "InpNewsBefore": "7", "InpNewsAfter": "6", "InpNewsOpen": "OPEN_CLOSE", "InpNewsOrder": "ORDER_REMOVE", "InpNewsUnknown": "UNKNOWN_BLOCK"}
ONLY = {"GoldScalpSl1Demo": {"InpSameDay": "true"}}                          # the 5m bot always closes at 16:30 New York time


def settings(source: str, change: dict) -> dict:
    names = {}
    for body in re.findall(r"^enum \w+\s*\{(.*?)\};", source, flags=re.M | re.S):
        names.update({name: str(k) for k, name in enumerate(re.findall(r"^\s*([A-Z_]+)\s*,?\s*(?://.*)?$", body, flags=re.M))})
    found = {name: value.strip().strip('"') for name, value in re.findall(r"^input (?!group)\w+\s+(\w+)\s*=\s*([^;]+);", source, flags=re.M)}
    assert set(change) <= set(found), set(change) - set(found)
    return {name: names.get(value, value) for name, value in {**found, **change}.items()}


if __name__ == "__main__":
    for bot, chart in (("GoldScalpDipDemo", "5m"), ("GoldScalpSl1Demo", "15m")):
        x = settings((Path(__file__).parent / f"{bot}.mq5").read_text(), {**FIRM, **ONLY.get(bot, {})})
        text = f"; {bot}, {chart} gold chart, FundYourFX Instant Classic $50,000\r\n" + "".join(f"{k}={v}\r\n" for k, v in x.items())
        (Path(sys.argv[1]) / f"FundYourFX_{chart}_{bot}.set").write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))      # as MT5 saves them
