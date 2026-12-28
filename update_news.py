"""Writes site/news.json from news RSS feeds: headline, date and link only. Runs on GitHub.
With --if-changed it also prints changed=true or changed=false, so a race-day run only publishes when there is something new."""
import html, json, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

# Australian circuit racing only: keep an item from a general feed when one of its categories is in the list
KEEP = {"supercars", "national", "bathurst", "bathurst 12 hour", "bathurst 12-hour", "super2", "carrera cup", "gt world challenge", "gt4 australia",
        "trans am", "ta2", "superutes", "toyota 86/excels", "gr cup", "aussie racing cars", "touring car masters", "formula ford", "state race series"}
DROP = {"speedway", "motogp", "f1", "formula 1", "supercross", "motocross", "rally", "poll", "about aa"}
FEEDS = [("Speedcafe", "https://speedcafe.com/feed/", True),
         ("Auto Action", "https://autoaction.com.au/feed", True),
         ("Motorsport.com", "https://motorsport.com/rss/v8supercars/news/", False)]
EACH, MOST = 8, 16
LIVE = "https://capitamidget.github.io/paddock-pi/news.json"
SYDNEY = ZoneInfo("Australia/Sydney")

def wanted(item):
    names = {(c.text or "").strip().lower() for c in item.iter("category")}
    return bool(names & KEEP) and not names & DROP

def parse(xml, source, choose):
    items = []
    for i in ET.fromstring(xml).iter("item"):
        title = html.unescape(i.findtext("title") or "").strip()
        link = (i.findtext("link") or "").strip()
        if not title or not link.startswith("https://") or choose and not wanted(i):
            continue
        try:
            date = parsedate_to_datetime(i.findtext("pubDate")).astimezone(SYDNEY)
        except (TypeError, ValueError):
            continue
        items.append((date, [date.strftime("%d %b %Y"), title, source, link]))
    return items[:EACH]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PaddockPI/0.1"})
    return urllib.request.urlopen(req, timeout=30).read()

def live_news():
    try:
        return json.loads(get(LIVE))
    except Exception as e:
        print("::warning::Could not read the live headlines:", e, file=sys.stderr)
        return {}

def day(item):
    try:
        return datetime.strptime(item[0], "%d %b %Y").replace(tzinfo=SYDNEY)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)

def build(feeds, live, now):
    """feeds: source name -> items, or None when that feed failed. Returns what to write, and whether the headlines differ from the live ones.
    A failed feed keeps its live headlines, and if every feed failed nothing changes."""
    old = live.get("items", [])
    if not any(feeds.values()):
        return {"updated": live.get("updated", now), "items": old}, False
    found = []
    for source, items in feeds.items():
        found += items or [(day(i), i) for i in old if i[2] == source]
    found.sort(key=lambda x: x[0], reverse=True)
    new = [i for _, i in found][:MOST]
    return {"updated": now, "items": new}, new != old

if __name__ == "__main__":
    feeds = {}
    for source, url, choose in FEEDS:
        try:
            feeds[source] = parse(get(url), source, choose)
        except Exception as e:
            print(f"::warning::{source} news feed failed:", e, file=sys.stderr)
            feeds[source] = None
    news, changed = build(feeds, live_news(), datetime.now(timezone.utc).isoformat())
    with open("site/news.json", "w") as f:
        json.dump(news, f)
    if "--if-changed" in sys.argv:
        print("changed=" + str(changed).lower())
    print(len(news["items"]), "headlines", {s: "failed" if i is None else len(i) for s, i in feeds.items()}, file=sys.stderr)
