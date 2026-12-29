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

## Go inside the chip
On the iPhone, press **Go inside the chip**. It opens the phone, flies to the processor and keeps going until you can count
atoms. Scroll to take over, drag to look around, Esc to leave.

- **True to size:** the chip (88 mm², 11.8 billion transistors), the distance between gates (about 51 nm) and between fins and the
  finest wires (28 nm), and the silicon crystal, where every atom is in its real place.
- **Made up:** Apple keeps its layout secret, so where each block sits, the exact wires and the small parts around the chip are a
  typical chip, not this one. Sizes of the upper wiring layers are typical figures. Layers fade as you reach them so you can
  fall through. In a real chip the gaps between the wires are filled with glass.

## Zoom in anywhere
On the iPhone, keep scrolling past the normal limit. The spot under the cursor keeps growing: screen, glass, aluminium, steel,
gold, copper, plastic, circuit board, foam or graphite, down to atoms. Move the mouse and scroll to aim at another spot. Scroll
back out, or press Esc, to return. On the processor it leads into the chip.

- **Real:** which material you land on comes from the model. Sizes follow measured ones where they are known: screen dots 55 µm
  apart, holes in the aluminium's skin about 100 nm apart, metal atoms and graphite sheets at their true distances.
- **Made up:** the exact scratches, grains and lumps. It shows what that kind of material typically looks like, not a scan of
  this phone. Colours stop meaning anything below about 400 nm, so it turns grey there like an electron microscope picture.

## How it fits together
| File | Job |
|---|---|
| `library/*.json` | one card per model: author, licence, part names, what each part does, how it comes apart |
| `src/real.js` | loads a model and splits it into parts |
| `src/apart.js` | takes a model apart in layers, one piece after another |
| `src/finish.js` | realistic plastic, metal, rubber and lacquer for models that came with plain colours |
| `src/view.js` | film lights with a visible beam, backdrop, lens blur, soft shadows (started from One of one) |
| `src/dive.js` | the dive into the iPhone's chip: board, chip, wiring, switches and atoms, all built to scale, and the timeline that runs it |
| `src/grain.js` | zoom in anywhere: one formula per material for its surface, and its atoms |
| `src/chipface.js`, `src/faceworker.js` | draws the face of the chip, in the background |
| `src/main.js`, `src/index.html` | the page |
| `prepare.py`, `src/prepare.js`, `src/smooth.js` | run once per new model: rounds off blocky curves and saves `smooth.glb` next to the original |
| `build.py` | puts it all in `dist/` |
| `tests/use.py` | uses the page like a person |
| `tests/parts.py` | clicks every part of every model |
| `tests/dive.py` | plays the dive, jumps around in it, turns into every corner and leaves again |
| `tests/deep.py` | scrolls into the materials down to atoms, looks around and comes back out |
| `tests/zoom.py` | zooms at the cursor and checks that everything always fits |

The model files are not in git. `build.py` looks for them in `../downloads/teardown-models/<name>/model.glb`.
On Windows, `Open teardown.bat` opens the page on the faster graphics card.

`research.py`, `fix.py`, `label.py`, `src/build.js`, `src/kit.js`, `src/casing.js` and `models/` belong to the first version, where an AI designed the models. The page no longer uses them.
