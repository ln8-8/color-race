"""Country World Cup: the Shorts form a weekly season, so viewers have a reason to follow their country.

- A season has 32 fixed countries (mostly the biggest YouTube audiences, a few surprises).
- Every Short is a round: 1 point per level survived, the round's champion gets 2 extra.
- The standings are shown at the end of every Short and in its description.
- The last Short on the final day (a Sunday) is the GRAND FINAL: the top 8 race for the cup.
State lives in data/state.json under "cup".
"""
import datetime as dt
import os
import random

import factory2d
from countries import COUNTRIES

NAMES = {c[0]: c[2] for c in COUNTRIES}
CODE_OF = {c[2]: c[0] for c in COUNTRIES}
SHORT_NAMES = {"US": "USA", "GB": "UK", "AE": "UAE", "KR": "South Korea", "CD": "DR Congo"}
FINAL_SIZE = 8
# Country Olympics: every round is an event in a different sport, the podium wins medals
EVENTS = ["penalties", "sumo", "bowling", "skijump", "marble", "basketball", "football"]
EVENT_NAMES = {"penalties": "Penalty Shootout", "sumo": "Sumo Ring", "bowling": "Bowling Duels", "marble": "Marble Run",
               "skijump": "Ski Jump", "football": "Football Race", "basketball": "Basketball Shootout"}
EVENT_EMOJI = {"penalties": "⚽", "sumo": "🥋", "bowling": "🎳", "marble": "🏁", "skijump": "⛷️", "football": "⚽",
               "basketball": "🏀"}


def nice(code):
    return SHORT_NAMES.get(code) or NAMES.get(code, code).title().replace(" And ", " & ")


def flag(code):
    return "".join(chr(0x1F1E6 + ord(ch) - 65) for ch in code) if len(code) == 2 and code.isalpha() else "🌍"


def season(state, today):
    """The running season, or a new one (its final is the first Sunday at least 3 days away)."""
    cup = state.get("cup")
    if cup and not cup.get("done") and today > dt.date.fromisoformat(cup["final"]):
        # the final day was missed: the leader takes the cup without a final race
        leader = standings(cup)[0][0]
        cup.setdefault("champions", []).append({"season": cup["no"], "code": leader, "date": cup["final"], "final": False})
        cup["done"] = True
    if cup and not cup.get("done"):
        return cup
    final = today + dt.timedelta(days=3)
    while final.weekday() != 6:
        final += dt.timedelta(days=1)
    no = (cup or {}).get("no", 0) + 1
    rng = random.Random(f"cup-{no}-{today}")
    popular = sorted(factory2d.POPULAR)
    others = sorted(c[0] for c in COUNTRIES if c[0] not in factory2d.POPULAR)
    rng.shuffle(popular)
    rng.shuffle(others)
    roster = sorted(popular[:26] + others[:6])
    cup = {"no": no, "start": today.isoformat(), "final": final.isoformat(), "roster": roster,
           "points": {c: 0 for c in roster}, "round": 0, "champions": (cup or {}).get("champions", [])}
    if os.environ.get("OLYMPICS", "1") != "0":
        cup["mode"] = "olympics"
        cup["medals"] = {c: [0, 0, 0] for c in roster}
    state["cup"] = cup
    return cup


def olympics(cup):
    return cup.get("mode") == "olympics"


def standings(cup):
    if olympics(cup):
        m = cup["medals"]
        return sorted(cup["points"].items(), key=lambda kv: (-m[kv[0]][0], -m[kv[0]][1], -m[kv[0]][2], -kv[1], kv[0]))
    return sorted(cup["points"].items(), key=lambda kv: (-kv[1], kv[0]))


def total_rounds(cup, n_shorts):
    days = (dt.date.fromisoformat(cup["final"]) - dt.date.fromisoformat(cup["start"])).days
    return max(cup["round"], days * n_shorts + n_shorts - 1)


def plan(cup, today, i, n_shorts):
    """What Short i of today is: a round, or the grand final."""
    final_day = today.isoformat() == cup["final"]
    if final_day and i == n_shorts - 1:
        top = [c for c, _ in standings(cup)[:FINAL_SIZE]]
        if olympics(cup):
            return {"final": True, "roster": top, "banner": "OLYMPICS GRAND FINAL", "after": "FINAL RESULT", "points": {},
                    "sport": "marble"}
        return {"final": True, "roster": top, "banner": "WORLD CUP FINAL", "after": "FINAL RESULT", "points": {}}
    r = cup["round"] + 1
    if olympics(cup):
        sport = EVENTS[(r - 1) % len(EVENTS)]
        return {"final": False, "round": r, "roster": list(cup["roster"]), "sport": sport,
                "banner": f"COUNTRY OLYMPICS · EVENT {r}", "after": f"AFTER EVENT {r} OF {total_rounds(cup, n_shorts)}",
                "points": dict(cup["points"]), "medals": {c: list(m) for c, m in cup["medals"].items()}}
    return {"final": False, "round": r, "roster": list(cup["roster"]), "banner": f"WORLD CUP · ROUND {r}",
            "after": f"AFTER ROUND {r} OF {total_rounds(cup, n_shorts)}", "points": dict(cup["points"])}


def apply(cup, p, meta):
    """Adds a rendered race to the season."""
    if p["final"]:
        cup.setdefault("champions", []).append({"season": cup["no"], "code": CODE_OF.get(meta["winner"], meta["winner"]),
                                                "date": cup["final"], "final": True})
        cup["done"] = True
    else:
        for c, pts in meta["race_points"].items():
            cup["points"][c] = cup["points"].get(c, 0) + pts
        if olympics(cup):
            rp = meta["race_points"]
            podium = meta.get("podium") or sorted(rp, key=lambda c: -rp[c])[:3]
            for k, c in enumerate(podium[:3]):
                cup["medals"].setdefault(c, [0, 0, 0])[k] += 1
        cup["round"] = p["round"]


ROUND_TITLES = [
    "{f1} {l1} Leads the Country World Cup! Round {r} {e} #shorts",
    "Can {l1} Stay #1? 🏆 Country World Cup Round {r} #shorts",
    "{l1} vs {l2} vs {l3} — World Cup Round {r} {e} #shorts",
    "{l2} Is Coming for {l1}! 😱 World Cup Round {r} #shorts",
    "World Cup Round {r}: Find Your Country in the {place} {e} #shorts",
    "{days} Days Until the Final! 🏆 Country World Cup Round {r} #shorts",
    "Is Your Country in the Top 8? 🌍 World Cup Round {r} #shorts",
]
FIRST_TITLES = [
    "The Country World Cup Begins! 🏆 32 Countries, ONE Champion #shorts",
    "NEW Country World Cup! Is Your Country In It? 🌍 #shorts",
]
FINAL_TITLES = [
    "WORLD CUP FINAL 🏆 {l1} vs {l2} vs {l3}… Who Wins? #shorts",
    "The Country World Cup Final! Top 8, Only ONE Champion 🏆 #shorts",
]


OLY_TITLES = {
    "penalties": ["⚽ Penalty Shootout: Can {l1} Beat the Keeper? Country Olympics #shorts",
                  "Only 3% Predict This Penalty Winner 🤔⚽ #shorts",
                  "32 Countries Penalty Shootout — Miss and You're OUT! ⚽ #shorts",
                  "⚽ Country Penalty Battle: Who Scores Last? Event {r} #shorts"],
    "sumo": ["🥋 32 Countries Sumo Battle — Last One in the Ring Wins! #shorts",
             "Pick Your Sumo Winner Before It Ends 🤔🥋 #shorts",
             "Country Sumo Royale: Can {l1} Survive the Ring? 🥋 #shorts",
             "🥋 Push Them OUT! Country Sumo — Olympics Event {r} #shorts"],
    "bowling": ["🎳 Country Bowling Duels: Who Gets the Strike? #shorts",
                "🎳 {l1} vs {l2} — Bowling Duel! Country Olympics #shorts",
                "STRIKE! 🎳 8 Countries Bowling Knockout #shorts"],
    "skijump": ["⛷️ Country Ski Jump: Who Flies the Furthest? #shorts",
                "Can {l1} Win the Ski Jump? ⛷️ Country Olympics #shorts",
                "⛷️ 10 Countries, 1 Giant Ski Jump — Who Wins Gold? #shorts"],
    "football": ["⚽ 32 Countries Football Race — Only ONE Scores Last! #shorts",
                 "Country Football Race: Can {l1} Get Past the Defenders? ⚽ #shorts",
                 "⚽ Score or Go Home! Country Football — Olympics Event {r} #shorts"],
    "basketball": ["🏀 Country Basketball: Miss and You're OUT! #shorts",
                   "🏀 Half-Court Shot for Gold? Country Basketball Shootout #shorts",
                   "Can {l1} Make the Three? 🏀 Country Olympics #shorts"],
    "marble": ["🏁 Country Marble Run — Olympics Event {r} #shorts",
               "Can You Predict the Marble Run Winner? 🤔🏁 #shorts",
               "Can {l1} Win the Marble Run? 🏁 Country Olympics #shorts"],
    "final": ["🏆 OLYMPICS GRAND FINAL: {l1} vs {l2} vs {l3}… Who Wins Gold? #shorts",
              "The Country Olympics Final! Top 8, Only ONE Champion 🏆 #shorts"],
}


def title_fmt(cup, p, place, emoji, today):
    order = [c for c, _ in standings(cup)] if not p["final"] else p["roster"]
    days = (dt.date.fromisoformat(cup["final"]) - today).days
    return dict(l1=nice(order[0]), l2=nice(order[1]), l3=nice(order[2]), f1=flag(order[0]), r=p.get("round", 0),
                place=place, e=emoji, days=max(1, days))


def templates(cup, p, today):
    if olympics(cup):
        return OLY_TITLES["final" if p["final"] else p.get("sport", "marble")]
    if p["final"]:
        return FINAL_TITLES
    if p["round"] == 1:
        return FIRST_TITLES
    t = list(ROUND_TITLES)
    if (dt.date.fromisoformat(cup["final"]) - today).days < 1:
        t.remove(ROUND_TITLES[5])
    return t


def description(cup, p, meta):
    if olympics(cup):
        return olympics_description(cup, p, meta)
    lines = []
    if p["final"]:
        lines.append(f"🏆 THE COUNTRY WORLD CUP FINAL (season {cup['no']}): the top {len(p['roster'])} countries race "
                     f"for the cup in the {meta['place']}. Only ONE becomes World Champion!")
        lines.append("")
        lines.append("Finalists: " + ", ".join(f"{flag(c)} {nice(c)}" for c in p["roster"]))
    else:
        lines.append(f"🏆 Country World Cup, season {cup['no']} — round {p['round']} in the {meta['place']}.")
        lines.append(f"Every level you survive = 1 point, the round's champion gets 2 extra. "
                     f"The top {FINAL_SIZE} race in the GRAND FINAL on Sunday {cup['final']}.")
        lines.append("")
        lines.append("Standings before this round:")
        for k, (c, pts) in enumerate(standings(cup)[:10]):
            lines.append(f"{k + 1}. {flag(c)} {nice(c)} — {pts}")
    lines.append("")
    lines.append("Which country are you supporting? Comment it 👇  Subscribe to follow your country every day!")
    if cup.get("champions"):
        last = cup["champions"][-1]
        lines.append(f"Last World Champion: {flag(last['code'])} {nice(last['code'])} (season {last['season']})")
    return "\n".join(lines)


def olympics_description(cup, p, meta):
    sport = p.get("sport", "marble")
    lines = []
    if p["final"]:
        lines.append(f"🏆 COUNTRY OLYMPICS GRAND FINAL (season {cup['no']}): the top {len(p['roster'])} countries of the "
                     "medal table race for the title. Only ONE becomes Olympic Champion!")
        lines.append("")
        lines.append("Finalists: " + ", ".join(f"{flag(c)} {nice(c)}" for c in p["roster"]))
    else:
        lines.append(f"{EVENT_EMOJI[sport]} Country Olympics, season {cup['no']} — event {p['round']}: {EVENT_NAMES[sport]}.")
        lines.append(f"Gold, silver and bronze go to the medal table. Every day new sports: penalties, sumo, bowling, "
                     f"ski jump, basketball, football and the marble run. The top {FINAL_SIZE} race in the GRAND FINAL "
                     f"on Sunday {cup['final']}.")
        lines.append("")
        lines.append("Medal table before this event (gold / silver / bronze):")
        for k, (c, _) in enumerate(standings(cup)[:10]):
            g, s_, b = cup["medals"].get(c, [0, 0, 0])
            lines.append(f"{k + 1}. {flag(c)} {nice(c)} — 🥇{g} 🥈{s_} 🥉{b}")
    lines.append("")
    lines.append("Which country are you supporting? Comment it 👇  Subscribe to follow your country every day!")
    if cup.get("champions"):
        last = cup["champions"][-1]
        lines.append(f"Last champion: {flag(last['code'])} {nice(last['code'])} (season {last['season']})")
    return "\n".join(lines)
