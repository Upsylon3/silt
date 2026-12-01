"""Revise Silt_Worldbuilding_Reference.pdf in place, keeping its typesetting.

Run from this folder:  python revise_reference.py
Reads the original from Downloads, writes Silt_Worldbuilding_Reference.pdf here.

Silt.md is the master text. This PDF is its illustrated science annex: when
Silt.md changes a figure the PDF also gives, correct it here and re-run.

1. Veirnith is the largest city on Silt, a megalopolis of about 4.6 million
   (Silt.md). Pages 25-26 scale the thermal store and the municipal water
   example to that size; the arithmetic is shown below.
2. Eight plates from visuals/Silt-Plates.html are added as pages 32-39, and
   the contents line and page footers follow. Plate images are exported by
   visuals/plateshot.py.
3. The circuit is the whole closed road, Ruveth to Eshvar included (Silt.md),
   so page 15 gives about 56,500 km and the travel rates that follow from it.
Fonts are the originals (DejaVu Sans, Liberation Serif) from C:/Windows/Fonts.
"""
import io, re
from pathlib import Path
import pymupdf
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = Path.home() / 'Downloads' / 'Silt_Worldbuilding_Reference.pdf'
OUT = HERE / 'Silt_Worldbuilding_Reference.pdf'
PLATES_HTML = HERE.parent / 'visuals' / 'Silt-Plates.html'
PLATES_DIR = HERE.parent / 'visuals' / 'plates'
FONTS = {'dvs': 'C:/Windows/Fonts/DejaVuSans.ttf', 'dvsb': 'C:/Windows/Fonts/DejaVuSans-Bold.ttf',
         'lsr': 'C:/Windows/Fonts/LiberationSerif-Regular.ttf', 'lsi': 'C:/Windows/Fonts/LiberationSerif-Italic.ttf'}
METRIC = {k: pymupdf.Font(fontfile=v) for k, v in FONTS.items()}
INK, MUTED, TEAL, CREAM = (0x17/255, 0x2d/255, 0x31/255), (0x46/255, 0x5d/255, 0x61/255), (0x17/255, 0x6a/255, 0x78/255), (.9686, .9490, .9098)

# --- the arithmetic for a metropolitan area of 4.6 million -----------------
PEOPLE, PER_HEAD, EFFICIENCY = 4_600_000, 140, .84
delivered = PEOPLE * PER_HEAD / 1000                     # 644,000 m3/day
intake = delivered / EFFICIENCY                          # ~767,000 m3/day
reliable = intake * 26_000 / 35_000                      # same shortfall ratio as the draft: ~570,000
deficit = intake - reliable                              # ~197,000 m3/day raw
storage = 30e6                                           # m3 spare usable storage
pump_mw = 1000 * 9.81 * (deficit / 86400) * 280 / .7 / 1e6   # ~9 MW
store_m3, swing_k, load_mw = 2e6, 10, 200
store_gwh = store_m3 * 1000 * 4180 * swing_k / 3.6e12    # ~23 GWh
store_days = store_m3 * 1000 * 4180 * swing_k / (load_mw * 1e6) / 86400   # ~4.8 days
r = lambda v, k: f'{round(v / k) * k:,.0f}'


def fonts(page):
    for k, v in FONTS.items():
        page.insert_font(fontname=k, fontfile=v)


def erase(page, rects):
    for rc in rects:
        page.add_redact_annot(pymupdf.Rect(rc), fill=False)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                          text=pymupdf.PDF_REDACT_TEXT_REMOVE)


def wrap(runs, width, size):
    """runs: [(text, font)] -> lines of [(text, font)] fitting width."""
    words = []
    for text, f in runs:
        for i, w in enumerate(re.split(r'(\s+)', text)):
            if w:
                words.append((w, f))
    lines, cur, cw = [], [], 0
    for w, f in words:
        wl = METRIC[f].text_length(w, fontsize=size)
        if w.isspace():
            if cur:
                cur.append((w, f)); cw += wl
            continue
        if cw + wl > width and cur:
            while cur and cur[-1][0].isspace():
                cw -= METRIC[cur[-1][1]].text_length(cur[-1][0], fontsize=size); cur.pop()
            lines.append(cur); cur, cw = [], 0
        cur.append((w, f)); cw += wl
    if cur:
        lines.append(cur)
    return lines


def write(page, x, y, runs, size, color, width, leading, max_lines=None):
    lines = wrap(runs, width, size)
    if max_lines:
        assert len(lines) <= max_lines, (len(lines), runs)
    for line in lines:
        xx = x
        for text, f in line:
            page.insert_text((xx, y), text, fontname=f, fontfile=FONTS[f], fontsize=size, color=color)
            xx += METRIC[f].text_length(text, fontsize=size)
        y += leading
    return y


def spans(page, pred):
    out = []
    for b in page.get_text('dict')['blocks']:
        for l in b.get('lines', []):
            for s in l['spans']:
                if pred(s):
                    out.append(s)
    return out


doc = pymupdf.open(SRC)
TOTAL_OLD = doc.page_count
FOOT_Y = spans(doc[20], lambda s: re.fullmatch(r'\d\d  /  \d\d', s['text'].strip() or 'x'))[0]['origin'][1]

# --- page 25: thermal store and the modern scale ---------------------------
p = doc[24]; fonts(p)
first = spans(p, lambda s: s['text'].startswith('A city-scale 100,000'))[0]
y_store, x_store = first['origin'][1], first['origin'][0]
first = spans(p, lambda s: s['text'].startswith('Modern scale proposal'))[0]
y_scale = first['origin'][1]
erase(p, [(192, 413, 536, 451), (52, 616, 545, 675)])
write(p, x_store, y_store, [(f'A city-scale {store_m3/1e6:.0f} million m³ water store spanning {swing_k}°C holds about '
      f'{store_gwh:.0f} GWh of sensible heat. At {load_mw} MW it buffers just under five Earth days. '
      'Seasonal storage needs more volume or a continuing source and sink.', 'dvs')], 9.3, INK, 337, 12.4, 3)
write(p, 53, y_scale, [('Modern scale.', 'dvsb'), (' Veirnith is the largest city on Silt, a megalopolis of about ', 'dvs'),
      ('4.6 million in its metropolitan area', 'dvsb'), (', with about ', 'dvs'), ('2.8 million in the core wards', 'dvsb'),
      (', fed by an extensive import network. Its most technically sophisticated fields are urban planning and water '
       'engineering. Across Silt, many regions use smaller, cheaper solutions because their settlements still move.', 'dvs')],
      10.4, INK, 489, 14.8, 5)

# --- page 26: the municipal water example, at the city's real size --------
p = doc[25]; fonts(p)
cells = {k: spans(p, lambda s, k=k: s['text'].startswith(k))[0]['origin'] for k in
         ('210,000 people', '26,000 m³/day', '1.4 million m³', 'Lifting 9,000')}
erase(p, [(251, 429, 536, 467), (251, 478, 536, 504), (251, 516, 536, 554), (251, 565, 536, 629)])
X = 252
write(p, X, cells['210,000 people'][1], [(f'4.6 million people × {PER_HEAD} L/day delivered = {r(delivered,1000)} m³/day. '
      f'At 84% delivery efficiency the city needs about {r(intake,1000)} m³/day of intake; farming is counted upstream.', 'dvs')],
      9.3, INK, 282, 12.4, 3)
write(p, X, cells['26,000 m³/day'][1], [(f'{r(reliable,10000)} m³/day. That is a raw deficit of about {r(deficit,1000)} m³/day, '
      f'or {r(deficit*EFFICIENCY,5000)} m³/day delivered.', 'dvs')], 9.3, INK, 282, 12.4, 2)
write(p, X, cells['1.4 million m³'][1], [(f'{storage/1e6:.0f} million m³ buys about {r(storage/deficit,10)} days at that raw deficit '
      'if everything else holds. Outages and rationing change the result.', 'dvs')], 9.3, INK, 282, 12.4, 3)
write(p, X, cells['Lifting 9,000'][1], [(f'Lifting {r(deficit,1000)} m³/day by 280 m needs roughly {pump_mw:.0f} MW at 70% pump '
      'efficiency, before friction. Energy for this part is feasible. A pipeline also needs time, intake rights, stable '
      'terrain, and a guaranteed supply. Moving a farm economy is a larger problem.', 'dvs')], 9.3, INK, 282, 12.4, 5)

# --- page 15: the circuit is the whole closed road -------------------------
# Silt.md: the migration road is a cycle, Ruveth to Eshvar included; the atlas
# measures it at about 56,500 km by land (53,500 by the later sea passage).
SPAN_FONT = {'LiberationSerif': 'lsr', 'LiberationSerif-Italic': 'lsi', 'DejaVuSans': 'dvs', 'DejaVuSans-Bold': 'dvsb'}


def respan(page, old, new):
    """Rewrite the one span containing `old`, in its own font, size, colour and place."""
    hit = spans(page, lambda s: old in s['text'])
    assert len(hit) == 1, (old, len(hit))
    s = hit[0]
    x0, y0, x1, y1 = s['bbox']
    erase(page, [(x0, y0 + 1, x1, y1 - 1)])
    c = s['color']
    page.insert_text(s['origin'], s['text'].replace(old, new), fontname=SPAN_FONT[s['font']], fontfile=FONTS[SPAN_FONT[s['font']]],
                     fontsize=s['size'], color=((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255))


CIRCUIT_KM, CIRCUIT_YEARS, TRAVEL_YEARS, KM_PER_DAY = 56_500, 600, 200, 15
p = doc[14]; fonts(p)
respan(p, '42,600 km', f'{CIRCUIT_KM:,} km')
respan(p, '~71 km/yr', f'~{CIRCUIT_KM / CIRCUIT_YEARS:.0f} km/yr')                    # ~94
respan(p, '~213 km/yr', f'~{CIRCUIT_KM / TRAVEL_YEARS:.0f} km/yr')                     # ~282
respan(p, '~14 days', f'~{CIRCUIT_KM / TRAVEL_YEARS / KM_PER_DAY:.0f} days')           # ~19

# --- the plates --------------------------------------------------------------
html = PLATES_HTML.read_text(encoding='utf-8')
plates = []
for m in re.finditer(r"id:'(\w+)',num:'(Plate [IVX]+)',title:'([^']+)',\s*place:'([^']+)',\s*text:'([^']+)'", html):
    plates.append(dict(id=m[1], num=m[2], title=m[3].replace('’', '’'), place=m[4], text=m[5]))
order = ['forms', 'anatomy', 'crossing', 'sightline', 'crops', 'wax', 'veirnith', 'dareth']
plates = list({q['id']: q for q in plates}.values())   # later definitions replace earlier ones, as in the page
plates.sort(key=lambda q: order.index(q['id']))
assert len(plates) == len(order), [q['id'] for q in plates]
TOTAL = TOTAL_OLD + len(plates)
W, H = doc[0].rect.width, doc[0].rect.height
for i, q in enumerate(plates):
    p = doc.new_page(width=W, height=H); fonts(p)
    p.draw_rect(p.rect, color=None, fill=CREAM, overlay=False)
    p.insert_text((53, 43.0), 'PLATES', fontname='dvsb', fontfile=FONTS['dvsb'], fontsize=9, color=TEAL)
    hdr = 'SILT  /  WORLD BUILDING REFERENCE'
    p.insert_text((542 - METRIC['dvs'].text_length(hdr, fontsize=8.5), 43.0), hdr, fontname='dvs', fontfile=FONTS['dvs'], fontsize=8.5, color=MUTED)
    p.insert_text((53, 95.0), q['title'], fontname='lsr', fontfile=FONTS['lsr'], fontsize=33, color=INK)
    y = 122
    if i == 0:
        y = write(p, 53, 128, [('Eight plates drawn for the Archive of Veirnith from this reference and the planetary atlas. '
                  'Wherever the low star lights a plate, the shadows run away from it and never swing round; at Dareth it never rises.', 'lsr')], 17, INK, 489, 21) + 2
    y = write(p, 53, y, [(q['num'] + ' · ' + q['place'], 'dvs')], 9, MUTED, 489, 12) + 2
    png = next(PLATES_DIR.glob(f"Plate-{order.index(q['id'])+1}-{q['id']}.png"))
    buf = io.BytesIO(); Image.open(png).convert('RGB').resize((2000, 1250), Image.LANCZOS).save(buf, 'JPEG', quality=88)
    rect = pymupdf.Rect(53, y, 542, y + 489 * 10 / 16)
    p.insert_image(rect, stream=buf.getvalue())
    write(p, 53, rect.y1 + 24, [(q['text'], 'dvs')], 10.4, INK, 489, 14.8)
    if i == 0:
        write(p, 53, 761, [('Revised 1 December 2026 as the illustrated science annex to Silt.md, the master text: where the two differ, '
              'Silt.md governs. Veirnith’s scale and its heat and water examples on pages 25–26 follow the '
              '4.6-million metropolis, page 15 measures the whole closed circuit, and these plates were added.', 'dvs')], 8.5, MUTED, 489, 11)

# --- contents line on page 2, and every footer --------------------------------
p = doc[1]; fonts(p)
line = spans(p, lambda s: s['text'].startswith('29–31'))[0]
erase(p, [tuple(pymupdf.Rect(line['bbox']) + (-1, -1, 1, 1))])
p.insert_text(line['origin'], f'29–{TOTAL}    Calculations, sources, and eight plates', fontname='dvsb', fontfile=FONTS['dvsb'], fontsize=10.8, color=TEAL)
for n in range(TOTAL):
    p = doc[n]; fonts(p)
    old = spans(p, lambda s: re.fullmatch(r'\d\d  /  \d\d', s['text'].strip() or 'x'))
    if old:
        erase(p, [tuple(pymupdf.Rect(old[0]['bbox']) + (-1, -1, 1, 1))])
    if old or n >= TOTAL_OLD:
        t = f'{n+1:02d}  /  {TOTAL}'
        p.insert_text((542 - METRIC['dvs'].text_length(t, fontsize=8.7), FOOT_Y), t, fontname='dvs', fontfile=FONTS['dvs'], fontsize=8.7, color=MUTED)
        if n >= TOTAL_OLD:
            p.insert_text((53, FOOT_Y), 'SILT', fontname='dvs', fontfile=FONTS['dvs'], fontsize=8.7, color=MUTED)

doc.save(OUT, garbage=4, deflate=True)
print(f'{OUT.name}: {doc.page_count} pages, {OUT.stat().st_size/1e6:.1f} MB')
print(f'water: delivered {delivered:,.0f}, intake {intake:,.0f}, reliable {reliable:,.0f}, deficit {deficit:,.0f}, '
      f'storage {storage/deficit:.0f} days, pumping {pump_mw:.1f} MW; store {store_gwh:.1f} GWh, {store_days:.1f} days')
