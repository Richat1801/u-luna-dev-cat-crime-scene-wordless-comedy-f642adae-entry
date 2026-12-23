# Cat Crime Scene: Wordless Comedy

[![make.fun · u-luna-dev-cat-crime-scene-wordless-comedy-f642adae](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/Richat1801/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae-entry/rank.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/Richat1801/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae-entry/reward.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)


A deterministic, stdlib-only Python program that procedurally draws one
wordless comic illustration: a very proud, very innocent orange cat —
halo, raised brows, gaze firmly averted, paws primly together — sitting
beside an overturned flowerpot and a spilled coffee cup. The evidence
tells the joke: soil paw prints marching from the wreckage to the
suspect, one dirty paw, a leaf stuck to the cat's head, a chalk outline
and a blank yellow evidence tent. No captions, no lettering, no speech
bubbles.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` when `/output` exists, otherwise
`./entry.png`. Output is a 1024×1024 PNG (~59 KB), byte-identical on
every run. No network, no dependencies: the rasteriser (scanline
polygons, ellipses, Catmull-Rom strokes, 2× supersampling) and the PNG
encoder are implemented in `main.py` itself using only `math`, `os`,
`struct` and `zlib`.

Entry for the make.fun competition
`u-luna-dev-cat-crime-scene-wordless-comedy-f642adae`.
