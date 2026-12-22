"""The CURSED PYRAMID world: its words and sounds (its pictures are the defaults in escape.py)."""
WORD = "CURSED PYRAMID"
TITLE = "The MUMMY KING Hunts 40 Countries! Only 1 Gets Out"
INTRO = "Forty countries. Trapped in a cursed pyramid. Seven deadly zones, and only one escapes. Find your country!"
CARD = {
    "sand": "Zone one. The sand flood! Only thirty two will get out.",
    "scarab": "Zone two. Scarab tunnel! Thousands of hungry beetles.",
    "boulder": "Zone three. The giant boulder! And it looks angry.",
    "poison": "Zone four. Poison river! Do not touch the green.",
    "spikes": "Zone five. The crushing wall! Twelve go in. Eight come out.",
    "fire": "Zone six. The hall of fire! Only five will make the final.",
    "mummy": "The final! The mummy king is awake. Only one escapes!",
}
OUT = {
    "sand": ["{} is buried in the sand!", "The sand takes {}!"], "scarab": ["The scarabs get {}!", "{} was too slow for the scarabs!"],
    "boulder": ["{} gets flattened!", "The boulder rolls over {}!"], "poison": ["{} falls into the poison!", "Poison for {}. Goodbye!"],
    "spikes": ["{} hits the spikes!", "The wall catches {}!"], "fire": ["{} is toast!", "{} gets burned!"],
    "mummy": ["The king grabs {}!", "{} is caught! Three left!", "{} is gone! Just two left!", "{} is caught, right at the door!"],
}
LEAD = ["{} is in front!", "{} takes the lead!", "Look at {}! First place!"]
EXIT = "The exit! {} is safe!"
WIN = ["{} escapes!", "{} escaped the cursed pyramid! What a run!"]
BAND = {"sand": (150, 1800), "scarab": (1500, 7000), "boulder": (25, 160), "poison": (90, 700), "spikes": (40, 260),
        "fire": (100, 1200), "mummy": (25, 170)}
MUSIC = dict(scale=[0, 1, 4, 5, 7, 8, 10], root=146.83, bpm=112, voice="oud")        # hijaz, the "Egyptian" sounding scale
