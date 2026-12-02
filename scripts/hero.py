"""One animated SVG: gold ASCII marble banner + tagline + live contribution graph, with a ripple
travelling left->right through the marble (including beneath the graph).
Stdlib only, so the hourly GitHub Action can run it.
Usage: python hero.py <username> <out.svg>   (LEVELS_FILE + TOTAL env for offline testing)"""
import datetime as dt, html, json, math, os, re, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

USER, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
def data(name):
    for p in (os.path.join(HERE, name), os.path.join(HERE, '..', 'assets', name)):
        if os.path.exists(p): return json.load(open(p))
    raise FileNotFoundError(name)
M = data('marble.json'); FONTS = data('fonts.json'); GLOW = data('glow.json')['b64']
tokscale = ElementTree.parse(Path(HERE).parent / 'assets' / 'tokscale.svg')
metrics = {node.get('id'): node.text for node in tokscale.iter() if node.get('id') in {'tokens', 'rank'}}

# ---------- contributions ----------
class P(HTMLParser):
    def __init__(s): super().__init__(); s.days = {}; s.in_h2 = False; s.h2 = ''
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == 'td' and 'ContributionCalendar-day' in (a.get('class') or '') and a.get('data-date'):
            s.days[a['data-date']] = int(a.get('data-level') or 0)
        if tag == 'h2' and not s.h2: s.in_h2 = True
    def handle_endtag(s, tag):
        if tag == 'h2': s.in_h2 = False
    def handle_data(s, d):
        if s.in_h2: s.h2 += d
if os.environ.get('LEVELS_FILE'):
    first, lv = open(os.environ['LEVELS_FILE']).read().split()
    d0 = dt.date.fromisoformat(first)
    days = {(d0 + dt.timedelta(i)).isoformat(): int(c) for i, c in enumerate(lv)}
    total = os.environ.get('TOTAL', '')
else:
    req = urllib.request.Request(f'https://github.com/users/{USER}/contributions', headers={'User-Agent': 'Mozilla/5.0'})
    p = P(); p.feed(urllib.request.urlopen(req, timeout=30).read().decode())
    days = p.days; total = (re.search(r'([\d,]+)\s+contributions?', p.h2) or [None, ''])[1]
if not days: sys.exit('no contribution data found')
dates = sorted(days)
start = dt.date.fromisoformat(dates[0]); end = dt.date.fromisoformat(dates[-1])
start -= dt.timedelta((start.weekday() + 1) % 7)
weeks = ((end - start).days // 7) + 1

# ---------- layout (character grid, 10 x 19 px cells) ----------
COLS, CW, CH = 120, 10, 19
ORIGINAL_ROWS = 34
ROWS = len(M['v'])
W, H = COLS * CW, ROWS * CH
TR = 16                      # tagline row
G_BOX = 20 * CH + 6          # graph box top (title sits just above)
PITCH, CELL = 19, 15
L0, L1 = 7, COLS - 7
RAMP = [(0, (44, 26, 2)), (0.30, (120, 76, 6)), (0.55, (206, 146, 18)), (0.74, (250, 196, 44)), (0.87, (255, 228, 120)), (0.95, (255, 246, 206)), (1, (255, 255, 255))]
def gold(x):
    x = max(0.0, min(1.0, x))
    for (p, a), (q, b) in zip(RAMP, RAMP[1:]):
        if x <= q:
            f = (x - p) / (q - p); return '#%02x%02x%02x' % tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))
    return '#ffffff'
GLYPHS = " .,:;-~=+*x%#&8@"

# dim the marble behind the tagline band and the graph block (soft edges)
def dimk(r, c):
    def band(r0, r1, k):
        dr = max(r0 - r, 0, r - r1)
        dc = max(L0 - 2 - c, 0, c - (L1 + 1))
        t = max(0.0, 1 - dr / 1.6) * max(0.0, 1 - dc / 4)
        return 1 - (1 - k) * t
    return min(band(TR, TR + 1, 0.12), band(18.8, 30.6, 0.15), band(33, 35, 0.12))

def marble(r, c):
    return M['v'][r][c] * dimk(r, c)

def mix(a, b, t):
    a = [int(a[i:i+2], 16) for i in (1, 3, 5)]; b = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(a[i] + (b[i] - a[i]) * max(0, min(1, t))) for i in range(3))
THEMES = {
  'dark': dict(glyph=lambda t: gold(0.28 + 0.80 * t ** 0.8), bg='#050301', panel='#070402', title='#fff6dc', tag='#ffd35c',
               rule='#7a5208', stroke='#5a3d0a', label='#e8c46a', label2='#c89b3c', lv0s='#3a2a0e',
               lv=['#21180b', '#6b4708', '#b8800e', '#f2b82a', '#ffe9a0']),
  'light': dict(light=True, glyph=lambda t: mix('#f1e2b8', '#d69a12', t ** 0.9), bg='#ffffff', panel='#ffffff', title='#3a2604', tag='#b07a0c',
               rule='#c9a55a', stroke='#d9c08a', label='#7a5a1e', label2='#8a6a2a', lv0s='#e6dcc2',
               lv=['#f5f0e4', '#ecc96a', '#d9a21e', '#a8740c', '#5e3d05']),
}
def render(P, OUT):
    # ---------- svg ----------
    NCLS = 14
    PER = 8.0
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    css = [f"@font-face{{font-family:HM;src:url(data:font/{FONTS['reg']['fmt']};base64,{FONTS['reg']['b64']}) format('{FONTS['reg']['fmt']}')}}",
           f"@font-face{{font-family:HM;font-weight:bold;src:url(data:font/{FONTS['bold']['fmt']};base64,{FONTS['bold']['b64']}) format('{FONTS['bold']['fmt']}')}}",
           "text{font-family:HM,ui-monospace,Menlo,Consolas,monospace;font-size:16.6px}",
           ".b{font-weight:bold}",
           # one travelling wave packet = a column bobs once as it passes; two packets per 20s loop
           f".w{{animation:rip {PER}s linear infinite}}",
           # one wave packet per loop; it leaves on the right exactly as the next enters on the left
           "@keyframes rip{0%{transform:translate(0,0);animation-timing-function:ease-in-out}"
           "4%{transform:translate(1.4px,-3.2px);animation-timing-function:ease-in-out}"
           "8%{transform:translate(-1.4px,3.2px);animation-timing-function:ease-in-out}"
           "12%{transform:translate(.7px,-1.4px);animation-timing-function:ease-in-out}"
           "16%,100%{transform:translate(0,0)}}"]
    for i in range(NCLS):
        t = (i + 0.5) / NCLS
        css.append(f'.c{i}{{fill:{"url(#foil)" if P.get("light") and t > 0.5 else P["glyph"](t)}}}')
    o.append('<style>' + ''.join(css) + '</style>')
    o.append('<defs><clipPath id="clip"><rect width="%d" height="%d" rx="8"/></clipPath>'
             '<filter id="g" x="-80%%" y="-80%%" width="260%%" height="260%%"><feGaussianBlur stdDeviation="2.4" result="b"/>'
             '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
             '<linearGradient id="bev" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/>'
             '<stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></linearGradient>'
             '<linearGradient id="foil" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="180" y2="90" spreadMethod="reflect">'
             '<stop offset="0" stop-color="#9a6508"/><stop offset=".35" stop-color="#e3a91c"/><stop offset=".55" stop-color="#ffe17a"/>'
             '<stop offset=".7" stop-color="#e8b02a"/><stop offset="1" stop-color="#a86f0a"/></linearGradient></defs>' % (W, H))
    # Fade the canvas into GitHub's page color below the last line of text.
    o.append(
        f'<defs><linearGradient id="bioFade" gradientUnits="userSpaceOnUse"'
        f' x1="0" y1="{H - 30}" x2="0" y2="{H}">'
        '<stop offset="0" stop-color="white"/>'
        '<stop offset="1" stop-color="white" stop-opacity="0"/>'
        '</linearGradient><mask id="bioBlend" maskUnits="userSpaceOnUse"'
        f' x="0" y="0" width="{W}" height="{H}">'
        f'<rect width="{W}" height="{H}" fill="url(#bioFade)"/>'
        '</mask></defs>'
    )
    o.append('<g clip-path="url(#clip)" mask="url(#bioBlend)">')
    o.append(f'<rect width="{W}" height="{H}" fill="{P["bg"]}"/>')
    if P.get('light'):   # glow image defined once; each wave group shows its own slice so the halo ripples with the glyphs
        o.append(f'<defs><image id="gl-original" href="data:image/png;base64,{GLOW}" width="{W}" height="{ORIGINAL_ROWS * CH}" preserveAspectRatio="none"/><g id="gl"><use href="#gl-original"/><use href="#gl-original" transform="translate(0 {2 * ORIGINAL_ROWS * CH}) scale(1 -1)"/></g></defs>')

    # marble glyphs, grouped by column and 4-row band so each group can ride the wave
    BAND = 4
    for c in range(COLS):
        for b0 in range(0, ROWS, BAND):
            items = []
            for r in range(b0, min(ROWS, b0 + BAND)):
                v = marble(r, c)
                gi = min(15, int(v * 16))
                if gi == 0: continue
                cls = min(NCLS - 1, int(max(v, 0.2) * NCLS))
                items.append(f'<text x="{c*CW}" y="{r*CH+15}" class="c{cls}">{html.escape(GLYPHS[gi])}</text>')
            glow = ''
            if P.get('light'):
                near = any(marble(rr, cc) > 0.45
                           for rr in range(max(0, b0 - 1), min(ROWS, b0 + BAND + 1))
                           for cc in range(max(0, c - 2), min(COLS, c + 3)))
                if near:
                    k = f'k{c}_{b0}'
                    glow = (f'<clipPath id="{k}"><rect x="{c*CW}" y="{b0*CH}" width="{CW}" height="{BAND*CH}"/></clipPath>'
                            f'<use href="#gl" clip-path="url(#{k})"/>')
            if not items and not glow: continue
            delay = -(PER * (1 - c / COLS)) + 0.35 * math.sin(b0 * 0.45)   # curved front; seamless wrap right -> left
            o.append(f'<g class="w" style="animation-delay:{delay:.3f}s">' + glow + ''.join(items) + '</g>')

    # tagline
    def T(x, y, s, fill, bold=False, size=None, extra=''):
        st = f' style="font-size:{size}px"' if size else ''
        return f'<text x="{x}" y="{y}" fill="{fill}"{st}{" class=\"b\"" if bold else ""}{extra}>{html.escape(s)}</text>'
    _t1 = 'PRETTY FLY FOR AN AI GUY.'
    o.append(f'<rect x="{L0*CW - 10}" y="{TR*CH - 3}" width="{len(_t1)*CW + 20}" height="{CH + 6}" rx="6" fill="{P["panel"]}" fill-opacity=".92"/>')
    o.append(f'<rect x="{L1*CW - len("zero-to-one builder")*CW - 10}" y="{TR*CH - 3}" width="{len("zero-to-one builder")*CW + 20}" height="{CH + 6}" rx="6" fill="{P["panel"]}" fill-opacity=".92"/>')
    o.append(T(L0*CW, TR*CH+15, _t1, P['title'], True))
    tag = 'zero-to-one builder'
    o.append(T(L1*CW - len(tag)*CW, TR*CH+15, tag, P['tag'], True))
    o.append(T(L0*CW, (TR+1)*CH+15, '═' * (L1 - L0), P['rule']))

    # ---- contribution graph, laid out like GitHub's own (title, bordered box, months, days, Less/More) ----
    SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
    def S(x, y, s, fill, size, anchor='start', weight='400'):
        return (f'<text x="{x}" y="{y}" fill="{fill}" text-anchor="{anchor}" '
                f'style="font-family:{SANS};font-size:{size}px;font-weight:{weight}">{html.escape(s)}</text>')
    LV = P['lv']
    BX, BY = L0*CW, G_BOX
    BW, BH = (L1 - L0)*CW, 214
    _tw = int(len(f'{total} contributions in the last year') * 8.6) + 24
    o.append(f'<rect x="{BX - 10}" y="{BY - 34}" width="{_tw}" height="30" rx="6" fill="{P["panel"]}" fill-opacity=".92"/>')
    o.append(S(BX, BY - 13, f'{total} contributions in the last year', P['title'], 17, weight='600'))
    o.append(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" rx="6" fill="{P["panel"]}" fill-opacity=".9" stroke="{P["stroke"]}" stroke-width="1"/>')
    GX = BX + 46; GT = BY + 40
    last = -9
    for w in range(weeks):
        d = start + dt.timedelta(w * 7)
        firsts = [d + dt.timedelta(i) for i in range(7) if (d + dt.timedelta(i)).day == 1]
        if firsts and w - last >= 3 and w < weeks - 2:
            o.append(S(GX + w*PITCH, GT - 10, firsts[0].strftime('%b'), P['label'], 13)); last = w
    for i, nm in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        o.append(S(BX + 14, GT + i*PITCH + 12, nm, P['label'], 13))
    def sq(x, y, lv, size=CELL):
        extra = f' stroke="{P["lv0s"]}" stroke-width=".8"' if lv == 0 else ''
        return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="3" fill="{LV[lv]}"{extra}/>'
    d = start
    while d <= end:
        k = d.isoformat()
        if k in days:
            w = (d - start).days // 7; r = (d.weekday() + 1) % 7
            o.append(sq(GX + w*PITCH, GT + r*PITCH, days[k]))
        d += dt.timedelta(1)
    fy = GT + 7*PITCH + 22
    lx = BX + BW - 18 - 34 - 5*(CELL+4) - 40
    o.append(S(lx, fy + 11, 'Less', P['label2'], 13))
    for i in range(5): o.append(sq(lx + 36 + i*(CELL+4), fy, i))
    o.append(S(lx + 36 + 5*(CELL+4) + 4, fy + 11, 'More', P['label2'], 13))

    # The ASCII field and ripple run continuously behind the Tokscale footer.
    footer_y = 34 * CH
    usage = f"{metrics['tokens']} tokens | {metrics['rank']} global rank by tokens"
    o.append(T(L0 * CW, footer_y - 13, '═' * (L1 - L0), P['rule']))
    o.append(T(L0 * CW, footer_y + 14, 'TOKSCALE / AI CODING USAGE', P['title'], True, 20))
    o.append(T(L0 * CW, footer_y + 40, usage, P['tag'], False, 18))
    o.append('</g></svg>')
    open(OUT, 'w').write('\n'.join(o))
    print(OUT, W, H, weeks, 'weeks', total, os.path.getsize(OUT), 'bytes')

render(THEMES['dark'], OUT)
if len(sys.argv) > 3: render(THEMES['light'], sys.argv[3])
