"""Draws the README's type as outlined SVGs, light and dark, and writes README.md. Needs fonttools + uharfbuzz."""
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
R = Path(__file__).resolve().parent.parent
A = R / "assets"; A.mkdir(exist_ok=True)
for old in A.glob("*.svg"): old.unlink()
FILE = R.parent / "shobin-portfolio/src/fonts/GeistSerif-Regular.ttf"
FONT = TTFont(FILE); HB = hb.Font(hb.Face(hb.Blob.from_file_path(str(FILE))))
GS, UPM = FONT.getGlyphSet(), FONT["head"].unitsPerEm
INK, PAPER = "#141312", "#fbfbfa"
GREY = ("#6e6e6b", "#8f8f8b")

HEADLINE = ["I design brands, interfaces,", "films and everyday tools."]
LINKS = [("work", "See my work", "https://www.shobin.art"), ("email", "Email me", "mailto:shobint7@gmail.com")]
CLIENTS = [("blurp", "Blurp"), ("nil", "NIL"), ("burgrix", "BURGRIX"), ("resilio", "Resilio"), ("herzens", "HERZENS")]

def line(text, size, track):
    s, x = size / UPM, 0
    pen = SVGPathPen(GS, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(HB, b, {"kern": True, "liga": False})
    for g, p in zip(b.glyph_infos, b.glyph_positions):
        GS[FONT.getGlyphName(g.codepoint)].draw(TransformPen(pen, (s, 0, 0, -s, x + p.x_offset * s, 0))); x += p.x_advance * s + track * size
    return pen.getCommands(), x - track * size

def save(name, w, h, label, draw, colours):
    for theme, c in zip(("light", "dark"), colours):
        (A / f"{name}-{theme}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}"><g fill="{c}">{draw}</g></svg>\n')

def path(d, y): return f'<path transform="translate(0 {y})" d="{d}"/>'
def pic(n, alt): return f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{n}-dark.svg"><img src="assets/{n}-light.svg" alt="{alt}"></picture>'

ls = [line(t, 64, -0.02) for t in HEADLINE]
save("headline", round(max(w for _, w in ls)) + 4, 190, " ".join(HEADLINE), "".join(path(d, 88 + i * 62) for i, (d, _) in enumerate(ls)), (INK, PAPER))
for k, t, _ in LINKS:
    d, w = line(t, 22, 0)
    save(f"link-{k}", round(w) + 24, 36, t, path(d, 23) + f'<rect y="30" width="{w:.1f}" height="1"/>', (INK, PAPER))
for k, t in CLIENTS:
    d, w = line(t, 20, 0)
    save(f"client-{k}", round(w) + 28, 34, t, path(d, 23), GREY)

(R / "README.md").write_text(f'''<p>{pic("headline", " ".join(HEADLINE))}</p>

Brand and concept designer at TIRON Agency in Dubai.

<br>

<p>{" ".join(f'<a href="{u}">{pic("link-" + k, t)}</a>' for k, t, u in LINKS)}</p>

<br><br>

<p>{" ".join(f'<a href="https://www.shobin.art/work/{k}">{pic("client-" + k, t)}</a>' for k, t in CLIENTS)}</p>
''')
