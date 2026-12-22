"""Narration starts (src/timeline.js) + durations -> cues.json for subtitles and the .srt; checks overlaps."""
import json, os, re
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
vo = [(a, float(b)) for a, b in re.findall(r"\['(\w+)', ([\d.]+)\]", open(os.path.join(H, 'src/timeline.js')).read().split('export const NAME_T')[0])]
L = {l['id']: l for l in json.load(open(os.path.join(H, 'voices/lines.json')))}; dur = json.load(open(os.path.join(H, 'voices/dur.json')))
cues = []
for k, (i, t) in enumerate(vo):
    nx = vo[k+1][1] if k+1 < len(vo) else 48.5
    assert t+dur[i] < nx+.06, (i, t+dur[i], nx)
    if i[0] == 'n': continue        # the eight names are shown on the marbles
    cues.append(dict(t0=t, t1=round(min(nx-.05, max(t+dur[i]+(.1 if i == 'l11' else .6), t+1.8)), 2), text=L[i]['sub']))
json.dump(cues, open(os.path.join(H, 'cues.json'), 'w'), indent=1); print(len(cues), 'cues ok')
