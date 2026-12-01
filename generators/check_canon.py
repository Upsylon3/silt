"""Check planet.json against every figure reference/Silt.md quotes.

The text is canon: when a generator change makes a line fail, fix the
generator, not the text. Run after generate.py (stdlib only):

    python check_canon.py            # checks planet.json next to this file
    python check_canon.py other.json
"""
import json, math, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads(Path(sys.argv[1] if len(sys.argv) > 1 else root / 'planet.json').read_text(encoding='utf-8-sig'))
sites = {s['name']: s for s in data['sites']}
failures = []


def check(label, ok, detail=''):
    print(f"{'ok  ' if ok else 'FAIL'} {label}{'  ' + str(detail) if detail else ''}")
    if not ok:
        failures.append(label)


def about(value, quoted, unit):
    """True when `value` rounds to the figure the text quotes at `unit` precision."""
    return abs(math.floor(value / unit + .5) * unit - quoted) < unit * 1e-6


def stellar(site):
    lat, lon = math.radians(site['lat']), math.radians(site['lon'] + 70)
    return math.degrees(math.asin(math.cos(lat) * math.cos(lon)))


def residents(name):
    return sites[name]['residents']


def km(a, b):
    l1, p1, l2, p2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    t = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * 6200 * math.asin(math.sqrt(min(1, t)))


# Silt and the Twilight Belt
check('open sea is about 14% of the surface', about(data['liquid'] * 100, 14, 1), f"{data['liquid']:.3f}")
check('ice-covered basins are about 24%', about(data['seaIce'] * 100, 24, 1), f"{data['seaIce']:.3f}")
check('open seas reach about 17° stellar altitude', about(data['openSeaMaxStellar'], 17, 1), f"{data['openSeaMaxStellar']:.2f}")
demo = data['demography']
check('one species in three forms, split 80/15/5',
      [round(demo[k] * 100) for k in ('central', 'warmward', 'darkward')] == [80, 15, 5], demo)
check('15 political groupings', len(data['realms']) == 15)
check('world population about 300 million', data['census']['world'] == 300_000_000)

# Veirnith
v = sites['Veirnith']
check('Veirnith is just inside the illuminated side', 0 <= stellar(v) < 1, f'{stellar(v):.3f}°')
check('Veirnith metro is 4.6 million', residents('Veirnith') == 4_600_000)
check('Veirnith is the largest city on Silt', all(s['residents'] < 4_600_000 for s in data['sites'] if s['name'] != 'Veirnith' and 'residents' in s))

# The 590-year circuit is the migration road, a closed cycle (Silt.md, "Circuits and paired roads").
trips = {j['id']: j for j in data['journeys']}
road = {stop for jid in ('eshvar', 'rim', 'islands', 'ruveth') for stop in trips[jid]['stops']}
big = [s['name'] for s in data['sites'] if s.get('residents', 0) >= 1_000_000]
check('every city of a million or more is on the migration road', all(n in road for n in big), ', '.join(n for n in big if n not in road) or f'{len(big)} cities')
closing = trips['return']['stops'][1:-1]
check('the road from Ruveth back to Eshvar has its own city, Tirresh', 'Tirresh' in closing and residents('Tirresh') >= 50_000, ', '.join(f'{n} {residents(n):,}' for n in closing))
check('the first circuits walk: Eshvar to Ruveth by the land road is all on foot',
      all(leg['mode'] == 'foot' for jid in ('eshvar', 'rim', 'ruveth') for leg in trips[jid]['legs']))
check('the later circuits take a sea passage', any(leg['mode'] == 'sea' for leg in trips['islands']['legs']))
spur = trips['ruveth']['legs'][trips['ruveth']['stops'].index('Ruveth'):]          # the store banks past Ruveth
loop = trips['eshvar']['length'] + trips['rim']['length'] + trips['ruveth']['length'] - sum(l['km'] for l in spur) + trips['return']['length']
check('the closed circuit by the land road is about 56,500 km', about(loop, 56_500, 100), f'{loop:,} km')
sea_loop = loop - trips['rim']['length'] + trips['islands']['length']
check('by the sea passage it is about 53,500 km', about(sea_loop, 53_500, 100), f'{sea_loop:,} km')
land_road = {s for jid in ('eshvar', 'rim', 'ruveth', 'return') for s in trips[jid]['stops']}
sea_road = {s for jid in ('eshvar', 'islands', 'ruveth', 'return') for s in trips[jid]['stops']}
stays = data['circuitStays']
check('eight long occupations on each road, all of them stops on it',
      len(stays['land']) == len(stays['sea']) == 8 and set(stays['land']) <= land_road and set(stays['sea']) <= sea_road,
      ' / '.join(', '.join(stays[k]) for k in ('land', 'sea')))
check('Vesh is a stop and an occupation on the land road', 'Vesh' in trips['rim']['stops'] and 'Vesh' in stays['land'])
# Silt.md, "Serev–Eshvar Crossing": a coastal branch of about 1,750 km links Tirresh, which has no railway, to Serev.
crossing = next(c for c in data['corridors'] if c['id'] == 'serev-crossing')
branch = [leg for leg in crossing['legs'] if leg['branch']]
tirresh_rail = [r['name'] for r in data['rail'] if 'Tirresh' in r['name'].split(' · ')]
check('Tirresh is linked to Serev by a coastal branch of about 1,750 km and has no railway',
      [leg['name'] for leg in branch] == ['Serev · Tirresh'] and branch[0]['mode'] == 'shipping'
      and about(sum(leg['km'] for leg in branch), 1_750, 50) and not tirresh_rail,
      f"{sum(leg['km'] for leg in branch):,} km" + (f", rail {tirresh_rail}" if tirresh_rail else ''))

# Settlement estimates table and the Inner Sea paragraphs
quoted = [('Orresh', 2_000_000, 100_000), ('Ruveth', 2_100_000, 100_000), ('Thesir', 1_500_000, 100_000),
          ('Eshvar', 1_780_000, 10_000), ('Ildren', 1_780_000, 10_000), ('Keth Avar', 1_400_000, 100_000),
          ('Avar Quays', 525_000, 5_000), ('Serev', 230_000, 10_000), ('Tharel Harbor', 115_000, 5_000),
          ('Ruveth Quays', 195_000, 5_000), ('Varesh', 500_000, 10_000), ('Dareth', 165_000, 5_000),
          ('Ashal Var', 30_000, 5_000), ('Tavren', 450_000, 10_000), ('Nereth', 270_000, 10_000),
          ('Havreth', 65_000, 5_000)]
for name, figure, unit in quoted:
    check(f'{name} about {figure:,}', about(residents(name), figure, unit), f'{residents(name):,}')
twin = residents('Keth Avar') + residents('Avar Quays')
check('Keth Avar and Avar Quays about 1.93 million combined', about(twin, 1_930_000, 10_000), f'{twin:,}')
dareth = sum(s['residents'] for s in data['sites'] if s['realm'] == 10)
check('four Dareth places', sum(1 for s in data['sites'] if s['realm'] == 10) == 4)
check('Dareth places about 204,000', about(dareth, 204_000, 1_000), f'{dareth:,}')
check('Dareth survey point near 1,080 m', abs(sites['Dareth']['z'] - 1080) <= 10, sites['Dareth']['z'])
inner = data['innerSea']
check('Inner Sea has 28 named settlements', len(inner['settlements']) == 28, len(inner['settlements']))
check('Inner Sea holds 8.72 million', about(inner['surveyResidents'], 8_720_000, 10_000), f"{inner['surveyResidents']:,}")

# Species majorities
def share(name, i): return sites[name]['species'][i]
check('Varesh is about 91% Ashal', round(share('Varesh', 1) * 100) == 91, f"{share('Varesh', 1):.3f}")
check('Keth Avar is Keth-majority', share('Keth Avar', 2) > .5, f"{share('Keth Avar', 2):.3f}")
check('Ashal Var is Ashal-majority', share('Ashal Var', 1) > .5, f"{share('Ashal Var', 1):.3f}")

# Corridors and journeys
gateway = next(c for c in data['corridors'] if c['id'] == 'inner-sound')
legs = {leg['name'].replace(' · ', ' > '): leg for leg in gateway['legs']}
check('Keth Avar to Avar Quays about 156 km of rail', abs(legs['Keth Avar > Avar Quays']['km'] - 156) <= 2,
      legs['Keth Avar > Avar Quays']['km'])
journeys = {j['id']: j for j in inner['journeys']}
table = [('avar-crossing', 'standard', 1560, 37), ('avar-crossing', 'disrupted', 5070, 73),
         ('avedh-hearing', 'standard', 1450, 21), ('avedh-hearing', 'disrupted', 2160, 32),
         ('salen-yard-shift', 'standard', 1390, 33), ('salen-yard-shift', 'disrupted', 2520, 38)]
for key, service, distance, hours in table:
    j = journeys[key][service]
    check(f'{key} {service}: about {distance:,} km and {hours} hours',
          about(j['km'], distance, 10) and round(j['hours']) == hours, f"{j['km']} km, {j['hours']} h")

# Lake Varesh
lake = data['varesh']
check('Lake Varesh about 24,000 km²', lake['area'] == 24_000)
check('Lake Varesh 2,600 km long', lake['length'] == 2_600)
check('Lake Varesh at 33°', about(lake['stellarAltitude'], 33, 1))
check('Lake Varesh 14 km at its widest', about(lake['width'], 14, 1), f"{lake['width']:.2f}")
check('Varesh relief 6.8–8.7 km', [round(x, 1) for x in lake['relief']] == [6.8, 8.7], lake['relief'])
check('about 95% of the lake in shadow', round(lake['shadowShare'] * 100) == 95, f"{lake['shadowShare']:.3f}")
check('220,000 km² catchment', lake['areaCatchment'] == 220_000)
check('water budget 2.4 / 19.8 / 16.8 / 5.4', lake['water'] == {'rain': 2.4, 'runoff': 19.8, 'evaporation': 16.8, 'outflow': 5.4})

# The annual arc, the 590-year swing and the deep change (after the reference PDF)
orbit = data['orbit']
e, tilt = orbit['eccentricity'], math.radians(orbit['obliquity'])
check('a 110.44-day year at 0.40 AU around a 0.70-solar-mass star',
      orbit['yearDays'] == 110.44 and abs(math.sqrt(orbit['au'] ** 3 / orbit['star']['mass']) * 365.25 - 110.44) < .01)
check('about 1,455 W/m² of starlight', abs(orbit['star']['luminosity'] * 1361 / orbit['au'] ** 2 - 1455) < 2)
check('0.91 g on a 6,200 km radius is about 0.862 Earth masses', abs(.91 * (6200 / 6371) ** 2 - .862) < .001)
check('one degree spans 108.2 km and the belt 38,956 km',
      round(6200 * math.pi / 180, 1) == 108.2 and round(2 * math.pi * 6200) == 38_956)
check('eccentricity 0.0425–0.0556, obliquity about 3.5°, inclination about 3.2°',
      orbit['eccentricityRange'] == [.0425, .0556] and orbit['obliquity'] == 3.5 and orbit['inclination'] == 3.2)
check('a 2.8-Jupiter-mass giant at 1.0 AU and a 590-year swing',
      orbit['giant'] == {'massJupiter': 2.8, 'au': 1.0} and orbit['alignmentCycleYears'] == 590)
check('hoops of ±1.2° at the polar arcs, about 130 km', orbit['hoop'] == 1.2 and about(1.2 * 6200 * math.pi / 180, 130, 10))
check('the star swings up to about 6° east and west', about(math.degrees(2 * e), 6, 1), f'{math.degrees(2 * e):.1f}°')


def kepler(M):
    E = M
    for _ in range(30):
        E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
    return 2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2), math.sqrt(1 - e) * math.cos(E / 2))


# Out of sight once the star's upper edge (about 0.45° in radius, plus about 0.5°
# of refraction) drops below the geometric horizon. Every phase of the swing.
peaks, hidden = [], []
phi, lam = math.radians(v['lat']), math.radians(v['lon'])
for phase in range(0, 360, 45):
    alts = []
    for step in range(720):
        M = 2 * math.pi * step / 720
        nu = kepler(M)
        star_lon, star_lat = math.radians(-70) + nu - M, math.asin(math.sin(tilt) * math.sin(nu + math.radians(phase)))
        alts.append(math.degrees(math.asin(math.sin(phi) * math.sin(star_lat) + math.cos(phi) * math.cos(star_lat) * math.cos(lam - star_lon))))
    peaks.append(max(alts))
    hidden.append(sum(a < -.95 for a in alts) / len(alts) * orbit['yearDays'])
check("Veirnith's star climbs about 4–7° above the horizon", 3.5 <= min(peaks) and max(peaks) <= 7.5, f'{min(peaks):.1f}–{max(peaks):.1f}°')
check('Veirnith loses the star for about 48 of 110 days', all(abs(h - 48) <= 3 for h in hidden), ', '.join(f'{h:.0f}' for h in hidden))

# Geography the text states outright
check('Buried Gardens lie under Veirnith (within 30 km)',
      km(*[(m['lon'], m['lat']) for m in data['markers'] if m['name'] == 'Buried Gardens'], (v['lon'], v['lat'])) < 30)
check('Havreth stands above Veirnith', sites['Havreth']['z'] > v['z'], f"{sites['Havreth']['z']} m vs {v['z']} m")

# Peoples, languages and belief (cultures.py). The chapter's tables are parsed
# and every name and figure in them is compared with the atlas.
md = (root.parent / 'reference' / 'Silt.md').read_text(encoding='utf-8')
chapter = md[md.index('## Peoples, languages and belief'):md.index('## Economy and trade')]
c = data['culture']
realm_names = [r[0] for r in data['realms']]


def table(header):
    """Body rows of the chapter's table whose header row starts with `header`."""
    block = chapter[chapter.index(header):].split('\n\n')[0].split('\n')[2:]
    return [[cell.strip() for cell in row.strip().strip('|').split('|')] for row in block]


def figure(text):
    """'31.0 million' or '300,000' as a number of people."""
    m = re.match(r'([\d.,]+)( million)?', text)
    return float(m.group(1).replace(',', '')) * (1e6 if m.group(2) else 1)


def quotes(world, text):
    """The world-model total rounds to the quoted figure (0.1 million or 100,000)."""
    return abs(round(sum(world) / 1e5) * 1e5 - figure(text)) < 1


def plain(text):
    return re.sub(r'[*_]', '', text)


families = [f for f in c['families'] if f['kind'] == 'family']
isolates = [f for f in c['families'] if f['kind'] == 'isolate']
words = {5: 'five', 3: 'three', 7: 'seven'}
check('10–15 cultural spheres, as the atlas brief asks', 10 <= len(c['spheres']) <= 15 and f"**{len(c['spheres'])} cultural spheres**" in chapter, len(c['spheres']))
check('19 mapped languages in five families and three isolates',
      len(c['languages']) == 19 and len(families) == 5 and len(isolates) == 3
      and all(s in chapter for s in ('**19 mapped languages**', '**five families**', '**three isolates**')))
check('seven traditions, 15 states, 10 disputed borders, 16 sacred sites',
      len(c['faiths']) == 7 and len(data['realms']) == 15 and len(c['disputes']) == 10 and len(c['sacred']) == 16
      and all(s in chapter for s in ('**seven traditions**', '**15 states**', '**10 disputed borders**', 'Sixteen **sacred sites**')))
check('every named settlement has a sphere, first language and leading tradition',
      all(s['sphere'] >= 0 and s['language'] >= 0 and s['faith'] >= 0 for s in data['sites']))

spheres = {s['name']: s for s in c['spheres']}
rows = table('| Sphere |')
check('the sphere table lists every sphere', [r[0] for r in rows] == [s['name'] for s in c['spheres']], [r[0] for r in rows])
bad = [r[0] for r in rows if r[0] in spheres and not quotes(spheres[r[0]]['world'], r[3])]
check('sphere populations match the atlas', not bad, bad)

langs = {l['name']: l for l in c['languages']}
fam_name = {f['id']: f['name'] for f in c['families']}
rows = table('| Family | Route label |')
bad = []
for name, label, members, _, speakers in rows:
    group = isolates if name == 'Isolates' else [f for f in families if f['name'] == name]
    ids = {f['id'] for f in group}
    listed = [l for l in c['languages'] if l['family'] in ids]
    ok = [m.strip() for m in members.split(',')] == [l['name'] for l in listed]
    ok &= quotes([sum(l['world']) for l in listed], speakers)
    ok &= name == 'Isolates' or (label == '—') == (group[0]['label'] is None) and label in ('—', group[0]['label'])
    if not ok: bad.append(name)
check('the family table matches the atlas (members, route labels, speakers)', not bad, bad)
rows = table('| Language | Family | Heartland |')
check('the language table lists every language', [r[0] for r in rows] == [l['name'] for l in c['languages']], [r[0] for r in rows])
bad = [r[0] for r in rows if r[0] in langs and (not quotes(langs[r[0]]['world'], r[3])
       or r[1] != ('Isolate' if fam_name[langs[r[0]]['family']] == r[0] else fam_name[langs[r[0]]['family']]))]
check('language families and speaker figures match the atlas', not bad, bad)
check('isolates each have under 2 million speakers',
      all(sum(l['world']) < 2e6 for l in c['languages'] if l['family'] in {f['id'] for f in isolates}))
check('the contact languages and scripts are all described', all(x['name'] in chapter for x in c['contact']))
by_lang = {}
for s in data['sites']:
    by_lang.setdefault(s['language'], set()).add(max(range(3), key=lambda k: s['species'][k]))
check('language is not form: some language is first in towns of different majority forms',
      any(len(forms) > 1 for forms in by_lang.values()))
check('Avari is spoken in Keth-majority Keth Avar and Central-majority Avar Quays',
      sites['Keth Avar']['language'] == sites['Avar Quays']['language']
      and max(range(3), key=lambda k: sites['Keth Avar']['species'][k]) == 2
      and max(range(3), key=lambda k: sites['Avar Quays']['species'][k]) == 0)
crossing = sum(len(l['realms']) > 1 for l in c['languages'])
check('most languages are spoken in more than one state', crossing >= len(c['languages']) * 2 / 3, f'{crossing} of {len(c["languages"])}')
check('several spheres span more than one state', sum(len(s['realms']) > 1 for s in c['spheres']) >= 5)
totals = [sum(l['world'][k] for l in c['languages']) / 3e8 for k in range(3)]
check('the culture register keeps the 80/15/5 split', [round(t * 100) for t in totals] == [80, 15, 5], [round(t, 3) for t in totals])

roots = {plain(r[0]): r for r in table('| Root | Meaning |')}
attested = {m for s in data['sites'] for _, parts in (s['etymology'] or []) for m, _ in parts}
forms = [f for group, _ in c['roots'] for f in group]
check('the naming table gives every Road Tongue root', all(', '.join(group) in roots for group, _ in c['roots']))
check('every Road Tongue root form is attested in an atlas place-name', all(f in attested for f in forms),
      [f for f in forms if f not in attested])
check('Veirnith reads as “the court of keeping”',
      [m for _, parts in sites['Veirnith']['etymology'] for m, _ in parts] == ['veir', '-nith'])

faiths = {f['name']: f for f in c['faiths']}
rows = table('| Tradition | Teaching and practice |')
check('the tradition table lists every tradition', [r[0] for r in rows] == [f['name'] for f in c['faiths']])
bad = [r[0] for r in rows if r[0] in faiths and not quotes(faiths[r[0]]['world'], r[3])]
check('where each tradition leads matches the atlas', not bad, bad)
polar = [s for s in data['sites'] if c['faiths'][s['faith']]['id'] == 'polar']
check('the Polar Creed leads on both margins of the belt',
      any(stellar(s) > 5 for s in polar) and any(stellar(s) < -5 for s in polar),
      f"{max(stellar(s) for s in polar):.0f}° to {min(stellar(s) for s in polar):.0f}°")
check('Polar Creed congregations lead in towns of all three majority forms',
      {max(range(3), key=lambda k: s['species'][k]) for s in polar} == {0, 1, 2})
rows = table('| Site | Tradition | Why it matters |')
bad = [s['name'] for s in c['sacred']
       if not any(r[0].startswith(s['name']) and r[1] == c['faiths'][[f['id'] for f in c['faiths']].index(s['faith'])]['name'] for r in rows)]
check('every sacred site is in the table with its tradition', not bad and len(rows) == len(c['sacred']), bad)

rows = table('| State | Government |')
bad = []
for r in rows:
    i = realm_names.index(r[0])
    st = c['states'][i]
    want_l = ', '.join(langs_by_id for langs_by_id in [next(l['name'] for l in c['languages'] if l['id'] == x) for x, v in st['languages'] if v >= .10])
    want_f = ', '.join(next(f['name'] for f in c['faiths'] if f['id'] == x) for x, v in st['faiths'] if v >= .10)
    if r[1] != data['realms'][i][1] or r[3] != want_l or r[4] != want_f: bad.append(r[0])
check('the state table matches the atlas (government, 10% languages and traditions)', not bad and len(rows) == 15, bad)
rows = table('| Dispute | Claimants |')
bad = [d['name'] for d in c['disputes']
       if not any(r[0] == d['name'] and r[1] == ', '.join(realm_names[i] for i in d['realms']) and r[2] == d['status'] for r in rows)]
check('every disputed border is in the table with its claimants and status', not bad, bad)
check('every disputed border is mapped', all(d['cells'] > 0 for d in c['disputes']))

# The Measure and the Keepers (measure.py). The station, source, line and
# period tables are parsed and compared with the atlas, and the network is
# checked against tidal-lock physics.
chapter = md[md.index('## The Measure and the Keepers'):md.index('## Cahleth’s story')]
whole = md
m = data['measure']
st = m['stations']
by_station = {s['name']: s for s in st}
cls_name = {k['id']: k['name'] for k in m['classes']}
src_name = {k['id']: k['name'] for k in m['sources']}
check('38 stations on the projection, 12 on the municipal register',
      len(st) == 38 and sum(s['source'] == 'register' for s in st) == 12
      and '**38 stations**' in chapter and 'Cahleth and Sera knew of **12**' in chapter
      and 'shows 38 stations where Cahleth and Sera knew of 12' in whole)
check('the stations are numbered 1–38', [s['no'] for s in st] == list(range(1, 39)))
rows = table('| Source | Stations |')
check('the source table gives each source’s count and precision',
      [r[0] for r in rows] == [k['name'] for k in m['sources']]
      and all(int(r[1]) == sum(s['source'] == k['id'] for s in st) for r, k in zip(rows, m['sources']))
      and all((r[2] == 'Surveyed') == (k['radius'] == 0) and (k['radius'] == 0 or f"About {k['radius']} km" == r[2])
              for r, k in zip(rows, m['sources'])), [r[:3] for r in rows])
rows = table('| No. | Station |')
bad = []
for r, s in zip(rows, st):
    where = s['where'][0].upper() + s['where'][1:]
    if (int(r[0]), r[1], r[2], r[3], r[4], r[5], r[6]) != (s['no'], s['name'], cls_name[s['cls']], where,
                                                          realm_names[s['realm']] if s['realm'] >= 0 else '—', src_name[s['source']],
                                                          m['statuses'][s['status'][2]]['label']):
        bad.append(r[1])
check('the station table matches the atlas (function, place, state, source, status)', len(rows) == 38 and not bad, bad)
references = [s for s in st if s['line'] == 'circuit']
check('ten belt references stand around the circuit, the rest at the Inner Sea',
      len(references) == 10 and 'The other ten are **belt references**' in chapter
      and 'Twenty-eight stations' in chapter)
check('every class named in the chapter is used by a station',
      all(f"**{k['name']}**" in chapter and any(s['cls'] == k['id'] for s in st) for k in m['classes']))
j = m['junction']
check('the junction lies under the shelf, off Salen Reach',
      j['water'] < 750 and km((j['lon'], j['lat']), (sites['Salen Reach']['lon'], sites['Salen Reach']['lat'])) < 120,
      f"{j['water']} m of water")
check('junction depth figures: about 350 m of water, galleries about 770 m down',
      f"about **{j['water']} m** of water" in chapter and f"about **{j['depth']} m** below sea level" in chapter,
      f"{j['water']} / {j['depth']}")
check('shelf reserve about 334,000 km²', f"about **{m['reserve']['km2']:,} km²**" in chapter, m['reserve']['km2'])
check('shelf branch about 550 km, coast branch about 1,690 km, seeps along about 1,070 km',
      f"About **{round(m['branches']['shelfKm'], -1)} km**" in chapter
      and f"About **{round(m['branches']['coastKm'], -1):,} km**" in chapter
      and f"about **{m['seepage']['km']:,} km**" in chapter,
      (m['branches'], m['seepage']['km']))
down = m['downstream']
check('the coast branch served six Keth Marches settlements, about 418,000 residents',
      len(down['settlements']) == 6 and all(realm_names[x['realm']] == 'Keth Marches' for x in down['settlements'])
      and f"about **{round(down['residents'], -3):,} residents**" in chapter
      and all(x['name'] in chapter for x in down['settlements']), down['residents'])
sw = m['swing']
expect = math.degrees(math.atan(math.tan(math.radians(data['orbit']['hoop'])) * math.sin(math.radians(sw['bearing']))))
check('at Veirnith’s bearing the swing moves the belt about ±0.5° (54 km), the deep change 2–3°',
      abs(expect - sw['degrees']) < .01 and f"about **±{sw['degrees']:.1f}°**" in chapter
      and f"about **{sw['km']} km**" in chapter and sw['deepChange'] == data['orbit']['deepChange']['shift'],
      f"{expect:.2f}°")
b = {s['name']: (s['bearing'], s['altitude']) for s in references}
def arc_gap(x, y): return abs((x - y + 180) % 360 - 180)
check('hinge references stand near both equatorial hinges',
      arc_gap(b['Senreth hinge stones'][0], 0) < 15 and arc_gap(b['Orresh level vault'][0], 180) < 15,
      (b['Senreth hinge stones'][0], b['Orresh level vault'][0]))
check('each arc has a planting-margin reference lightward of a frost-margin one',
      arc_gap(b['Rim Steps reference'][0], 90) < 30 and arc_gap(b['Inlet Watch frost reference'][0], 90) < 30
      and b['Rim Steps reference'][1] > 0 > b['Inlet Watch frost reference'][1]
      and arc_gap(b['Eshvar reference stones'][0], 270) < 35 and arc_gap(b['Varethi frost reference'][0], 270) < 35
      and b['Eshvar reference stones'][1] > b['Varethi frost reference'][1])
check('frost references and the Darkward relay are darkward and below freezing',
      all(by_station[n]['altitude'] < 0 and by_station[n]['t'] < 0
          for n in ('Varethi frost reference', 'Inlet Watch frost reference', 'Darkward relay')))
coast = [s for s in st if s['line'] == 'coast']
check('the coast branch runs along the darkward shore, colder than Veirnith',
      all(s['altitude'] < 0 and s['t'] < sites['Veirnith']['t'] for s in coast), [s['name'] for s in coast if s['altitude'] >= 0])
check('the seepage coast runs from about 0 °C at Nereth to -17 °C at Lower Nereth',
      round(sites['Nereth']['t']) == 0 and round(sites['Lower Nereth']['t']) == -17)
check('four stations were added by the adaptation program',
      sum(s['founded'] == 'program' for s in st) == 4 and 'Four stations are added after the charter' in chapter)
check('the lower survey station is isolated after the override and wakes in the story',
      by_station['Lower survey station']['status'] == ['active', 'isolated', 'waking']
      and 'waking after more than six centuries' in whole)
check('only the coast and its relays are held, and Esren is abandoned',
      {s['name'] for s in st if s['status'][2] == 'held'} == {s['name'] for s in coast if s['name'] != 'Esren host station'}
      and by_station['Esren host station']['status'][2] == 'abandoned'
      and any(x['name'] == 'Esren stores' and x['kind'] == 'ruin' for x in data['markers']))
rows = table('| Line | Kind |')
check('the line table names every line', [r[0] for r in rows] == [l['name'] for l in m['lines']], [r[0] for r in rows])
moved = [s['name'] for s in st if s.get('moveTo')]
check('buoy crews move the two sea relays and nothing else',
      moved == ['Sea-centre relay', 'Sea-head relay'] and 'move the Sea-centre and Sea-head relays' in whole)
ranks = sorted(st, key=lambda s: s['handoffRank'])
check('the recovery sequence starts at the House of Measures and ends at Lower Nereth',
      ranks[0]['name'] == 'House of Measures' and ranks[-1]['name'] == 'Lower Nereth reception stones'
      and [s['handoffRank'] for s in ranks] == list(range(1, 39)))
check('the four periods are in the table', [r[0] for r in table('| Period | When |')] == [p['name'] for p in m['periods']])

# Veirnith (veirnith.py): wards, the old city and the vertical section. The
# chapter's tables are parsed and compared with the survey, and the survey is
# checked against the Measure, the Inner Sea chart and tidal-lock physics.
chapter = md[md.index('### Veirnith'):md.index('### Politics and belief')]
vs = data['veirnith']
era_name = {e['id']: e['name'] for e in vs['eras']}
check('17 wards hold the 4.6 million metro, nine core wards its 2.8 million',
      len(vs['wards']) == 17 and sum(w['residents'] for w in vs['wards']) == residents('Veirnith')
      and sum(w['residents'] for w in vs['wards'] if w['core']) == 2_800_000 and sum(w['core'] for w in vs['wards']) == 9
      and all(x in chapter for x in ('**17 wards**', '**nine core wards**', 'about **2.8 million**', '**4.6 million**'))
      and 'The core wards account for about 2.8 million' in chapter)
rows = table('| Era | When |')
check('the era table lists the five building eras', [r[0] for r in rows] == [e['name'] for e in vs['eras']]
      and all(r[1] == e['date'] for r, e in zip(rows, vs['eras'])))
rows = table('| Ward | Core or outer |')
by_ward = {w['name']: w for w in vs['wards']}
bad = [r[0] for r in rows if r[0] not in by_ward or r[1] != ('Core' if by_ward[r[0]]['core'] else 'Outer')
       or r[2] != era_name[by_ward[r[0]]['era']] or int(r[3].replace(',', '')) != by_ward[r[0]]['residents']]
check('the ward table matches the survey (core, era, residents)', len(rows) == 17 and not bad, bad)
check('the three founding settlements lie in founding-era wards',
      all(any(w['era'] == 'founding' and math.hypot(w['x'] - x['x'], w['y'] - x['y']) < 1.25 * w['r']
              for w in vs['wards']) for x in vs['sites'] if x['kind'] == 'footprint'))
kind_name = {'civic': 'Civic and administration', 'learning': 'Learning and archives', 'market': 'Market', 'worship': 'Worship',
             'transit': 'Transit', 'utility': 'Water and air', 'story': 'Story place'}
rows = table('| Place | Kind | Ward |')
bad = [l['name'] for l in vs['landmarks']
       if not any(r[0] == l['name'] and r[1] == kind_name[l['kind']] and r[2] == l['ward']
                  and r[3] == (str(l['step']) if l.get('step') else '—') for r in rows)]
check('the old city’s places are in the table with their kind, ward and plot step', len(rows) == len(vs['landmarks']) and not bad, bad)
check('each place stands inside the ward the table gives it',
      all(math.hypot(l['x'] - by_ward[l['ward']]['x'], l['y'] - by_ward[l['ward']]['y']) < by_ward[l['ward']]['r'] for l in vs['landmarks']))
check('five bridges, three lines with eight stops, three upper routes',
      len(vs['bridges']) == 5 and len(vs['tram']) == 3 and len(vs['stops']) == 8 and len(vs['upperRoutes']) == 3
      and all(b['name'].split()[0] in chapter for b in vs['bridges']) and all(t['name'] in chapter for t in vs['tram'])
      and all(r['name'].split()[0] in chapter for r in vs['upperRoutes'])
      and all(x in chapter for x in ('**Five bridges**', '**Three lines**', '**eight stops**', '**Three upper routes**')))
# the star stands due west of Veirnith: the initial bearing to the substellar point
phi1, lam1 = math.radians(v['lat']), math.radians(v['lon'])
lam2 = math.radians(-70)
bearing = math.degrees(math.atan2(math.sin(lam2 - lam1), -math.sin(phi1) * math.cos(lam2 - lam1))) % 360
check('the star stands due west, and the museum sightline points there',
      abs(bearing - 270) < 1 and vs['sightline']['bearing'] == 270 and '**due west**' in chapter, f'{bearing:.1f}°')
sec = vs['section']
mid = lambda key: next(x for x in sec['stations'] if x['key'] == key)
at = lambda k: min(len(sec['horizon']) - 1, round(k / sec['lightStep']))
check('the section runs about 89 km from A to H', about(sec['km'], 89, 1) and 'about **89 km**' in chapter, sec['km'])
check('the star peaks at 4.3–7.2° across the swing, as Silt.md’s 4–7°',
      sec['peaks'] == {'strong': round(max(peaks), 1), 'weak': round(min(peaks), 1)}
      and f"**{sec['peaks']['weak']}–{sec['peaks']['strong']}°**" in chapter, sec['peaks'])
check('the starward ridge rises to 612 m and shades 2.3–4.0 km at the star’s highest',
      sec['ridge']['z'] == 612 and f"**{sec['ridge']['z']} m**" in chapter
      and f"**{sec['ridgeShadowKm']['7']}–{sec['ridgeShadowKm']['4']} km**" in chapter, sec['ridgeShadowKm'])
cliff, crossing = sec['lightDays']['strong'][at(mid('B')['km'])], sec['lightDays']['strong'][at(mid('D')['km'])]
check('the Cliff wards see the star on at most 15 days, the old crossing on about 56 of 110',
      max(sec['lightDays']['strong'][at(mid('B')['km'])], sec['lightDays']['weak'][at(mid('B')['km'])]) == 15
      and f"at most **{cliff} days**" in chapter and f"about **{crossing} of 110 days**" in chapter, (cliff, crossing))
def ground_at(k):
    g = sec['ground']
    return next(z1 + (z2 - z1) * (k - k1) / (k2 - k1) for (k1, z1), (k2, z2) in zip(g, g[1:]) if k1 <= k <= k2)
falls = [round(ground_at(mid(key)['km'])) for key in 'DEFGH']
check('the ground falls from the old crossing to the Sound', all(a > b for a, b in zip(falls, falls[1:])), falls)
check('the upper store stands above the city it supplies', sec['reservoir'] > max(z for k, z in sec['ground'] if k >= mid('C')['km']))
check('the section’s depths are those the chapter gives',
      all(x in chapter for x in ('about 12 m above the street', 'about 6 m down', 'lie 4–18 m under the crossing',
                                    'lie 6–14 m under the southern quarter', '14–24 m down', '26–36 m down',
                                    'about 22 m down', 'about 19 m down'))
      and {(x['name'], x['top'], x['base']) for x in sec['structures']} >= {('Crossing settlement layers', -4, -18), ('Ancient terraces', -6, -14),
                                                                       ('Older installations', -14, -24), ('Instrument chamber', -26, -36)}
      and {(x['name'], x['depth']) for x in sec['lines']} >= {('Upper routes', 12), ('Utility corridor', -6), ('Keeper service passages', -22), ('Older pressure channel', -19)})
# the Measure's city stations stand on the survey's own features
feature = {x['name']: (x['x'], x['y']) for x in [*vs['wards'], *vs['sites']]}
pairs = {'House of Measures': 'House of Measures', 'Upper reservoir gauge': 'Upper reservoir', 'Spring intake': 'Spring intake',
         'Divide recorder': 'The divide', 'Southern flood gates': 'Flood gates', 'Southern gate chamber': 'Older gate chamber',
         'Lower survey station': 'Hidden building', 'Harbor regulator': 'Harbor regulator', 'North air tower': 'North air tower',
         'North works pressure station': 'North works', 'South lines reference station': 'South lines'}
bad = [n for n, f in pairs.items() if tuple(by_station[n]['city']) != feature[f]]
check('the Measure’s city stations stand on the survey’s features', not bad and all(s.get('city') is None or s['name'] in pairs for s in st), bad)
metro = next(x for x in data['innerSea']['metros'] if x['id'] == 'veirnith')
centre = lambda x, y: (v['lon'] + (x - 800) * .06 / (6200 * math.pi / 180 * math.cos(math.radians(v['lat']))), v['lat'] + (500 - y) * .06 / (6200 * math.pi / 180))
match = {'Upper reservoirs': 'Upper reservoir', 'North works': 'North works', 'South lines': 'South lines',
         'East banks': 'East banks', 'Western approaches': 'Western approaches', 'Founding wards': 'Crossing settlement'}
bad = [d['name'] for d in metro['built'] if d['name'] in match and km(d['center'], centre(*feature[match[d['name']]])) > 8]
check('the Inner Sea chart’s Veirnith districts sit on the city survey’s wards', not bad, bad)

# Economy and trade (economy.py). The chapter's tables are parsed and compared
# with the model; the model is checked against the reference PDF's food pages,
# its own mass balances, the settlement texts and the physics of a fixed star.
chapter = md[md.index('## Economy and trade'):md.index('## The Measure and the Keepers')]
ec = data['economy']
ew = ec['world']
par = ec['parameters']
rn = [r[0] for r in data['realms']]
st_by = {rn[x['realm']]: x for x in ec['states']}
check('the food pages of the reference PDF: 9 MJ, 270 diets in 300 people, 14.5 MJ/kg, 22%, 1.8 t/ha, 10%',
      (par['dietMJ'], par['adultEquivalent'], par['stapleMJkg'], par['seedAndLosses'], par['seedYield'], par['darkConversion'])
      == (9.0, .9, 14.5, .22, 1.8, .1) and '**9 MJ**' in chapter and 'about 270 adult diets' in chapter)
food = data['census']['world'] * .9 * 9 * 365.25 / 1e9
check('300 million people eat about 888 PJ of food a year', round(food) == round(ew['foodPJ']) == 888 and '**888 PJ**' in chapter, f'{food:.1f}')
made = {c['id']: sum(m['produced'][c['id']] for m in ec['markets']) for c in ec['commodities']}
need = {c['id']: sum(m['needed'][c['id']] for m in ec['markets']) for c in ec['commodities']}
check('every commodity balances: what is made is what is needed', all(abs(made[c] - need[c]) < .01 * need[c] for c in made),
      {c: round(made[c] - need[c], 3) for c in made})
check('diet shares add up and the world eats about 68% grain, 12% dark beds, 10% catch',
      abs(sum(ew['diet'].values()) - 1) < .01 and f"**{round(ew['diet']['seed'] * 100)}% grain**" in chapter
      and f"**{round(ew['diet']['dark'] * 100)}% dark-bed food**" in chapter and f"**{round(ew['diet']['aquatic'] * 100)}% catch**" in chapter)
check('grain, area, irrigation, dark beds and catch as the chapter gives them',
      f"about **{round(ew['grainMt'])} Mt**" in chapter and f"**{ew['grainMha']:.1f} million hectares**" in chapter
      and f"About **{round(ew['irrigatedShare'] * 100)}%**" in chapter and f"about **{ew['darkFoodMt']:.1f} Mt** of food" in chapter
      and f"about **{round(ew['feedstockMt'])} Mt** of organic feedstock" in chapter and f"land about **{ew['catchMt']:.1f} Mt**" in chapter)
check('dark beds return about a tenth of their feedstock as food',
      abs(ew['darkFoodMt'] / sum(m['needed']['feedstock'] for m in ec['markets']) - .1) < .01)
def num(text):
    text = text.replace('−', '-').replace('+', '').replace(' million', '')
    return float(text)
rows = table('| State | People | Grain made |')
bad = []
for r in rows:
    x = st_by[r[0]]
    p_, n_ = x['produced'], x['needed']
    if not (abs(num(r[1]) - x['pop'] / 1e6) < .06 and abs(num(r[2]) - p_['grain']) < .06 and abs(num(r[3]) - n_['grain']) < .06
            and abs(num(r[4]) - (p_['grain'] - n_['grain'])) < .06 and abs(num(r[5]) - (p_['catch'] - n_['catch'])) < .06
            and abs(num(r[6]) - (p_['feedstock'] - n_['feedstock'])) < .06):
        bad.append(r[0])
check('the state food table matches the model', len(rows) == 15 and not bad, bad)
grain = lambda name: st_by[name]['produced']['grain'] / st_by[name]['needed']['grain']
check('the Thesiri Basin grows twice its own grain and ships the rest (Silt.md, the Thesiri Grain Road)', grain('Thesiri Basin') > 1.8, f"{grain('Thesiri Basin'):.2f}")
edge = {x['name']: x for x in ec['edges']}
def moved(name, c, frm):
    x = edge[name]
    return x['flows'][c] if x['a'] == frm else -x['flows'][c]
check('Thesiri grain goes to Thesir’s mills and down the Grain Road toward Eshvar',
      moved('Lower Thesiri Fan · Thesir', 'grain', 'Lower Thesiri Fan') > 1 and moved('Shelen · Shelen Portage', 'grain', 'Shelen Portage') > 1)
check('the inland road brings the Ashal Reach the grain the basin cannot grow (Silt.md, Varesh)',
      grain('Ashal Reach') < 1 and moved('Varesh Gate · Ashal Var', 'grain', 'Ashal Var') > 1)
dark = ['Dareth Highlands', 'Varan Shelf Commons', 'Orresh Icegate League']
check('the darkward networks import their staples and the organic matter for their beds',
      all(st_by[n]['produced']['grain'] < .01 < st_by[n]['needed']['grain'] and st_by[n]['needed']['feedstock'] > st_by[n]['produced']['feedstock'] for n in dark))
check('the cold coasts export catch: the Keth Marches, the Varan commons and the Icegate League',
      all(st_by[n]['produced']['catch'] > st_by[n]['needed']['catch'] for n in ('Keth Marches', 'Varan Shelf Commons', 'Orresh Icegate League')))
check('Sovar Shelf ships salt and ore, and Erevan ore goes to Sovar (Silt.md: salt and ore support heavy trade)',
      all(st_by['Sovar Shelf']['produced'][c] > 2 * st_by['Sovar Shelf']['needed'][c] for c in ('salt', 'ore'))
      and moved('Sovar · Erevan', 'ore', 'Erevan') > 5)
sitesE = {x['name']: x for x in ec['sites']}
check('Tirresh ships salt from the floor of the Varren Cut', sitesE['Varren Cut salt floor']['site'] == 'Tirresh' and sitesE['Varren Cut salt floor']['value'] > .5)
kind_name = {'salt': 'Salt', 'mineral': 'Ore and stone', 'fuel': 'Fuel'}
rows = table('| Works | Kind | Market |')
bad = [r[0] for r in rows if r[0] not in sitesE or kind_name[sitesE[r[0]]['kind']] != r[1] or sitesE[r[0]]['site'] != r[2]
       or abs(num(r[3]) - sitesE[r[0]]['value']) > .051]
check('the works table matches the model', len(rows) == sum(x['kind'] in kind_name for x in ec['sites']) and not bad, bad)
light = lambda x: stellar(x)
check('salt works and fuel fields lie on the lightward side, under the old seabeds',
      all(light(x) > 0 for x in ec['sites'] if x['kind'] in ('salt', 'fuel')), [x['name'] for x in ec['sites'] if x['kind'] in ('salt', 'fuel') and light(x) <= 0])
check('starlight benches stand lightward, where the star is high enough to farm its light',
      all(light(x) > 8 for x in ec['sites'] if x['kind'] == 'starlight'), [round(light(x), 1) for x in ec['sites'] if x['kind'] == 'starlight'])
check('dark beds are kept only where the ground is cool, or in heated halls darkward of the lit side',
      all(m['diet']['dark'] == 0 or m['temp'] < 24 or m['alt'] < 1.5 for m in ec['markets']))
check('about 480 GW, 1.6 kW a person, and the world mix as tabled',
      round(ew['energyGW']) == 480 and '**480 GW**' in chapter and '**1.6 kW**' in chapter
      and abs(sum(ew['mix'].values()) - ew['energyGW']) < .5)
src_name = {x['id']: x['name'] for x in ec['sources']}
rows = table('| Source | GW | Share |')
check('the energy-mix table matches', {r[0]: float(r[1]) for r in rows} == {src_name[k]: round(v, 1) for k, v in ew['mix'].items()})
rows = table('| State | GW | kW a person |')
bad = []
for r in rows:
    x = st_by[r[0]]
    tot = sum(x['energy'].values())
    shares = [round(x['energy'][k] / tot * 100) for k in ('geothermal', 'starlight', 'hydro', 'wind', 'fuel')]
    if abs(float(r[1]) - x['demandGW']) > .06 or [int(c.rstrip('%')) for c in r[3:8]] != shares:
        bad.append(r[0])
check('the state energy table matches the model', len(rows) == 15 and not bad, bad)
check('Dareth’s field delivers its 240 MW of district heat (Silt.md, Dareth)',
      ec['heatFields']['Dareth'] == .24 and sitesE['Dareth thermal works']['value'] == .24 and '**240 MW**' in chapter)
check('the darkward towns use the most power a person', max(ec['markets'], key=lambda m: m['watts'])['temp'] < -10)
check('the Icegate League runs on its ice-margin turbines (Silt.md: modern wind-powered services)',
      sitesE['Orresh ice-margin turbines']['value'] == 4.0 and st_by['Orresh Icegate League']['energy']['wind'] >= 4.0)
rows = table('| Centre | Field |')
check('six biotechnology centres', len(rows) == 6 == len(ec['biotech']) and [r[0] for r in rows] == [b['site'] for b in ec['biotech']])
# freight
names = [s_['name'] for s_ in data['sites']]
adj = {n: set() for n in names}
for x in ec['edges']:
    adj[x['a']].add(x['b']); adj[x['b']].add(x['a'])
seen, stack = set(), [names[0]]
while stack:
    x = stack.pop()
    if x in seen:
        continue
    seen.add(x); stack.extend(adj[x] - seen)
check('every named settlement reaches the freight network', seen == set(names), sorted(set(names) - seen))
check('the Dareth ice line joins Velan Iceworks to Kelvar',
      any(x['name'] == 'Dareth ice line' and {x['a'], x['b']} == {'Velan Iceworks', 'Kelvar'} and x['mode'] == 'ice' for x in ec['edges'])
      and '**Dareth ice line**' in chapter)
cname = {c['id']: c['name'] for c in ec['commodities']}
tot = {'grain': ew['grainMt'], 'feedstock': ew['feedstockMt'], 'catch': ew['catchMt'], 'salt': ew['saltMt'], 'ore': ew['oreMt'], 'fuel': ew['fuelMt'], 'goods': ew['goodsMt']}
rows = table('| Commodity | Made |')
check('the freight table matches the model', {r[0]: (r[1], r[2]) for r in rows} == {cname[c]: (f'{tot[c]:.1f} Mt', f"{ew['tradedMt'][c]:.1f} Mt") for c in tot})
rows = table('| Corridor | Busiest leg |')
bad = [c['name'] for c in ec['corridors'] if not any(r[0] == c['name'] and r[1] == c['busiest']['name'] and abs(float(r[2]) - c['busiest']['total']) < .06
                                                    and int(r[3]) == round(c['tkm']) for r in rows)]
check('the corridor table matches the model', len(rows) == 6 and not bad, bad)
rows = table('| Port | Mt a year |')
check('the port table matches the model', [(r[0], float(r[1])) for r in rows] == [(x['site'], round(x['total'], 1)) for x in ec['ports'][:8]])
check('the flows the chapter quotes are the model’s',
      f"About **{moved('Lower Thesiri Fan · Thesir', 'grain', 'Lower Thesiri Fan'):.1f} Mt** a year goes from the Lower Thesiri Fan" in chapter
      and f"About **{moved('Shelen · Shelen Portage', 'grain', 'Shelen Portage'):.1f} Mt**" in chapter
      and f"About **{moved('Varesh Gate · Ashal Var', 'grain', 'Ashal Var'):.1f} Mt** goes inland" in chapter
      and f"about **{round(moved('Vesh Rain Stair · Vesh', 'fuel', 'Vesh Rain Stair'))} Mt** on its last leg" in chapter
      and f"About **{round(moved('Sovar · Erevan', 'ore', 'Erevan'))} Mt** of Erevan ore" in chapter
      and f"about **{moved('Dareth ice line', 'feedstock', 'Velan Iceworks'):.1f} Mt** of organic feedstock" in chapter)
check('sea freight is cheaper than rail, and rail than the ice lines and roads',
      par['modeCost']['shipping'] < par['modeCost']['rail'] < par['modeCost']['ice'] < par['modeCost']['road'])

print(f"\n{len(failures)} failure(s)" if failures else '\nAll canon checks pass.')
sys.exit(1 if failures else 0)
