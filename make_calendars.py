"""Writes one calendar file per 2027 race weekend, for iPhones and iPads, from the dates in index.html. Runs on GitHub.
Usage: python3 make_calendars.py <output folder>"""
import pathlib, re, sys, unicodedata
from datetime import datetime, timedelta
from race_day import load

def slug(text):
    """Same rule as slug() in index.html, which builds the links to these files."""
    plain = "".join(c for c in unicodedata.normalize("NFD", text) if not "\u0300" <= c <= "\u036f")
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")

def escape(text):
    return re.sub(r"([\\;,])", r"\\\1", text)

def fold(line):
    """Calendar lines may be 75 bytes at most; longer ones carry on after a space."""
    out, size = "", 0
    for char in line:
        n = len(char.encode())
        if size + n > 74:
            out, size = out + "\r\n ", 1
        out, size = out + char, size + n
    return out

def calendar(first, end, venue, series, names):
    name = f"{first}-{slug(venue)}"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Paddock PI//Race weekends//EN", "BEGIN:VEVENT",
             f"UID:{name}@paddock-pass", "DTSTAMP:20270101T000000Z", f"DTSTART;VALUE=DATE:{first}", f"DTEND;VALUE=DATE:{end}",
             f"SUMMARY:{escape('Race weekend: ' + names.get(first + '|' + venue, venue))}", f"LOCATION:{escape(venue)}", f"DESCRIPTION:{escape(', '.join(series))}",
             "TRANSP:TRANSPARENT", "END:VEVENT", "END:VCALENDAR"]
    return name + ".ics", "\r\n".join(map(fold, lines)) + "\r\n"

if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    names = load(pattern=r"^const NAMED=(\{.*\});$")
    for weekend in load():
        name, text = calendar(*weekend, names)
        (folder / name).write_bytes(text.encode())
    # Overseas races: one file with the days at the circuit, and an -au one a day later for races that land the next morning in Australia
    later = lambda day: (datetime.strptime(day, "%Y%m%d") + timedelta(1)).strftime("%Y%m%d")
    for first, end, venue, series, title, kind, *_ in load(pattern=r"^const ABROAD=(\[.*\]);$"):
        name, text = calendar(first, end, venue, series, {first + "|" + venue: title})
        (folder / name).write_bytes(text.encode())
        if kind == "next":
            _, text = calendar(later(first), later(end), venue, series, {later(first) + "|" + venue: title})
            (folder / name.replace(".ics", "-au.ics")).write_bytes(text.encode())
