"""Inner Sea settlements, historical readings, and shore services."""

import math

from settlement_geography import to_geographic

REGION_BOUNDS = (16, 49, -19, 13)

SHORE_TOWNS = [
    ['Salen Reach', 24.66, 26.46, 0, 'town',
     'A sheltered landing on the Veirnith shore. Harbor dues keep hostel beds open to pilgrims and workers. The old toll room matches crews with work in the repair yards.'],
    ['Ithren Head', 31.50, 25.74, 5, 'town',
     'A cold-shore docks and heating town near the head of the Inner Sea. The upkeep of its yards depends on the same heat main that warms its housing.'],
    ['Avedh Ford', 13.86, 33.66, 3, 'town',
     'A watered inland crossing below the Nareth uplands. It supplies Tavren with food and freight. The spring court keeps a place in the hearing queue for claimants with a witnessed closure record from a cooperating refuge.'],
]

# The larger survey follows the feeder valleys and approach ridges as well as
# the shoreline. Exact positions are screened against the terrain by generate.py.
REGIONAL_TOWNS = [
    ('Esth Bank', 24.15, 1.25, 0, 'A satellite town where the intake line meets an inland rail approach. Water-board families live uphill of the distribution works.'),
    ('Poren Flats', 23.06, 3.8, 0, 'A string of small fields and orchard yards supplies the western shore. The market moves sheds when the lower stretches flood.'),
    ('Lethren Gate', 26.82, 3.4, 0, 'A bridge market between the springs and the inland gardens. During inspections the market inns take travelers stranded on the Havreth side of the span.'),
    ('Maren Cloisters', 28.65, 3.2, 0, 'Hospices and inns shelter travelers near the inland gardens. Rents keep reserve beds available when the Lethren span closes. The carrier pays for beds it calls into use.'),
    ('Edrin Fields', 30.80, 4.0, 0, 'A chain of drain-fed market gardens holds this inland shelf. A shared washhouse is both a works depot and a meeting place.'),
    ('Othar Granaries', 32.70, 5.0, 3, 'Elevated freight floors store the north-bank harvest. Cooperative barns exchange wagon access for passage through the spring courts.'),
    ('Taresh Orchards', 34.56, 6.9, 3, 'Orchards and intermittent milling works occupy watered terraces above Tavren. Clay roads remain in daily use between rail stops.'),
    ('Seldra Steps', 35.74, 5.66, 3, 'A sloped market town where travelers reach the first open views of the Inner Sea. Older guest houses share the terraces with commuter housing.'),
    ('Hulven Reach', 37.89, 2.38, 5, 'A sheltered agricultural district feeding the Avar cities. Protected grazing and storage bridges are held under old communal leases.'),
    ('North Basin Yards', 39.2, .4, 5, 'Rail sidings and cold-chain stores stand inland of the Avar shore. Freight moves between the two ports through this district.'),
    ('Torven Pumphouses', 25.99, -8.55, 5, 'A small maintenance town at an intermediate pump station. Spare valves are kept close because exposed water mains can fail between dispatches.'),
    ('Baren Bench', 28.71, -12, 5, 'A cold-slope service settlement where the outer crossings meet a safer bench. Families share costly heated accommodation above the route.'),
]

SHORE_TOWNS.extend([name,*to_geographic(bearing,altitude),realm,'town',description]
                   for name,bearing,altitude,realm,description in REGIONAL_TOWNS)

SHORE_PORTS = {'Salen Reach': (21.5, 36.5), 'Ithren Head': (21.5, 36.5)}
SHORE_ROLES = {'Tavren': 2.1, 'Nereth': 1.85, 'Salen Reach': 1.55, 'Ithren Head': 1.0, 'Avedh Ford': .95}
SHORE_ROLES.update({'Esth Bank': .7, 'North Basin Yards': .62, 'Hulven Reach': .55,
                    'Maren Cloisters': .52, 'Seldra Steps': .52, 'Baren Bench': .25, 'Torven Pumphouses': .32})

SHORE_RAIL = [
    ['Avedh Ford', 'Tavren'], ['Veirnith Outer Quays', 'Salen Reach', 'Nereth', 'Ithren Head'],
    ['Poren Flats','Esth Bank','Veirnith Outer Quays'],
    ['Havreth','Lethren Gate','Maren Cloisters','Edrin Fields','Othar Granaries','Avedh Ford'],
    ['Avedh Ford','Taresh Orchards','Seldra Steps','Tavren'],
    ['Keth Avar','North Basin Yards','Hulven Reach','Avar Quays'],
    ['Nereth','Nereth Heat Steps','Torven Pumphouses','Ithren Head','Baren Bench'],
]
SHORE_SHIPPING = [['Tavren', 'Salen Reach', 'Nereth', 'Ithren Head']]

# Historical anchors use the locations of their present-day settlements. The
# early map shows sites and interpretations, rather than exact ancient tracks.
SHORE_PLACES = {
    'Havreth': ('Havreth Spring Court', 0, 'Repeated visits left repaired basins, paths and water tallies. Custodians heard competing withdrawal claims under an obligation to help travelers rejoin their route.'),
    'Tavren': ('Tavren Assembly Terraces', 0, 'Generations returned to the sheltered terraces to exchange stores, arrange marriages and hear disputes. Town markets and a harbor later grew around the assembly grounds.'),
    'Keth Avar': ('First Stores of Keth Avar', 0, 'Mobile Keth households returned to protected stores above the shore. Reciprocal shelter and inherited maintenance duties gave the foothold political weight.'),
    'Avedh Ford': ('Avedh Spring Court', 1, 'A court grew at a reliable crossing where food from the upland valleys reached the shore. It still keeps copies of agreements used by people with no permanent holding there.'),
    'Veirnith': ('Lower Terraces', 1, 'Early agricultural works stand beneath the later capital. The charter of roughly 2,100 years ago joined three settlements and drew on older obligations of the Elemental Path.'),
    'Salen Reach': ('Pilgrims’ Landing', 1, 'Boatyards, lodging, and stores grew around the landing that carried visitors between shore communities. Their successors handle ferries and ship repair.'),
    'Nereth': ('Nereth Heat Houses', 1, 'Families cooperated to maintain cold-shore refuges. Heat rights later supported more housing, workshops and a stop on the Inner Sound Line.'),
    'Veirnith Outer Quays': ('Veirnith Outer Quays', 2, 'Cargo and intercity ferries unload here. Regional service towns grew around warehouses and the rail approaches.'),
    'Avar Quays': ('Avar Quays', 2, 'Inner Sea twin city of Keth Avar. Its modern berth handles pilgrims as well as scheduled cargo and passenger traffic to Veirnith.'),
    'Ithren Head': ('Ithren Head', 2, 'A modern service port on the colder shore. Heat distribution and repair contracts make permanent residence possible.'),
}

SHORE_PHASES = [
    dict(name='Gatherings and return', date='Provisional · 20,000–14,000 years ago',
         text='Mobile Fahri families returned to dependable springs, sheltered landings and food stores. Repeated gatherings made the Inner Sea an early center of ritual, exchange and mediation, and cultivation began to regularize local stays.'),
    dict(name='Settlement and pilgrimage', date='Provisional · 14,000–2,100 years ago',
         text='Some custodians stayed year-round, tended gardens and kept water accounts. Other families continued to move between regions. Later pilgrims called the basin the Shore of Return. Its customs traveled with the Great Fahri Migration, when the paired routes were surveyed about 9,000–7,000 years ago.'),
    dict(name='Cities and the modern basin', date='From about 2,100 years ago to the present',
         text='Courts, granaries and ports grew into several cities. Veirnith became the first city to stay through a complete swing, and its charter drew on older shore customs. Over the last few hundred years the Outer Continent and other belts amassed rival markets, while these shores kept their sacred and commercial importance.'),
]

# The same inhabitants can rely on a wider service area without belonging to a
# single contiguous city. Shapes model built-up districts around named centers.
# District dimensions are km across; district offsets are east and north.
METROS = [
    ('veirnith', 'Veirnith', ('Veirnith','Veirnith Outer Quays','Esth Bank'),
     'The 4.6 million metropolitan estimate belongs to Veirnith’s 96 × 60 km city survey. Outer Quays and Esth Bank also use its freight and water systems, with their own census entries.', [
        ('Founding wards','Veirnith',0,0,37,23,20,'civic'),
        # centred on the wards of the Veirnith city survey (veirnith.py)
        ('Upper reservoirs','Veirnith',-34,18,14,11,25,'water'),
        ('North works','Veirnith',20,13,17,9,12,'works'),
        ('South lines','Veirnith',-15,-21,24,10,15,'housing'),
        ('East banks','Veirnith',13,6,16,9,-16,'housing'),
        ('Western approaches','Veirnith',-35,4,14,10,20,'housing'),
        ('Outer Quays yards','Veirnith Outer Quays',-5,4,13,10,30,'works'),
        ('Esth Bank terraces','Esth Bank',4,1,15,9,10,'housing'),
     ]),
    ('avar', 'Avar cities and outer harbor', ('Keth Avar','Avar Quays','Keth Landing','North Basin Yards'),
     'The two cities form a polycentric region with distinct built-up areas. Scheduled rail connects their labor markets. The outer harbor has its own warehouses and resident register, and the yards lie inland.', [
        ('Sheltered Cove wards','Keth Avar',0,0,24,18,12,'civic'),
        ('Covered market','Keth Avar',-9,8,15,12,22,'housing'),
        ('First Stores','Keth Avar',-8,-6,9,8,10,'civic'),
        ('Upper heat halls','Keth Avar',7,-8,13,10,-25,'works'),
        ('West berth district','Avar Quays',2,3,16,10,18,'civic'),
        ('Quays housing spine','Avar Quays',9,4,17,10,34,'housing'),
        ('New exchange yards','Keth Landing',-3,-6,13,9,-15,'works'),
        ('North Basin cold stores','North Basin Yards',0,0,19,8,11,'works'),
     ]),
    ('tavren', 'Tavren and the spring towns', ('Tavren','Seldra Steps','Avedh Ford'),
     'Tavren’s waterfront and terrace wards form its urban area. Seldra and Avedh share its ferry, rail and food market. The intervening valleys retain farms and smaller independent settlements.', [
        ('Assembly terraces','Tavren',-5,-2,16,13,30,'civic'),
        ('East ferry wards','Tavren',2,3,14,9,-18,'housing'),
        ('Clay quay works','Tavren',4,-8,13,7,12,'works'),
        ('Seldra market steps','Seldra Steps',1,0,12,8,38,'housing'),
        ('Avedh spring court','Avedh Ford',0,0,12,8,-12,'civic'),
     ]),
    ('nereth', 'Nereth and the cold-shore towns', ('Nereth','Nereth Heat Steps','Salen Reach','Ithren Head'),
     'Separate harbor towns share cold-shore freight. Nereth’s heating mains and workshops support the central settlements. Ithren Head and Salen Reach retain their own dock labor and feeder markets.', [
        ('Nereth lower wards','Nereth',0,0,14,11,20,'housing'),
        ('Heat exchange yards','Nereth',0,-10,14,8,-40,'works'),
        ('Heat Steps terraces','Nereth Heat Steps',-3,3,11,7,10,'housing'),
        ('Salen landing wards','Salen Reach',-5,-4,13,9,-18,'civic'),
        ('Salen haulout yards','Salen Reach',-8,5,11,8,10,'works'),
        ('Ithren covered docks','Ithren Head',2,-5,10,8,-12,'works'),
     ]),
    ('nareth', 'Nareth upland terraces', ('Nareth','Karreth Steps'),
     'Nareth’s compact ridge city and its outlying terraces supply the old crossing. The nearby steps have their own stores and steward council. The two centers are separated by high ground.', [
        ('Nareth terrace core','Nareth',1,0,13,9,28,'civic'),
        ('Lower trail wards','Nareth',6,-5,10,6,32,'housing'),
        ('Karreth service steps','Karreth Steps',0,0,8,5,12,'housing'),
    ]),
]

# Access and daily work are recorded per district so a reader can follow
# movement through a city at a scene scale.
DISTRICT_NOTES = {
    'Founding wards': 'The three old wards share the court and lower cisterns. Market alleys follow abandoned embankments, and residents cross between wards by ramps through the floodwalls.',
    'Upper reservoirs': 'Intake patrols use the upper tram. Water-board clerks and repair crews issue permits at the balancing pools before opening the lower gates.',
    'North works': 'Foundries and pump shops draw power from city utility loops. Heavy loads go around the museum quarter through a gated service yard.',
    'South lines': 'Freight sidings became a spine of apartment streets. Walkers can use narrow bridges under the passenger rail and descend toward the older terraces.',
    'East banks': 'Schools and tightly packed housing occupy former river lots. The public bridges close in sequence when the lower quays raise their flood gates.',
    'Western approaches': 'Travelers arriving from the feeder valleys pass inspection yards before the lower city. Sleep-watch lodging grew beside the inexpensive feeder tram.',
    'Outer Quays yards': 'Bonded warehouses, ferry ramps and marshalling sidings occupy the shoreline. The terminal has its own register and service crew housing outside the core wards.',
    'Esth Bank terraces': 'Maintenance households cluster near the inland approach and water accounts office. Travelling merchants use the freight court without entering the main city.',
    'Sheltered Cove wards': 'The old harbor stairs reach customs sheds in the protected cove. Workshops and covered housing climb inland to the well courts.',
    'Covered market': 'Stalls operate under connected roofs to reduce heat loss. Ferry arrivals and rail crews buy supplies from opposite ends of the same hall.',
    'First Stores': 'The earliest store courts remain above the shoreline. Pilgrims queue with food and service accounts beside the modern bonded warehouses.',
    'Upper heat halls': 'Heat loops run beneath the platform yards. Shift workers descend by covered inclines to the market, and freight bypasses the old steps.',
    'West berth district': 'Sheltered waiting rooms open onto the quay and the regional railway. Most travelers wait in the cool concourse. A smaller warmed room serves anyone who needs it, and its benches fill first. When wind closes the harbor, municipal staff open the reserve waiting rooms.',
    'Quays housing spine': 'Rail workers and ferry families live on terraces along the enclosed service streets. Farther uphill from the berth, room rents fall. Shared maintenance agreements govern the walks between roofs.',
    'New exchange yards': 'The open-sea roadstead handles cargo bound beyond the basin. Customs transfers passengers and time-sensitive freight onto the inland railway at the end of a protected gangway.',
    'North Basin cold stores': 'Insulated warehouses sit beside a cluster of independent workshops. Goods can be held here while either port waits for a safe loading window.',
    'Assembly terraces': 'Small accommodation courts surround the hearing grounds. Older pilgrim paths still determine who can cross the terraces during assemblies.',
    'East ferry wards': 'Packers and boat crews work below the orchard roads. The passenger landing serves Tavren year-round, while the upper streets go inland to Seldra.',
    'Clay quay works': 'Potteries and boat repair sheds consume freight from the uplands. The shore is laid out around workshops, shared ovens and a public haulout.',
    'Seldra market steps': 'Commuter housing and hearing rooms occupy the flat parts of the ascent. Steep steps connect bus stands, old hostels and the orchard carts.',
    'Avedh spring court': 'Water agreements are read aloud on a covered platform beside the crossing. A witnessed closure record can save a claimant’s place in the hearing queue. The clerk still needs the original deed to rule.',
    'Nereth lower wards': 'Homes on the colder shore sit close to shared heat loops and rail stops. The short trail to the quays runs through glazed passages.',
    'Heat exchange yards': 'District mains, pumps and the freight railway converge here. A heated concourse carries workers between repair depots and the lower wards.',
    'Heat Steps terraces': 'Residents repair and insulate shared service ducts in exchange for access to warm rooms. Steps and enclosed bridges link the rows of homes.',
    'Salen landing wards': 'The old toll room sends crews to the haulout yards. Harbor dues reserve beds in the landing hostels. A worker can ask for one before taking a contract.',
    'Salen haulout yards': 'Workshops and hoists stand above the hauling slopes along the rail spur. Inexpensive rooms behind the yards depend on shared heat loops. Tenants pay toward the cost of keeping them open.',
    'Ithren covered docks': 'Roofed bays let crews service boats and pump equipment on the cold shore. Warm supply corridors connect the berths to the slopes above.',
    'Nareth terrace core': 'The spring board sets hauling and tram hours along the ridge. Houses stand on terraces separated by headwalls and protected stair turns.',
    'Lower trail wards': 'Guides and packers maintain weather shelters facing the pass. Travelers can buy a relay to the basin without taking the merchant route through the high center.',
    'Karreth service steps': 'Store rooms and repair houses cluster around maintained trail steps. The steward council can close the ridge crossings until the structures are repaired.',
}


def _stellar(lon, lat):
    p,l = math.radians(lat),math.radians(lon + 70)
    return (math.degrees(math.atan2(math.sin(p),math.cos(p)*math.sin(l))) % 360,
            math.degrees(math.asin(math.cos(p)*math.cos(l))))


def _offset(point, east, north):
    x,y = point
    return [x + math.degrees(east / (6200*math.cos(math.radians(y)))), y + math.degrees(north/6200)]


def _district(shape, by_name, navigation):
    name,anchor,east,north,wide,tall,rotation,kind = shape
    s = by_name[anchor]
    center = _offset([s['lon'],s['lat']],east,north)
    if not navigation.land.ravel()[navigation.cell(*center)]:
        old = center
        center = [s['lon'],s['lat']]
        for factor in (.75,.5,.25,0):
            trial = [a+(b-a)*factor for a,b in zip(center,old)]
            if navigation.land.ravel()[navigation.cell(*trial)]:
                center=trial
                break
    angle=math.radians(rotation)
    border=[]
    for i in range(24):
        t=i*math.pi/12
        r=.88+.12*math.cos(3*t + len(name))
        a,b=wide*.5*math.cos(t)*r,tall*.5*math.sin(t)*r
        dx,dy=a*math.cos(angle)-b*math.sin(angle),a*math.sin(angle)+b*math.cos(angle)
        # Clip along each ray to the first dry part of the modeled shore.
        point=center
        for step in range(1,9):
            trial=_offset(center,dx*step/8,dy*step/8)
            if not navigation.land.ravel()[navigation.cell(*trial)]:
                break
            point=trial
        border.append([round(v,5) for v in point])
    return dict(name=name,anchor=anchor,kind=kind,center=[round(v,5) for v in center],shape=border,
                text=DISTRICT_NOTES[name])


def build_shore_survey(sites, navigation):
    """Map every registered settlement inside the survey extent."""
    left,right,bottom,top = REGION_BOUNDS
    by_name={s['name']:s for s in sites}
    names=[]
    for s in sites:
        bearing,altitude=_stellar(s['lon'],s['lat'])
        if left<=bearing<=right and bottom<=altitude<=top:
            names.append(s['name'])
    metros=[]
    for ident,name,anchors,description,shapes in METROS:
        districts=[_district(shape,by_name,navigation) for shape in shapes]
        bounds=[p for district in districts for p in district['shape']]
        xmin=min(p[0] for p in bounds)-.22
        xmax=max(p[0] for p in bounds)+.22
        ymin=min(p[1] for p in bounds)-.16
        ymax=max(p[1] for p in bounds)+.16
        metros.append(dict(id=ident,name=name,anchors=anchors,description=description,
                           residents=sum(by_name[n]['residents'] for n in anchors),built=districts,
                           extent=[[xmin,ymin],[xmin,ymax],[xmax,ymax],[xmax,ymin]]))
    return dict(bounds=REGION_BOUNDS,settlements=names,metros=metros,
                surveyResidents=sum(by_name[n]['residents'] for n in names))
