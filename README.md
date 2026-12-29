# Teardown

Type the name of a thing and get a 3D model you can take apart, with what each part does.

**Status: early test.** It runs from the command line on a few objects to see how good the designs are.

    python research.py "film camera"   # look it up, design it   -> models/film-camera.json
    python fix.py film-camera          # measure, photograph and correct it
    python label.py film-camera        # letters and numbers printed on it
    python build.py                    # -> dist/index.html, open it in a browser

Needs Python, `pip install playwright pillow`, Chrome, and a free Gemini key in `.env` as `GEMINI_API_KEY=...`.

| File | Job |
|---|---|
| `research.py` | finds iFixit and Wikipedia text, asks Gemini for a parts list, checks its quotes are real |
| `build_prompt.txt`, `fix_prompt.txt` | what Gemini is told |
| `src/build.js` | turns a parts list into 3D shapes |
| `src/kit.js` | ready-made parts: circuit boards, chips, motors, batteries, screws |
| `src/casing.js` | smooth moulded casings, with holes cut wherever a button pokes through |
| `src/surface.js` | materials: plastics, rubber, metals, leather, glass |
| `src/view.js` | studio lights, lens blur, soft shadows (from One of one) |
| `src/check.js` | finds parts that collide, float, or cannot come out |
| `src/main.js`, `src/index.html` | the page |
| `shot.py`, `look.py`, `fix.py` | quick screenshots, finished photos, and the correction round |
| `tests/use.py` | uses the page like a person |

A part is **confirmed** only when the words Gemini quotes are really in a source about that exact product. If the source is only about
that kind of thing it says **typical**, and everything else says **best guess**.
Shapes and sizes are always Gemini's estimate, even for confirmed parts. The small components, traces and part numbers on circuit
boards are decoration made up by the code.

Reference text comes from iFixit (CC BY-NC-SA) and Wikipedia (CC BY-SA).
