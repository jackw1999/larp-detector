#!/usr/bin/env python3
"""LARP Detector: log Steam playtime for a chosen list of games. Python 3.8+, no extra packages.

Needs a Steam Web API key (https://steamcommunity.com/dev/apikey) in the
STEAM_API_KEY environment variable. The profile's "Game details" must be public.
"""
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
# The top bar logo (PNG, base64).
LOGO = (
    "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"
)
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


PRICE_TAB = "Winter Sale 2026"  # for prices.csv rows with no tab
BAR_MINUTES = 300  # every progress bar is full at 5 hours


@functools.lru_cache(maxsize=None)
def store_image(appid):
    """Banner address from the store."""
    url = f"https://store.steampowered.com/api/appdetails?appids={appid}&filters=basic"
    image = f"https://cdn.cloudflare.steamstatic.com/steam/apps/{appid}/header.jpg"
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.load(response)[str(appid)]["data"].get("header_image") or image
    except (OSError, ValueError, KeyError, TypeError):
        return image


def price_tag(price):
    """Steam-style price box showing what was paid."""
    if price is None:
        return ""
    now = money(price) if price else "Free"
    return f'<div class="tag"><span class="cost"><b>{now}</b></span></div>'


def game_card(title, minutes, change, info, deal):
    """One game laid out as a Steam-style row. deal: (price, bought text) or None."""
    appid, recent = info
    image = store_image(appid)
    foot = ""
    if deal:
        price, bought = deal
        foot = f'<div class="foot"><small>{bought}</small>{price_tag(price)}</div>'
    done = min(minutes / BAR_MINUTES, 1)
    def stat(label, value):
        return f"<div><span>{label}</span>{value}</div>"
    return (f'<article class="card"><img src="{html.escape(image)}" alt="" loading="lazy">'
            f'<div><h3>{html.escape(title)}</h3><div class="stats">'
            + stat("Last two weeks", f"{recent} minutes")
            + stat("Since last check", change)
            + f'<div class="playtime"><span>Total played <b>{minutes / 60:.1f} / {BAR_MINUTES / 60:g} hours</b></span>'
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
    body = "".join(
        f"<tr><td>{html.escape(title)}<div class='bar' style='width:{min(m / BAR_MINUTES, 1):.0%}'></div></td>"
        f"<td>{m / 60:.1f}</td><td>{change}</td>"
        + (f"<td>{money(prices.get(title))}<br><small>{bought.get(title, '')}</small></td>"
           if prices is not None else "")
        + "</tr>"
        for title, m, change in sorted(results, key=lambda r: -r[1]))
    cards = "".join(
        game_card(t, m, change, (art or {}).get(t),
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
        cost = (f'<p class="total"><small>{len(known)} of {len(results) + len(missing)} games priced</small>'
                f'<span class="cost"><b>{money(sum(known))}</b></span></p>')
        heading = "<th>Price</th>"
    # Every game needs at least `needed` minutes; unfound games count as unplayed.
    larping = bool(missing) or any(m < needed for _, m, _ in results)
    verdict = "LARPING" if larping else "No longer larping"
    colour = "#e00" if larping else "#1a9c46"
    # The line under the verdict in the Steam skin's banner.
    count = len(results) + len(missing)
    games = f"{count} game{'' if count == 1 else 's'}"
    short = len(missing) + sum(m < needed for _, m, _ in results)
    if not larping:
        note = f"All {games} played" if count > 1 else "Played"
    elif needed == 6:
        note = f"{short} of {games} still unplayed"
    else:
        note = f"{short} of {games} under {needed / 60:g} hours"
    state = "" if larping else " done"
    # Overall progress: each game on the tab counts for up to 5 hours.
    target = (len(results) + len(missing)) * BAR_MINUTES
    played = sum(min(m, BAR_MINUTES) for _, m, _ in results)
    done = played / target if target else 0
    summary = (f'<div class="summary"><div class="head">'
               f"<span>{total / 60:.1f} hours across {len(results)} games</span>"
               f"<span>{played / 60:.1f} / {target / 60:g} hours</span></div>"
               f'<div class="track"><div style="width:{done:.1%}"></div></div>{cost}</div>')
    return f"""<div class="verdict{state}" style="color: {colour}"><b>{verdict}</b><span>{note}</span></div>
{summary}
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
            known[g["appid"]] = {"appid": g["appid"], "name": g.get("name", ""),
                                 "first_seen": "" if first_run else today}
    with LIBRARY_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["appid", "name", "first_seen", "price"],
                                restval="")
        writer.writeheader()
        writer.writerows(known.values())
    hours = {g["appid"]: g.get("playtime_forever", 0) / 60 for g in games}
    added = [(r["name"], r["first_seen"], hours.get(int(r["appid"])))
             for r in known.values() if r["first_seen"]]
    return sorted(added, key=lambda a: a[1], reverse=True)


def additions_panel(added, paid):
    if not added:
        return "<p>No new games spotted since tracking began.</p>"
    body = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{seen}</td>"
        f"<td>{'?' if h is None else f'{h:.1f}'}</td><td>{money(paid.get(normalise(name)))}</td></tr>"
        for name, seen, h in added)
    return f"<table><tr><th>Game</th><th>First seen</th><th>Hours</th><th>Price paid</th></tr>{body}</table>"


def with_quote(panel, tab):
    """Swap the LARPING verdict for a quote on tabs that have them."""
    if tab not in QUOTES:
        return panel
    choices = [f"\u201c{q}\u201d" for q in QUOTES[tab]]
    data = html.escape(json.dumps(choices))
    # The tab's name takes the place of the game count under the quote.
    head, rest = panel.split("<b>LARPING</b><span>", 1) if "<b>LARPING</b>" in panel else (panel, None)
    if rest is None:
        return panel
    return (f'{head}<b data-quotes="{data}">{html.escape(choices[0], quote=False)}</b>'
            f'<span>{html.escape(tab)}</span>{rest.split("</span>", 1)[1]}')


def steam_bar(names, profile, total=""):
    """Top bar for the Steam-style skin. names: every tab, in radio button order."""
    def button(i, text, extra=""):
        return f'<button type="button" data-tab="t{i}" class="{extra}">{html.escape(text)}</button>'
    def drop(text, members):
        menu = "".join(button(i, label) for i, label in members)
        ids = " ".join(f"t{i}" for i, _ in members)
        return (f'<div class="drop" data-tabs="{ids}"><button type="button" onclick="this.focus()">'
                f'{text}</button><div class="menu">{menu}</div></div>')
    sales = [(i, n.replace(" Sale", "")) for i, n in enumerate(names) if " Sale " in n]
    quotes = [(names.index(n), n) for n in ("Pragmata", "Friendslop", "OOT is not the priority")
              if n in names]
    items = (button(names.index("New to library"), "New") + drop("Sale", sales)
             + button(names.index(GOLD_TAB), "LARP", "gold") + drop("Quotes", quotes))
    name = html.escape(profile.get("personaname") or VANITY_NAME)
    link = html.escape(profile.get("profileurl")
                       or f"https://steamcommunity.com/id/{VANITY_NAME}")
    avatar = profile.get("avatarmedium")
    icon = (f'<img src="{html.escape(avatar)}" alt="">' if avatar
            else f'<span class="initial">{name[:1]}</span>')
    logo = f'<img src="data:image/png;base64,{LOGO}" alt="LARP">'
    # Highlight whichever button (and the Sale menu) matches the checked tab.
    active = ",".join(f'body:has(#t{i}:checked) nav > [data-tab="t{i}"]' for i in range(len(names)))
    active += "," + ",".join(f'body:has(#t{i}:checked) .drop[data-tabs~="t{i}"] > button'
                             for i in range(len(names)))
    return (f'<style>{active} {{ color: #1a9fff; border-bottom-color: #1a9fff; }}</style>'
            f'<header class="topbar"><div><span class="logo">{logo}</span><nav>'
            f'{items}</nav>'
            f'<div class="me"><div class="who">'
            f'<button type="button" class="account" aria-expanded="false">{name} <i>▾</i></button>'
            f'<small>{total}</small><div class="menu">'
            f'<a href="{link}">View my profile</a>'
            f'<button type="button" data-skin-choice="">Default skin</button>'
            f'<button type="button" data-skin-choice="steam">Steam-style skin ✓</button>'
            f'</div></div><a href="{link}">{icon}</a></div></div></header>')


def paid_prices(tabs, saved):
    """{game: price paid} for every game on the page, each counted once."""
    paid = {}
    for _, _, _, prices, _ in tabs:
        for title, price in (prices or {}).items():
            if price is not None:
                paid.setdefault(normalise(title), price)
    return paid


def write_report(tabs, added, when, profile=None, art=None, saved=None):
    """Save an HTML page with one tab per list. tabs: (name, results, missing, prices)."""
    buttons = "".join(
        f'<input type="radio" name="tab" id="t{i}"{" checked" if i == 0 else ""}>'
        f'<label for="t{i}" class="{"gold" if name == GOLD_TAB else ""}">{html.escape(name)}</label>'
        for i, (name, _, _, _, _) in enumerate(tabs))
    panels = "".join(f'<div class="panel" id="p{i}">{with_quote(section(r, m, c, d, MIN_MINUTES.get(n, 6), art), n)}</div>'
                     for i, (n, r, m, c, d) in enumerate(tabs))
    new = len(tabs)  # the extra tab goes last
    buttons += f'<input type="radio" name="tab" id="t{new}"><label for="t{new}">New to library</label>'
    # New games can be priced by adding a row for them to prices.csv.
    paid = paid_prices(tabs, saved)
    typed = {normalise(game): to_number(text) for (_, game), text in (saved or {}).items() if text}
    for name, _, _ in added:
        price = paid.get(normalise(name), typed.get(normalise(name)))
        if price is not None:
            paid[normalise(name)] = price
    panels += f'<div class="panel" id="p{new}">{additions_panel(added, paid)}</div>'
    show = "".join(f"#t{i}:checked ~ #p{i} {{ display: block; }}\n" for i in range(new + 1))
    bar = steam_bar([t[0] for t in tabs] + ["New to library"], profile or {},
                    money(sum(paid.values())) if paid else "")
    REPORT_FILE.write_text(f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LARP Detector</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;700&display=swap">
<style>
:root {{ color-scheme: light dark; scrollbar-gutter: stable; }}
body {{ font-family: system-ui, sans-serif; max-width: 46rem; margin: auto; padding: 1rem; }}
table {{ width: 100%; border-collapse: collapse; }}
th, td {{ padding: .4rem; text-align: right; border-bottom: 1px solid #8884; }}
th:first-child, td:first-child {{ text-align: left; }}
.verdict {{ font-size: clamp(1.8rem, 7vw, 3.2rem); font-weight: 900; text-align: center; margin: 1rem 0; }}
.verdict b {{ display: block; font-weight: inherit; }}
.verdict span {{ display: none; }}
[data-skin="steam"] .verdict {{ text-align: left; background: #16202d; border-left: 4px solid; padding: 12px 16px; margin: 1rem 0; font-size: 18px; font-weight: 500; }}
[data-skin="steam"] .verdict b {{ color: #fff; margin-bottom: 4px; }}
[data-skin="steam"] .verdict span {{ display: block; color: #8f98a0; font-size: 13px; font-weight: 400; }}
[data-skin="steam"] .verdict.done {{ border-color: #a1cd44; }}
.bar {{ height: 4px; background: #3b9ae1; }}
input[name=tab] {{ position: absolute; opacity: 0; }}
label {{ display: inline-block; padding: .5rem 1rem; cursor: pointer; border-bottom: 3px solid #8884; }}
input:checked + label {{ border-color: #3b9ae1; font-weight: 700; }}
input:focus-visible + label {{ outline: 2px solid #3b9ae1; }}
.gold {{ background: #ffd700; color: #111; border-radius: 6px 6px 0 0; }}
input:checked + label.gold {{ border-color: #a67c00; }}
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
[data-skin="steam"] main {{ position: relative; box-sizing: border-box; max-width: 940px; padding: 22px 0 1rem; }}
[data-skin="steam"] h1 {{ font-size: 26px; line-height: 1.2; margin: 0 0 6px; }}
[data-skin="steam"] h1 + p {{ font-size: 16px; color: #8f98a0; margin-top: 0; }}
[data-skin="steam"] .skin {{ position: absolute; top: 22px; right: 0; margin: 0; }}
.topbar > div {{ position: relative; box-sizing: border-box; max-width: 940px; min-height: 104px; padding: 25px 0 19px; grid-template-columns: auto 1fr; gap: 31px; }}
.logo img {{ display: block; position: relative; top: -3px; height: 44px; width: auto; filter: brightness(.77); }}
.topbar nav {{ gap: 4px 14px; padding-right: 0; }}
.topbar button {{ font: 500 16px "Motiva Sans", Figtree, Arial, sans-serif; text-transform: uppercase; }}
.drop {{ position: relative; }}
.menu {{ display: none; }}
.drop:hover .menu, .drop:focus-within .menu {{ display: block; }}
.menu button {{ font-size: 13px; }}
.me {{ position: absolute; top: 6px; right: 0; font-size: 12px; }}
.me img, .initial {{ width: 32px; height: 32px; }}
/* Sizes and positions measured from Steam's own top bar. */
.logo {{ width: 176px; }}
.topbar nav {{ position: relative; top: -2px; }}
.topbar nav button {{ line-height: 18px; padding: 3px 0 1px; }}
.me {{ gap: 11px; }}
.who {{ padding-right: 13px; line-height: 24px; align-self: flex-start; }}
.who small {{ font-size: 11px; line-height: 14px; margin-top: 3px; }}
.me img, .initial {{ box-sizing: content-box; width: 32px; height: 32px; padding: 1px; align-self: flex-start; }}
[data-skin="steam"] .skin {{ display: none; }}
.me > a {{ text-decoration: none; color: inherit; }}
.menu {{ left: -6px; min-width: 7rem; box-shadow: 0 0 12px #000a; }}
.topbar .menu button, .topbar .menu a {{ display: block; box-sizing: border-box; width: 100%; border: 0; padding: 0 15px; font: 400 13px/30px "Motiva Sans", Figtree, Arial, sans-serif; text-align: left; text-transform: none; white-space: nowrap; color: #dcdedf; text-decoration: none; }}
.topbar .menu button:hover, .topbar .menu a:hover, .topbar .menu button:focus-visible {{ background: #dcdedf; color: #171a21; }}
.who {{ position: relative; padding-right: 0; }}
.who small {{ padding-right: 13px; }}
.topbar .who .account {{ display: block; margin-left: auto; border: 0; padding: 0; font: 400 12px/24px "Motiva Sans", Figtree, Arial, sans-serif; text-transform: none; color: #b8b6b4; }}
.topbar .who .account:hover {{ color: #fff; }}
.account i {{ font-style: normal; }}
.who .menu {{ left: auto; right: 0; top: 25px; min-width: 185px; text-align: left; }}
.topbar .who .menu button, .topbar .who .menu a {{ line-height: 35px; }}
.who.open .menu {{ display: block; }}
@media (min-width: 1216px) {{
  [data-skin="steam"] main, .topbar > div {{ max-width: 1200px; }}
  .card > img {{ width: 300px; }}
}}
@media (max-width: 58.75rem) {{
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
.topbar .menu button {{ text-transform: none; white-space: nowrap; }}
.who {{ text-align: right; }}
.who small {{ display: block; font-size: 12px; color: #8f98a0; }}
.summary {{ padding: 0 10px; margin-bottom: 14px; }}
.head {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25rem 1rem; }}
.total {{ display: flex; justify-content: flex-end; align-items: center; gap: 8px; margin: 10px 0 0; }}
.total small {{ color: #8f98a0; }}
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
// The name at the top right opens its menu on click.
const account = document.querySelector(".account");
function showAccount(open) {{
  account.parentElement.classList.toggle("open", open);
  account.setAttribute("aria-expanded", open);
}}
document.addEventListener("click", e => {{
  showAccount(account.contains(e.target) && !account.parentElement.classList.contains("open"));
}});
document.addEventListener("keydown", e => {{ if (e.key === "Escape") showAccount(false); }});
for (const choice of document.querySelectorAll("[data-skin-choice]")) {{
  choice.onclick = () => {{
    skin.value = choice.dataset.skinChoice;
    skin.onchange();
  }};
}}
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
    write_report(tabs, added, now, profile, art, saved)
    webbrowser.open(REPORT_FILE.resolve().as_uri())


if __name__ == "__main__":
    main()
