# The Paper River Cup — treatment

Style: Flow-field Wind Lines (Lemo-Opuscar `flow-field`). Vertical 1080×1920, 30 fps, about 49 s.
Brief (films/…/BRIEF.json): bracket — two semi-finals with different challenges, then a final. Countries Iceland,
Germany, Colombia, Poland. Winner: Colombia. English narration, comment call at the end.

## Three candidate structures

1. **The river is the bracket (chosen).** One fictional river printed as an engraved chart: two arms (the two
   semi-finals) join in a lake and leave through one narrows (the final). Four paper boats ride the current.
   The flow field is the referee: a rock in the west arm, a whirlpool in the east arm, a fast jet in the narrows.
   Each challenge is a different native move of the medium (the coast/obstacle twists the lines; the field
   organises; the ramp crosses a threshold), and the ending is the field relaxing.
2. **Three locked charts.** Three separate tanks, one per match, each with a field and a scoreboard. Clear, but the
   bracket would be a slide, not a place, and the camera would have nothing to travel over.
3. **Countdown race.** One long race down one river with a timer. Simple, but only one challenge — no bracket.

Why 1: the bracket becomes geography, so the camera can pull up to show the whole tournament as one picture and dive
into each match; every result is decided by the field the viewer learns to read in the first seconds.

## Logline and arc

Four countries put paper boats on a river whose current is drawn as thousands of ink lines; the boat that reads the
lines best gets out. Setup: the hook and the river-as-bracket. Turn: in the final, Iceland leads by the bank while the
fastest (vermilion) line runs down the middle — Colombia steers into it and passes. Ending: Colombia crosses the
finish, the current relaxes back to ink, and we ask who should race next.

## Benchmark (grammar only)

- Meteorological streamline charts and engraved river/sea charts: double coastlines, italic water names, cartouches,
  one warm magnitude ramp. Learn: lines that follow a real field; legends printed in the same ramp.
- Sports broadcast race graphics: learn the clarity of "who is ahead" in one glance (name tags, a reading, a stamp).
- Not taken: any real chart layout, colour ramp, typeface, broadcast logo, real tournament marks.

## The field (derived, not placed by eye)

Fictional geography (no real map, no borders). The current is a 2-D potential flow: a stream function solved
(Laplace, scipy sparse solve) on the river with each bank held at a constant (west bank 0, island 0.5, east bank 1,
rock 0.25), so the flow splits evenly into the two arms and every streamline is a level line of ψ. The whirlpool is a
Gaussian vorticity patch solved as a Poisson problem with ψ = 0 on all banks, added with a strength that spins up in
time. Bank friction scales the speed (1 − 0.7·e^(−d/30)), so water by the banks and in front of the rock is slow.
Boats are integrated through the same field (RK4) plus a small steering term per boat. Speeds are model values in
knots (the model is fictional; no real statistic is claimed).

## Shot list

| # | Time | Framing / camera | What | Why |
|---|---|---|---|---|
| 1 | 0–4.4 | close on the start gates, slow push in | one ink line draws across blank paper and multiplies into the field; four boats bob; title block "4 COUNTRIES · 1 RIVER" | hook in the first second; teaches "lines = current" |
| 2 | 4.4–8.6 | pull-up to the whole river, north up | the river is printed as the bracket: SEMI-FINAL 1 · THE ROCK, SEMI-FINAL 2 · THE WHIRLPOOL, FINAL · THE NARROWS, FINISH; legend prints row by row | the signature shot: the tournament is a place |
| 3 | 8.6–20 | dive to the west arm, top-down follow, small rotation | Germany takes the middle into the rock's slack water (lines spread and drain to ink); Iceland rides the fast gap; readings in knots; stamp ICELAND ✓ | the coast/obstacle twists the lines |
| 4 | 20–30.5 | pan east over the island, then orbit round the whirlpool while descending | the field organises: lines tighten into a spiral, colour climbs the ramp, the core clears; Poland is caught and circles; Colombia skims the fast edge and slingshots out; stamp | the field organises |
| 5 | 30.5–39 | rise and follow up the lake into the narrows, top-down | the jet in the middle runs vermilion; Iceland leads by the bank (ochre, slow); Colombia steers into the red and passes at ~37.5 | the ramp crosses a threshold |
| 6 | 39–40.4 | locked with creep on the finish line | near-silence: music cut, current keeps running | the breath before the verdict |
| 7 | 40.4–43.4 | push in on Colombia's boat at the finish | WINNER · COLOMBIA cartouche prints; low piano and timpani | the verdict |
| 8 | 43.4–49 | long pull-back to the whole river | the field relaxes: speed drains, colour returns to ink; bracket cartouche with the champion; "Which country races next? Comment ↓" | an ending that answers the first line |

## Beat sheet / narration (spoken numbers spelled out, subtitles in digits)

| ~Start | Line |
|---|---|
| 0.1 | Your country is a paper boat, but which of 4 boats makes it out? |
| 4.6 | This river is the bracket. Every line is the current. |
| 8.9 | Semi-final 1: Iceland against Germany, and a rock. |
| 12.8 | Germany takes the middle line, straight into slack water. |
| 16.6 | Iceland rides the fast lines round it. Iceland is through! |
| 20.6 | Semi-final 2: Colombia against Poland. The water starts to turn. |
| 25.2 | Poland is pulled into the whirlpool. |
| 27.8 | Colombia rides the edge and slingshots out! |
| 31.0 | The final. The fastest line is red. |
| 34.6 | Iceland leads by the bank. Colombia goes for the red. |
| 40.6 | Colombia wins the river! |
| 43.6 | Which country should race next? Tell us in the comments. |

## Cue map

Pulse 100 bpm (0.6 s/beat) during the races, unmetred elsewhere. E minor.
- 0–4.4: a single high string harmonic (B5) over a low E drone; a pluck on the first line.
- 4.4–8.6: low strings swell; a harp pluck for each legend row and each bracket label.
- 8.6–20: pizzicato ostinato on the beat (E–B–G–B), low strings; a muffled low thump when Germany meets the rock;
  a mallet tone when Iceland is through (16.6 stamp lands on a beat).
- 20–30.5: strings climb (Em–C–D–B), the ostinato doubles, a low swirl rises with the whirlpool strength; a mallet
  on Colombia's slingshot.
- 30.5–39: full pulse, rising line; at the overtake (~37.5) an upward harp run.
- 39–40.4: music cut; current only.
- 40.4: low piano E + timpani on the verdict; bowed mallet chord.
- 43.4–49: open E-minor-add9 chord, harp spread, decays with the field; 1.2 s fade.

## Sound design table

| Section | Ambience bed | Main foley | Music |
|---|---|---|---|
| Hook | river noise (3 bands) driven by the on-screen current | pen scratch on the first line, paper | harmonic + drone |
| Bracket | river noise, soft | whoosh on the pull-up, paper ticks per printed row | strings swell, harp per row |
| Semi 1 | river noise, whistle on the fast gap | low muffled thump at the rock, paper stamp | pizzicato pulse |
| Semi 2 | river + rising swirl (band-passed noise sweeping) | gurgle when Poland is caught, whoosh on the slingshot, stamp | pulse doubles |
| Final | river at its loudest, whistle follows the jet | whoosh on the overtake | full pulse, harp run |
| Breath | river only | — | silence |
| Verdict | river | stamp | piano + timpani |
| Ending | river fades with the field | paper | open chord fades |

## Type, subtitles, titles

Newsreader (roman 600 for headings, italic for water names and subtitles) and IBM Plex Mono Medium for readings,
names and units; all OFL, self-hosted. Water names printed on the chart in letter-spaced italic. Readings at the end of
leaders. Cartouches: paper fill, double rule. Subtitles: Newsreader italic ~50 px on a soft elliptical paper wash,
centred, baseline above y = 1620 (the Shorts UI covers the bottom). English only.

## Characters

Paper boats: a folded paper hull in the country's colour, a sail with a simple flag patch, a mono name tag. No people,
kits, logos or trophies. No map of any real place, no borders.
