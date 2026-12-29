#!/usr/bin/env python3
"""LARP Detector: log Steam playtime for a chosen list of games. Python 3.8+, no extra packages.

Needs a Steam Web API key (https://steamcommunity.com/dev/apikey) in the
STEAM_API_KEY environment variable. The profile's "Game details" must be public.
"""
import csv
import html
import json
import os
import sys
import unicodedata
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path

VANITY_NAME = "Wheatly099"
LOG_FILE = Path(__file__).with_name("playtime_log.csv")
REPORT_FILE = Path(__file__).with_name("larp_report.html")
FIELDS = ["timestamp", "game", "appid", "minutes"]

# The Death end re;Quest Deluxe Pack is left out: playtime is recorded on the base game.
GAMES = [
    "Demon Tides",
    "Monster Hunter Stories 3: Twisted Reflection",
    "The Talos Principle: Reawakened",
    "Touhou Koumakyou: Classic - the Embodiment of Scarlet Devil",
    "Touhou Koumakyou: New Classic - the Embodiment of Scarlet Devil",
    "ROMEO IS A DEAD MAN",
    "Duskfade",
    "Denshattack!",
    "BAIONLENJA",
    "Legacy of Kain: Defiance Remastered",
    "Mega Man Star Force Legacy Collection",
    "Capcom Fighting Collection 2",
    "Blue Prince",
    "Demon Turf: Queens Edition",
    "Queen's Domain",
    "Mina the Hollower",
    "Nine Sols",
    "Lumines Arise",
    "RAIDOU Remastered: The Mystery of the Soulless Army",
    "Marvel's Midnight Suns Legendary Edition",
    "Death end re;Quest",
    "The Talos Principle 2",
    "Outcast - Second Contact",
    "Danganronpa Another Episode: Ultra Despair Girls",
    "The House in Fata Morgana",
]

# The library may list a game under a different name from the store.
ALIASES = {
    "Marvel's Midnight Suns Legendary Edition": ["Marvel's Midnight Suns"],
    "Demon Turf: Queens Edition": ["Demon Turf"],
}


def normalise(name):
    """Ignore case, punctuation and trademark symbols when comparing names."""
    name = name.replace("™", "").replace("®", "").replace("©", "")
    name = unicodedata.normalize("NFKC", name).casefold()
    return "".join(c for c in name if c.isalnum())


def api(path, **params):
    url = f"https://api.steampowered.com/{path}/?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.load(response)["response"]
    except (OSError, ValueError, KeyError) as error:
        # The URL holds the API key, so it is deliberately not printed.
        sys.exit(f"Steam request failed: {error}")


def fetch_library(key):
    user = api("ISteamUser/ResolveVanityURL/v1", key=key, vanityurl=VANITY_NAME)
    if user.get("success") != 1:
        sys.exit(f"Could not find the profile '{VANITY_NAME}'.")
    owned = api("IPlayerService/GetOwnedGames/v1", key=key,
                steamid=user["steamid"], include_appinfo=1,
                include_played_free_games=1)
    if not owned.get("games"):
        sys.exit("No games returned. Set 'Game details' to Public in the "
                 "profile's privacy settings.")
    return owned["games"]


def previous_minutes():
    """Latest logged minutes for each appid."""
    if not LOG_FILE.exists():
        return {}
    with LOG_FILE.open(newline="", encoding="utf-8") as f:
        return {int(r["appid"]): int(r["minutes"]) for r in csv.DictReader(f)}


def write_report(results, missing, total, when):
    """Save an HTML page of the results, most played first."""
    top = max((r[1] for r in results), default=0) or 1
    body = "".join(
        f"<tr><td>{html.escape(title)}<div class='bar' style='width:{m / top:.0%}'></div></td>"
        f"<td>{m / 60:.1f}</td><td>{change}</td></tr>"
        for title, m, change in sorted(results, key=lambda r: -r[1]))
    gone = "".join(f"<li>{html.escape(t)}</li>" for t in missing)
    REPORT_FILE.write_text(f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LARP Detector</title>
<style>
:root {{ color-scheme: light dark; }}
body {{ font-family: system-ui, sans-serif; max-width: 46rem; margin: auto; padding: 1rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: .4rem; text-align: right; border-bottom: 1px solid #8884; }}
th:first-child, td:first-child {{ text-align: left; }}
.bar {{ height: 4px; background: #3b9ae1; }}
</style>
<h1>LARP Detector</h1>
<p>{html.escape(VANITY_NAME)} · {when.replace("T", " ")} · {total / 60:.1f} hours across {len(results)} games</p>
<table><tr><th>Game</th><th>Hours</th><th>Since last</th></tr>{body}</table>
<h2>Not found in library</h2>
<ul>{gone or "<li>None</li>"}</ul>
""", encoding="utf-8")


def main():
    key = os.environ.get("STEAM_API_KEY")
    if not key:
        sys.exit("Set the STEAM_API_KEY environment variable first.")

    print("=== LARP DETECTOR ===\n")
    library = {normalise(g.get("name", "")): g for g in fetch_library(key)}
    previous = previous_minutes()
    now = datetime.now().isoformat(timespec="seconds")
    rows, missing, total = [], [], 0
    results = []

    print(f"{'Game':<64}{'Hours':>8}{'Since last':>12}")
    for title in GAMES:
        names = [title] + ALIASES.get(title, [])
        game = next((library[normalise(n)] for n in names
                     if normalise(n) in library), None)
        if game is None:
            missing.append(title)
            continue
        appid = game["appid"]
        minutes = game.get("playtime_forever", 0)
        change = f"+{(minutes - previous[appid]) / 60:.1f}" if appid in previous else "new"
        print(f"{title:<64}{minutes / 60:>8.1f}{change:>12}")
        rows.append({"timestamp": now, "game": title, "appid": appid, "minutes": minutes})
        total += minutes
        results.append((title, minutes, change))

    print(f"\nTotal: {total / 60:.1f} hours across {len(rows)} games")
    if missing:
        print("\nNot found in the library (not owned, or named differently):")
        for title in missing:
            print(f"  - {title}")

    if rows:
        is_new = not LOG_FILE.exists()
        with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerows(rows)


    write_report(results, missing, total, now)
    webbrowser.open(REPORT_FILE.resolve().as_uri())


if __name__ == "__main__":
    main()
