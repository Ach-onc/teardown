# Teardown

Type the name of a thing and get a 3D model you can take apart, with what each part does.

**Status: early test.** It runs from the command line on a few objects to see how good the designs are.

    python research.py "film camera"   # look it up, design it   -> models/film-camera.json
    python fix.py film-camera          # measure, photograph and correct it
    python build.py                    # -> dist/index.html, open it in a browser

Needs Python, `pip install playwright pillow`, Chrome, and a free Gemini key in `.env` as `GEMINI_API_KEY=...`.

| File | Job |
|---|---|
| `research.py` | finds iFixit and Wikipedia text, asks Gemini for a parts list, checks its quotes are real |
| `build_prompt.txt`, `fix_prompt.txt` | what Gemini is told |
| `src/build.js` | turns a parts list into 3D shapes |
| `src/check.js` | finds parts that collide, float, or cannot come out |
| `src/main.js`, `src/index.html` | the page |
| `shot.py`, `fix.py` | screenshots, and the correction round |

A part is **confirmed** only when the words Gemini quotes are really in a source about that exact product. If the source is only about
that kind of thing it says **typical**, and everything else says **best guess**.
Shapes and sizes are always Gemini's estimate, even for confirmed parts.

Reference text comes from iFixit (CC BY-NC-SA) and Wikipedia (CC BY-SA).
