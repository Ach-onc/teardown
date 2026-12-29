# Teardown

Real objects you can take apart in your browser: one good model per kind of device.

The 3D models are made by people who share them under Creative Commons licences. Each one is credited on the page.
No AI makes the models. The short part descriptions were written with an AI's help. Each piece was looked at, but only a few were checked against repair guides.

| Model | Author | Licence |
|---|---|---|
| [iPhone 12](https://sketchfab.com/3d-models/iphone-12-teardown-708eaa5d195544918e5f70b69eedcdfa) | Peter_D | CC BY 4.0 |
| [Victorinox multitool](https://sketchfab.com/3d-models/victorinox-multitool-knife-a3f1fa2a50134e549532914adba2cf0a) | Halil Kantarci | CC BY 4.0 |
| [Electric guitar](https://sketchfab.com/3d-models/electric-guitar-animated-exploded-view-36592d5c6f084d46b0b3daaa643c07e7) | Addison Moyer | CC BY 4.0 |
| [Radial air engine](https://sketchfab.com/3d-models/3d-printable-radial-pneumatic-engine-3cbddbecd6c5462391e9936a3ccd7d32) | Slava Z. | CC BY 4.0 |

Changes made to them: new lighting, new surfaces on the guitar and the engine, rounder curves on everything except the iPhone, leftover objects hidden, and a new take-apart for everything except the iPhone, whose author animated it.

Use the bar to take the model apart: the camera always pulls back so everything fits. Drag to turn it, and scroll to zoom in on whatever the cursor points at. Click a part to outline it and look around it. Click it again to see it on its own. Esc goes back.

## How it fits together
| File | Job |
|---|---|
| `library/*.json` | one card per model: author, licence, part names, what each part does, how it comes apart |
| `src/real.js` | loads a model and splits it into parts |
| `src/apart.js` | takes a model apart in layers, one piece after another |
| `src/finish.js` | realistic plastic, metal, rubber and lacquer for models that came with plain colours |
| `src/view.js` | film lights with a visible beam, backdrop, lens blur, soft shadows (started from One of one) |
| `src/main.js`, `src/index.html` | the page |
| `prepare.py`, `src/prepare.js`, `src/smooth.js` | run once per new model: rounds off blocky curves and saves `smooth.glb` next to the original |
| `build.py` | puts it all in `dist/` |
| `tests/use.py` | uses the page like a person |
| `tests/parts.py` | clicks every part of every model |
| `tests/zoom.py` | zooms at the cursor and checks that everything always fits |

The model files are not in git. `build.py` looks for them in `../downloads/teardown-models/<name>/model.glb`.
On Windows, `Open teardown.bat` opens the page on the faster graphics card.

`research.py`, `fix.py`, `label.py`, `src/build.js`, `src/kit.js`, `src/casing.js` and `models/` belong to the first version, where an AI designed the models. The page no longer uses them.
