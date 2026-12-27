"""Prints race=true when a national race weekend is on, using the 2027 dates in index.html. Runs on GitHub."""
import json, re
from datetime import datetime
from zoneinfo import ZoneInfo

def is_race_day(day, rounds):
    """rounds: [first day, day after the last, venue, series]; days are YYYYMMDD."""
    return any(first <= day < end and set(series) != {"State Racing"} for first, end, _, series in rounds)

def load(path="index.html", pattern=r"^const ROUNDS=(\[.*\]);$"):
    with open(path, encoding="utf-8") as f:
        return json.loads(re.search(pattern, f.read(), re.M)[1])

if __name__ == "__main__":
    today = datetime.now(ZoneInfo("Australia/Sydney")).strftime("%Y%m%d")
    print("race=" + str(is_race_day(today, load())).lower())
