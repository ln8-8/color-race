"""Narration starts -> data/timeline.js (CUES, VOICE, DUR) and cues.json for the .srt."""
import json, os
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUR = 49.6
START = {'l01': 0.15, 'l02': 4.55, 'l03': 8.6, 'l04': 12.75, 'l05': 16.2, 'l06': 20.3, 'l07': 24.75,
         'l08': 27.1, 'l09': 31.0, 'l10': 33.5, 'l11': 40.45, 'l12': 43.9}
lines = json.load(open(os.path.join(HERE, 'voices', 'lines.json')))
dur = json.load(open(os.path.join(HERE, 'voices', 'dur.json')))
ids = [l['id'] for l in lines]
cues, voice = [], []
for k, l in enumerate(lines):
    t0 = START[l['id']]
    t1 = max(t0 + dur[l['id']] + 0.6, t0 + 1.8)
    if k + 1 < len(lines):
        t1 = min(t1, START[ids[k + 1]] - 0.05)
    assert t1 - t0 >= dur[l['id']] + 0.3, (l['id'], t0, t1)
    if k + 1 < len(lines):
        assert t0 + dur[l['id']] < START[ids[k + 1]] - 0.2, l['id']
    cues.append({'t0': round(t0, 2), 't1': round(min(t1, DUR - 0.1), 2), 'text': l['sub']})
    voice.append({'t': t0, 'id': l['id'], 'dur': dur[l['id']]})
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
open(os.path.join(HERE, 'data', 'timeline.js'), 'w').write(
    f"export const DUR = {DUR};\nexport const CUES = {json.dumps(cues)};\nexport const VOICE = {json.dumps(voice)};\n")
json.dump(cues, open(os.path.join(HERE, 'cues.json'), 'w'), indent=1)
for c in cues: print(c)
