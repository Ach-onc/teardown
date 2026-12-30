"""The shapes of the big word on the home page, from narrow to wide -> src/word.json. Only needed again when the word or the font changes.
The font itself could stretch live, but redrawing letters this big in a browser stutters. Blending finished shapes does not."""
import io, json, pathlib
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from playwright.sync_api import sync_playwright

R = pathlib.Path(__file__).parent
FONT = R.parent / 'downloads' / 'fonts' / 'HubotSans.ttf'
WORD, WEIGHT, STOPS = 'Teardown', 720, (75, 87.5, 100, 112.5, 125)


class Pen(BasePen):
    def __init__(self, glyphs):
        super().__init__(glyphs)
        self.ops, self.at = '', []

    def _moveTo(self, p): self.ops += 'M'; self.at += p
    def _lineTo(self, p): self.ops += 'L'; self.at += p
    def _qCurveToOne(self, a, p): self.ops += 'Q'; self.at += (*a, *p)
    def _closePath(self): self.ops += 'Z'


letters = [{'ops': None, 'at': []} for _ in WORD]
for s in STOPS:
    f = instantiateVariableFont(TTFont(FONT), {'wdth': s, 'wght': WEIGHT})
    f = TTFont(io.BytesIO((lambda b: (f.save(b), b.getvalue())[1])(io.BytesIO())))
    glyphs, names, em = f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
    for c, l in zip(WORD, letters):
        pen = Pen(glyphs)
        glyphs[names[ord(c)]].draw(pen)
        assert l['ops'] in (None, pen.ops), 'the shapes must match to be blended'
        l['ops'] = pen.ops
        l['at'].append([round(x / em, 4) for x in pen.at])
with sync_playwright() as p:                                            # where the browser would put each letter
    b = p.chromium.launch(channel='chrome', headless=True)
    pg = b.new_page()
    (R / 'shots').mkdir(exist_ok=True)
    page = R / 'shots' / 'word.html'
    page.write_text(f'<style>@font-face{{font-family:H;src:url("{FONT.as_uri()}");font-weight:200 900;font-stretch:75% 125%}}b{{font:{WEIGHT} 1000px H;letter-spacing:-.02em;white-space:nowrap}}</style><b>{WORD}</b>', 'utf-8')
    pg.goto(page.as_uri())
    pg.evaluate("document.fonts.load('720 100px H')")
    xs = [pg.evaluate('''s => { const b = document.querySelector('b'), r = document.createRange(), t = b.firstChild; b.style.fontStretch = s + '%'; const x = i => { r.setStart(t, i); r.setEnd(t, i + 1); return r.getBoundingClientRect(); }, a = x(0).left; return [...t.data].map((_, i) => +((x(i).left - a) / 1000).toFixed(4)).concat(+((x(t.length - 1).right - a) / 1000 + .02).toFixed(4)); }''', s) for s in STOPS]
    b.close()
(R / 'src' / 'word.json').write_text(json.dumps({'x': xs, 'letters': letters}, separators=(',', ':')))
print('narrow to wide:', [x[-1] for x in xs], (R / 'src' / 'word.json').stat().st_size, 'bytes')
