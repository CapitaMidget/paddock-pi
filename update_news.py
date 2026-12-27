"""Writes site/news.json from a news RSS feed. Runs on GitHub.
With --if-changed it also prints changed=true or changed=false, so a race-day run only publishes when there is something new."""
import json, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEED = "https://motorsport.com/rss/v8supercars/news/"
SOURCE = "Motorsport.com"
LIVE = "https://capitamidget.github.io/paddock-pi/news.json"

def parse(xml):
    items = []
    for i in ET.fromstring(xml).iter("item"):
        title = (i.findtext("title") or "").strip()
        link = (i.findtext("link") or "").strip()
        if not title or not link.startswith("https://"):
            continue
        try:
            date = parsedate_to_datetime(i.findtext("pubDate")).strftime("%d %b %Y")
        except (TypeError, ValueError):
            date = ""
        items.append([date, title, SOURCE, link])
    return items[:10]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PaddockPI/0.1"})
    return urllib.request.urlopen(req, timeout=30).read()

def live_news():
    try:
        return json.loads(get(LIVE))
    except Exception as e:
        print("::warning::Could not read the live headlines:", e, file=sys.stderr)
        return {}

def build(new, live, now):
    """Returns what to write, and whether the headlines differ from the live ones. A failed feed keeps the live headlines."""
    if not new:
        return {"updated": live.get("updated", now), "items": live.get("items", [])}, False
    return {"updated": now, "items": new}, new != live.get("items")

if __name__ == "__main__":
    try:
        items = parse(get(FEED))
    except Exception as e:
        print("::warning::News feed failed:", e, file=sys.stderr)
        items = []
    news, changed = build(items, live_news(), datetime.now(timezone.utc).isoformat())
    with open("site/news.json", "w") as f:
        json.dump(news, f)
    if "--if-changed" in sys.argv:
        print("changed=" + str(changed).lower())
    print(len(news["items"]), "headlines", file=sys.stderr)
