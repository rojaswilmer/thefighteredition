"""Generate SVG wordmark assets for THE FIGHTER EDITION(R) from Montserrat outlines."""
import re
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen

FONT = '/usr/share/fonts/truetype/sand-box/google/Montserrat/Montserrat-VariableFont_wght.ttf'

def load(w):
    return instancer.instantiateVariableFont(TTFont(FONT), {'wght': w})

def layout(font, segments, size, tracking_em):
    """segments: list of (text, glyph_scale). Returns [(glyph, x, scale)] and advance width."""
    upm = font['head'].unitsPerEm
    s = size / upm
    cmap = font.getBestCmap(); hmtx = font['hmtx']
    flat = [(ch, sc) for text, sc in segments for ch in text]
    out = []; x = 0.0
    for i, (ch, sc) in enumerate(flat):
        g = cmap[ord(ch)]
        if ch != ' ':
            out.append((g, x, sc))
        x += hmtx[g][0] * s * sc
        if i < len(flat) - 1:
            x += tracking_em * size
    return out, x

def ink_x(font, placed, size):
    upm = font['head'].unitsPerEm; s = size / upm
    gs = font.getGlyphSet(); lo, hi = 1e9, -1e9
    for g, x, sc in placed:
        bp = BoundsPen(gs); gs[g].draw(bp)
        if bp.bounds is None: continue
        lo = min(lo, x + bp.bounds[0] * s * sc); hi = max(hi, x + bp.bounds[2] * s * sc)
    return lo, hi

def ink_y(font, placed, size, baseline):
    upm = font['head'].unitsPerEm; s = size / upm
    gs = font.getGlyphSet(); lo, hi = 1e9, -1e9
    for g, x, sc in placed:
        bp = BoundsPen(gs); gs[g].draw(bp)
        if bp.bounds is None: continue
        lo = min(lo, baseline - bp.bounds[3] * s * sc); hi = max(hi, baseline - bp.bounds[1] * s * sc)
    return lo, hi

def fmt(n):
    return f'{n:.2f}'.rstrip('0').rstrip('.')

def draw(font, placed, size, dx, baseline):
    upm = font['head'].unitsPerEm; s = size / upm
    gs = font.getGlyphSet(); frags = []
    for g, x, sc in placed:
        pen = SVGPathPen(gs); gs[g].draw(pen)
        d = pen.getCommands()
        if not d: continue
        d = re.sub(r'-?\d+\.\d+', lambda m: fmt(float(m.group(0))), d)
        k = s * sc
        frags.append(f'<path transform="translate({fmt(dx + x)} {fmt(baseline)}) scale({k:.5f} -{k:.5f})" d="{d}"/>')
    return frags

def logo(logo_width, bold_w=800, light_w=400, word_track=0.42, tag_track=0.55):
    """Builds the logo block with its ink left edge at x=0 and cap top at y=0.
    Returns (fragments, rule, width, height)."""
    bold = load(bold_w); light = load(light_w)
    word_size = 100.0
    segs = [('THE FIGHTER EDITION', 1.0), ('\u00ae', 0.36)]
    placed, _ = layout(bold, segs, word_size, word_track)
    x0, x1 = ink_x(bold, placed, word_size)
    word_size *= logo_width / (x1 - x0)
    placed, _ = layout(bold, segs, word_size, word_track)
    x0, x1 = ink_x(bold, placed, word_size)
    word_dx = -x0

    tsegs = [('WEAR YOUR FIGHTER.', 1.0)]
    tsize = word_size * 0.34
    tp, _ = layout(light, tsegs, tsize, tag_track)
    tx0, tx1 = ink_x(light, tp, tsize)
    tsize *= (logo_width * 0.58) / (tx1 - tx0)
    tp, _ = layout(light, tsegs, tsize, tag_track)
    tx0, tx1 = ink_x(light, tp, tsize)
    tag_dx = (logo_width - (tx1 - tx0)) / 2 - tx0

    cap = bold['OS/2'].sCapHeight * word_size / bold['head'].unitsPerEm
    word_base = cap
    gap1 = word_size * 0.40
    gap2 = word_size * 0.46
    rule_y = word_base + gap1
    tcap_top, tbot = None, None
    # tagline cap top
    tcap = light['OS/2'].sCapHeight * tsize / light['head'].unitsPerEm
    tag_base = rule_y + gap2 + tcap
    _, tbot = ink_y(light, tp, tsize, tag_base)

    frags = draw(bold, placed, word_size, word_dx, word_base)
    frags += draw(light, tp, tsize, tag_dx, tag_base)
    sw = word_size * 0.016
    rule = (f'<line x1="0" y1="{fmt(rule_y)}" x2="{fmt(logo_width)}" y2="{fmt(rule_y)}" '
            f'stroke="#fff" stroke-width="{sw:.2f}"/>')
    return frags, rule, logo_width, tbot

def compose(canvas_w, canvas_h, logo_width, bg=True, pad_ratio=0.0):
    frags, rule, lw, lh = logo(logo_width)
    # shift into canvas
    dx = (canvas_w - lw) / 2
    dy = (canvas_h - lh) / 2
    body = f'<g transform="translate({fmt(dx)} {fmt(dy)})"><g fill="#fff">{"".join(frags)}</g>{rule}</g>'
    b = f'<rect width="{canvas_w}" height="{canvas_h}" fill="#000"/>' if bg else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(canvas_w)} {fmt(canvas_h)}" '
            f'width="{fmt(canvas_w)}" height="{fmt(canvas_h)}" role="img" '
            f'aria-label="THE FIGHTER EDITION® — WEAR YOUR FIGHTER.">'
            f'<title>THE FIGHTER EDITION® — WEAR YOUR FIGHTER.</title>{b}{body}</svg>\n'), lw, lh

if __name__ == '__main__':
    svg, lw, lh = compose(1200, 630, 860, bg=True)
    open('assets/og-image.svg', 'w').write(svg)
    # standalone logo, tight, transparent
    frags, rule, lw, lh = logo(1000)
    pad = 12
    W = lw + 2 * pad; H = lh + 2 * pad
    body = f'<g transform="translate({pad} {pad})"><g fill="#fff">{"".join(frags)}</g>{rule}</g>'
    open('assets/logo.svg', 'w').write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {fmt(W)} {fmt(H)}" width="{fmt(W)}" height="{fmt(H)}" '
        f'role="img" aria-label="THE FIGHTER EDITION® — WEAR YOUR FIGHTER.">'
        f'<title>THE FIGHTER EDITION® — WEAR YOUR FIGHTER.</title>{body}</svg>\n')
    print('logo block', lw, lh)
