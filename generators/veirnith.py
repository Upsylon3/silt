"""Veirnith: the city survey's districts, institutions and vertical section.

After Silt.md, "Veirnith", the working plot sequence and "Resolved continuity".
Silt.md is the master text; this module is the atlas's copy of the city survey,
and check_canon.py compares the two.

Survey coordinates: the metropolitan survey is 1600 x 1000 units of 60 m, so
96 x 60 km. x runs east, which near Veirnith is darkward, toward the Sound; y
runs south. The Veirnith site sits at the middle of the survey (800, 500).

The star stands due west of Veirnith, on the terminator, and climbs 4-7° above
the geometric horizon at most, depending on the phase of the 590-year swing.
The surface wind blows lightward: in off the Sound and up the valley.
"""

import math

CITY_UNIT_KM = .06
CENTRE = (800, 500)
KM_PER_DEGREE = math.pi*6200/180

ERAS = [
    dict(id='founding', name='Founding settlements', date='About 2,600–2,150 years ago', color='#c9a46b',
         text='The upper intake, the crossing above the floodplain and the lower agricultural terraces, each with its own routes, water accounts and fallbacks.'),
    dict(id='charter', name='Charter city', date='From about 2,100 years ago', color='#b9b07c',
         text='The charter joins the three settlements and lays out the House of Measures, the first bridge and the shaded streets under the starward ridge.'),
    dict(id='program', name='Adaptation program', date='The centuries after the charter', color='#93ad8a',
         text='Terraces, ponds, reservoirs and ventilation rights reshape the floodplain and the upper wards as the city draws on the shelf reserve.'),
    dict(id='industrial', name='Industrial city', date='Recent centuries', color='#a79178',
         text='Rail yards, works and quays push the city to the Sound and along the rail approaches.'),
    dict(id='modern', name='Modern city', date='The last generations', color='#8fa3a8',
         text='Newer blocks on the embankments, built tall around upper routes and sealed utility corridors.'),
]

# x, y, r: survey units. Residents: the 4.6 million metro of the working census;
# the nine core wards hold its 2.8 million.
WARDS = [
    dict(name='Upper intake', x=280, y=242, r=163, color='#a5a682', era='founding', core=False, residents=160_000,
         text='The uppermost of the three founding settlements. Upper reservoirs buffer flow before the river reaches the old crossing, and the release gates still mark the edge of the built city.'),
    dict(name='Upper city', x=589, y=270, r=207, color='#b2ac85', era='program', core=True, residents=420_000,
         text='Higher residential terraces catch moving air. Street angles preserve the alignment of older ventilation rights.'),
    dict(name='Hall of Origin', x=756, y=432, r=145, color='#c6ba92', era='founding', core=True, residents=180_000,
         text='The museum and National History Archive hold the founding exhibit and early maps. The square stands on the old crossing settlement, where routes from the intake and the terraces met.'),
    dict(name='East banks', x=1014, y=406, r=196, color='#a9ae8d', era='industrial', core=True, residents=380_000,
         text='Mixed housing and workshops share deep courtyards and adjustable ventilation. Several bridges give the neighborhood alternate transit routes.'),
    dict(name='Southern quarter', x=717, y=692, r=207, color='#a99e7d', era='program', core=True, residents=400_000,
         text='Lower streets occupy a reshaped floodplain. Pumps, overflow gates and stepped tram approaches allow ordinary operation during high water.'),
    dict(name='Reservoir wards', x=386, y=554, r=148, color='#adb595', era='program', core=True, residents=260_000,
         text='Water stores and settlement corridors descend from the higher pools. Some streets still follow the faces of earth retaining walls.'),
    dict(name='Buried Gardens', x=884, y=718, r=109, color='#8d9e79', era='founding', core=False, residents=200_000,
         text='Ancient terraces emerge as the southern flood drains. The newly exposed pressure-sealed building sits beside a split irrigation channel.'),
    dict(name='Lower quays', x=1141, y=678, r=149, color='#998f7c', era='industrial', core=False, residents=170_000,
         text='Flood basins, warehouses and rail spurs sit at the mouth of the river. Old foundations continue into the modern docks.'),
    dict(name='House of Measures', x=530, y=483, r=96, color='#b0aa8c', era='charter', core=True, residents=150_000,
         text='The building stands above an older instrument chamber and tunnel system. The Instrument of Continuous Measure was expected beneath it.'),
    dict(name='North works', x=1130, y=283, r=116, color='#a59580', era='industrial', core=False, residents=150_000,
         text='Repair yards and a trunk pressure station climb the slope behind the north quay. Large blocks reflect open-air industrial work.'),
    dict(name='Eastern cut', x=1040, y=837, r=155, color='#aaaa84', era='modern', core=False, residents=250_000,
         text='Newer blocks sit above the low embankment. The rail loop and diverted channel skirt the southern service works.'),
    dict(name='North terraces', x=820, y=197, r=151, color='#b4a889', era='program', core=True, residents=380_000,
         text='Thousands of compact dwellings follow two old contour roads. The upper terraces look out across the watershed.'),
    dict(name='Western approaches', x=220, y=429, r=149, color='#a39d80', era='industrial', core=False, residents=260_000,
         text='Working suburbs developed along the upper river bridges. Travelers from the feeder valleys pass inspection yards here before the lower city.'),
    dict(name='South lines', x=553, y=846, r=142, color='#aa9a81', era='industrial', core=False, residents=330_000,
         text='Rail yards fed a chain of industrial suburbs south of the historic city. Narrow residential blocks occupy the old sidings.'),
    dict(name='Sound steps', x=1232, y=484, r=137, color='#b4a690', era='industrial', core=False, residents=280_000,
         text='Housing, dry docks and passenger piers share the slope above the inner sound.'),
    dict(name='Cliff wards', x=401, y=292, r=137, color='#a9a583', era='charter', core=True, residents=300_000,
         text='The starward ridge gives these streets long-lasting shelter from direct light. Measured shade depends on the height and local orientation of each street.'),
    dict(name='Middle bank', x=609, y=572, r=111, color='#b5a287', era='charter', core=True, residents=330_000,
         text='A dense working district at the junction of the first bridge and the later south-bank rail works.'),
]

# Water, air and buried features of the existing survey layers.
SITES = [
    dict(name='Upper reservoir', x=206, y=189, kind='water', text='The upper store and its supply works govern releases toward the city.'),
    dict(name='Flood gates', x=850, y=600, kind='water', text='One of the southern gate complexes. Earlier directives warn against closing both gates together.'),
    dict(name='Lower reservoir', x=360, y=659, kind='water', text='Balances drawdown across the reservoir wards and the southern exchange.'),
    dict(name='Spring intake', x=432, y=116, kind='water', text='The second intake inside the old watershed. Its feeder from the springs under the divide now runs low through most of the swing.'),
    dict(name='The divide', x=318, y=40, kind='water', text='The ridge at the head of the old catchment. Since the deep change, meltwater that once reached either intake crosses here into another basin, and neither half of the 590-year swing brings it back.'),
    dict(name='Harbor regulator', x=1230, y=645, kind='water', text='Separates the sea’s high-water season from much of the city’s drainage network.'),
    dict(name='North air tower', x=982, y=300, kind='air', text='One of the tall ventilation and atmospheric monitoring structures.'),
    dict(name='Terrace air tower', x=595, y=323, kind='air', text='Trunk ventilation crosses a narrow saddle here before serving the older wards.'),
    dict(name='Hidden building', x=901, y=749, kind='known', text='The low pressure-sealed building contains the planetary projection and an apparently living sample.'),
    dict(name='Tea-house passage', x=744, y=668, kind='uncertain', text='A divided-circle mark by an old water pipe leads into a maintained passage below the southern quarter.'),
    dict(name='Older gate chamber', x=780, y=612, kind='uncertain', text='The manuscript links the southern gates with an earlier settlement boundary. This survey proposes one location.'),
    dict(name='Intake settlement', x=300, y=286, kind='footprint', text='One of the three settlements of 2,600–2,150 years ago. It held the upper intake, with its own routes, water accounts and fallbacks, before the charter of about 2,100 years ago joined it to the others.'),
    dict(name='Crossing settlement', x=800, y=512, kind='footprint', text='One of the three settlements of 2,600–2,150 years ago. It held the crossing above the floodplain and kept its own routes and water accounts until the charter.'),
    dict(name='Terrace settlement', x=792, y=806, kind='footprint', text='One of the three settlements of 2,600–2,150 years ago. It farmed the lower agricultural terraces now exposed as the Buried Gardens. Its terrace chamber already existed when the charter was sealed.'),
]

# The old city: institutions and places the brief and the manuscript ask for.
# kind: civic, learning, market, worship, transit, bridge, utility, story.
# step: the plot step at which a place first matters, if it does.
LANDMARKS = [
    dict(name='Charter Hall', kind='civic', x=812, y=490, ward='Hall of Origin',
         text='The assembly of the city’s wards on the old crossing square. Delegates of the three founding wards still sit together on their own benches.'),
    dict(name='Water Board', kind='civic', x=585, y=512, ward='House of Measures',
         text='The board that sets releases, licenses withdrawals and runs the pumping stations. With delegates of the founding wards, it sealed the continuation order about 650 years ago.'),
    dict(name='National History Archive', kind='learning', x=742, y=452, ward='Hall of Origin', step=1,
         text='Cahleth’s workplace: stacks and reading rooms behind the Hall of Origin, where catalogues, maintenance logs and old maps are kept.'),
    dict(name='Museum terrace', kind='story', x=718, y=446, ward='Hall of Origin', step=1,
         text='The starward terrace of the museum. A known sightline runs due west from it down the valley, and when the low airflow clears the mist the star shows here, where it has always been.'),
    dict(name='University of Veirnith', kind='learning', x=930, y=470, ward='East banks',
         text='Laboratories and teaching terraces on the north bank. Its hydrologists, soil scientists and engineers sit on the city’s utility panels.'),
    dict(name='Crossing market', kind='market', x=765, y=505, ward='Hall of Origin',
         text='The oldest market, on the square where routes from the intake and the terraces met. Stalls still open and close by the market’s own watch bells.'),
    dict(name='Gate market', kind='market', x=812, y=655, ward='Southern quarter', step=4,
         text='A covered market on pumped ground in the southern quarter. Its lower stalls close whenever the gates are shut.'),
    dict(name='Path court', kind='worship', x=690, y=470, ward='Hall of Origin',
         text='The Elemental Path’s oldest court in the city, where a settlement once accounted in public for what it took and what it left.'),
    dict(name='Middle Doctrine hall', kind='worship', x=620, y=525, ward='Middle bank',
         text='The Middle Doctrine’s meeting hall, beside the Water Board and the utility guilds that support it.'),
    dict(name='Polar Creed house', kind='worship', x=700, y=735, ward='Southern quarter', step=4,
         text='A Polar Creed meeting house in the flood-prone southern quarter. Its congregation argues that the city has engineered away the limits of place.'),
    dict(name='Crossing interchange', kind='transit', x=765, y=565, ward='Southern quarter',
         text='Where the Crossing line meets the South-bank rail, beside the First Bridge.'),
    dict(name='Crossing shaft', kind='utility', x=736, y=475, ward='Hall of Origin', step=4,
         text='A ventilation shaft feeding the old crossing from the trunk under the Upper city. When the controls respond in the story, shafts and towers like this one change position and signal.'),
    dict(name='Charter fountain', kind='utility', x=790, y=520, ward='Hall of Origin', step=4,
         text='The public fountain on the crossing square, fed from the upper store. Fountains are among the first services the controls shut.'),
    dict(name='Southern fire', kind='story', x=660, y=760, ward='Southern quarter', step=1,
         text='The fire in the southern quarter that seals the museum in the opening, while the southern district suffers a visible disturbance.'),
]

BRIDGES = [
    dict(name='Intake Bridge', x=346, y=354, dx=6, text='The upper river crossing on the road from the feeder valleys.'),
    dict(name='Measures Bridge', x=525, y=433, dx=6, text='Joins the House of Measures to the north bank.'),
    dict(name='First Bridge', x=753, y=538, dx=10, step=4,
         text='The first bridge, at the old crossing. Flood barriers rise from its deck in the high-water season and when the controls close the southern quarter.'),
    dict(name='Gate Bridge', x=877, y=551, dx=5, text='Carries the gate road over the river above the southern outlet.'),
    dict(name='Quay Bridge', x=1118, y=584, dx=3, text='The last crossing before the river meets the Sound.'),
]

TRAM = [
    dict(name='Crossing line', kind='tram', points=[[326, 263], [496, 296], [592, 354], [690, 369], [748, 470], [765, 565], [773, 675], [746, 827], [879, 909], [1116, 907], [1264, 862]],
         text='From the Upper intake over the old crossing to the southern quarter and the Eastern cut.'),
    dict(name='South-bank rail', kind='rail', points=[[343, 546], [485, 542], [625, 529], [765, 565], [888, 611], [997, 653], [1121, 707], [1249, 708]],
         text='The later south-bank rail works, from the reservoir wards along the south bank to the quays.'),
    dict(name='Upper tram', kind='tram', points=[[585, 283], [740, 303], [880, 323], [1053, 312], [1090, 344], [1054, 430], [1110, 506], [1129, 597]],
         text='Along the upper terraces to the north works and down to the river.'),
]
STOPS = [
    ('Cliff stop', 496, 296), ('Upper city stop', 690, 369), ('Crossing interchange', 765, 565), ('Gate stop', 870, 604),
    ('Quays stop', 1121, 707), ('South lines stop', 746, 827), ('North works stop', 1053, 312), ('East banks stop', 1054, 430),
]

# Upper routes carry walkers above the streets when the lower city floods or closes.
UPPER_ROUTES = [
    dict(name='Crossing high walk', points=[[742, 452], [757, 500], [753, 538], [740, 580], [700, 610], [650, 600], [609, 572]]),
    dict(name='Measures high walk', points=[[530, 483], [585, 512], [609, 572]]),
    dict(name='Southern high walk', points=[[700, 735], [760, 690], [812, 655], [850, 600], [860, 572]]),
]

# The southern quarter in the plot's fourth step: the flood, and the ground it leaves.
FLOOD = dict(step=4, points=[[618, 640], [690, 618], [780, 625], [858, 640], [935, 690], [968, 760], [930, 812],
                             [840, 820], [742, 790], [660, 772], [612, 720]],
             text='The southern quarter floods as the controls change flow (plot step 4). As it drains, the ancient terraces and the pressure-sealed building emerge (step 5).')

# The museum terrace's sightline runs due west: the star stands due west of Veirnith.
SIGHTLINE = dict(name='Museum sightline', start=[718, 446], bearing=270, length=700)

# The vertical section: a staggered line A–H across the city, lightward to darkward.
# Each leg lists control points as (fraction of the leg, ground elevation in m).
SECTION_STATIONS = [
    ('A', 'Upper reservoir', 206, 189), ('B', 'Cliff wards', 401, 292), ('C', 'House of Measures', 530, 483),
    ('D', 'Hall of Origin', 756, 432), ('E', 'Southern flood gates', 850, 600), ('F', 'Buried Gardens', 901, 749),
    ('G', 'Lower quays', 1141, 678), ('H', 'Veirnith Sound', 1340, 660),
]
SECTION_GROUND = [
    [(0, 418), (.12, 425), (.55, 520), (.84, 612), (.93, 420), (1, 330)],          # A-B: up the starward ridge and down its face
    [(0, 330), (.38, 210), (.66, 120), (.72, 128), (1, 170)],                       # B-C: down to the upper river
    [(0, 170), (.28, 104), (.34, 95), (.40, 104), (.75, 176), (1, 190)],            # C-D: across the river to the crossing
    [(0, 190), (.30, 165), (.58, 58), (.62, 40), (.66, 50), (1, 45)],               # D-E: down to the floodplain
    [(0, 45), (.55, 34), (1, 30)],                                                  # E-F: the southern quarter
    [(0, 30), (.5, 12), (1, 6)],                                                    # F-G: to the quays
    [(0, 6), (.25, 2), (.3, -8), (1, -30)],                                         # G-H: the Sound
]
RIVER_CROSSINGS = [('B', .66, 120), ('C', .34, 95), ('D', .62, 40)]
RESERVOIR_LEVEL = 410          # the upper store's surface, behind its dam at A
# Beyond A the feeder-valley uplands rise toward the divide: the city's far western horizon.
WEST_UPLANDS = [(-20, 760), (-8, 640), (-2.6, 414), (-1.4, 382), (-.2, 405), (0, 418)]
RESERVOIR_SPAN = (-2.45, -.12)   # km: the upper store behind its dam at A
STAR_MAX = (4, 7)              # Silt.md: the star climbs 4-7° above the geometric horizon at most

# What lies below and above the ground along C-F, the old city's detail panel.
# depth: metres below the local street (negative) or above it (positive).
SECTION_STRUCTURES = [
    dict(name='House of Measures', at='C', from_km=-.6, to_km=.7, top=46, base=-12, kind='civic',
         text='The Office of Measure’s building and records complex.'),
    dict(name='Older installations', at='C', from_km=-.5, to_km=.6, top=-14, base=-24, kind='buried',
         text='Older works open off the lower floors.'),
    dict(name='Instrument chamber', at='C', from_km=-.2, to_km=.3, top=-26, base=-36, kind='buried',
         text='Where the Instrument of Continuous Measure was expected. It is empty.'),
    dict(name='National History Archive', at='D', from_km=-.6, to_km=.4, top=38, base=-10, kind='civic',
         text='Stacks below ground, reading rooms above.'),
    dict(name='Museum terrace', at='D', from_km=-.9, to_km=-.6, top=52, base=46, kind='terrace',
         text='The starward terrace with the sightline down the valley.'),
    dict(name='Crossing settlement layers', at='D', from_km=-1.8, to_km=2.4, top=-4, base=-18, kind='founding',
         text='Floors, drains and store hollows of the crossing settlement.'),
    dict(name='Southern gate chamber', at='E', from_km=-1.6, to_km=-.9, top=-6, base=-20, kind='buried',
         text='An older controller chamber behind the gates.'),
    dict(name='Southern flood gates', at='E', from_km=-.3, to_km=.3, top=14, base=-8, kind='utility',
         text='Gate towers on the floodplain.'),
    dict(name='Ancient terraces', at='F', from_km=-2.4, to_km=1.6, top=-6, base=-14, kind='founding',
         text='The terrace settlement’s fields under the southern quarter: the Buried Gardens.'),
    dict(name='Lower survey station', at='F', from_km=-.2, to_km=.25, top=-7, base=-16, kind='buried',
         text='The pressure-sealed building, with its wide stairway for a survey sledge.'),
]
SECTION_LINES = [
    dict(name='Upper routes', depth=12, from_at='D', from_km=-1.0, to_at='F', to_km=.5, kind='upper',
         text='Walkways and sky bridges that carry walkers above the street.'),
    dict(name='Tram and street', depth=0, from_at='C', from_km=-.8, to_at='F', to_km=1.0, kind='street',
         text='Street level, with the trams.'),
    dict(name='Utility corridor', depth=-6, from_at='C', from_km=-.8, to_at='F', to_km=1.0, kind='utility',
         text='Sealed corridors for water mains, heat and wire.'),
    dict(name='Keeper service passages', depth=-22, from_at='C', from_km=0, to_at='F', to_km=0, kind='service',
         text='The maintained passages between the House of Measures, the gate chamber and the lower terraces.'),
    dict(name='Older pressure channel', depth=-19, from_at='E', from_km=-1.2, to_at='F', to_km=0, kind='pressure',
         text='The channel that wakes the lower survey station in the story.'),
]


# ---------------------------------------------------------------------------
# Geometry: the survey's water, ported from atlas.js so placements can be checked.
# ---------------------------------------------------------------------------
RIVER = [[0, 123], [165, 234], [322, 341], [464, 409], [615, 465], [716, 528], [852, 560], [971, 530], [1082, 569], [1199, 621], [1340, 646], [1600, 660]]
COAST = [[1355, 0], [1360, 102], [1316, 190], [1343, 255], [1299, 320], [1322, 395], [1268, 454], [1298, 527], [1275, 598], [1290, 659], [1254, 751], [1287, 840], [1256, 923], [1299, 1000]]
OUTLET = [[872, 556], [881, 605], [924, 620], [969, 646], [1047, 659], [1100, 664], [1192, 711], [1270, 704], [1345, 690]]


def at_line(points, value):
    k = 0
    while k < len(points)-2 and points[k+1][0] < value:
        k += 1
    (ax, ay), (bx, by) = points[k], points[k+1]
    f = max(0, min(1, (value-ax)/(bx-ax)))
    return ay+f*(by-ay)


def river_y(x):
    return at_line(RIVER, x)


def is_water(x, y):
    coast_x = at_line([[b, a] for a, b in COAST], y)
    half = 3+11*(x/1600)**1.7
    return (x > coast_x or abs(y-river_y(x)) < half+1.2 or (x > 875 and abs(y-at_line(OUTLET, x)) < 7)
            or math.hypot((x-206)/1.78, y-189) < 32 or math.hypot((x-360)/1.2, y-659) < 24)


def to_geo(veirnith, x, y):
    east, north = (x-CENTRE[0])*CITY_UNIT_KM, (CENTRE[1]-y)*CITY_UNIT_KM
    return [round(veirnith['lon']+east/(KM_PER_DEGREE*math.cos(math.radians(veirnith['lat']))), 4),
            round(veirnith['lat']+north/KM_PER_DEGREE, 4)]


def build_section(star_arcs, year_days):
    stations = []
    for key, name, x, y in SECTION_STATIONS:
        stations.append(dict(key=key, name=name, x=x, y=y))
    km = 0
    for a, b in zip(stations, stations[1:]):
        a['km'] = round(km, 2)
        km += math.hypot(b['x']-a['x'], b['y']-a['y'])*CITY_UNIT_KM
    stations[-1]['km'] = round(km, 2)
    by_key = {s['key']: s for s in stations}
    ground = []
    for (a, b), leg in zip(zip(stations, stations[1:]), SECTION_GROUND):
        span = b['km']-a['km']
        for f, z in leg:
            point = [round(a['km']+f*span, 3), z]
            if not ground or ground[-1][0] < point[0]:
                ground.append(point)
    rivers = []
    for key, f, z in RIVER_CROSSINGS:
        a = by_key[key]
        b = stations[stations.index(a)+1]
        rivers.append([round(a['km']+f*(b['km']-a['km']), 3), z])

    def elevation(k):
        for (x0, z0), (x1, z1) in zip(ground, ground[1:]):
            if x0 <= k <= x1:
                return z0+(z1-z0)*(k-x0)/(x1-x0)
        return ground[-1][1]

    # Direct light: the star stands due west, so the section's lightward side is
    # its left. Each point's horizon is the steepest ground to its left, including
    # the uplands beyond A; it sees the star on the days the star clears it.
    west = [list(p) for p in WEST_UPLANDS[:-1]]+ground
    step = .25
    samples = [round(i*step, 3) for i in range(int(ground[-1][0]/step)+1)]
    horizon = []
    for k in samples:
        z = elevation(k)
        angle = max((math.degrees(math.atan2(z2-z, (k-k2)*1000)) for k2, z2 in west if k2 < k-.05), default=0)
        horizon.append(round(max(angle, 0), 2))
    light = {}
    for label, arc in star_arcs.items():
        light[label] = [round(sum(a > h-.95 for a in arc)/len(arc)*year_days) for h in horizon]
    ridge = max(ground[:6], key=lambda p: p[1])
    cliff = by_key['B']
    shadow = {str(alt): round((ridge[1]-elevation(cliff['km']))/math.tan(math.radians(alt))/1000, 1) for alt in STAR_MAX}
    structures = []
    for s in SECTION_STRUCTURES:
        base = by_key[s['at']]['km']
        structures.append(dict(s, start=round(base+s['from_km'], 3), end=round(base+s['to_km'], 3)))
    lines = [dict(l, start=round(by_key[l['from_at']]['km']+l['from_km'], 3), end=round(by_key[l['to_at']]['km']+l['to_km'], 3))
             for l in SECTION_LINES]
    return dict(stations=stations, ground=ground, rivers=rivers, reservoir=RESERVOIR_LEVEL, starMax=list(STAR_MAX),
                west=[list(p) for p in WEST_UPLANDS], reservoirSpan=list(RESERVOIR_SPAN), horizon=horizon, lightDays=light, lightStep=step,
                peaks={k: round(max(v), 1) for k, v in star_arcs.items()},
                ridge=dict(km=ridge[0], z=ridge[1]), ridgeShadowKm=shadow,
                structures=structures, lines=lines, km=round(km, 1))


def star_arc(v, orbit, phase):
    """The star's altitude at Veirnith through one year, at one phase of the 590-year swing."""
    e, tilt = orbit['eccentricity'], math.radians(orbit['obliquity'])
    phi, lam = math.radians(v['lat']), math.radians(v['lon'])
    out = []
    for step in range(720):
        M = 2*math.pi*step/720
        E = M
        for _ in range(30):
            E -= (E-e*math.sin(E)-M)/(1-e*math.cos(E))
        nu = 2*math.atan2(math.sqrt(1+e)*math.sin(E/2), math.sqrt(1-e)*math.cos(E/2))
        star_lon, star_lat = math.radians(-70)+nu-M, math.asin(math.sin(tilt)*math.sin(nu+math.radians(phase)))
        out.append(math.degrees(math.asin(math.sin(phi)*math.sin(star_lat)+math.cos(phi)*math.cos(star_lat)*math.cos(lam-star_lon))))
    return out


def build_veirnith(sites, orbit):
    v = {s['name']: s for s in sites}['Veirnith']
    arcs = [star_arc(v, orbit, phase) for phase in range(0, 360, 45)]
    strong, weak = max(arcs, key=max), min(arcs, key=max)
    total = sum(w['residents'] for w in WARDS)
    core = sum(w['residents'] for w in WARDS if w['core'])
    if total != v['residents']:
        raise ValueError(f'The wards hold {total:,}, but the census gives Veirnith {v["residents"]:,}')
    names = {w['name'] for w in WARDS}
    for rec in [*SITES, *LANDMARKS, *[dict(b, kind='bridge') for b in BRIDGES]]:
        if rec.get('ward') and rec['ward'] not in names:
            raise ValueError(f"{rec['name']} names an unknown ward {rec['ward']}")
        if rec.get('kind') != 'bridge' and rec.get('kind') not in ('water',) and is_water(rec['x'], rec['y']):
            raise ValueError(f"{rec['name']} falls in the water of the city survey")
    for name, x, y in STOPS:
        if is_water(x, y):
            raise ValueError(f'{name} falls in the water')
    for b in BRIDGES:
        if abs(b['y']-river_y(b['x'])) > 12:
            raise ValueError(f"{b['name']} does not cross the river")
    wards = [dict(w, lonlat=to_geo(v, w['x'], w['y'])) for w in WARDS]
    landmarks = [dict(l, lonlat=to_geo(v, l['x'], l['y'])) for l in LANDMARKS]
    return dict(
        eras=ERAS, wards=wards, sites=SITES, landmarks=landmarks, bridges=BRIDGES, tram=TRAM,
        stops=[dict(name=n, x=x, y=y) for n, x, y in STOPS], upperRoutes=UPPER_ROUTES, flood=FLOOD,
        sightline=SIGHTLINE, section=build_section({'strong': strong, 'weak': weak}, orbit['yearDays']),
        residents=dict(total=total, core=core, coreWards=sum(w['core'] for w in WARDS)),
        core=dict(x0=440, y0=400, x1=1040, y1=775),
    )


def report(c):
    r = c['residents']
    s = c['section']
    print(f"Veirnith: {len(c['wards'])} wards, {r['total']:,} residents ({r['core']:,} in {r['coreWards']} core wards); "
          f"{len(c['landmarks'])} landmarks, {len(c['bridges'])} bridges")
    print(f"  section A-H {s['km']} km; ridge {s['ridge']['z']} m at {s['ridge']['km']} km; "
          f"ridge shadow {s['ridgeShadowKm']} km; star peaks {s['peaks']}")
    for st in s['stations']:
        i = min(round(st['km']/s['lightStep']), len(s['horizon'])-1)
        print(f"   {st['key']} {st['name']:22s} {st['km']:6.2f} km  horizon {s['horizon'][i]:4.1f}°  "
              f"star in sight {s['lightDays']['strong'][i]}/{s['lightDays']['weak'][i]} days")
