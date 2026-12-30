"""The thumbnail picture: ANG=22 PYTHONPATH=. python glass_world_thumb.py OUT 1280 64"""
import math
import os
import sys
src = open("glass_world.py").read().split("\nnow = None")[0]
sys.argv = ["x", sys.argv[1], sys.argv[2], sys.argv[3], "0"]
__file__ = os.path.abspath("glass_world.py")
exec(src)
WHO = "US BR JP FR IN DE GB CA MX KR TR AR IT ES AU ZA SE NG".split()
D[3] = dict(D[3]); D[3]["who"] = WHO
balls, spins, slides, start, end = build(3)
sc.render.use_motion_blur = False
S0 = G.BOARDS[3]["len"] - 1.6
R = 1.0
P = [(-2.75,3.2,1.22,-10),(0.0,3.6,1.35,0),(2.75,3.1,1.22,12),(-1.45,.9,1,5),(1.45,1.0,1,-8),(-3.7,.6,1,14),(3.75,.5,1,-14),
     (-.1,-1.3,.95,8),(-2.5,-1.6,.95,-6),(2.4,-1.5,.95,9),(-4.7,-1.9,.95,0),(4.7,-1.8,.95,4),(-1.2,-3.7,.95,0),(1.3,-3.8,.95,6),(3.6,-4,.95,0),(-3.5,-4,.95,9),(.1,-6,.95,0),(-2.4,-6.2,.95,0)]
co_s = S0 + 9.6
for o, (x, s, r, a) in zip(balls, P):
    o.scale = (r / RAD,) * 3
    o.location = (x, -(S0 + s), r)
    o.rotation_mode = "XYZ"
    o.rotation_euler = (math.radians(-32), math.radians(a), math.radians(float(os.environ.get("ANG", "0")) + a - x * 5))
end.location.z = -1.5; start.location.z = -1.5
a, b = Vector(G.world(0, S0 + 9.6, 4.9)), Vector(G.world(0, S0 + .2, 1.55))
co.location, co.rotation_quaternion = a, (b - a).to_track_quat("-Z", "Y")
cam.lens = 33
sc.frame_set(2)
K.shoot(OUT, "thumb.jpg")
