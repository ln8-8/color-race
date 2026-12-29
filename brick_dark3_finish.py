"""Pause the light 3 in a kitchen of toy bricks: the words. Same steps and options as neon_dark2_finish.py."""
import neon_dark2_finish as N

N.FILE, N.TITLE, N.READY = "brick_dark3.json", ("WHAT DO COUNTRIES DO", "AT 3 A.M.?"), [800, 800, 1130]
N.SAY = {"n0": "What do countries do in the kitchen, at three in the morning? Stop the video when the light is on!", "n1": "Round one. Easy!", "n2": "Round two. Faster!",
         "n3": "Round three. Good luck!", "n9": "Did you catch all three? Tell me who you saw!"}
N.FOUND = [("CAUGHT!", "ITALY TAKES A BATH!"), ("CAUGHT!", "USA SURFS A PIZZA!"), ("AT HOME", "CANADA!!!")]
N.SAYS = ["IT'S A HOT TUB!", "BEST WAVE EVER!", "FINALLY, NICE WEATHER!"]
N.BUBBLE, N.DROP = [(640, 640), (690, 690), (640, 560)], 20
N.AFTER = ["TWO MORE MINUTES!", "WHAT PIZZA?", "CLOSE THE DOOR!"]

if __name__ == "__main__":
    N.main()
