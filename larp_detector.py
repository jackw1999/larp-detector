#!/usr/bin/env python3
"""LARP Detector: log Steam playtime for a chosen list of games. Python 3.8+, no extra packages.

Needs a Steam Web API key (https://steamcommunity.com/dev/apikey) in the
STEAM_API_KEY environment variable. The profile's "Game details" must be public.
"""
import base64
import csv
import functools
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
LOGO_FILE = Path(__file__).with_name("larp_logo.png")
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

# Added to the library on 6 July 2026, demos left out.
SUMMER = [
    "Phantom Brave PC", "Voidbreaker", "Stellaris", "X4: Foundations",
    "The 25th Ward: The Silver Case", "Barony",
    "BRAVELY DEFAULT FLYING FAIRY HD Remaster", "Bubsy 4D",
    "FATAL FRAME II: Crimson Butterfly REMAKE", "Fields of Mistria",
    "FINAL FANTASY TACTICS - The Ivalice Chronicles", "Genokids",
    "Myst", "Myst III: Exile", "Myst IV: Revelation", "Myst: Masterpiece Edition",
    "Myst V: End of Ages", "NINJA GAIDEN 4",
    "PARANORMASIGHT: The Seven Mysteries of Honjo", "realMyst: Masterpiece Edition",
    "Riven", "Riven: The Sequel to MYST", "Romancing SaGa 2: Revenge of the Seven",
    "Super Meat Boy Forever", "TOUHOU SKY ARENA MATSURI CLIMAX",
    "URU: Complete Chronicles", "Wonderful Everyday Down the Rabbit-Hole",
    "Yooka-Replaylee", "Ys IX: Monstrum Nox",
]

MERCHANTS = ["Indiana Jones and the Great Circle", "STAR WARS: Galactic Racer",
             "Attack on Titan 3 / A.O.T. 3"]
OOT = ["SILENT HILL: Townfall", "CONTROL Resonant", "Rayman Legends Retold",
       "STAR WARS: Galactic Racer", "FINAL FANTASY RESONANCE"]
GOLD_TAB = "Biggest Larp Merchants"

TABS = {"Winter Sale 2026": GAMES, "Summer Sale 2026": SUMMER, GOLD_TAB: MERCHANTS,
        "OOT is not the priority": OOT, "Pragmata": ["PRAGMATA"],
        "Friendslop": ["Big Walk"]}

# Minutes each game needs to count as played. Other tabs need 6 (0.1 hours).
# Friendslop has no target, so its quote always shows.
MIN_MINUTES = {"Pragmata": 300, "Friendslop": float("inf")}

# While larping, one of these replaces the word LARPING, picked on each page load.
QUOTES = {"Friendslop": [
    "Nope Nope nope nope",
    "Friendslop, instantly writing it off",
    "New Fad has dropped",
    "People won\u2019t shut up about it and it will be dropped in a month",
    "Not for me",
    "Who knows maybe I will change my mind",
    "They need to fix the audio at least first",
], "Pragmata": [
    "This is my next Mirror’s Edge/Portal",
    "It’s doing everything I want",
    "I fell in love with Pragmata all over again",
    "Easily my most anticipated game",
]}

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
    return owned["games"], fetch_profile(key, user["steamid"])


def fetch_profile(key, steamid):
    """Name, avatar and link for the top bar, or {} if Steam won't give them."""
    url = ("https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/?"
           + urllib.parse.urlencode({"key": key, "steamids": steamid}))
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.load(response)["response"]["players"][0]
    except (OSError, ValueError, KeyError, IndexError):
        return {}


def previous_minutes():
    """Latest logged minutes for each appid."""
    if not LOG_FILE.exists():
        return {}
    with LOG_FILE.open(newline="", encoding="utf-8") as f:
        return {int(r["appid"]): int(r["minutes"]) for r in csv.DictReader(f)}


PRICE_TAB = "Winter Sale 2026"  # the only tab priced automatically


def store_price(appid):
    """Today's UK price from the Steam store, or None if unavailable."""
    url = ("https://store.steampowered.com/api/appdetails"
           f"?appids={appid}&cc=gb&filters=price_overview")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)[str(appid)]["data"]
        return data["price_overview"]["final"] / 100
    except (OSError, ValueError, KeyError, TypeError):
        return None


@functools.lru_cache(maxsize=None)
def store_info(appid):
    """(banner address, full UK price or None) from the store."""
    url = ("https://store.steampowered.com/api/appdetails"
           f"?appids={appid}&cc=gb&filters=basic,price_overview")
    image = f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.load(response)[str(appid)]["data"]
        image = data.get("header_image") or image
        return image, data["price_overview"]["initial"] / 100
    except (OSError, ValueError, KeyError, TypeError):
        return image, None


def price_tag(price, full):
    """The store's price box. price: what was recorded, full: undiscounted price."""
    if price is None:
        return ""
    badge, was = "", ""
    if full and price < full:
        badge = f'<span class="off">-{round((1 - price / full) * 100)}%</span>'
        was = f"<s>{money(full)}</s>"
    now = money(price) if price else "Free"
    return f'<div class="tag">{badge}<span class="cost">{was}<b>{now}</b></span></div>'


def game_card(title, minutes, change, info, needed, deal):
    """One game laid out as a Steam-style row. deal: (price, bought text) or None."""
    appid, recent = info
    image, full = store_info(appid)
    foot = ""
    if deal:
        price, bought = deal
        foot = f'<div class="foot"><small>{bought}</small>{price_tag(price, full)}</div>'
    # Full once the game counts as played. Tabs with no reachable target stay empty.
    done = min(minutes / needed, 1)
    def stat(label, value):
        return f"<div><span>{label}</span>{value}</div>"
    return (f'<article class="card"><img src="{html.escape(image)}" alt="" loading="lazy">'
            f'<div><h3>{html.escape(title)}</h3><div class="stats">'
            + stat("Last two weeks", f"{recent} minutes")
            + stat("Since last check", change)
            + f'<div class="playtime"><span>Total played <b>{minutes / 60:.1f} hours</b></span>'
            f'<div class="track"><div style="width:{done:.0%}"></div></div></div></div>{foot}</div></article>')


PRICE_FILE = Path(__file__).with_name("prices.csv")
SALE_ENDS = "2027-01-04"  # no new prices are saved from this date


# Used when a game's date is blank in prices.csv.
DEFAULT_DATES = {"Summer Sale 2026": "2026-07-06"}


def saved_dates():
    """{(tab, game): purchase date text} from prices.csv."""
    if not PRICE_FILE.exists():
        return {}
    with PRICE_FILE.open(newline="", encoding="utf-8-sig") as f:
        return {(r.get("tab") or PRICE_TAB, r["game"]): (r.get("date") or "").strip()
                for r in csv.DictReader(f)}


def age(text):
    """'Bought 6 Jul 2026 · 177 days ago', or '' if there is no usable date."""
    for layout in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            bought = datetime.strptime(text, layout).date()
        except ValueError:
            continue
        days = (datetime.now().date() - bought).days
        ago = "today" if days == 0 else "1 day ago" if days == 1 else f"{days} days ago"
        return f"Bought {bought.day} {bought:%b %Y} · {ago}"
    if text:
        print(f"Ignoring a date that isn't YYYY-MM-DD or DD/MM/YYYY: {text}")
    return ""


def saved_prices():
    """{(tab, game): text} from prices.csv. Blank means no price yet."""
    if not PRICE_FILE.exists():
        return {}
    with PRICE_FILE.open(newline="", encoding="utf-8-sig") as f:
        # Files from the older version have no tab column: they are Winter prices.
        return {(r.get("tab") or PRICE_TAB, r["game"]): (r.get("price") or "").strip()
                for r in csv.DictReader(f)}


def save_prices(saved, dates):
    with PRICE_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["tab", "game", "price", "date"])
        writer.writerows((tab, game, price, dates.get((tab, game), ""))
                         for (tab, game), price in saved.items())


def to_number(text):
    try:
        return float(text.replace("£", "")) if text else None
    except ValueError:
        print(f"Ignoring a price that isn't a number: {text}")
        return None


def money(price):
    return "?" if price is None else f"£{price:.2f}"


def section(results, missing, prices, bought, needed=6, art=None):
    """Verdict and table for one tab. prices is None on tabs without them."""
    total = sum(m for _, m, _ in results)
    top = max((m for _, m, _ in results), default=0) or 1
    body = "".join(
        f"<tr><td>{html.escape(title)}<div class='bar' style='width:{m / top:.0%}'></div></td>"
        f"<td>{m / 60:.1f}</td><td>{change}</td>"
        + (f"<td>{money(prices.get(title))}<br><small>{bought.get(title, '')}</small></td>"
           if prices is not None else "")
        + "</tr>"
        for title, m, change in sorted(results, key=lambda r: -r[1]))
    cards = "".join(
        game_card(t, m, change, (art or {}).get(t), needed,
                  (prices.get(t), bought.get(t, "")) if prices is not None else None)
        for t, m, change in sorted(results, key=lambda r: -r[1]) if t in (art or {}))
    def extra(t):
        """Price and purchase date for a game that isn't in the library."""
        if prices is None or (prices.get(t) is None and not bought.get(t)):
            return ""
        return f"<br><small>{money(prices.get(t))} {bought.get(t, '')}</small>"

    gone = "".join(f"<li>{html.escape(t)}{extra(t)}</li>" for t in missing)
    cost, heading = "", ""
    if prices is not None:
        known = [v for v in prices.values() if v is not None]
        cost = (f"<p>{money(sum(known))} "
                f"({len(known)} of {len(results) + len(missing)} games priced)</p>")
        heading = "<th>Price</th>"
    # Every game needs at least `needed` minutes; unfound games count as unplayed.
    larping = bool(missing) or any(m < needed for _, m, _ in results)
    verdict = "LARPING" if larping else "No longer larping"
    colour = "#e00" if larping else "#1a9c46"
    return f"""<p class="verdict" style="color: {colour}">{verdict}</p>
<p>{total / 60:.1f} hours across {len(results)} games</p>
{cost}
<div class="cards">{cards}</div>
<table class="games"><tr><th>Game</th><th>Hours</th><th>Since last</th>{heading}</tr>{body}</table>
<h2>Not found in library</h2>
<ul>{gone or "<li>None</li>"}</ul>"""


LIBRARY_FILE = Path(__file__).with_name("library.csv")


def track_library(games, today):
    """Remember every game seen. Returns those added since the first run."""
    known = {}
    first_run = not LIBRARY_FILE.exists()
    if not first_run:
        with LIBRARY_FILE.open(newline="", encoding="utf-8") as f:
            known = {int(r["appid"]): r for r in csv.DictReader(f)}
    for g in games:
        if g["appid"] not in known:
            # Games already there on the first run have no "added" date.
            # Price it once, when first spotted: later prices may differ.
            price = None if first_run else store_price(g["appid"])
            known[g["appid"]] = {"appid": g["appid"], "name": g.get("name", ""),
                                 "first_seen": "" if first_run else today,
                                 "price": "" if price is None else f"{price:.2f}"}
    with LIBRARY_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["appid", "name", "first_seen", "price"],
                                restval="")
        writer.writeheader()
        writer.writerows(known.values())
    hours = {g["appid"]: g.get("playtime_forever", 0) / 60 for g in games}
    added = [(r["name"], r["first_seen"], hours.get(int(r["appid"])),
              to_number(r.get("price") or ""))
             for r in known.values() if r["first_seen"]]
    return sorted(added, key=lambda a: a[1], reverse=True)


def additions_panel(added):
    if not added:
        return "<p>No new games spotted since tracking began.</p>"
    body = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{seen}</td>"
        f"<td>{'?' if h is None else f'{h:.1f}'}</td><td>{money(price)}</td></tr>"
        for name, seen, h, price in added)
    return f"<table><tr><th>Game</th><th>First seen</th><th>Hours</th><th>Price when spotted</th></tr>{body}</table>"


def with_quote(panel, tab):
    """Swap the LARPING verdict for a quote on tabs that have them."""
    if tab not in QUOTES:
        return panel
    choices = [f"\u201c{q}\u201d" for q in QUOTES[tab]]
    data = html.escape(json.dumps(choices))
    return panel.replace(
        '>LARPING</p>',
        f' data-quotes="{data}">{html.escape(choices[0], quote=False)}</p>')


def steam_bar(names, profile):
    """Top bar for the Steam-style skin. names: every tab, in radio button order."""
    def button(i, text, extra=""):
        return f'<button type="button" data-tab="t{i}" class="{extra}">{html.escape(text)}</button>'
    sales = [i for i, n in enumerate(names) if " Sale " in n]
    menu = "".join(button(i, names[i].replace(" Sale", "")) for i in sales)
    others = "".join(button(i, n, "gold" if n == GOLD_TAB else "")
                     for i, n in enumerate(names) if i not in sales)
    name = html.escape(profile.get("personaname") or VANITY_NAME)
    link = html.escape(profile.get("profileurl")
                       or f"https://steamcommunity.com/id/{VANITY_NAME}")
    avatar = profile.get("avatarmedium")
    icon = (f'<img src="{html.escape(avatar)}" alt="">' if avatar
            else f'<span class="initial">{name[:1]}</span>')
    if LOGO_FILE.exists():
        data = base64.b64encode(LOGO_FILE.read_bytes()).decode()
        logo = f'<img src="data:image/png;base64,{data}" alt="LARP">'
    else:
        logo = "LARP"
    # Highlight whichever button (and the Sale menu) matches the checked tab.
    active = ",".join(f'body:has(#t{i}:checked) [data-tab="t{i}"]' for i in range(len(names)))
    if sales:
        active += "," + ",".join(f"body:has(#t{i}:checked) .sale > button" for i in sales)
    return (f'<style>{active} {{ color: #1a9fff; border-bottom-color: #1a9fff; }}</style>'
            f'<header class="topbar"><div><span class="logo">{logo}</span><nav>'
            f'<div class="sale"><button type="button" onclick="this.focus()">Sale ▾</button><div class="menu">{menu}</div></div>{others}</nav>'
            f'<a class="me" href="{link}"><span>{name}</span>{icon}</a></div></header>')


def write_report(tabs, added, when, profile=None, art=None):
    """Save an HTML page with one tab per list. tabs: (name, results, missing, prices)."""
    buttons = "".join(
        f'<input type="radio" name="tab" id="t{i}"{" checked" if i == 0 else ""}>'
        f'<label for="t{i}" class="{"gold" if name == GOLD_TAB else ""}">{html.escape(name)}</label>'
        for i, (name, _, _, _, _) in enumerate(tabs))
    panels = "".join(f'<div class="panel" id="p{i}">{with_quote(section(r, m, c, d, MIN_MINUTES.get(n, 6), art), n)}</div>'
                     for i, (n, r, m, c, d) in enumerate(tabs))
    new = len(tabs)  # the extra tab goes last
    buttons += f'<input type="radio" name="tab" id="t{new}"><label for="t{new}">New to library</label>'
    panels += f'<div class="panel" id="p{new}">{additions_panel(added)}</div>'
    show = "".join(f"#t{i}:checked ~ #p{i} {{ display: block; }}\n" for i in range(new + 1))
    bar = steam_bar([t[0] for t in tabs] + ["New to library"], profile or {})
    REPORT_FILE.write_text(f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LARP Detector</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;700&display=swap">
<style>
:root {{ color-scheme: light dark; }}
body {{ font-family: system-ui, sans-serif; max-width: 46rem; margin: auto; padding: 1rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: .4rem; text-align: right; border-bottom: 1px solid #8884; }}
th:first-child, td:first-child {{ text-align: left; }}
.verdict {{ font-size: clamp(2.5rem, 12vw, 6rem); font-weight: 900; text-align: center; margin: 1rem 0; }}
.bar {{ height: 4px; background: #3b9ae1; }}
input[name=tab] {{ position: absolute; opacity: 0; }}
label {{ display: inline-block; padding: .5rem 1rem; cursor: pointer; border-bottom: 3px solid #8884; }}
input:checked + label {{ border-color: #3b9ae1; font-weight: 700; }}
input:focus-visible + label {{ outline: 2px solid #3b9ae1; }}
.gold {{ background: #ffd700; color: #111; border-radius: 6px 6px 0 0; }}
input:checked + label.gold {{ border-color: #a67c00; }}
.verdict[data-quotes] {{ font-size: clamp(1.8rem, 7vw, 3.2rem); }}
.skin {{ text-align: right; }}
.skin label {{ border: 0; padding: 0; }}
:root[data-skin="steam"] {{ color-scheme: dark; background: #1b2838; }}
[data-skin="steam"] body {{ color: #c7d5e0; font-family: Arial, Helvetica, sans-serif; }}
[data-skin="steam"] h1, [data-skin="steam"] h2 {{ color: #fff; font-weight: 400; }}
[data-skin="steam"] table {{ border-collapse: separate; border-spacing: 0 4px; }}
[data-skin="steam"] td {{ background: #16202d; border: 0; }}
[data-skin="steam"] th {{ color: #8f98a0; border: 0; font-weight: 400; }}
[data-skin="steam"] label[for^=t] {{ border: 0; border-radius: 2px; margin: 0 2px 2px 0; background: #2a475e; color: #fff; }}
[data-skin="steam"] input:checked + label {{ background: linear-gradient(90deg, #06bfff, #2d73ff); }}
[data-skin="steam"] label.gold, [data-skin="steam"] input:checked + label.gold {{ background: #ffd700; color: #111; }}
[data-skin="steam"] input:checked + label.gold {{ box-shadow: inset 0 -3px #a67c00; }}
[data-skin="steam"] .bar {{ background: #66c0f4; }}
.topbar {{ display: none; }}
[data-skin="steam"] body {{ max-width: none; margin: 0; padding: 0; }}
[data-skin="steam"] main {{ max-width: 46rem; margin: auto; padding: 1rem; }}
[data-skin="steam"] .topbar {{ display: block; background: #171a21; }}
[data-skin="steam"] main > label[for^=t] {{ display: none; }}
.topbar > div {{ max-width: 66rem; margin: auto; padding: 1rem; display: grid; grid-template-columns: auto 1fr auto; gap: 1.5rem; align-items: center; }}
.logo {{ display: flex; align-items: center; gap: .5rem; color: #c5c3c0; font-size: 1.8rem; letter-spacing: .15em; }}
.topbar nav {{ display: flex; flex-wrap: wrap; align-items: center; gap: .25rem 1rem; }}
.topbar button, .topbar summary {{ font: 700 .9rem Arial, sans-serif; text-transform: uppercase; color: #dcdedf; background: none; border: 0; border-bottom: 3px solid transparent; padding: .3rem 0; cursor: pointer; list-style: none; }}
.topbar summary::-webkit-details-marker {{ display: none; }}
.topbar button:hover, .topbar summary:hover {{ color: #fff; }}
.topbar button.gold {{ color: #ffd700; background: none; }}
.topbar details {{ position: relative; }}
.menu {{ position: absolute; top: 100%; left: 0; z-index: 1; min-width: 10rem; background: #3d4450; box-shadow: 0 4px 12px #0008; }}
.menu button {{ display: block; width: 100%; text-align: left; text-transform: none; font-weight: 400; padding: .6rem 1rem; border: 0; }}
.menu button:hover {{ background: #dcdedf; color: #171a21; }}
.me {{ display: flex; align-items: center; gap: .5rem; color: #b8b6b4; font-size: .8rem; text-decoration: none; }}
.me img, .initial {{ width: 40px; height: 40px; border: 1px solid #57cbde; }}
.initial {{ display: grid; place-items: center; }}
@media (max-width: 45rem) {{
  .topbar > div {{ grid-template-columns: 1fr auto; }}
  .topbar nav {{ grid-row: 2; grid-column: 1 / -1; }}
}}
.cards {{ display: none; }}
[data-skin="steam"] .cards {{ display: block; }}
[data-skin="steam"] .games {{ display: none; }}
.card {{ display: flex; gap: 10px; padding: 10px; margin-bottom: 10px; background: #16202d; }}
.card > img {{ width: 36%; aspect-ratio: 460 / 215; object-fit: cover; align-self: start; }}
.card > div {{ flex: 1; min-width: 0; }}
.card h3 {{ margin: 0 0 .7rem; color: #fff; font-size: 1.05rem; }}
.stats {{ display: flex; flex-wrap: wrap; gap: .6rem 1.2rem; font-size: .8rem; color: #8f98a0; }}
.stats span {{ display: block; text-transform: uppercase; font-weight: 700; margin-bottom: .2rem; }}
.playtime {{ flex: 1; min-width: 11rem; }}
.playtime b {{ float: right; font-weight: 400; text-transform: none; margin-left: .5rem; }}
.track {{ height: 10px; border-radius: 5px; background: #3d4450; overflow: hidden; margin-top: .4rem; }}
.track div {{ height: 100%; background: #1a9fff; }}
@media (max-width: 34rem) {{
  .card {{ display: block; }}
  .card > img {{ width: 100%; margin-bottom: .5rem; }}
}}
[data-skin="steam"] body {{ font-family: "Motiva Sans", Figtree, Arial, sans-serif; font-size: 14px; }}
[data-skin="steam"] main {{ position: relative; box-sizing: border-box; max-width: 948px; padding: 22px 0 1rem; }}
[data-skin="steam"] h1 {{ font-size: 26px; line-height: 1.2; margin: 0 0 6px; }}
[data-skin="steam"] h1 + p {{ font-size: 16px; color: #8f98a0; margin-top: 0; }}
[data-skin="steam"] .skin {{ position: absolute; top: 22px; right: 0; margin: 0; }}
.topbar > div {{ position: relative; box-sizing: border-box; max-width: 948px; min-height: 104px; padding: 30px 0 14px; grid-template-columns: auto 1fr; gap: 28px; }}
.logo img {{ display: block; height: 44px; width: auto; }}
.topbar nav {{ gap: 4px 14px; padding-right: 0; }}
.topbar button {{ font: 500 16px "Motiva Sans", Figtree, Arial, sans-serif; text-transform: uppercase; }}
.sale {{ position: relative; }}
.menu {{ display: none; }}
.sale:hover .menu, .sale:focus-within .menu {{ display: block; }}
.menu button {{ font-size: 13px; }}
.me {{ position: absolute; top: 6px; right: 0; font-size: 12px; }}
.me img, .initial {{ width: 32px; height: 32px; }}
@media (max-width: 62rem) {{
  [data-skin="steam"] main, .topbar > div {{ padding-left: 1rem; padding-right: 1rem; }}
  [data-skin="steam"] .skin {{ position: static; }}
  .me {{ right: 1rem; }}
}}
@media (max-width: 45rem) {{ .topbar > div {{ grid-template-columns: 1fr; padding-top: 48px; }} .topbar nav {{ grid-column: 1; }} }}
.foot {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: end; gap: .5rem; margin-top: .6rem; color: #8f98a0; }}
.tag {{ display: flex; margin-left: auto; }}
.off {{ display: flex; align-items: center; padding: 0 6px; background: #a1cd44; color: #171a21; font-size: 18px; font-weight: 700; }}
.cost {{ display: flex; align-items: center; gap: 6px; padding: 5px 7px; background: #000; }}
.cost s {{ font-size: 11px; color: #738895; }}
.cost b {{ font-size: 15px; font-weight: 500; color: #fff; }}
.panel {{ display: none; }}
{show}</style>
{bar}
<main>
<p class="skin"><label>Skin <select id="skin">
<option value="">Default</option><option value="steam">Steam-style</option>
</select></label></p>
<h1 id="title">LARP Detector</h1>
<p>{html.escape(VANITY_NAME)} · {when.replace("T", " ")}</p>
{buttons}{panels}
</main>
<script>
// In the Steam skin the logo names the app, so the heading names the open tab.
function setTitle() {{
  const tab = document.querySelector("input[name=tab]:checked");
  document.getElementById("title").textContent =
    document.documentElement.dataset.skin === "steam" ? tab.nextElementSibling.textContent : "LARP Detector";
}}
for (const button of document.querySelectorAll("[data-tab]")) {{
  button.onclick = () => {{
    document.getElementById(button.dataset.tab).checked = true;
    button.blur();
    setTitle();
  }};
}}
document.addEventListener("keydown", e => {{ if (e.key === "Escape") document.activeElement.blur(); }});
for (const radio of document.querySelectorAll("input[name=tab]")) radio.addEventListener("change", setTitle);
const skin = document.getElementById("skin");
function useSkin(name) {{
  document.documentElement.dataset.skin = name;
  skin.value = name;
  setTitle();
}}
try {{ useSkin(localStorage.getItem("skin") === "steam" ? "steam" : ""); }} catch (e) {{}}
skin.onchange = () => {{
  useSkin(skin.value);
  try {{ localStorage.setItem("skin", skin.value); }} catch (e) {{}}
}};
for (const el of document.querySelectorAll("[data-quotes]")) {{
  const quotes = JSON.parse(el.dataset.quotes);
  el.textContent = quotes[Math.floor(Math.random() * quotes.length)];
}}
</script>
""", encoding="utf-8")


def main():
    key = os.environ.get("STEAM_API_KEY")
    if not key:
        sys.exit("Set the STEAM_API_KEY environment variable first.")

    print("=== LARP DETECTOR ===")
    owned, profile = fetch_library(key)
    library = {normalise(g.get("name", "")): g for g in owned}
    previous = previous_minutes()
    now = datetime.now().isoformat(timespec="seconds")
    rows, tabs, art = {}, [], {}
    saved = saved_prices()
    dates = saved_dates()

    for tab, titles in TABS.items():
        results, missing, prices = [], [], {}
        bought = {}
        print(f"\n{tab}\n{'Game':<64}{'Hours':>8}{'Since last':>12}")
        for title in titles:
            names = [title] + ALIASES.get(title, [])
            game = next((library[normalise(n)] for n in names
                         if normalise(n) in library), None)
            key_ = (tab, title)
            text = saved.setdefault(key_, "")
            # Only Winter is filled in automatically. A price is never overwritten.
            if tab == PRICE_TAB and not text and game and now[:10] < SALE_ENDS:
                price = store_price(game["appid"])
                if price is not None:
                    text = saved[key_] = f"{price:.2f}"
            prices[title] = to_number(text)
            if not dates.get(key_):
                dates[key_] = DEFAULT_DATES.get(tab, "")
            bought[title] = age(dates[key_])
            if game is None:
                missing.append(title)
                continue
            appid = game["appid"]
            minutes = game.get("playtime_forever", 0)
            change = f"+{(minutes - previous[appid]) / 60:.1f}" if appid in previous else "new"
            print(f"{title:<64}{minutes / 60:>8.1f}{change:>12}")
            # Keyed by appid so a game on both tabs is logged once.
            rows[appid] = {"timestamp": now, "game": title, "appid": appid, "minutes": minutes}
            results.append((title, minutes, change))
            art[title] = (appid, game.get("playtime_2weeks", 0))
        if missing:
            print("Not found in the library: " + ", ".join(missing))
        if tab != PRICE_TAB and all(v is None for v in prices.values()) and not any(bought.values()):
            prices = None
        tabs.append((tab, results, missing, prices, bought))

    if rows:
        is_new = not LOG_FILE.exists()
        with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerows(rows.values())

    save_prices(saved, dates)
    added = track_library(owned, now[:10])
    write_report(tabs, added, now, profile, art)
    webbrowser.open(REPORT_FILE.resolve().as_uri())


if __name__ == "__main__":
    main()
