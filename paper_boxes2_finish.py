"""Mystery boxes 2 (a pop-up book of paper): the times, the words and the sound. Same steps and options as plush_boxes_finish.py, and
  python paper_boxes2_finish.py times VOICE_DIR          writes paper_boxes2.json for paper_boxes2.py"""
import json
import math
import os
import sys

import skia

import boxes_reel as B
import escape as X
import plush_boxes_finish as F
import stats_reel as R

TWIST = 1.25                                                        # seconds in which the last box looks empty
B.ROUNDS = F.ROUNDS = [("FR", "THE 2ND SOCK", 1, "GERMANY! IT'S HERE!", ""), ("KR", "A ROBOT", 2000, "MY BEST FRIEND!", ""), ("MX", "ONE BANANA", .3, "THAT'S LUNCH?", ""),
                       ("IT", "BROKEN UMBRELLA", 3, "BUT IT'S RAINING!", ""), ("CA", "GOLDEN CROWN", 20000, "SORRY, I'M KING!", ""), ("GB", "KEY TO A CASTLE", 5000000, "TEA FOR EVERYONE!", "")]
SAY = {"box": "Six new countries, six new secret boxes. Everyone pays one hundred dollars!",
       "box0a": "France.", "box0b": "The second sock!", "box1a": "Korea.", "box1b": "A robot!", "box2a": "Mexico.", "box2b": "One banana!", "box3a": "Italy.", "box3b": "A broken umbrella!",
       "box4a": "Canada.", "box4b": "A golden crown!", "box5a": "Only the giant box is left, for the United Kingdom.", "box5b": "It's empty?", "box5c": "Wait! A key to a castle!",
       "box9": "Which box do you want? Tell me in the comments!"}
F.BANNER, F.AGAIN, F.HINT, F.TWIST, F.SHADE = 1575, "6 NEW BOXES", ("SO BIG!", 300, 740), ("EMPTY?!", TWIST), 0x14304A
F.HEADS = {(cc, m): skia.Image.open(p) for cc, *_ in F.ROUNDS for m in ("happy", "sad") if os.path.exists(p := os.path.join(X.HERE, "assets", "paper", f"{cc.lower()}_{m}.png"))}


def make(kind, voice):
    d = {k: len(R.wav(f"{voice}/{k}.wav")) / R.M.SR for k in SAY}
    d["box5b"] = TWIST + d["box5c"] + .15
    s = B.Boxes(d)
    s.youtube, s.ask, s.sub = kind.endswith("-youtube"), "WHICH BOX DO YOU WANT?", "COMMENT BELOW"
    opn = s.r[5][1]
    s.say.append((opn + TWIST + .04, "box5c"))
    if "--quiet" in sys.argv:                                       # no narrator: only the countries' own babble
        s.say = []
        for k, (t, o, cash, _end) in enumerate(s.r):
            up, v = B.ROUNDS[k][2] > 100, "abcabc"[k]
            s.say += [(t + .3, f"~{('ask', 'hey', 'hm')[k % 3]}_{v}"), (o + .08, f"~{'huh' if k == 5 or not up else 'ooh'}_{v}"), (cash + .15, f"~{'yay' if up else 'sad'}_{v}")]
        s.say += [(o + TWIST + .1, "~wow_c"), (cash + 1.0, "~laugh_c"), (.4, "~happy_a"), (1.2, "~talk_b"), (s.run + .2, "~yay_a"), (s.run + .3, "~yay_b"), (s.run + 1.6, "~ask_c")]
    s.ev += [(opn + TWIST - .02, "whoosh", 0), (opn + TWIST + 1.1, "thud", 5)]
    return s


def main():
    if sys.argv[1] == "times":
        s = make("boxes", sys.argv[2])
        json.dump({"t0": s.t0, "rounds": s.r, "run": s.run, "twist": TWIST}, open("paper_boxes2.json", "w"))
        print(s.r, s.run, math.ceil(s.run * F.FPS) + F.LOOP, "pictures")
        return
    if sys.argv[1] == "--cover":
        f = F.picture(sys.argv[2])
        F.shade(f.getCanvas(), 760)
        X.text(f.getCanvas(), 540, 330, "WHAT IS", 200, max_w=940)
        X.text(f.getCanvas(), 540, 540, "INSIDE?", 270, F.YEL, max_w=940)
        f.makeImageSnapshot().save(sys.argv[3], skia.kJPEG, 94)
        return
    R.make = make
    F.main()


if __name__ == "__main__":
    main()
