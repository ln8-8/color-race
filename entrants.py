"""Viewers enter the race: a comment that names a country puts its author into the next "YOUR race" Short.

engage.py calls add_from_comment() for every new comment; daily.py takes the waiting entrants with take().
State: data/state.json "entrants" = waiting list, "entrants_done" = author ids already raced (last 500).
"""
import re
import unicodedata

from countries import COUNTRIES

ALIASES = {
    "usa": "US", "u.s.a": "US", "america": "US", "united states": "US", "uk": "GB", "britain": "GB", "england": "GB",
    "scotland": "GB", "wales": "GB", "great britain": "GB", "korea": "KR", "south korea": "KR", "north korea": "KP",
    "russia": "RU", "uae": "AE", "emirates": "AE", "holland": "NL", "czechia": "CZ", "czech": "CZ", "turkiye": "TR",
    "türkiye": "TR", "ivory coast": "CI", "cote d'ivoire": "CI", "côte d'ivoire": "CI", "drc": "CD", "congo": "CG", "bosnia": "BA",
    "vatican": "VA", "palestine": "PS", "taiwan": "TW", "iran": "IR", "syria": "SY", "laos": "LA", "vietnam": "VN",
    "brasil": "BR", "méxico": "MX", "deutschland": "DE", "españa": "ES", "italia": "IT", "россия": "RU",
    "украина": "UA", "հայաստան": "AM", "armenia": "AM", "india": "IN", "bharat": "IN", "pakistan": "PK",
    "philippines": "PH", "pinas": "PH", "indonesia": "ID", "nigeria": "NG", "egypt": "EG", "morocco": "MA",
    "argentina": "AR", "colombia": "CO", "peru": "PE", "chile": "CL", "canada": "CA", "japan": "JP", "china": "CN",
}
_NAMES = {}
for cc, lab, name in COUNTRIES:
    _NAMES[name.lower()] = cc
    _NAMES[name.lower().replace("&", "and")] = cc
_NAMES.update(ALIASES)
_PATTERNS = sorted(_NAMES, key=len, reverse=True)          # longest first ("south korea" before "korea")


def find_country(text):
    """The country a comment names: a flag emoji first, then a name or nickname. None if there is none."""
    if not text:
        return None
    chars = [ord(c) for c in text]
    for a, b in zip(chars, chars[1:]):                     # regional-indicator pair = flag emoji
        if 0x1F1E6 <= a <= 0x1F1FF and 0x1F1E6 <= b <= 0x1F1FF:
            cc = chr(a - 0x1F1E6 + 65) + chr(b - 0x1F1E6 + 65)
            cc = "GB" if cc == "UK" else cc
            if any(c[0] == cc for c in COUNTRIES):
                return cc
    low = " " + re.sub(r"[^\w'.& ]+", " ", text.lower()) + " "
    for p in _PATTERNS:
        if f" {p} " in low:
            return _NAMES[p]
    return None


def clean_name(name):
    """A short, safe display name for the ball (no links, no odd characters, max 14 chars)."""
    name = unicodedata.normalize("NFKC", name or "").strip().lstrip("@")
    name = re.sub(r"[^\w .\-]", "", name)[:14].strip()
    return name or "viewer"


def add_from_comment(state, author_id, author_name, text, video_id):
    """Adds the author to the waiting list if the comment names a country. Returns the country code or None."""
    if not author_id or re.search(r"https?://|www\.", text or "", re.I):
        return None
    cc = find_country(text)
    if not cc:
        return None
    waiting = state.setdefault("entrants", [])
    if any(e["id"] == author_id for e in waiting):                 # already waiting (fans may enter again later)
        return None
    waiting.append({"id": author_id, "name": clean_name(author_name), "cc": cc, "video": video_id})
    return cc


def take(state, n=32):
    """Up to n waiting entrants for today's race, at most one ball per country (the first who asked)."""
    waiting = state.get("entrants", [])
    picked, seen = [], set()
    for e in waiting:
        if e["cc"] not in seen and len(picked) < n:
            picked.append(e)
            seen.add(e["cc"])
    return picked


def mark_raced(state, picked):
    ids = {e["id"] for e in picked}
    state["entrants"] = [e for e in state.get("entrants", []) if e["id"] not in ids]
    done = state.setdefault("entrants_done", [])
    done.extend(ids)
    state["entrants_done"] = done[-500:]
