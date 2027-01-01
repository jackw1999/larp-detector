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
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/e382ec72f1ee14645c4545f2f1af3106.webm" muted loop playsinline preload="metadata"></video>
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
<p>Built for Steam, and ideal for never leaving the mod manager.</p></div>
<video src="crossworlds_controller_clean.mp4" muted loop playsinline preload="metadata"></video>
</section>
<style>
.more{background:#fff;color:#000;text-align:left;font-size:16px;line-height:23px}
.more video,.more>video{display:block;width:100%;height:auto}
.tv .more h3{color:inherit;font-size:46px;line-height:1.15;font-weight:900;margin:0 0 40px}
.tv .more h4{color:inherit;font-size:23px;line-height:28px;font-weight:900;margin:16px 0 6px}
.more p{margin:0}.more .w,.pink,.kraft,.blue,.specs{padding:64px}
.g2,.g3,.g4{display:grid;gap:64px;grid-template-columns:repeat(3,minmax(0,1fr))}
.g2{grid-template-columns:repeat(2,minmax(0,1fr))}.g4{grid-template-columns:repeat(4,minmax(0,1fr));gap:24px;margin-top:80px}
.split{display:grid;grid-template-columns:3fr 2fr;gap:32px;align-items:center;margin-bottom:64px}
.pink{background:#e0d8d8;color:#0e141b}.icons img{width:200px;height:200px;object-fit:contain;object-position:left bottom}
.more .dark{background:#23262b;color:#fff;padding:64px;margin:0;grid-template-columns:2fr 3fr}.dark img{width:100%}
.more .mid,.kraft,.blue{text-align:center}
.kraft{background:#ceae8e;color:#111}.kraft h3,.tv .more .kraft h3{color:#fff;max-width:600px;margin:0 auto 32px}
.kraft>p{max-width:600px;margin:auto}.g4 img{max-width:100%}
.pill{display:inline-block;background:#fff;color:#000;border-radius:2rem;padding:8px 22px;font-weight:700;font-size:14px;margin-top:12px}
.blue{background:#1a9fff;color:#0e141b}.tv .more .blue h3{font-size:34px;margin:0}.blue u{color:#fff}
.specs{background:#1b1b1b;color:#fff}.specs>img{display:block;width:100%;max-width:970px;margin:0 auto 80px}
.specs dl{display:grid;grid-template-columns:1fr 2fr;margin:0 0 40px}
.specs dt,.specs dd{border-top:1px solid #67707b;padding:16px 0;margin:0}.specs dt{color:#67707b;font-weight:700}
@media(max-width:700px){.g2,.g3,.split,.more .dark{grid-template-columns:minmax(0,1fr)}.g4{grid-template-columns:1fr 1fr}.more .w,.pink,.kraft,.blue,.specs,.more .dark{padding:24px}.tv .more h3{font-size:30px}}
</style>
<div class="more">
<video src="crossworlds_monitor.mp4" muted loop playsinline preload="metadata"></video>
<div class="w"><h3>Defining features of Steam Controller</h3>
<div class="split"><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/8d8da0aabee7012eb746a50facf19273.webm" muted loop playsinline preload="metadata"></video><div><h4>Plug and never play with the Steam Controller Puck</h4><p>One puck, two jobs: it connects your controller and it charges it. Either way, it stays fully charged, because nobody has used it.</p></div></div>
<div class="g3"><div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/7ea20922c968a43ad82b06fdfd0b8f03.webm" muted loop playsinline preload="metadata"></video><h4>Next-generation untouched thumbsticks</h4><p>Magnetic TMR sticks built for long-term reliability. Yours will last forever at this rate.</p></div>
<div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/f3f90f329870658293d420476116f550.webm" muted loop playsinline preload="metadata"></video><h4>High definition rumble</h4><p>Powerful motors for immersive haptics, felt mostly while testing that the mods loaded.</p></div>
<div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/ab0ed462f1605c13f55fb41e15d00d1a.webm" muted loop playsinline preload="metadata"></video><h4>Grip-enabled gyro</h4><p>Grip Sense turns on gyro aiming when you hold it. Not that you'll need it.</p></div>
</div></div>
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/12676aa9b73284ccb1405b7c4cae6306.webm" muted loop playsinline preload="metadata"></video>
<div class="pink"><h3>Plus, all the inputs you'd ignore</h3><div class="g3 icons"><div><img src="data:image/jpeg;base64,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" alt=""><h4>Control &amp; comfort</h4><p>Comfortable for extended play, or for extended menu browsing.</p></div>
<div><img src="data:image/jpeg;base64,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" alt=""><h4>Trackpads</h4><p>Make a config tweak here and there. Then never touch the game again.</p></div>
<div><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBAUEBAYFBQUGBgYHCQ4JCQgICRINDQoOFRIWFhUSFBQXGiEcFxgfGRQUHScdHyIjJSUlFhwpLCgkKyEkJST/2wBDAQYGBgkICREJCREkGBQYJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCT/wAARCACsAMgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD3iiiikahRRRQAUUUUAFFFFABRRRQAUdK5nxr8RfDvgK08/Wb1VlYfu7WL5ppPovp7nA96+ZfiJ8dPEXjjzLO2Y6VpLZU20LndKv8A00bv9BgfWmotkymkfX6srqGUhlIyCOhFLXhfh79pzwvZaXZWN5perxvbwRxF41jdSVUDP3ge1dRp37RPw+vmVZNSubMtx/pFs4A+pXIo5WCmu56ZRWZpHibRNfQPpWr2F8CM/wCjzq5H1AORWnSKCiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigDwT4rfs9XesXl1r3hu9mubqZvMls7uUsWP+w5/k359BXz1qOmXukXktlqFrNa3MR2vFKhVlP0NfoBXNeNPh54e8eWfkazZBpFB8u5i+WaL6N/Q5HtVxnbczlTvsfHUnw88Xx26XJ8M6w0Eih1kS0dlKkZByBWLc2V1ZOUubaaBgcYkQqf1r7806yXTtPtrJGLrbxJEGPUhQBn9KLvT7O/jMV3aW9xGwwVljDA/gaOcXsj8/4Z5beRZYZHjdTlWRiCD6g16L4V+Pvjbw1Iiz6h/a9qvBhvvnOPZ/vZ+pP0r3/wARfATwJ4gEjLpf9mTv/wAtbFvLwf8Ad5X9K8b8Y/s0eI9ERrnQbiPWrcdYwPLmUf7pOG/A59qrmT3J5JR2PWfA37QHhbxcYrS9c6NqLnaIrlv3bn/Zk6fnj8a9OBDAEEEHkEV+fd1aXFhcyW11BLbzxMVeORSrKR1BB6GvRPhv8ctf8DPFZ3TvqmkA4NtK3zxj/pmx6fQ8fTrUuHYcanc+waKxPCPjLRfG+lLqWi3azRcCSM8SQt/dZex/yK26g2CiiigAooooAKKKKACiiigArnvHXjjTPAGgyavqe91DCOKGP78rnoo/InJ9K6GvPPjf4CvfHvhAW+msDe2Uv2mKInAmwpBXPY88ULfUUr20MvwJ+0NoPjHWF0m6spdInmOIHmlDxyN2XOBhj29fWvV6/PqaGexuXhmSSC4hcqyMCrIwPQ+hBr6S+B3xvXWVg8MeJbgC/UBLW8kP/HwOyOT/AB+h7/Xrco9jOFS+jPc6KK8t+Ivx90DwYZbDTdur6qoIKRt+6ib/AG27n2HP0qErmraW56kSAMk4A71x2vfF7wP4cLpe+IbRpUyDFb5mbPp8gOD9cV8qeMPir4s8bSP/AGlqksdseBaW5McQHoQPvfjmuRALHABJNaKHcxdXsfT99+1R4ZhcrZ6NqtyB0Z9kYP6ms1v2sbPPy+Fbgj3vAP8A2SvEdO8AeLNWVXsvDuqzo3Rltn2n8SMVsp8EviE67h4Zuse8kYP5FqOVC55s9etf2rdFcgXXh3UIh3McyP8AzxXW6F+0D4C1sBX1OTTpT/yzvYin/jwyv618z3vwp8caeCZ/C+pgDqY4i4/8dzXM3Vnc2MzQ3dvNbyr1SVCrD8DRyJh7SS3Pv2w1Gy1W2S6sLuC7t3+7LBIHU/iKsV8D6H4m1nwzdC60fU7qxlBBzDIQG+o6Eexr3TwD+07veOx8ZW6qCQov7ZOB7ug/mv5UnBlxqJ7nrXjf4aeHPH1r5erWYFwo/d3cOEmj/wCBdx7HIr5Y+JHwj1z4dXPmXC/bNMc4ivYl+XP91h/C36Hsa+yNP1Gz1azivbC5huraUbkliYMrD6inX1ja6naS2d7bx3FtMpSSKRdysD2IqVJoqUEz4Y8I+MdY8EavHqmjXJhlXh0PKSr3Vh3H8u2K+wfhx8SNK+I2jC8siIbuLAurRmy0LfXup7H+tfPXxm+C03gWZtZ0ZZJ9ClbkHlrRj0Vj1Kns34HsTwPhHxbqfgvXLfWNKm2TRHDIfuyp3Rh3B/8Ar1o0pK6MlJxdmfeFFYHgfxlp/jvw9b6zpzYV/lliJ+aGQdVP+eQQa36yNwooooAKKKKACiiigAooooA8f+NnwVj8YQya9oUSR61EuZIhgC7Uf+z+h79D2r5Zkjns7ho5EkhnibDKwKsjA9/Qiv0Gr5F/aF1fw9qvjmRdEtlW4t1MV9cpws8oPp3KjgnufpmtIPoY1Ircq6n8ePF+qeEoPD7XXksgKTXsZImnTspPb3I5P558+t7ae9uEt7eKSeaRtqRxqWZj6ADrVzw94f1LxRq1vpOlWzXF3O2FUdAO5J7AdzX1z8L/AIQaR8O7NJ2RLzWXX97eMv3MjlYx/Cvv1Pf0DbUSYpyPJ/Af7Muo6miXviu6bToGAZbSDBmP+8ei/Tk/Svc/DXw38KeEkj/snRbWKVBxO6+ZKT672ya6Wis22zZQSCiiikUFZ+r+H9J1+DyNV020vo+yzxB8fTPStCigDxHxr+zHo2pJLdeF7l9MuTyttKS8DH0B+8v6/SvnzxT4P1vwZqLafrdjJbSj7rHlJB6qw4Ir7xrJ8TeFtI8X6XJpms2cd1bvyNw+aNsfeU9QfcVSm1uZypp7Hx98Ofinrfw6vw9pI1xp7tmexkb5H9x/db3H45r688IeMNJ8b6LFq2kT+ZE/Do3DxN3Vh2P8+or5M+Knwo1H4b6kDlrrSbhsW93jv/ccDow/XqO4FD4a/EPUPh14gS/ti0lpKQl3bZ4mT/4oZJB/oTVNJ6oiMnF2Z9r3lpBf2s1pdRJNBMhjkjcZV1IwQa+O/jH8MJfh1r+bYM+j3hL2kh5KesbH1Hb1H419e6LrNl4h0q11XTphNa3UYkjceh7H0I6EVmeO/B9n458M3ei3gA81d0MmOYpR91h/noSKmLszWUeZHyr8G/iRJ8PvE6NcSN/ZN6RFeJgnaO0gHqv8ia+yI5EmjWSNldHAZWU5BB6EV8B6xpV3oWqXWmX0RiurWVopEPYg4/L3r6f/AGcfHh8ReGH0G8mZ77SQFQueXgP3f++fu/TbTmupFOXQ9foooqDUKKKKACiiigAooooA85+OPxCPgXwm0dnKq6rqO6G255RcfPIPoCMe5FfH0cctzMsUatJLIwVVHJYk8Cu7+OHi9/F3j++ZHBs7AmztwDxhT8zfi2T9MV1P7NPgVdc8QzeJLyNXtdLIWFWGQ05HB/4COfqVrVe6rnPJ80rHr/wa+F0Hw+0FZrqNW1q9QNdSdfLHURr7Dv6n8K6/xR4m07whodzrOqSmO2t1yQvLOTwFUdyTWrXg/wC1ddyx6NoFopIiluJZHHYlVUD/ANCNZrVmz91aHKa9+1B4ovLpv7HsrDT7UH5RIhlkI9yTj8hVjQv2ptftXC61pFjfRd2gLQv/AFB/IV5X4M8LT+NPE1loNtcw20t2XCyy52gqjNzj124/Guu8Sfs/eOfD8qiGwTVoWIAlsW34J9VIDD64x71paOxipS3PozwR8XvCvjzZDp979nvmGTZXOElz329m/Amu1ryf4RfA6y8ExxavrKx3euEbl7x2mR0X1b/a/L1Pa+N/HuieAdLN/q9xtZgfJt05knYdlH5c9BWbSvobJu15HQySJDG0kjqiKMszHAA9Sa8o8Z/tHeFvDjvbaSr65dqcEwNthU+79/wBHvXhXxF+MXiD4gzvDJKbHSg2Y7KFsAjsXP8AEf09BXG6ZpV9rV7HY6baT3lzKcJFChZm/AVah3M5VOx6rqX7T3jO6mLWVvpdjFn5UWEyNj3LHn8AK6nwB+01Le6hBp/i20toY5mCC+twVCE9C6knj3HT0rjtO/Zv8XT6TNqWpTWGlpHG0nkzOWkwBnkKCB+deU07Jk80luffGvaFp3inRrjStShW4s7pNrD9QwPYg4INfFXxC8EXvgDxNcaPd5eMfvLebtNEfut9ex9wa+u/hTqE+qfDnw/dXJLStZojMerbflBP1AzXOfH7wKni3wZLfwRg6hpIa4iOOXjx86fkM/Vfeoi7OxpOPMrnmX7NXxDbS9Xbwlfyj7JfEval2/1c2OVHswH5getfTdfn3aXc1hdw3du5jmgkWSNx1Vgcg/nX3R4I8Sx+L/Cmma4iqpu4QzqvRXHDgfRgRTmuoqUuh4Z+1D4LW1vbLxZaxELc4tbvA43gZRj9QCP+AivNPhL4tbwZ4603UGm8q1kf7PdZPBic4JP0OG/4DX1r8R/DX/CXeCdW0hVDTTQFoc/89F+Zf1Ar4bYFGKkYIOCD2px1ViZq0rn6Eg5GRRXI/CfxF/wlHw+0bUGfdKIBBNk870+U5+uM/jXXVmbp3CiiigAooooAKwPHuuHw14M1jVlfZJbWrtG3o5GF/wDHiK368o/aW1J7L4btbIcfbLyKJvdRl/5qKFuKTsj5NdizFiSSeSTX2t8H/Da+F/h5pFoYRFPNCLqfjBMj/Mc+4GB+FfHfhrTxq3iLS9PYZF1dxQkeoZwP6197AYAA7Vc30MqS6i15F+0x4dl1fwLFqUC7m0u4Erjv5bDaT+ZX8M167VXVdMttZ026029j8y2uomhkX1Vhg1CdmatXVj4S8N63L4b8QafrEAJeznSYAHG4A8j8RkV92aTqlrremWup2UnmW11EssbeqkZr4b8aeFrvwZ4lvtEvFbdbyHY5HEkZ5Vh9RivZ/wBmr4krHu8F6nMRuJk093PAPVov6j8fatJK6uZU3Z2Z6d8Uvitpnw403DbbrVp1JtrQH/x9/RQfz6DuR8ieJvE2q+LtWm1XWLt7i5lPfhUHZVHYD0r2D9o34aXlnqcnjKxM1xZ3JVbtWO4274wCP9g4A9j9RVP4L/A2TxOYfEHiSJo9JBDQWx4a69z6J/P6URslcJXk7HNfDD4Max8Q5Vu5N1hoyt89268yc8rGO59+g/Svqbwf4D0DwNYC00WxSEkfvJ2+aWU+rN1P06VuW9vDaQR29vEkMMShEjQYVVHQAdhRcXEVpBJcTyLFDEpd3Y4CqBkkmocmzSMFE88+PXjBfCvgC7hilVL3VAbOFc/NtYfvGH0XIz2JFfIFrbS3lzFbQI0ksziNFUZLMTgAV2nxf+IL/ELxXLdxMRptqDBZoRj5M8uR6sefpgdq6f8AZv8AAjeIPFJ8QXUf+g6SQyEjh5z90f8AAfvfXb61ovdRjJ80rI+mPDGkLoHhzTNJQDFnaxwcdyqgE/ic1pOqupRgGVhgg9CKWisjoPhj4jeHR4U8b6xpCIUiguCYh6Rt8yf+OsK90/ZW117nw/q+iySFvsc6zxgn7qyDBA9srn8a479qTTVtvGthfKoH2uyAYjuyMw/kRVb9mLUWtPiFNa7jsvLGRCvqylWB/IH861esTBaTPq3rXw58TtDPh3x9runFdqJdvJGPSN/nX/x1hX3HXyT+0raC3+JksoGPtFpDJ+QK/wDstTDcuqtD0f8AZW1X7R4X1bSy2WtLtZQPRZF/xQ17fXzL+ypetH4n1mzz8s1mshHurgD/ANDNfTVTLcdN+6FFFFIsKKKKACvE/wBqlyPCOkr2N9z/AN+2r2yvGv2pLYyeB7CfHEV+oP4o/wDhTjuTPY8F+FUSzfEjw2rDIGoQt+IYEfyr7fr4W+Hl39g8eeHrknCx6jAW+nmDP6V901UyaWwUUUVBoeT/AB9+GR8ZaENY0yENq+nITtXrPD1Ke5HUfiO9fKVvcTWNzHcwSNFPC4dHU4KMDkEe4Nfd2g+K9H8TPfR6XeJcPYTtbTqOqOP6eh6HFeA/tAfCBtMnm8XaFATZytuvoEH+pcn/AFgH90nr6E+h4uL6MyqRvqj034TfEmw+KHhx7DU1hfU4YvLvbaRRtnU8bwvdT3HYn6V6OiLGioihVUYAAwAK+B/D3iDUfC+r2+raVcNb3Vu25WHQjuCO4I4Ir7D+GHxQ0z4j6SJYitvqUCj7VaE8of7y+qn9OhpSjYcJ30Z21fOX7QfxcW8aXwfoVxmFDi/uI2++R/yyB9B3/L1ruv2gPGfiDwn4Yjj0S0mRLwmKfUU/5dx/dGOQzc8np256fJtvbz31zHbwRvNPM4REQZZ2J4AHc04R6iqS6F7w34c1DxZrdro+mQmW5uX2j0Ud2PoAOTX234L8J2Pgnw5aaJYDKQL88hGDK5+859yf6VyHwW+FEXw/0n7bqCI+uXiDzmwD5CdfLU/qT3P0Fd4uvaY+tvoa3kR1JIBctbg/MIycZ/OlKVyoRtqy/RRRUlnzp+1kgF34bf8AiKXIP4GP/GuI/Z6cr8UtLx/EkwP/AH7auu/auuw+uaDaA8xW0sh/4EwH/stcv+zjbNcfFCzcDIht5pD7Dbj+bCtF8Jg/jPrDWI7+bS7pNLnjt74xt5EkibkV8cbh3GetfFHxD8Ua94q8RSS+JEiTUbNfsbrHHs27Gbgj1yTX3HXzp+0z8PTDPH4z0+IlJNsN8qrwrdEkP1+6fovrUwepdRaHkngLxbrvhDXBc+HVja+ul+yqjx7925hgAeuQK+1vD6apHotmNalil1Lygbhol2pvPJAHoOn4V88fs0/Dz+0tRk8XahCGtrNjHZqw+/L3f/gI6e59q+l6JvUKa0uFFFFSaBRRRQAVwXxy0Y618MdZjVcyWyLdJ7bGBP8A47urvahvbOHULOezuEDwzxtFIp7qRgj8jQgaurH5/wBvcSWtxFcRHbJEwdT6EHIr718O6zD4i0HT9XtxiK9t0nUf3dwzj6jp+FfDXifQpvDPiHUdGuM+ZZztFkjG4A8H8Rg/jX0f+zL4xGreFp/DtxIpudLfdCM8tAxz+OGyPoRWk1pcxpuzsez1xvxc8Xf8IX4E1HUYpfLu5F+zWpHXzX4BHuBub/gNdlXg/wC1fdSJo2gWoJ8uS4lkb6qqgf8AoRqIrU1k7I8S8BeN9W8DeI4dV01mkZmCTwHpcITyp9/Q9jX27Af7Q0+Nrm1Mf2iIGS3lwSu4co3Y9cGvij4VwadP8QdEGrXUFrZRz+dJLO4RBsUuASeOSoH419MeKfj74J8NREQ3/wDa1z0ENj84+pf7oH4k+1VNamVN2Wp498avglN4Tml17w/C8uiud0sK8tZn+ZT37dDXluh67qPhrU4NU0q6e1u4DuR1/kR3B9DX2/4W8U6N470FNS0yVLi1mXZJE4G6Nsco69jz/wDrFeHfFv8AZ6lgebXPB0JkhOXm01eWU55MXqP9nt29A4y6MJQ6xO4+HHxi0D4naedE1uK3t9TlTypbSbBiuxjkpnr3+XqPfrWn4O+CfhnwX4iutbskkmlc/wCixzfMLQEchT3PueQOPUn45/e2s3G+KWNvdWUj+Rr2T4e/tI6toEcen+Jon1ayRQqXCkC4Qe5PD/jg+9Di+gRmvtHvnxJ8Zf8ACB+EbzW1tXuZI8RxoOm9jgFj2UGvkrw18QtT0v4g23i69uJLi4a433RJ5kjbh19B8vQdBgV9Ja18RPAPj7wXqliNesVF1aOvlXT+U6PtyvDY5DYPGeRXx/0oggqPVWP0HhmS4hSaNgySKGUjuCMin1ynwov5dS+HHh65myZDZJGSep2fLn8dtaXjHxJb+EfDOo63cldtrCWVWON79FX8WIH41nY2vpc+Vf2gdfGu/Eq+SNsw6eiWaH1KjLf+PMw/Cux/ZT0XzdY1rWmHEECWqfV23H/0AfnXh19ez6le3F7dOZJ7iRpZGP8AEzHJP5mvrv4A+Fx4b+HVnK6FbjUyb2TPo2Ag+m0KfxNaS0VjCGsrnpFU9Y0m013S7rS7+IS2t1GYpE9Qf61corM3M/w/oVl4Z0a00jT4/LtbSMRoO59SfcnJPua0KKKACiiigAooooAKKKKAPnT9p/wK0dxbeMLSIeXIFtrzaOQw+45+o+XPsteR/D/xjc+BPFNnrduC6xtsniz/AK2I/eX8uR7gV9s65o1l4h0i70rUIhLa3UZjkU+h7j3B5B9RXxN4/wDBN/4B8SXOj3qs0andbzlcCeI9GH8iOxBFaQd1YxqKzuj7b0fV7LXtMttT0+dZ7W5jEkbr3B/kfauA+PXgG78ceEUbTUMl/pshuIogOZVIwyj36EeuMd68X+CPxhfwNeDR9Ykd9DuHzu5JtHP8QHdT3H4j3+r7a5hvII7i3lSaGVQ6SIwKsD0II6ioa5WWmpI/PuaGW2leGaN45EJVkcYKkdQRS29vNdzLDbxSTSucKkalmY+gAr7t1fwV4a16f7RqmhadeTHgyywKXP1OM1NpHhfQtAJOlaPYWLEYLQQKjEe5AzV+0I9l5ng3wK+Gvj7RNYi1l5f7F02TAnt7kEtcp6eXng+jHBHv3+jaKKhu5rGNlY86+I3wR8PePA95Go0zViDi6hXiQ/8ATRejfXg+9fN3jL4Q+LfBMrte6c9zaDkXdqDJHj3wMr+IFfa1HWmpNEygmfnrmtjwr4U1XxlrEOlaTbPNNIwDNj5Yl7sx7AV9p3/w/wDCeqTNPeeHNKmlY5Z2tk3MfUnHNaOk6FpegwGDStOtLGInJW3iVAT6nA5quclUhvh7RofD2hafpFv/AKqyt0gU+u0AZ/HrXzj+0d8SE13VE8LaZMr2Vg++5dDkSTYxt+i5/Mn0ru/jh8Z4fC1rN4e0G4V9ZmXbNMh/49FPv/f9u3X0r5djjmvLhY41kmmlbAVQWZ2J/Uk0oR6sJy6I6f4XeCpfHfjKy0sA/ZVbz7p+yxKRn8Two9zX25HGkUaxxqERAFVQMAAdq8++C3w2X4feGgbtFOrX2JLpuP3f92MH0GefcmvQ6UndlU42QUUUVJYUUUUAFFFFABRRRQAUUUUAFcj8Svhzp3xG0M2V1iG8iy1rdBctE3p7qcDI/wAK66igGrnwX4n8Map4P1ibSdXtmguIj9VcdmU9wa7H4XfGrV/h662UytqGjM2WtWb5osnJaM9vp0Pt1r6e8c/D/RPiBpZsdXg+dATDcx8Swt6qfT2PBr5W+IXwd8ReAJpJpYGvtLB+S+gUlQO28dUP14960Uk9GYSi4u6Pq3wh4+8PeOLP7TouoRzMB88DfLLH/vL1/Hp710Nfn5ZX93pt0l1ZXM1tcRnKSwuUZT7EV6l4Y/aT8YaIFi1MW2swDj9+Nkv/AH2v9QaTh2KVVdT6xorxHS/2qfDs4A1PRdTtXPeApKo/Mqf0rdT9pHwA67jd3yH+61q2f0qeVl88e56jRXj2oftQeDLZSLS01a8fttiVF/Mtn9K4nxD+1Rq91G0WhaNbWJPHnXDmVh9BwM/XNHKwc4o+jtQ1Ky0m0kvNQuobW3jGXlmcKqj6mvn/AOJ/7SHnxy6V4LLorDbJqTrhv+2anp/vH8B3rxjxJ4y1/wAX3P2jW9Uubxh91HbCJ/uqOB+Apnhrwnrfi+/FhomnzXk3ViowqD1ZjwB9atQtuZuo3ojKkkkuJWkkZpJHJZmJyWJ7mrGl6ld6NqFvqFjM0F1bSCSKReqsOhr6q+FvwH0rwT5ep6uYtT1nGQxXMVvx/AD1P+0fwArz744fBE6KZ/E3hm3JsCS91aIM/Z/V1H9z1Hb6dHzLYnkaVz1b4SfFmx+I2l+VMY7bWrdR9ots4Dj++nqvr6H8CfQa+AtF1q/8PapBqemXMltd27bkkQ4I9j6g9CO4r6/+E3xWsfiRpWH2W2sWyj7TbA8H/bTnJUn8jx6ExKNjSE76M76iiipNAooooAKKKKACiiigAooooAKKKKACmyRpKjJIqujDBVhkEU6igDy7xl+zz4R8TtLc2Ub6Leyc77UDyifePp/3zivIfEf7NPjLSQZNMNprEWekMnlyAepV8D8ia+r6Kak0Q4Jnwzf/AA18Z6Zu+1eGNWQL1ZbZnUfioIrGfR9SjfY9hdK3oYmB/lX3/RVc5PsvM+DrHwV4m1M4svD+q3HvHauR+eK6vQ/gD4+1qVVfSBp0TdZr2UIF/wCAjLfpX2NRRzsFSR4Z4T/Zb0myYT+JdTl1Fx0t7YGKP8W+8fw217Jo2haX4esksdJsLeytkGBHCgUH3Pqfc81foqW2zRRS2CkdFkQo6hlYYIIyCKWikM+Z/jT8CZ9JuJPEHhSzknsZWLXFlCpZrcnJLIAPue3b6dKX7OXg7Xj42j1x7K4ttOtYpFeaVCiyMRgIM9eufbH0r6loquZ2sR7NXuFFFFSWFFFFABRRRQB//9k=" alt=""><h4>Motion control</h4><p>Aim more naturally at the 'Exit to Desktop' button.</p></div>
<div><img src="data:image/jpeg;base64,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" alt=""><h4>Grip Buttons</h4><p>Four buttons on the back, all waiting to be assigned.</p></div>
<div><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBAUEBAYFBQUGBgYHCQ4JCQgICRINDQoOFRIWFhUSFBQXGiEcFxgfGRQUHScdHyIjJSUlFhwpLCgkKyEkJST/2wBDAQYGBgkICREJCREkGBQYJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCT/wAARCADwAMgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD3iiiikahRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRVa61Oxsf+Pq9trf/AK6yqv8AM1TXxZ4ddtq69pTMOwu4yf50AatFV7bUbK8/49ry3n/65yK38jVigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiuP+IHxS8P/Dy13ajOZ711JhsoSDI/uf7q+5/DNAN2OvZlRSzEKoGSSeBXnni/47+DfCTvb/bW1O8Ucw2WHAPoX+6PzJHpXzr4++M/ifx48sE1ybDTH4FjbMQjD/bPV/x49q4OrUO5k6vY9l8RftP+KdR3x6NZWekxn7rkedKPxYbf/Ha881X4i+L9aLfbvEepyhuqidkU/wDAVwK500lWooycmxzyPIxZ3ZmPUk5JptFFMkcrsjBlZlI5BBxit3TPH3ivRtv2HxFqkKr0UXDFR+BOKwKKB3PXvD37TPjDSwseqRWerxjq0ieVIR/vJx+leueEf2h/B/iV4re9lk0a7fjbd48rPoJBx+LYr5FoqXBMtVGj9CIZ4rmJZoZEljcZV0YFWHqCKfXxF4I+KPibwFOn9l37PZhtz2U5LQv68fwn3GDX018NvjToHxARLQsNO1fHzWcrcOfWNv4vp19u9Q4tGsZpnodFFFSWFFFFABRRRQAUUUUAFFFFABRRXkfxz+L48FWZ0PRpVOt3KZaQYP2SM9z/ALR7enX0yJXE3ZXYz4xfHK38HCXRNAaO51ojbJJ95LT6+r+3bv6V8u6jqV5q97NfX9zLc3MzF5JZWLMx+pqGWV5pGkldndyWZmOSxPcmo62jGxzyk2KaSiiqICiiigAooooAKKKfDDLcSrFDG8kjnaqIMlj6ACgBlFdfZfCPx3qCB4PC+pBTyDLH5f8A6Fin3Xwd8fWaF5fC+oED/nmokP5KTSuiuVnG0+KWSCVJYnaORCGV1OCp9Qafd2Vzp9w9teW81vPGcPHKhVlPuDyKhpkn0f8ABz4/fbng8P8Ai64AuGIS31B+BIegWT3/ANrv39T751r89a+jPgF8ZWuzB4R8RXOZgAlhdSN9/wBImPr6Hv09KylHqjeE+jPfqKKKg1CiiigAooooAKKKKAOW+JPjm1+H/ha41aba9wf3VrCf+WkpHA+g6n2FfFOrarea5qVzqV/M091cyGSWRv4ia7/48ePW8Y+MpbW3kJ03Sy1vAAeHfPzv+JGB7AV5pWsFZGE5XYUUUVZkFFFFABRRRQAUUV3nwd+HTfEPxSkFwrDS7MCa8cHBK9kB9WP6Amk3YaV9DS+FHwT1L4gFdSvnew0RWwZsfPOR1EY/TcePrzX074U8BeHPBdqkGi6XBbsow05XdK/uznk/yrbtbWCxtorW2iSGCFBHHGgwqKBgAD0xXkfxS/aCsfCNzLpHh+KLUdUjO2WRzmGA+nH3m9h09c8Vk25HQoqCPYaK+SrTVPjP8RJDc2EutyQvyrQn7LBj2b5V/WnXafG3wORd3EmvrGnJfzRdxj/ewWAH1o5Q9p5H054i8JaF4stGtda0y2vYyNoLr86/7rDlfwNfNnxY+AV54Pim1nQGlvtIT5pY25lth6n+8vv1Hf1rtvhp+0fDrF1FpXi2KGzuJCEjvo/liZumHB+79en0r3IhZUwQGRh9QRRdxBpTR+e1PileGRJYnZJEIZWU4KkdCDXqPx6+GSeB9eTU9Mi2aRqTEoo6QS9WT6dx+I7V5XWqdznas7H2L8EviUPH3hoRXsg/tfTwI7nJGZR/DIB79/cH1FejV8OfDbxnP4E8XWWsRkmEN5VzH/fhbG4fUcEe4Ffb9tcw3lvFc28iywzIJI3U5DKRkEH0xWUlZnRTldElFFFSWFFFFABXGfF7xd/whngPUb+OXy7uVfs1qQefMfgEfQZb8K7Ovm/9qnxIZtT0jw7GTtt42u5uerMdqj8Arf8AfVOKuyZuyPBScnJpKU0lbnKFFFFABRRRQAUUUUAFfXv7PHhqPQvh3a3bRBbnVGN1I2OSucIPpgZ/4Ea+REUu6qoJJOAB3r708J2R03wto9kYzGbeyhiKEYKlUAx+lZzNaS1OO+Onj2bwN4NY2LlNR1BjbW7qcGIYyzj3A4HuRXmXwA+EVp4gh/4S3xFALm23lbS2lGVlYHmRvUA8AdyDmof2rL+WTxPotgxPkw2bTKP9p3IP6RivffAtlFp3gzQ7WBQscdjCBj/cBJqdkXvLU21VUUKoAA4AHalxmiipNDwn4+fB+xn0u58W6Dapb3dvmW9hiXCzJ3kAHRh1PqMnrWt+zj4+m8S+HZtC1CV5b3Sgojkc5LwHhfxUjH0xXrlzBHdW0sEqh45UKMpGQQRgivlf9ni4fTfizNZQn91NBcQN9FO4fqoqlqjN6SVj3r4veGYvFPw+1e0ePfNBCbqA45WSMbhj6gEfQmviav0JkRZI2RwGVgQQe4r8/b2IQXk8S9EkZR+BqqbJqrqQivrD9m7xc2v+CW0mds3Gjv5IOeWibJQ/h8y/RRXydXqn7OPiF9H+IkNkZMQanC9uyk8FgNyn6/KR+JpzWhFN2Z9b0UUVkdIUUUUAFfGHxw1ka18T9blU5jt5RaKPTywFP/jwavs+vjj4m/DHxfomvanqt5pUs9nc3MtwLm2/eIAzFvmxyvXuBVQ3M6t7HnlJRRWxzhRRRQAUUUUAFFFdN8O/BF54/wDE9to9tlIifMuZscRRA/Mfr2HuRSGlc9I/Z0+GH9t6kPFmqwE2Fk/+iI68TTD+L3C/zx6Gvp2qej6RZ6DpdtpenwrBa2sYjjQdgP5n1PerlYt3Z0xjZWPAf2q/DzS2ejeIIoyRCz2kzAdA2GT9Q/513/wQ8YQeLPANgFcfa9PjW0uI88gqMK30ZQD+fpXW+ItAsfFGiXejajHvtbuMo4HUehHuDgj6V8p3dj4x/Z+8XtcWxL2sh2pMVJgvI/7rejD06jtx1a1ViX7rufX1FeQeHv2mvCGowINXjvNJuMfPmMyx59iuT+lWNa/aU8D6fCWsJbzVJcfKkUDRjPuXAx+RpcrK513O1+IPiy28FeEtQ1i4Zd8cZSBCceZKRhVH4/oDXhf7LuhTX3ibVfEM0bGO3gMCyEcGWRgTj3Cg/wDfVczqmseMv2gPE8Npb2+y1ib93CmfItFPV3bucd+p6Adq+nfA3g6x8CeG7bRbHLLH80sp6yyH7zH/AD0Ap7KxK9536Ghr+qR6JoeoanLjZaW8kxz32qTj9K+BZHMjs7HJYkk+tfUX7SvjmPR/DKeGrWZftupkGZVPKQKc8+m4gD3AavluqgtLkVXrYK1PDOpyaL4i0vUozh7W6imH/AWBrLpQeRVszR+hKOJEV1OQwyKKzfDF2b/w1pN2Tkz2cMp/4EgP9aKwOs06KKKACiiigDhPF/wU8G+MFeSfTVsbxjn7VZYjfPuPut+IrxLxf+zR4m0YyT6FNFrVqo3BARHOB/uk4P4HJ9K+qKKak0S4Jn5+3+nXul3DW1/aXFpOv3o54yjD8DVavvXxB4U0PxVbC21vS7W+jGdvmoCyf7rdV/A1414v/Zbs7jzbnwrqbWrn5ltLzLR/QOOQPqD9a0U11MnSa2Pm+iut1n4U+M9C1KLT7rQLx5Z22QtAnmJIfQMuR+dd/wCGf2Xdf1GITa7qVtpSnkQxr50n44IUfgTT5kQotni9vBLdTxwQRtJLKwREUZLMTgACvsv4PfDiP4eeGFhmUNqt5iW8fIOGxwgPoufzJNYvgL9nzRvBOvxa1JqE2pzQKfJjmhVVjf8Av9TyOcenWvVqiUr7G0IW1YUUUVBoFVdS0ux1mzkstRtILu2k+9FMgZT+Bq1RQB5NrP7NHgnUrhprM6hpm7rHBKGQfQOCR+dRaX+zF4Msp1lvLjU9QVTnypJQiN9doB/IivT9c17TPDenS6lq15DZ2sQy0kjY/ADuT6DmuAvP2jfh/aoWjvru5YfwQ2zZP/fWB+tO7IaitzvtE0DSvDlkLLSLC3sbcHOyFAuT6n1PuawfiL8StH+HekNdXsizXsikW1mrfPM3bP8AdX1Y/qeK8b8W/tSX93FLbeGNKWxDAhbq6IeQD1CD5QfqWrxTVtY1DXr+XUNUvJry6lOXllYsx/8Are1Uo9xOolsWPE/iTUfFut3WsapMZbm4bJ9EXsqjsAOKyqDRmtEjC4lL6UlKBkgUAfdXw8z/AMID4a3df7Ktc/8AfpaKveGbQ2HhzSrQ8GCzhi/75QD+lFYHWjSooooAKKK4H4pfEi7+GjaZftpq3+l3TvDOFbZJE4AKlTyCCN3BHbrQDdjvqK4nwj8Y/B3jJYo7PVEtbyTj7Jd4jkz6DPDfgTXbdaATvsFFFFABWfrthe6lp0lvp+qTaXct9y4jjSQqfdWBBH5H3rQooA+ffFWjfHHwtcPd2GvXGuWoy262RGYD3iI/9BzR4A/aVn+2ppfja2SLLbPt0SFNh/6aJ9e4xj0r6Crxj9ob4ZWer6BP4q062Eep2Ch7jy1A8+H+It6svXPoCPTFJp6MzcWtUeyQyx3ESTROskbqGV1OQwPQg0+vEv2Y/Gdxq2h3nhy8l8x9M2vbEn5vJYnK/RT/AOhAV7Tc3MNnBJcXM0cMMSl3kkYKqgdSSegqWrOxad1ckrgviT8YdC+HkDQSML7VWXMdlE3Iz0Ln+EfqfSvOPij+0dgzaR4LcHqkmpkfmIgf/Qj+A6Gvn24uZrud57iWSaaQ7nkkYszE9yT1NXGHciVS2xv+NvH2u+PdR+2axdF1UnyrdOIoQeyr/U8mubpTSVoYMKUUlKKGCA0lKaShAFavhbSpNb8S6VpsYJa6u4ovoCwBP5VlV6t+zf4efWPiHHfsmYNLhedmI43kbFH1+Yn/AICaG7IcVd2PrRVCKFUYAGBRS0VgdQUUUUAFcj8VvCQ8aeBtS0xIvMulTz7X181OQB9eV/GuuooBq5+ezBkcqQVYHBB4INdx4Q+M/jHwdtittSa8tB/y7XmZUA9ieV/Aitj9oDwCfCXi99StYmGm6sWnQgcJLn50/M5H19q8trZWaOV3iz6o8IftMeG9Y8u316CXRrluDJ/rICf94cj8Rgetetadqdjq9qt3p93Bd27/AHZYXDqfxFfn7Xsn7MviyLRvFtzoty+2LVYgIiTx5yZIH4gsPriplDqjSFR3sz6norjviD47ufh+trqdxpMt/orny7qW2P721bsxB4ZT06jB7nIFWfCnxM8KeM4Q2k6vA0vQ28p8uZf+AHk/UZFZ2Nbq9jqKw/HVxBa+C9dmuSohWwn3buh/dkY/HpWtd3trYQtPd3MNvCvJklcKo/E183/Hf4z2XiW0bwt4cl8+zLg3d0v3ZSp4RPVcgHPfAxx1aV2KUkkUP2WY5m8eahImfKXTHDntkyx4H6H8qvftQ+J9THiW08Pw30qacLJJ5bdDhXkLvy2OvAXAPSu9/Z58BzeD/C0+r6mhhvNU2y7HGDFCoO0HPQnJP5V8+/FjxTH4x8eapqkDFrbzBDAfWNBtB/HGfxq1rIzekLHIUUUVoYhRRRQAUUUUAFFFFAC19Zfs4+ED4e8D/wBqTri51hxPyOkQ4Qfjy3/AhXzv8MvBU3j3xfZ6SgItw3nXT/3IVI3fieAPcivty3gitYI7eCNY4olCIijAVQMAAfSspvob049SSiiioNQooooAKKKKAOc+IHgqz8e+GLrRroBXcb7eXvFKPut/Q+xNfE2uaLfeHdWutK1GEw3dq5jkQ+vqPUHqDX35Xlvxt+Ecfj3Tf7T0tETXbRPk7C5Qc+Wff0P4HrkVGVjOpC+qPkapbW5msrmK5t5XhmhcSRyIcMjA5BB9QaLq1nsrmW2uYZIZ4mKSRyKVZGBwQQehqKtjnPrb4W/FzRviRpA0PXfsyas0RimtpgPLvFxglQeDkdV+vaub8ZfsvW15cS3nhTU1sS53C0ugTGp9FccgfUGvnBHaNg6MVYHIIOCK9E8OfH3x14diSD+0ItShQYVL9PMOP94EMfxNZ8rWxspJq0jZX9mjx7cTLFPeaWIxx5j3LsAPYbc16b4A/Z30LwlcJqetXI1e9iw6K6bYImHO7afvEep49q8/l/ap8TtDtj0XR0kx95hIR+W4fzrh/Ffxf8ZeMYWttQ1V47RvvW1svlIfY45I+pNFpMLxR6r8cvjdamyuPCvhi6WZ5gY7y8ib5VXoY0I6k9CemOPp87UGkqkrGcpNsKKKKokKKKKACiiigAqSCCW5mSGFGklkYKiKMliegAqOvpP4B/BttMWHxZ4ht8XbDdZWsg/1QP8Ay0Yf3j2Hbr16TJ2KjG7O2+C3w2X4feGR9qUf2tf7Zbs8Hy+PljB9Bk/iTXoVFFYs6kraBRRRQAUUUUAFFFFABRRRQB5X8XvglZ+O4n1XSRFZ66i/ePEdyB2fH8Xo34Htj5U1fR9Q0HUJtO1O0ltLuE4eKVcEf4j3r7/rl/HPw48P/ECx+z6va/vkH7q6i+WWL6HuPY5FVGVjOdO+qPhyivSfH3wJ8TeC3kubeFtW0wE4uLZCWQf7adR9eR715uQR1GK1TuYtNCUUUUyQooooAKKKKACiiigAqW2t5rueO3t4pJppGCJHGpZmJ6AAdTXXeB/hL4o8eSq1hZNb2R+9e3IKRAe3dvwzX058Ovg54e+HsSzwx/btUIw97Mo3D1CDoo/X1JqXJIuMGzhfg58Al0l4PEPiyFZLwYe3sG5WA/3pOxbpgdB9enu1FFYt3OhJLYKKKKBhRRRQAUUUUAFFFFABRRRQAUUUUAFcL4w+C/g7xl5ktzpq2d453G6s8RuT6kfdb8Rmu6oouDV9z5m8S/ss61aOZPD+rWt/F/zzuQYpB7AjKn68V53rfwm8caA5W98N37L/AM9LdPPT80yB+NfbtFUpszdJH5+3GmX1oSLiyuYSO0kbL/MVX2n0NfoSyK33lB+opvkRf880/wC+RVe0F7LzPz+hsrq5OILaaU+iIW/lW9pHw28Y67IqWHhvU5N3R3gMaf8AfbYX9a+5BGi9EUfQU6lzh7JHy14e/Zf8U6hKrazeWWlQfxAN50v4AfL/AOPV634R/Z/8GeFyJp7VtXuwQfNvcMq/RB8v55NelUVLk2WoJDURY0CIoVVGAAMACnUUUigooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKAP/Z" alt=""><h4>Steam Button</h4><p>The quickest way to your library, so you can admire it.</p></div>
<div><img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBAUEBAYFBQUGBgYHCQ4JCQgICRINDQoOFRIWFhUSFBQXGiEcFxgfGRQUHScdHyIjJSUlFhwpLCgkKyEkJST/2wBDAQYGBgkICREJCREkGBQYJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCQkJCT/wAARCADwAMgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD3iiiikahRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRRRQAUUUUAFFFFABRVPV9Y0/QdPm1HU7uK0tIRl5ZWwB/ifavnnx1+07f3Mz2nhC2W0gUkfbLlA0j+hVDwo+uT9KaTYnJLc+kSwUZJA+tM8+H/nrH/wB9CvhDV/F3iDXpml1PWtQu2Y5IlnYqPoM4A9hWQTuOSST71XIZ+18j9BvtEP8Az1j/AO+hR9oh/wCesf8A30K/PnAowKOQPa+R+g32iH/nrH/30KPtEP8Az1j/AO+hX584FGBRyB7XyP0G+0Q/89Y/++hR9oh/56x/99Cvz5wKMCjkD2vkfoN9oh/56x/99Cj7RD/z1j/76FfnzgUYo5A9r5H6DfaIf+esf/fQpRNE3SRD9GFfnxj3p8U8sDboZXjYd0Yg0cge18j9B6K+JfDPxc8aeFZAbHXLmWHvb3TGaM/QN0/DFfQPw0/aB0fxjJFpmspHpOqvhVy37mdvRSfuk/3T+ZpOLRUaiZ6zRRRUlhRRRQAUUUUAFFFFABUV3dQWNrLdXMqQwQoZJJHOAqgZJNS141+014uk0bwra6FbTFJtWkPm7Tz5KYJH4kqPfBoSuJuyueMfFv4p3vxF1p0ikeHRrZyLW3yRu/6aMO7H9Bx654E0dKM1ulY5m7iUUUUyQoqeWzubdFea3mjRvus6EA/SocUDEooooEFFTS2dzborzW80aN91nQgH6ZqLFIdhKKKKYgoqaWzubdFea3miVvus6EA/TNRYpDsJSgkEEHBHekopiPpv9n74uy6/GPCuu3G+/hTNncSH5p0HVCe7Ad+4+nPuFfAOjatd6DqtpqljIYrm0lWWNh2IP8q+7vD+sQ+INC0/Vrcjyr23SdQD03KDj8OlYzVjopyurGhRRRUmgUUUUAFFFFABXyn+0/ePP8Qre3JO23sIwo9MsxNfVlfK37UNi9v4+tLsqfLubBNrdiVZgR/L86qG5FTY8dopTSVscwV9Dfs1/DrTL3T5vFupwR3U4nMNpHIuVi2gEv8A72TgemPevnmvdv2evirpfhy1n8M67cx2cEkpntrqQ4QMQAyMegHAIJ46+1RPYuFr6n0TqekWGs2MtjqFpBdWsq7XilQMrD6V8YfFbwfF4H8b6hpFtn7ICs1vk5IjcZA/A5H4V9fav468M6Fp5v7/AFzT44MZUiZWMn+6AcsfpXxz8SfGJ8d+ML/W1R44JSEgjfqsajC59zjJ9yamBpUscvX0N+zV8OtMvdOm8W6nbx3U4nMNmki5WLbjL4/vZOB6Y96+ea92/Z4+K2l+HLSfwzr11HZwSSme1uZThFY4DIx6AcZBPHX2q5XtoZwtfU+itS0mw1ixlsdRs4Lq1lXa8UqBlYV8X/FbwfF4H8b3+kWxJtPlmt8nJEbDIB+hyPwr691jx34Y0KwN/f67p8cGNykTKxk/3QCS34V8c/Ejxi3jvxhfa2EaOGUiOCNuqxqMLn3PU+5qKd7mlS1jmK+hv2a/h3pl5p03izU7aK5nE5hs1kG5YtoGXx0zk4Hpj3r55r3b9nj4q6X4ctLjwzr10lnBJKZ7W5lOEViAGRj26Agnjrz0q53toZwtfU+idT0mw1mxlsdRtIbq1mG14pUDKwr4v+Kvg+LwP42v9ItmLWo2zW+eojYZCn6cj3xX19q/jrwzoVgb7UNc0+KDG5SJlYyf7oGS34Zr46+JPjFvHXjC+1sRmKGUiOCM9VjUYXPuep9zWcE7mlS1jl6KKK2MAr7A/Z2u3uvhZp6uxPkTTRDPpvJ/9mr4/r7D/Z7sJLH4WaYZFKm4kmmAPoXIB/EAGonsa0tz0iiiisjcKKKKACiiigAryT9pDwdJ4i8Gx6tax77nR3MpA6mFsB8fTCn6A163TJYo54nilRZI3UqysMhgeoIoTsJq6sfnwaSvUPjP8IrrwLqcmp6dC8ug3L5jZRn7Mx/5Zt7eh79OteX1unc5WrOzCiiimIXJpKKKACiiigBaSiigAooooAUGlpKM0hi0lLSxRSTypFEjSSOQqooyWJ6ACkM0PDuhXfibXbLR7FN1xdyrEvouerH2AyT9K+7dH0yHRdJs9MthiG0gSBP91VAH8q8r+BHwhbwZaHX9aiA1m7TbHERn7LGe3+8e/oOPWvX6zk7m9ONlcKKKKksKKKKACiiigAooooAhu7S3v7aW1uoY54JlKSRyKGV1PUEHrXhXjz9mK3u5Jb7whdpauzbjY3JPl/8AAH5I+hz9RXvdFNNoTinufEWu/Cjxr4dlKXvhy/ZR/wAtbePzkP8AwJMgfjisJvDusqcHSNQB9Dbv/hX31RVc5m6SPgT/AIR/WP8AoE6h/wCA7/4Uf8I/rH/QJ1D/AMB3/wAK++6KPaB7LzPgT/hH9Y/6BOof+A7/AOFH/CP6x/0CdQ/8B3/wr77oo9oHsvM+BP8AhH9Y/wCgTqH/AIDv/hR/wj+sf9AnUP8AwHf/AAr77oo9oHsvM+BP+Ef1j/oE6h/4Dv8A4Uf8I/rH/QJ1D/wHf/Cvvuij2gey8z4E/wCEf1j/AKBOof8AgO/+FSQ+FteuHCQ6JqcjHslq5P8AKvveij2gey8z488NfADx14hMckunDSrdjzJfNsYD/c5b8wK9/wDh18EvD3gB1vOdT1QdLudAPL/3F5C/Xk+9eiUVLk2XGCQUUUUigooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooA//2Q==" alt=""><h4>Quick Access Menu</h4><p>Check which friends are actually playing something.</p></div>
</div></div>
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/3751aee7df23fbe8e48ee5a9be577ff6.webm" muted loop playsinline preload="metadata"></video>
<div class="split dark"><div><h3>Customisable for Steam Input</h3><p>Every input can be remapped. Spend the whole evening on it, share your layout, and never load a save.</p></div><img src="https://clan.fastly.steamstatic.com/images/clan/45479024/f62242c14e7f409211d1c82f17ba2694.avif" alt="Controller inputs"></div>
<div class="w"><h3 class="mid">Steam Controller larps well, wherever Steam is</h3><div class="g2"><div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/c1681913cdc2a50471c14a7587acf701.webm" muted loop playsinline preload="metadata"></video><h4>With anything running Steam</h4><p>PC, laptop, tablet or phone. Larp on all of them.</p></div>
<div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/a9717b1e05a39ae1aea7bd84f295b64b.webm" muted loop playsinline preload="metadata"></video><h4>Steam Deck</h4><p>Docked or on the go, your backlog comes with you.</p></div>
<div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/a8c63769d594d1d193f4cc3c3d432eaf.webm" muted loop playsinline preload="metadata"></video><h4>Steam Machine</h4><p>Wake it from the couch, then fall asleep before finishing the tutorial.</p></div>
<div><video src="https://clan.fastly.steamstatic.com/images/clan/45479024/81cacaa2b1aa398a9c9c756ef2f6d397.webm" muted loop playsinline preload="metadata"></video><h4>Steam Frame</h4><p>Not play your games on a giant virtual screen.</p></div>
</div></div>
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/cf6b114b18edb66fced44c605538b576.webm" muted loop playsinline preload="metadata"></video>
<video src="https://clan.fastly.steamstatic.com/images/clan/45479024/2a974e5918143381548424b0353aee08.webm" muted loop playsinline preload="metadata"></video>
<div class="kraft"><h3>Powered by Steam, optimised for larping in any form.</h3><p>Steam Hardware is designed to help players get even more into their Steam Library without opening it.</p><div class="g4"><div><img src="data:image/jpeg;base64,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" alt=""><h4>Steam Deck</h4><span class="pill">Larp Now</span></div><div><img src="data:image/jpeg;base64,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" alt=""><h4>Steam Controller</h4><span class="pill">Sign Up</span></div><div><img src="data:image/jpeg;base64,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" alt=""><h4>Steam Machine</h4><span class="pill">Larp Now</span></div><div><img src="data:image/jpeg;base64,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" alt=""><h4>Steam Frame</h4><span class="pill">Sign Up</span></div></div></div>
<div class="blue"><h3>Follow <u>Steam Hardware</u> for updates, news,<br>and things to not play.</h3><span class="pill">Follow</span></div>
<div class="specs"><img src="data:image/jpeg;base64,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t5PHGvxXFncLfAS2VidNgbyk+S3IIKdOeGPJ5560Adj4X+GGh+LLeea1vNZtUnM39nyXMUIWQRpk7vnyecj5Rxx1rE17wfoXhnQdPbUdS1B9a1Gwj1GGKCBTbpG5OxWYsDuIGSQOOlVNB+JvirwzYwWOl6msMFu7SRBreOQxlvvAFlJAPcdD6VC/xB8SS6IdEkv1ksdrIFeCNnRSclVcruVc9gQKAPTfih8MLCHxtBLM8lsuu6lDa2sVoi+XBGI4wzP6MSchfTnvXOTfC7Rr1C+h6lq14LPU/wCzb1HtUV2OGPmRDfgj5TwxGOtY+mfFPXR4gTUNYvGvLaa+gvLuMQx5dosAFBgBW2jHy4z3pdb+LXibUdaW+tdRNvDbXMlxaxJBFGFLZGXVVw7bTgls0AdHffBzSLeeyv49YvRosunXGoT7oo3uIxC+xlXaxRiSRg5479KxvivZaTZ2Xg46Msn2WbRRIJJoljlkPny8uFJG7gDOe1Z8nxa8ZST2kx1VQ1mZPJVbaJUQOAHXaFwVOPukY9qx/Eni3WfFs1tNrF0tw9rF5EO2JIxHHuLbQFAGMscenToKAMeiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigD/9k=" alt="Diagram of the controller inputs, front and back"><h3>Tech Specs*</h3><h4>Controls and Input</h4><dl><dt>Gamepad controls</dt><dd>A B X Y, D-pad, triggers, bumpers, View, Menu, Steam, QAM and 4 grip buttons, all unpressed</dd><dt>Thumbsticks</dt><dd>2x magnetic (TMR) with capacitive touch</dd><dt>Haptics</dt><dd>4x haptic motors</dd><dt>Trackpads</dt><dd>2x 34.5mm square, pressure-sensitive</dd><dt>Gyro</dt><dd>6-axis IMU</dd><dt>Grip Sense</dt><dd>2x capacitive areas on the handles</dd></dl><h4>Connectivity</h4><dl><dt>Steam Controller Puck</dt><dd>2.4GHz wireless, up to 4 controllers per puck</dd><dt>Bluetooth</dt><dd>4.2 minimum, 5.0 or higher recommended</dd><dt>USB</dt><dd>USB-C tethered larp</dd></dl><h4>Power</h4><dl><dt>Charging</dt><dd>Puck or USB-C</dd><dt>Battery</dt><dd>8.39 Wh Li-ion, 35+ hours of modding</dd></dl><h4>Size and Weight</h4><dl><dt>Size</dt><dd>111mm x 159mm x 57mm</dd><dt>Weight</dt><dd>292 g, mostly guilt</dd></dl><p><i>*hours played subject to change, but unlikely</i></p></div>
</div>
<section>
<h3>Mod it without getting up</h3>
<div class="tv-cols">
<div><h4>1. Open Big Picture Mode</h4><p>Steam's TV layout, built to be driven with a controller. Start it from the View menu on your PC.</p></div>
<div><h4>2. Subscribe on the Workshop</h4><p>For games that support it, open the game's Workshop and subscribe. Steam downloads the mods for you.</p></div>
<div><h4>3. Set up the controls</h4><p>In the game's controller settings, Steam Input lets you put keyboard keys on buttons, handy for mod menus.</p></div>
</div>
<p>Mods from outside the Workshop usually need a mod manager. Steam's desktop controller layout can move the mouse for that, though a keyboard is less painful. Back up your saves first.</p>
<video src="skyrim_nexus.mp4" muted loop playsinline preload="metadata" style="display:block;width:100%;height:auto;margin-top:1rem" aria-label="Browsing Skyrim Special Edition on Nexus Mods"></video>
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
<link rel="icon" href="https://store.steampowered.com/favicon.ico">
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
.menu {{ position: absolute; top: 100%; left: 0; z-index: 3; min-width: 10rem; background: #3d4450; box-shadow: 0 4px 12px #0008; }}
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
.tv .tv-mod {{ background: #404040; color: #fff; text-align: left; padding: 0; }}
.tv-mod-text {{ padding: 64px 64px; max-width: 700px; font-size: 16px; line-height: 23px; }}
.tv .tv-mod h3 {{ font-size: 36px; line-height: 42px; font-weight: 900; margin: 0 0 6px; }}
.tv-mod-text p {{ margin: 0; }}
.tv-mod video {{ display: block; width: 100%; height: auto; }}
@media (max-width: 600px) {{ .tv-mod-text {{ padding: 24px; }} }}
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
// Phones stop videos when too many play at once, so only play those on screen.
const onScreen = new Set();
function playVisible() {{
  if (document.hidden) return;
  for (const video of onScreen) if (video.paused) video.play().catch(() => {{}});
}}
const watcher = new IntersectionObserver(entries => {{
  for (const {{ target, isIntersecting }} of entries) {{
    if (isIntersecting) onScreen.add(target);
    else {{ onScreen.delete(target); target.pause(); }}
  }}
  playVisible();
}});
for (const video of document.querySelectorAll("video")) {{
  video.muted = true;
  watcher.observe(video);
  video.addEventListener("canplay", playVisible);
}}
// Start again after switching apps, going back, or a tap if autoplay was blocked.
for (const event of ["visibilitychange", "pageshow", "focus", "pointerup"]) {{
  window.addEventListener(event, playVisible);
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
