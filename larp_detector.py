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
    "gg=="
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

# Kingdom Hearts. Steam only records one playtime per collection, so it is shared
# between the games inside by their achievements: the fraction of each game's
# achievements unlocked, times the rough hours needed to get all of them.
KH_TAB = "Kingdom Larps"
KH3 = "Kingdom Hearts 3"
KH3_APPID = 2552450
# {collection appid: {game: (hours for every achievement, achievement names)}}
# Lists are from Natofdeath's "By Game" Steam guides.
KH_COLLECTIONS = {
    2552430: {
        "Kingdom Hearts 1": (65, """Proud Player|Final Mix Master|Novice Player|The Rabbit Hole|Junior Hero|Member of the Tribe|Where the Bells Toll|Magic Lamp|Honest Soul|Master of the Seas|Pumpkin Prince|Pixie Dust|End of the World|Pooh's Friend|Novice Hero|Artisan Hero|Hero of the Coliseum|Coliseum Champion|The Frosty Giant|One-Winged Angel|Supreme Soloist|Time Attacker|Record Keeper|Storyteller|Searcher|Professor|Top Dog|Best Friend|Mini-Game Maniac|Oathkeeper|Blade Master|Master Magician|Master Defender|Synthesis Master|First Synthesis|Synthesis Novice|Synthesis Amateur|Synthesis Vet|Gummi Ship Collector|Flying Ace|Customizer|Top Gun|Test Pilot|Veteran Pilot|Ace Pilot|Unchanging Armor|Undefeated|Speedster|He Who Doesn't Exist|The Cloaked Shadow|The Sandy Blade|Treasure Hunter|From Rags to Riches|Heartless Hunter|Level Master"""),
        "Kingdom Hearts Chain of Memories": (50, """Proud Player: Sora|Proud Player: Riku|Natural Player: Sora|Natural Player: Riku|Novice Player: Sora|Novice Player: Riku|A Slumber to Remember|Road to Dawn|Undefeated|No Escape|Confronting the Darkness|Challenge from the Inner Darkness|Overcoming the Darkness|Card of Memories|Woven Memories|The Truth|Record Keeper Sora|Card Master Sora|Storyteller Sora|Character Professor Sora|Record Keeper Riku|Card Master Riku|Storyteller Riku|Character Professor Riku|Mini-game Maniac Sora|Veggie Master|Ace Pilot|High Jumper|Sky Diver|Bee Buster|Hard Hitter|Sleight Master|Novice Deck Builder|Expert Deck Builder|Premium Card Maker|Level Master Sora|Level Master Riku|Card Breaker|Tightrope Walker|Interceptor|Duel Master|Battle Card Collector|Moogle Mogul|Regular Customer|Room Creator|Treasure Hunter|Ace Striker"""),
        "Kingdom Hearts 2": (70, """Critical Competitor|Proud Player|Ambitious Adventurer|Summer's End|A Timeless World|Above Honor|A Budding Romance|Hail the Hero|Lifting the Curse|What Friends Are For|The Gift of Love|Return of the King|Electric Spark|Always Together|Kindred Spirits|A Taste of the Past|Rookie|Novice Hero|Artisan Hero|True Hero|Coliseum Competitor|Coliseum Star|Hero of the Coliseum|Coliseum Champion|Searcher|Professor|Heartless Highbrow|Nobody Know-It-All|Treasure Hunter|Puzzler|Navigator|Conqueror|Minigame Maniac|Limit Master|Craftsman|Seeker|Veteran Pilot|Ace Pilot|Top Gun|Gummi Ship Collector|Mushroom Master|Pro Skater|Struggle Champion|Reunion|Level Master|My Hero|Lingering Will|One-Winged Angel|To Rule Them All|Corroded by Darkness"""),
        "Kingdom Hearts Birth by Sleep": (80, """Critical Competitor|The Lost Chapter|Connected Hearts|The Adventurer: Terra|The Adventurer: Ventus|The Adventurer: Aqua|The Warrior: Terra|The Warrior: Ventus|The Warrior: Aqua|Musclehead|B-Boy|Majorette|The Vessel|The Dormant|The Seeker|The Journey Begins|Pursuit of Truth|Defying Darkness|Entrusting Power|Encounters|A Moment of Rest|A Friend in Need|Drifting Apart|Hopeful Hearts|Pawn of the Arena|Knight of the Arena|Queen of the Arena|King of the Arena|Keepers of the Arena|Villains' Vendetta|Savage Slayer|Collector|Profiler|Perfect Shot|Justice & Dark|D.J.|Pâtissier|Command Board Conqueror|Maestro|Rapid Racer|Fantasista|A Mere Shell|Time's Teller|Darkness's Will|Light's Will"""),
    },
    2552440: {
        "Kingdom Hearts Dream Drop Distance": (55, """Ability Ace|Mark of Mastery|A Divided World|Dark Intervention|Memory and Heart|Inhabitants of the Sleeping Worlds|Distinct Worlds|All for One, and One for All|A Sound Idea|The Depths of Darkness|Champions of All Districts|Champions of the Cathedral|Champions of the Digital World|Champions of the Endless Ocean|Champions of the Opéra House|Champions of the Harmonic Score|Champions of the Dark City|Brave Challengers|Seekers of Secrets|Record Keeper|Star Combatant|Storyteller|Item Collector|Loyal Customer|Command Collector|Recipe Collector|Dream Piece Collector|Nostalgic|Easy as 1-2-3|True Trainer|Happy Campers|Kindred Spirits|Golden Egg|Strongest Link|Lifesaver|Droplet Magnet|Dream Dropper|Deft Diver|Ace Diver|Flick Rush Fever|Medal Master|Lucky Seven|Super Cyclist|Balloon Master|Water Barrel Master|Candy Goggles Master|Level Masters|Bull's-Eye|Sliding By|Super Hacker|Bubble Burster|Comic King|Maestro|Chain Reaction"""),
        "Kingdom Hearts 0.2 Birth by Sleep": (8, """Proud Player|Critical Competitor|Undefeated|Wandering in the Dark|Flow of Time|False Temptations|Real or Illusion?|Into the Depths of Darkness|Treasure Hunter|Ambitious|Heartless Hunter|Ice Queen|A Magical Finale|Shotlock Star|Dark Explorer|Fashionista"""),
    },
}


def fetch_achievements(key, steamid, appid):
    url = ("https://api.steampowered.com/ISteamUserStats/GetPlayerAchievements/v1/?"
           + urllib.parse.urlencode({"key": key, "steamid": steamid,
                                     "appid": appid, "l": "english"}))
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.load(response)["playerstats"]["achievements"]
    except (OSError, ValueError, KeyError):
        print(f"Could not get achievements for app {appid}: its Kingdom Hearts "
              "games can't be estimated this run.")
        return None


def split_collection(games, achievements, minutes, recent, now):
    """{game: (minutes, last two weeks)} estimated from unlocked achievements."""
    lists = {g: {normalise(n) for n in text.split("|")} for g, (_, text) in games.items()}
    seen = [n for names in lists.values() for n in names]
    weight, fresh = {}, {}
    for game, (hours, _) in games.items():
        # A name used by two games can't say which one it came from, so skip it.
        own = {n for n in lists[game] if seen.count(n) == 1}
        found = [a for a in achievements if normalise(a.get("name", "")) in own]
        per = hours / len(found) if found else 0
        weight[game] = per * sum(a["achieved"] for a in found)
        fresh[game] = per * sum(a["achieved"] and now - a.get("unlocktime", 0) < 14 * 86400
                                for a in found)
    total = sum(weight.values())
    recents = fresh if sum(fresh.values()) else weight
    share = lambda amount, parts, g: round(amount * parts[g] / sum(parts.values())) if total else 0
    return {g: (share(minutes, weight, g), share(recent, recents, g)) for g in games}


def kingdom_hearts(key, steamid, owned):
    """{title: (log id, store appid, minutes, last two weeks)} for owned games."""
    library = {g["appid"]: g for g in owned}
    found = {}
    for appid, games in KH_COLLECTIONS.items():
        if appid not in library:
            continue
        minutes = library[appid].get("playtime_forever", 0)
        recent = library[appid].get("playtime_2weeks", 0)
        achievements = fetch_achievements(key, steamid, appid) if minutes else []
        if achievements is None:
            continue
        split = split_collection(games, achievements, minutes, recent,
                                 datetime.now().timestamp())
        if minutes and not any(m for m, _ in split.values()):
            print(f"App {appid} has playtime but no achievements to split it by.")
        for i, (title, (m, r)) in enumerate(split.items(), 1):
            # A made-up id per game, so each has its own "since last check".
            found[title] = (appid * 10 + i, appid, m, r)
    if KH3_APPID in library:
        g = library[KH3_APPID]
        found[KH3] = (KH3_APPID, KH3_APPID, g.get("playtime_forever", 0),
                      g.get("playtime_2weeks", 0))
    return found


TABS = {"Winter Sale 2026": GAMES, "Summer Sale 2026": SUMMER, GOLD_TAB: MERCHANTS,
        "OOT is not the priority": OOT, "Pragmata": ["PRAGMATA"],
        "Friendslop": ["Big Walk"],
        KH_TAB: [g for games in KH_COLLECTIONS.values() for g in games] + [KH3]}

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
    "I care about Pragmata more than them lmao",
], KH_TAB: [
    "Kingdom Hearts is more than just a franchise for me",
    "Buy Kingdom Hearts",
    "Imo if you love the core of Disney I don\u2019t know why you wouldn\u2019t love Kingdom Hearts",
    "Touching KH is like touching my Soul, That\u2019s how important that franchise is to me, "
    "You will never understand and that\u2019s okay",
    "Kingdom Hearts and Sonic Adventure are just the gifts that keep on giving",
]}

# Quotes with their own small text underneath.
CAPTIONS = {
    "I care about Pragmata more than them lmao":
        "In response to Silksong, Kingdom Hearts, and Sonic Movie 3 not being at The Game Awards",
    "Touching KH is like touching my Soul, That\u2019s how important that franchise is to me, "
    "You will never understand and that\u2019s okay":
        "In response to Kingdom Hearts coming to Fortnite",
}

# The library may list a game under a different name from the store.
ALIASES = {
    "Marvel's Midnight Suns Legendary Edition": ["Marvel's Midnight Suns"],
    "Demon Turf: Queens Edition": ["Demon Turf"],
    "Myst V: End of Ages": ["Myst V"],
    "Riven: The Sequel to MYST": ["Riven (1997)"],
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
    return owned["games"], fetch_profile(key, user["steamid"]), user["steamid"]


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
HOURS_ONLY = {"Friendslop"}  # no target or bar, just the hours in large text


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


def game_card(title, minutes, change, info, deal, target=True):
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
    progress = (f'<div class="playtime"><span>Total played <b>{minutes / 60:.1f} / {BAR_MINUTES / 60:g} hours</b></span>'
                f'<div class="track"><div style="width:{done:.0%}"></div></div></div>') if target else ""
    return (f'<article class="card"><img src="{html.escape(image)}" alt="" loading="lazy">'
            f'<div><h3>{html.escape(title)}</h3><div class="stats">'
            + stat("Last two weeks", f"{recent} minutes")
            + stat("Since last check", change)
            + f'{progress}</div>{foot}</div></article>')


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


def section(results, missing, prices, bought, needed=6, art=None, target_bar=True):
    """Verdict and table for one tab. prices is None on tabs without them."""
    total = sum(m for _, m, _ in results)
    def bar(m):
        return f"<div class='bar' style='width:{min(m / BAR_MINUTES, 1):.0%}'></div>" if target_bar else ""

    body = "".join(
        f"<tr><td>{html.escape(title)}{bar(m)}</td>"
        f"<td>{m / 60:.1f}</td><td>{change}</td>"
        + (f"<td>{money(prices.get(title))}<br><small>{bought.get(title, '')}</small></td>"
           if prices is not None else "")
        + "</tr>"
        for title, m, change in sorted(results, key=lambda r: -r[1]))
    cards = "".join(
        game_card(t, m, change, (art or {}).get(t),
                  (prices.get(t), bought.get(t, "")) if prices is not None else None, target_bar)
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
    if not target_bar:
        big = f'<p class="bighours">{total / 60:.1f} hours</p>' if results else ""
        summary = f'<div class="summary">{big}{cost}</div>'
    # Only shown when there is something to list.
    not_found = f"<h2>Not found in library</h2>\n<ul>{gone}</ul>" if missing else ""
    return f"""<div class="verdict{state}" style="color: {colour}"><b>{verdict}</b><span>{note}</span></div>
{summary}
<div class="cards">{cards}</div>
<table class="games"><tr><th>Game</th><th>Hours</th><th>Since last</th>{heading}</tr>{body}</table>
{not_found}"""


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


HOURS_FILE = Path(__file__).with_name("hours.csv")
HOURS_FIELDS = ["checked", "previous_check", "appid", "name", "minutes", "added",
                "last_played", "status"]


def last_check():
    """Time of the previous run, taken from the playtime log."""
    if not LOG_FILE.exists():
        return ""
    with LOG_FILE.open(newline="", encoding="utf-8") as f:
        return max((r["timestamp"] for r in csv.DictReader(f)), default="")


def online_status(profile, previous_check):
    """Whether Steam showed the account offline since the last check."""
    state = profile.get("personastate")
    if state is None:
        return ""
    if state:
        return "Online at check"
    logoff = profile.get("lastlogoff")
    if not logoff or not previous_check:
        return "Offline at check"
    if logoff <= datetime.fromisoformat(previous_check).timestamp():
        return "PLAYED WHILE OFFLINE"
    return "Offline at check, but online since the last one"


def track_hours(games, now, previous_check, profile=None):
    """Log every game whose playtime changed. Returns the changes, newest first."""
    rows = []
    if HOURS_FILE.exists():
        with HOURS_FILE.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    latest = {int(r["appid"]): int(r["minutes"]) for r in rows}
    new = []
    status = online_status(profile or {}, previous_check)
    for g in games:
        appid, minutes = g["appid"], g.get("playtime_forever", 0)
        if latest.get(appid) == minutes:
            continue
        played = g.get("rtime_last_played", 0)
        new.append({
            "checked": now, "previous_check": previous_check, "appid": appid,
            "name": g.get("name", ""), "minutes": minutes,
            # A game's first row is only a starting point, so nothing was added.
            "added": minutes - latest[appid] if appid in latest else 0,
            "last_played": datetime.fromtimestamp(played).isoformat(
                timespec="minutes") if played else "",
            "status": status if appid in latest else ""})
    with HOURS_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HOURS_FIELDS)
        writer.writeheader()
        writer.writerows(rows + new)
    changes = [r for r in rows + new if int(r["added"])]
    return sorted(changes, key=lambda r: r["checked"], reverse=True)


def hours_panel(changes):
    if not changes:
        return "<p>No changes in playtime since tracking began.</p>"

    def when(text):
        return text[:16].replace("T", " ") or "?"

    body = "".join(
        f"<tr><td>{html.escape(r['name'])}</td><td>{int(r['added']):+d} min</td>"
        f"<td>{when(r['previous_check'])} to {when(r['checked'])}</td>"
        f"<td>{when(r['last_played'])}</td><td>{r.get('status') or '?'}</td></tr>"
        for r in changes)
    return ("<p>Every playtime change across the whole library. Times are those of "
            "the computer running the check (UTC on GitHub).</p>"
            "<div style='overflow-x: auto'><table><tr><th>Game</th><th>Added</th>"
            f"<th>Between checks</th><th>Last played</th><th>Status</th></tr>{body}</table></div>")


def with_quote(panel, tab):
    """Swap the LARPING verdict for a quote on tabs that have them."""
    if tab not in QUOTES:
        return panel
    if "<b>LARPING</b>" not in panel:
        return panel
    head, rest = panel.split("<b>LARPING</b><span>", 1)
    note, rest = rest.split("</span>", 1)
    # Under the quote: the tab's name, or on Kingdom Larps how many are unplayed.
    under = tab
    if tab == KH_TAB:
        under = note.replace(" of ", " out of ").replace(" still ", " ")
    choices = [(f"\u201c{q}\u201d", CAPTIONS.get(q, under)) for q in QUOTES[tab]]
    data = html.escape(json.dumps(choices))
    quote, caption = (html.escape(text, quote=False) for text in choices[0])
    return f'{head}<b data-quotes="{data}">{quote}</b><span>{caption}</span>{rest}'


# Icons for the "Ways to larp" tiles.
CAST_ICON = ('<svg viewBox="0 0 40 32" aria-hidden="true"><path d="M2 9V3h36v26H24"/>'
             '<path d="M2 15a14 14 0 0 1 14 14M2 22a7 7 0 0 1 7 7M2 28v1h1"/></svg>')
TV_ICON = ('<svg viewBox="0 0 40 32" aria-hidden="true"><path d="M2 3h36v21H2z"/>'
           '<path d="M12 30h16M20 24v6"/></svg>')


TV_TAB = "Larp on a TV"
CONTROLLER = (
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwYIDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMU"
    "FRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQU"
    "FBQUFBQUFBT/wAARCAEKAWgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUF"
    "BAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVW"
    "V1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi"
    "4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAEC"
    "AxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVm"
    "Z2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq"
    "8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD9U6KKKACiiigAooooAKKK8G+OP7ZHgP4KyTafJeLrWvRj57C0kUJb/wDXaU/LH/u8t/s4"
    "5oA94qOe5htYjJNKkMY6vIwUD8TX5t+IP+Cgnirx1O8Ol6hFoNgxx/xK7cFyPTzZQWP1VVPoao6T4+g12UXOqWev+JLg8+dfzu4/"
    "77mbIH0FAH6LXHxD8L2jbZfEWlo3p9rjz/OnWnj7w1fyBLfX9Nlc9FW6TJ/Wvhiy8c2dptMHgzTIT63d87H8lAFU/EPiCbxDGq+R"
    "o+mJg5W1tpJGP4s+P0oA/REMGAIIIPIIozX57+A/Gnir4e2s9po3jfVILSZg32Z4YZ4ojz/q1lR9nuFwDW/L8W/G15J++8c60wP/"
    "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"
    "hWKNR7KoArVooAKKKKACiiigD//Z"
)
TV_PAGE = """<div class="tv">
<section class="tv-hero">
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/e382ec72f1ee14645c4545f2f1af3106.webm" autoplay muted loop playsinline></video>
<div><h2>Larp from the sofa</h2>
<p>Big screen, controller in hand, forty mods installed and not one hour played.</p></div>
</section>
<section class="tv-product">
<figure class="pad"><img src="data:image/jpeg;base64,CONTROLLER_IMAGE" alt="Steam Controller"><b id="tv-word">LARPING</b></figure>
<div class="tv-specs"><h3>Steam Controller <span>£85</span></h3>
<ul>
<li>Magnetic thumbsticks (TMR)</li>
<li>Full set of inputs to not use across your whole Steam library</li>
<li>4x haptic motors for high definition rumble</li>
<li>8.39 Wh battery; 35+ hours of modding on a single charge</li>
<li>Steam Controller Puck (USB cable included) enables plug-and-play low-latency wireless connection &amp; easy magnetic charging</li>
</ul></div>
<div class="tv-buy"><button type="button" onclick="const w = document.getElementById('tv-word'); w.textContent = w.textContent === 'LARPING' ? 'STILL LARPING' : 'LARPING';">Press A to start playing</button>
<p>Estimated first playthrough:<br>2027</p></div>
</section>
<section class="tv-mod">
<div class="tv-mod-text"><h3>Mod your whole Steam library</h3>
<p>Built for Steam, and ideal for never leaving the mod manager.</p>
<video class="tv-tutorial" src="crossworlds_modding.webm" autoplay muted loop controls playsinline></video></div>
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/1895a1a7ba078f58607b858ac80b4832.webm" autoplay muted loop playsinline></video>
</section>
<section>
<h3>Mod it without getting up</h3>
<div class="tv-cols">
<div><h4>1. Open Big Picture Mode</h4><p>Steam's TV layout, built to be driven with a controller. Start it from the View menu on your PC.</p></div>
<div><h4>2. Subscribe on the Workshop</h4><p>For games that support it, open the game's Workshop and subscribe. Steam downloads the mods for you.</p></div>
<div><h4>3. Set up the controls</h4><p>In the game's controller settings, Steam Input lets you put keyboard keys on buttons, handy for mod menus.</p></div>
</div>
<p>Mods from outside the Workshop usually need a mod manager. Steam's desktop controller layout can move the mouse for that, though a keyboard is less painful. Back up your saves first.</p>
</section>
<section>
<h3>Are you TV larping?</h3>
<table>
<tr><th>You say</th><th>What happened</th></tr>
<tr><td>"It's perfect on the big screen"</td><td>You saw the title screen</td></tr>
<tr><td>"I've got it modded just right"</td><td>Three hours of load order, no game</td></tr>
<tr><td>"Controller support is great"</td><td>You tested one jump</td></tr>
<tr><td>"I'll start it tonight"</td><td>You watched something else on the TV</td></tr>
</table>
</section>
</div>"""


def ways_to_larp(tv):
    """Steam's "Ways to Play" menu, larp edition. tv: index of the TV page's tab."""
    tiles = (f'<div class="tile">{CAST_ICON}<span>Remote Larp</span></div>'
             f'<button type="button" class="tile" data-tab="t{tv}">{TV_ICON}<span>{TV_TAB}</span></button>')
    return (f'<div class="drop ways" data-tabs="t{tv}"><button type="button" onclick="this.focus()">Ways to Larp <i>⌄</i></button>'
            f'<div class="menu"><h4>Ways to larp games</h4><div class="tiles">{tiles}</div></div></div>')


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
             + button(names.index(GOLD_TAB), "LARP", "gold") + drop("Quotes", quotes)
             + button(names.index(KH_TAB), KH_TAB)
             + button(names.index("Hours watch"), "Hours watch"))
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
            f'</div></div><a href="{link}">{icon}</a></div></div></header>'
            f'<div class="subbar"><div>{ways_to_larp(names.index(TV_TAB))}</div></div>')


def paid_prices(tabs, saved):
    """{game: price paid} for every game on the page, each counted once."""
    paid = {}
    for _, _, _, prices, _ in tabs:
        for title, price in (prices or {}).items():
            if price is not None:
                paid.setdefault(normalise(title), price)
    return paid


def write_report(tabs, added, changes, when, profile=None, art=None, saved=None):
    """Save an HTML page with one tab per list. tabs: (name, results, missing, prices)."""
    buttons = "".join(
        f'<input type="radio" name="tab" id="t{i}"{" checked" if i == 0 else ""}>'
        f'<label for="t{i}" class="{"gold" if name == GOLD_TAB else ""}">{html.escape(name)}</label>'
        for i, (name, _, _, _, _) in enumerate(tabs))
    panels = "".join(f'<div class="panel" id="p{i}">{with_quote(section(r, m, c, d, MIN_MINUTES.get(n, 6), art, n not in HOURS_ONLY), n)}</div>'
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
    hours = new + 1
    buttons += f'<input type="radio" name="tab" id="t{hours}"><label for="t{hours}">Hours watch</label>'
    panels += f'<div class="panel" id="p{hours}">{hours_panel(changes)}</div>'
    tv = hours + 1
    buttons += f'<input type="radio" name="tab" id="t{tv}"><label for="t{tv}">{TV_TAB}</label>'
    panels += f'<div class="panel" id="p{tv}">{TV_PAGE.replace("CONTROLLER_IMAGE", CONTROLLER)}</div>'
    show = "".join(f"#t{i}:checked ~ #p{i} {{ display: block; }}\n" for i in range(tv + 1))
    on = f':root[data-skin="steam"]:has(#t{tv}:checked)'
    show += (f'{on}, {on} body {{ background: #e0d8d8; }}\n'
             f'{on} main {{ padding-top: 0; }}\n'
             f'{on} .updated {{ color: #222; }}\n')
    bar = steam_bar([t[0] for t in tabs] + ["New to library", "Hours watch", TV_TAB], profile or {},
                    money(sum(paid.values())) if paid else "")
    REPORT_FILE.write_text(f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LARP Detector</title>
<link rel="stylesheet" href="https://store.fastly.steamstatic.com/public/shared/css/motiva_sans.css">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;700;900&display=swap">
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
.updated {{ text-align: center; font-size: 12px; opacity: .6; margin: 2rem 0 0; }}
[data-skin="steam"] .skin {{ position: absolute; top: 22px; right: 0; margin: 0; }}
.topbar > div {{ position: relative; box-sizing: border-box; max-width: 940px; min-height: 104px; padding: 25px 0 19px; grid-template-columns: auto 1fr; gap: 31px; }}
.logo img {{ display: block; position: relative; top: -3px; height: 44px; width: auto; }}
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
.drop.ways {{ position: static; }}
.subbar {{ display: none; position: relative; z-index: 2; background: #1b2430; }}
[data-skin="steam"] .subbar {{ display: block; }}
.subbar > div {{ position: relative; max-width: 940px; margin: auto; padding: 0 1rem; }}
.ways > button {{ font: 500 14px "Motiva Sans", Figtree, Arial, sans-serif; color: #fff; background: none; border: 0; border-bottom: 2px solid transparent; margin: 12px 0; padding: 2px 0; cursor: pointer; }}
.ways > button i {{ font-style: normal; margin-left: 4px; }}
.ways::after {{ content: ""; position: absolute; left: 0; bottom: 0; width: 12rem; height: 14px; display: none; }}
.ways:hover::after {{ display: block; }}
.ways:hover > button, .ways:focus-within > button {{ color: #1a9fff; border-bottom-color: #1a9fff; }}
.ways .menu {{ left: 0; right: 0; top: 100%; box-sizing: border-box; padding: 4px 1rem 20px; background: #1b2430; }}
.ways h4 {{ margin: 0 0 8px; font-size: 12px; text-transform: uppercase; color: #7a828c; }}
@media (min-width: 1216px) {{ .subbar > div {{ max-width: 1200px; }} }}
.tiles {{ display: flex; flex-wrap: wrap; gap: 4px; }}
.tile {{ flex: 1; min-width: 11rem; display: flex; align-items: center; justify-content: center; gap: 12px; height: 86px; border-radius: 2px; background: linear-gradient(#42a4dd, #4272d1); color: #fff; font-weight: 700; font-size: 14px; text-transform: uppercase; }}
.ways .menu button.tile {{ display: flex; align-items: center; gap: 12px; width: auto; height: 86px; padding: 0; justify-content: center; background: linear-gradient(#42a4dd, #4272d1); color: #fff; font-weight: 700; font-size: 14px; text-transform: uppercase; cursor: pointer; }}
.ways .menu button.tile:focus-visible {{ outline: 2px solid #fff; outline-offset: -4px; }}
.tv {{ background: #0f1722; color: #c7d5e0; text-align: center; }}
.tv section {{ padding: 2rem 1rem; }}
.tv h2 {{ margin: 0; color: #fff; font-size: clamp(2rem, 7vw, 3.5rem); }}
.tv h3 {{ color: #fff; font-size: 1.5rem; margin-top: 0; }}
.tv .tv-hero {{ position: relative; padding: 0; min-height: 22rem; aspect-ratio: 16 / 9; max-height: 75vh; width: 100%; overflow: hidden; background: #111; }}
.tv-hero video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
.tv-hero > div {{ position: absolute; inset: auto 0 0; padding: 6rem 1rem 3rem; color: #fff; background: linear-gradient(transparent, #000d); }}
.tv-hero p {{ margin: .4rem 0 0; }}
.tv .tv-product {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 2rem 4rem; background: #fff; color: #000; }}
.pad {{ flex: 0 1 360px; margin: 0; }}
.pad img {{ display: block; width: 100%; height: auto; }}
.pad b {{ font-size: 1.5rem; font-weight: 900; }}
.tv-specs {{ flex: 1; min-width: 16rem; max-width: 26rem; text-align: left; }}
.tv .tv-specs h3 {{ color: #000; font-size: 1.8rem; margin: 0; }}
.tv-specs span {{ font-weight: 400; margin-left: .5rem; }}
.tv-specs li {{ margin: .5rem 0; }}
.tv-buy {{ flex-basis: 100%; }}
.tv-buy button {{ font: inherit; font-weight: 700; color: #fff; background: #000; border: 0; border-radius: 2rem; padding: .7rem 1.6rem; cursor: pointer; }}
.tv-buy p {{ font-size: .8rem; }}
.tv .tv-mod {{ display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); align-items: center; gap: 1.5rem; padding: 3rem 1.5rem; background: #404040; color: #fff; text-align: left; }}
.tv .tv-mod h3 {{ font-size: 2rem; margin: 0; }}
.tv-mod video {{ display: block; width: 100%; height: auto; }}
.tv-mod .tv-tutorial {{ margin-top: 1.5rem; }}
@media (max-width: 600px) {{ .tv .tv-mod {{ grid-template-columns: minmax(0, 1fr); }} }}
.tv-cols {{ display: flex; flex-wrap: wrap; gap: 1rem; text-align: left; }}
.tv-cols > div {{ flex: 1; min-width: 14rem; border-top: 3px solid #1a9fff; }}
.tv h4 {{ color: #fff; margin: .8rem 0 0; }}
.tv table {{ text-align: left; }}
.tv th, .tv td {{ text-align: left; }}
.tv td {{ background: #16202d; }}
[data-skin="steam"] .tv h2 {{ font-size: clamp(2rem, 5vw, 50px); font-weight: 900; }}
[data-skin="steam"] .tv-hero p {{ font-size: 18px; }}
[data-skin="steam"] .tv .tv-specs h3 {{ font-size: 34px; font-weight: 900; margin-bottom: 20px; }}
[data-skin="steam"] .tv-specs ul {{ font-size: 15px; line-height: 19px; padding-left: 18px; }}
[data-skin="steam"] .tv-specs li {{ margin: 0 0 6px; }}
[data-skin="steam"] .tv-buy button {{ font-size: 15px; line-height: 20px; padding: 8px 24px; }}
.tile:hover {{ filter: brightness(1.15); }}
.tile svg {{ width: 40px; height: 32px; fill: none; stroke: currentColor; stroke-width: 3.5; }}
.who {{ text-align: right; }}
.who small {{ display: block; font-size: 12px; color: #8f98a0; }}
.summary {{ padding: 0 10px; margin-bottom: 14px; }}
.head {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: .25rem 1rem; }}
.total {{ display: flex; justify-content: flex-end; align-items: center; gap: 8px; margin: 10px 0 0; }}
.total small {{ color: #8f98a0; }}
.bighours {{ font-size: clamp(3rem, 12vw, 5rem); font-weight: 700; line-height: 1.1; text-align: center; margin: .5rem 0; }}
.panel {{ display: none; }}
#title:has(~ input:last-of-type:checked) {{ display: none; }}
{show}</style>
{bar}
<main>
<p class="skin"><label>Skin <select id="skin">
<option value="">Default</option><option value="steam">Steam-style</option>
</select></label></p>
<h1 id="title">LARP Detector</h1>
{buttons}{panels}
<p class="updated">{when.replace("T", " ")}</p>
</main>
<script>
// In the Steam skin the logo names the app, so the heading names the open tab.
function setTitle() {{
  const tab = document.querySelector("input[name=tab]:checked");
  document.getElementById("title").textContent =
    document.documentElement.dataset.skin === "steam" ? tab.nextElementSibling.textContent : "LARP Detector";
}}
// The open tab is kept in the address, so a refresh stays on it.
function tabHash(radio) {{
  return "#tab=" + encodeURIComponent(radio.nextElementSibling.textContent);
}}
function rememberTab() {{
  history.replaceState(null, "", tabHash(document.querySelector("input[name=tab]:checked")));
}}
for (const radio of document.querySelectorAll("input[name=tab]")) {{
  if (tabHash(radio) === location.hash) radio.checked = true;
}}
for (const button of document.querySelectorAll("[data-tab]")) {{
  button.onclick = () => {{
    document.getElementById(button.dataset.tab).checked = true;
    button.blur();
    setTitle();
    rememberTab();
  }};
}}
document.addEventListener("keydown", e => {{ if (e.key === "Escape") document.activeElement.blur(); }});
for (const radio of document.querySelectorAll("input[name=tab]")) radio.addEventListener("change", () => {{ setTitle(); rememberTab(); }});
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
  const [quote, caption] = quotes[Math.floor(Math.random() * quotes.length)];
  el.textContent = quote;
  el.nextElementSibling.textContent = caption;
}}
</script>
""", encoding="utf-8")


def main():
    key = os.environ.get("STEAM_API_KEY")
    if not key:
        sys.exit("Set the STEAM_API_KEY environment variable first.")

    print("=== LARP DETECTOR ===")
    owned, profile, steamid = fetch_library(key)
    kingdom = kingdom_hearts(key, steamid, owned)
    library = {normalise(g.get("name", "")): g for g in owned}
    previous = previous_minutes()
    now = datetime.now().isoformat(timespec="seconds")
    rows, tabs, art = {}, [], {}
    previous_check = last_check()  # read before this run is logged
    saved = saved_prices()
    dates = saved_dates()

    for tab, titles in TABS.items():
        results, missing, prices = [], [], {}
        bought = {}
        print(f"\n{tab}\n{'Game':<64}{'Hours':>8}{'Since last':>12}")
        for title in titles:
            key_ = (tab, title)
            text = saved.setdefault(key_, "")
            prices[title] = to_number(text)
            if not dates.get(key_):
                dates[key_] = DEFAULT_DATES.get(tab, "")
            bought[title] = age(dates[key_])
            if tab == KH_TAB:
                entry = kingdom.get(title)
            else:
                names = [title] + ALIASES.get(title, [])
                game = next((library[normalise(n)] for n in names
                             if normalise(n) in library), None)
                entry = game and (game["appid"], game["appid"], game.get("playtime_forever", 0),
                                  game.get("playtime_2weeks", 0))
            if entry is None:
                missing.append(title)
                continue
            appid, store_id, minutes, recent = entry
            change = f"{(minutes - previous[appid]) / 60:+.1f}" if appid in previous else "new"
            print(f"{title:<64}{minutes / 60:>8.1f}{change:>12}")
            # Keyed by appid so a game on both tabs is logged once.
            rows[appid] = {"timestamp": now, "game": title, "appid": appid, "minutes": minutes}
            results.append((title, minutes, change))
            art[title] = (store_id, recent)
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
    changes = track_hours(owned, now, previous_check, profile)
    write_report(tabs, added, changes, now, profile, art, saved)
    webbrowser.open(REPORT_FILE.resolve().as_uri())


if __name__ == "__main__":
    main()
