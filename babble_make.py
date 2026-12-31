"""Cartoon babble: short nonsense words, pitched up, so the countries can react without any narrator. Writes assets/babble/<name>.wav (needs kokoro).
  python babble_make.py MODEL.onnx VOICES.bin"""
import os
import sys

import numpy as np
import soundfile as sf
import soxr
from kokoro_onnx import Kokoro

SAY = {"hey": ("Hey!", 1.5), "wait": ("Wayt?", 1.45), "no": ("No!", 1.45), "huh": ("Huh?", 1.5), "ooh": ("Ooooh!", 1.5), "wow": ("Wow!", 1.5), "aah": ("Aaaah!", 1.6),
       "happy": ("Ba-doo pa-dee!", 1.6), "sad": ("Oh, no no no.", 1.5), "talk": ("Meeka lo-ba doo.", 1.6), "ask": ("Bo na dee ka?", 1.6), "angry": ("Gra-ba da-ko!", 1.35), "laugh": ("Ha ha ha ha!", 1.6), "hm": ("Hmm.", 1.4), "yay": ("Yaaay!", 1.6)}
WHO = {"a": ("am_puck", 1.0), "b": ("af_bella", .93), "c": ("bm_lewis", 1.12)}

if __name__ == "__main__":
    k, here = Kokoro(*sys.argv[1:3]), os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "babble")
    os.makedirs(here, exist_ok=True)
    for w, (voice, f) in WHO.items():
        for n, (t, p) in SAY.items():
            a, sr = k.create(t, voice=voice, speed=.8, lang="en-us")
            b = np.where(np.abs(a) > .015)[0]
            a = soxr.resample(a[max(0, b[0] - 600):b[-1] + 900].astype(np.float32), sr * p * f, sr)
            a *= .8 / np.abs(a).max()
            a[-400:] *= np.linspace(1, 0, 400)
            sf.write(f"{here}/{n}_{w}.wav", a, sr, subtype="PCM_16")
            print(n, w, round(len(a) / sr, 2), end="; ")
