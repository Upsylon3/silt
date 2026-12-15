"""Silt's economy: food, catch, minerals, energy and industry, and the freight between them.

Silt.md is the master text; this module is the atlas's copy of its economy
chapter, and check_canon.py compares the two.

The food system follows the worldbuilding reference PDF (pages 12-14): 9 MJ of
food a day for each adult equivalent and 270 of them in 300 people; a dry
lightward seed staple at 14.5 MJ/kg with 22% kept back for seed and losses and
1.8 t/ha of gross yield; and darkward dark beds that turn organic substrate
into food at about 10% of its dry weight. Everything else is a design value
named below, with the Earth analogue it was set against.

The model runs in Earth years, on the census's 1° grid:
  1. Every person in the world model belongs to a market: the named
     settlement they reach most easily over the travel graph, larger towns
     first, the way cultures.py assigns the countryside.
  2. Each market's climate sets its diet and what its land and water can
     produce. Production is spread over the potential in proportion, so a
     market with more good land per person grows a surplus.
  3. Surpluses move to deficits by the cheapest route over the rail, shipping,
     ice and road network. Those flows are the atlas's freight.
"""

import math

import numpy as np
from scipy import ndimage as nd
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, csr_matrix, hstack, vstack
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

R_KM = 6200
KM_PER_DEG = math.pi*R_KM/180
YEAR_DAYS = 365.25            # production figures are per Earth year, as in the PDF

# ---------------------------------------------------------------------------
# Design values
# ---------------------------------------------------------------------------
DIET_MJ = 9.0                  # PDF p.14: per adult equivalent per day
ADULT_EQUIVALENT = .9          # PDF p.14: 270 adult-equivalent diets in 300 people
STAPLE_MJ_KG = 14.5            # PDF p.14: dry edible staple, seed and dark-bed food alike
SEED_AND_LOSSES = .22          # PDF p.14: share of gross harvest kept for seed or lost
SEED_YIELD = 1.8               # PDF p.14: t/ha gross dry staple
ARABLE = .30                   # most of a 1° cell is rough ground, water, towns or rest plots
IRRIGATED_BONUS = .5           # silt and controlled water: an irrigated hectare yields 1.5 times
DARK_CONVERSION = .10          # PDF p.14: dry food per dry substrate
FRESH_SHARE = .10              # oils and fresh growth, eaten where they grow; not traded here
CATCH_MJ_KG = 4.0              # edible energy per kg of landed catch, fish-like fauna whole
RESIDUE = .5                   # usable dry crop residue per tonne of gross grain
WASTE_T = .10                  # processed dry organic waste per resident per year
SALT_KG = 30                   # per resident per year: food, preserving and industry
ORE_KG = 250                   # per resident per year: metal ore and fluxes
MANUFACTURES_KG = 400          # per resident per year of finished and semi-finished goods
FUEL_MJ_KG = 42                # fuel oils and solid fuels from buried organic beds
# Mean primary power per resident: a base for work, transport and services,
# plus heating below 14 °C and cooling above 26 °C. The coldest towns use most.
POWER_BASE_W = 1200
POWER_HEAT_W = 60              # per °C below 14
POWER_COOL_W = 30              # per °C above 26
# The world's energy mix by source, the targets the regional potentials are
# scaled to. Starlight is steady on the lightward side because the star never sets.
ENERGY_MIX = dict(starlight=.18, wind=.16, hydro=.14, geothermal=.12)   # fuel supplies the rest
ENERGY_CAP = dict(starlight=.55, wind=.45, hydro=.6, geothermal=.35)  # most a market can take from one source
# Freight cost per tonne-km, relative to rail.
MODE_COST = dict(rail=1.0, shipping=.35, ice=2.2, road=3.0, local=3.5)

DIET = dict(dark=.20, dark_cold=.25, aquatic_coast=.14, aquatic_cold_coast=.20, aquatic_inland=.06)

# Engineered irrigation: canals and releases carry river water across a plain.
# (name, anchor settlements along the trunk, reach in degrees, text)
IRRIGATION = [
    ('Thesiri irrigation district', ['Thesir', 'Lower Thesiri Fan', 'Shelen Portage'], 3.2,
     'Releases from the upper river and the lower spoil banks water the fan. Silt laid between engineered releases keeps the yields high.'),
    ('Varesh lakeshore terraces', ['Varesh', 'Westwater', 'East Spill', 'Seln Terrace'], 1.3,
     'Irrigated terraces just beyond the deepest cliff shade. The lake and the escarpment streams water them.'),
]

# Freight links the mapped network lacks: the cold-side railway the Ruveth rail
# compact runs to Dareth's freight line at Kelvar.
FREIGHT_LINKS = [
    ('Velan Iceworks', 'Kelvar', 'ice', 'Dareth ice line',
     'The cold-side freight line from Velan Iceworks to Kelvar, with long empty sections between maintained shelters.'),
]

COMMODITIES = [
    dict(id='grain', name='Grain', color='#e8c27a', text='The dry lightward seed staple, graded and stored.'),
    dict(id='feedstock', name='Organic feedstock', color='#9fbf6f', text='Litter, crop residue and processed waste shipped to the dark beds.'),
    dict(id='catch', name='Catch', color='#8fd3e6', text='Fish-like fauna, landed weight, much of it salted, dried or chilled for shipping.'),
    dict(id='salt', name='Salt', color='#f2ede0', text='Rock and evaporated salt from the exposed basins and the arid shores.'),
    dict(id='ore', name='Ore', color='#d39a6a', text='Metal ore and fluxes from the uplifted belts.'),
    dict(id='fuel', name='Fuel', color='#c78bd8', text='Fuel oils and solid fuels from buried organic beds under the old seabeds.'),
    dict(id='goods', name='Manufactures', color='#d8d2c0', text='Machinery, fittings, cloth, glass and processed goods.'),
]
SOURCES = [
    dict(id='geothermal', name='Geothermal heat', color='#e98a5f'),
    dict(id='hydro', name='Water power', color='#6fb8d8'),
    dict(id='wind', name='Wind', color='#c9e3d8'),
    dict(id='starlight', name='Starlight', color='#ffd36e'),
    dict(id='fuel', name='Fuel', color='#b48ad0'),
]

# Industry: a town's manufacturing weight follows its trades as the atlas
# describes them. Keywords in a settlement's text and corridor roles raise it.
INDUSTRY_WORDS = {'works': 1.0, 'workshop': .8, 'foundr': 1.2, 'fabricat': 1.2, 'processing': 1.0, 'repair': .6,
                  'yards': .6, 'engineering': 1.0, 'machinery': 1.0, 'milling': .8, 'shipyard': .8, 'mill': .4,
                  'pumps': .8, 'refit': .5, 'cold-chain': .6, 'kiln': .6}

# Biotechnology: living stock the Fahri breed, keep and ship. Named centres.
BIOTECH = [
    ('Thesir', 'Seed grading and seed banks',
     'The grain market grades seed by viable sowing mass and keeps banked lines from every district of the fan.'),
    ('Keth Avar', 'Dark-bed starter cultures',
     'Living decomposer starters and host propagules for the darkward beds, kept and shipped in separate stocks.'),
    ('Veirnith', 'Membranes and water biology',
     'University laboratories breed biofilms for salinity sensing and water treatment, and work on condenser fauna.'),
    ('Sovar', 'Seep and brine cultures',
     'Chemosynthetic cultures from the mineral seeps of the shelf, used to leach ore and treat brine.'),
    ('Dareth', 'Cold storage biology',
     'Cold-adapted ferments and curing cultures for perishables held in the city’s cold chambers.'),
    ('Ildren', 'Shellfish and mat nurseries',
     'Nursery beds for shoreline mats and filter-feeding stock along the sheltered island channels.'),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def gc_km(a, b):
    (x1, y1), (x2, y2) = a, b
    p1, p2 = math.radians(y1), math.radians(y2)
    h = math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(x2-x1)/2)**2
    return 2*R_KM*math.asin(min(1, math.sqrt(h)))


def path_km(points):
    return sum(gc_km(a, b) for a, b in zip(points, points[1:]))


def stellar_alt(lon, lat):
    p, l = math.radians(lat), math.radians(lon+70)
    return math.degrees(math.asin(max(-1, min(1, math.cos(p)*math.cos(l)))))


def clip(a, lo=0., hi=1.):
    return np.clip(a, lo, hi)


class Coarse:
    """Maps the generator's 0.36° grid onto the census's 1° grid."""

    def __init__(self, H, W, GH, GW):
        self.fy = (np.arange(H)*GH//H)
        self.fx = (np.arange(W)*GW//W)
        self.shape = (GH, GW)
        self.index = (self.fy[:, None]*GW+self.fx[None, :]).ravel()

    def sum(self, fine):
        return np.bincount(self.index, weights=np.asarray(fine, float).ravel(), minlength=self.shape[0]*self.shape[1]).reshape(self.shape)

    def max(self, fine):
        out = np.zeros(self.shape[0]*self.shape[1])
        np.maximum.at(out, self.index, np.asarray(fine, float).ravel())
        return out.reshape(self.shape)

    def mean(self, fine):
        n = np.bincount(self.index, minlength=self.shape[0]*self.shape[1]).reshape(self.shape)
        return self.sum(fine)/np.maximum(n, 1)


def head_start(site):
    return 2.0*math.log10(4_600_000/max(site['residents'], 1000))


# ---------------------------------------------------------------------------
# 1. People and markets
# ---------------------------------------------------------------------------
def world_population(sites, people, species, glat, global_species, world):
    """The census's world model, cell by cell: register residents where they live,
    everyone else spread by the census's own weights."""
    GH, GW = people.shape
    mapped = np.zeros(3)
    for s in sites:
        mapped += s['residents']*np.asarray(s['species'])
    weighted = people*np.cos(np.radians(glat[:, None]))
    outside = world*np.asarray(global_species)-mapped
    pop = np.zeros((GH, GW))
    for k in range(3):
        w = weighted*species[k]
        pop += w/w.sum()*outside[k]
    for s in sites:
        y, x = site_cell(s, GH, GW)
        pop[y, x] += s['residents']
    return pop


def site_cell(s, GH, GW):
    return int(np.floor(90-s['lat'])) % GH, int(np.floor(s['lon']+180)) % GW


def market_areas(sites, graph, GH, GW):
    N = graph.shape[0]
    nodes = [site_cell(s, GH, GW) for s in sites]
    flat = [y*GW+x for y, x in nodes]
    starts = coo_matrix(([head_start(s) for s in sites], ([0]*len(sites), flat)), shape=(1, N))
    aug = vstack([hstack([graph, csr_matrix((N, 1))]), hstack([starts, csr_matrix((1, 1))])]).tocsr()
    dist, pred = dijkstra(aug, indices=N, return_predecessors=True)
    first = {}
    for i, n in enumerate(flat):
        if pred[n] == N and n not in first:
            first[n] = i
    label = np.full(N, -1)
    for n in np.argsort(dist[:N]):
        if not np.isfinite(dist[n]):
            break
        p = pred[n]
        label[n] = first.get(n, -1) if p == N else label[p]
    return label.reshape(GH, GW)


# ---------------------------------------------------------------------------
# 2. Potentials
# ---------------------------------------------------------------------------
def seed_suitability(ca, ct, cr, ch, cland, cflow, district):
    irr = clip(np.log10(np.maximum(cflow, 1)/3)/1.5)
    irr = np.where(district, 1., irr)
    s_alt = clip((ca+1.5)/3)*clip((14-ca)/6)
    # irrigated terraces in cliff shade can farm far lightward, as at Lake Varesh
    s_alt = np.maximum(s_alt, .5*irr*clip((ca-10)/4)*clip((36-ca)/6))
    s_t = clip((ct-4)/8)*clip((36-ct)/10)
    s_w = np.maximum(clip((cr-250)/500), irr)
    s_h = clip((2600-ch)/1800)
    return s_alt*s_t*s_w*s_h*cland, irr


def dark_suitability(ca, ct, cr, cland, cflow):
    water = np.maximum(clip((cr-200)/300), clip(np.log10(np.maximum(cflow, 1))/1.5))
    return clip((1.5-ca)/3)*clip((ca+12)/3)*clip((ct+8)/4)*clip((16-ct)/4)*water*cland


def litter_potential(ca, ct, cr, cland, cb):
    """Dry litter, flood debris and shore mats a cell can spare for the dark beds,
    in t/ha: productive, lit, watered ground gives most."""
    npp = clip(cr/900, 0, 1.3)*clip((ct+4)/18)*clip((ca+4)/6)*clip((14-ca)/8)
    return npp*.8*cland


def district_mask(sites, glon, glat, cland):
    by = {s['name']: s for s in sites}
    LON, LAT = np.meshgrid(glon, glat)
    masks = []
    for name, anchors, reach, _ in IRRIGATION:
        pts = [(by[a]['lon'], by[a]['lat']) for a in anchors]
        segs = list(zip(pts, pts[1:])) or [(pts[0], pts[0])]
        near = np.full(LON.shape, 1e9)
        for (x1, y1), (x2, y2) in segs:
            for t in np.linspace(0, 1, 40):
                x, y = x1+(x2-x1)*t, y1+(y2-y1)*t
                near = np.minimum(near, np.hypot(((LON-x+180) % 360-180)*math.cos(math.radians(y)), LAT-y))
        masks.append((near < reach) & cland)
    return masks


def fishery_potential(stellar, height, temp, liquid, ice, land):
    """Relative catch per sea cell: lit water grows its own food, the shelf holds
    it near the shore, and darkward water lives on what the currents carry."""
    lit = clip(np.sin(np.radians(stellar))/np.sin(np.radians(12)), 0, 1)
    # darkward of the terminator, water connected to the lit seas lives on what
    # the currents carry from them, thinning out toward the deep cold
    carried = clip((stellar+30)/14)*clip(1-stellar/2)*.6
    shelf = 1+1.8*clip((height+700)/600)
    cold = 1+.4*clip((8-temp)/16)
    coast = nd.maximum_filter(land, 9, mode=('nearest', 'wrap'))
    p = np.maximum(lit, carried)*shelf*cold*(liquid | ice)
    near_shore = nd.maximum_filter(land, 5, mode=('nearest', 'wrap'))
    p = np.where(ice, p*np.where(near_shore, .55, .15), p)          # worked through leads and shore lifts
    return p*np.where(coast, 1., .35)


# ---------------------------------------------------------------------------
# 3. Network and freight
# ---------------------------------------------------------------------------
def build_network(sites, rail, marine, dark_routes, corridors, navigation=None):
    names = [s['name'] for s in sites]
    index = {n: i for i, n in enumerate(names)}
    edges = []
    def add(a, b, mode, points, name=None, text=None):
        if a not in index or b not in index:
            return
        edges.append(dict(a=a, b=b, mode=mode, km=round(path_km(points)), points=points, name=name or f'{a} · {b}', **({'text': text} if text else {})))
    for mode, routes in (('rail', rail), ('shipping', marine), ('ice', dark_routes)):
        for r in routes:
            a, b = r['name'].split(' · ')
            add(a, b, mode, r['points'])
    seen = {(e['a'], e['b']) for e in edges} | {(e['b'], e['a']) for e in edges}
    for c in corridors:
        for leg in c['legs']:
            a, b = leg['name'].split(' · ')
            if (a, b) not in seen and leg['mode'] == 'road':
                add(a, b, 'road', leg['points'])
                seen |= {(a, b), (b, a)}
    by = {s['name']: s for s in sites}
    for a, b, mode, name, text in FREIGHT_LINKS:
        pts = None
        if navigation is not None:
            try:
                pts = navigation.trace('ice', navigation.nearest([by[a]['lon'], by[a]['lat']], navigation.land | navigation.shelf),
                                       navigation.nearest([by[b]['lon'], by[b]['lat']], navigation.land | navigation.shelf))
            except Exception:
                pts = None
        pts = [[by[a]['lon'], by[a]['lat']], *(pts or []), [by[b]['lon'], by[b]['lat']]]
        add(a, b, mode, pts, name, text)
    # Every other place reaches the network by a local road or boat to its nearest connected neighbour.
    def components():
        adj = {n: set() for n in names}
        for e in edges:
            adj[e['a']].add(e['b']); adj[e['b']].add(e['a'])
        comp, out = {}, []
        for n in names:
            if n in comp:
                continue
            stack, group = [n], set()
            while stack:
                x = stack.pop()
                if x in group:
                    continue
                group.add(x); stack.extend(adj[x]-group)
            for x in group:
                comp[x] = len(out)
            out.append(group)
        return comp, out
    comp, groups = components()
    while len(groups) > 1:
        main = max(range(len(groups)), key=lambda i: len(groups[i]))
        best = None
        for i, g in enumerate(groups):
            if i == main:
                continue
            for a in g:
                for b in groups[main]:
                    d = gc_km((by[a]['lon'], by[a]['lat']), (by[b]['lon'], by[b]['lat']))
                    if best is None or d < best[0]:
                        best = (d, a, b)
            break
        _, a, b = best
        add(a, b, 'local', [[by[a]['lon'], by[a]['lat']], [by[b]['lon'], by[b]['lat']]])
        comp, groups = components()
    n = len(names)
    best = {}
    for e in edges:
        key = tuple(sorted((index[e['a']], index[e['b']])))
        c = max(e['km'], 1)*MODE_COST[e['mode']]
        best[key] = min(best.get(key, c), c)          # parallel routes: the cheapest carries the freight
    rows = [i for i, j in best]+[j for i, j in best]
    cols = [j for i, j in best]+[i for i, j in best]
    cost = list(best.values())*2
    graph = coo_matrix((cost, (rows, cols)), shape=(n, n)).tocsr()
    return edges, graph, index


def route_flows(supply, demand, graph, edges, index, tol=1e-6):
    """Least-cost transport of one commodity from surplus to deficit markets,
    returning each edge's flow (t/yr) and the origin-destination pairs."""
    n = len(supply)
    net = np.asarray(supply)-np.asarray(demand)
    src = [i for i in range(n) if net[i] > tol]
    dst = [i for i in range(n) if net[i] < -tol]
    flows = np.zeros(len(edges))
    if not src or not dst:
        return flows, []
    dist, pred = dijkstra(graph, indices=src, return_predecessors=True)
    c = np.array([[dist[a][j] for j in dst] for a in range(len(src))])
    S, D = len(src), len(dst)
    rows, cols, vals = [], [], []
    for a in range(S):
        for j in range(D):
            rows.append(a); cols.append(a*D+j); vals.append(1)
    for j in range(D):
        for a in range(S):
            rows.append(S+j); cols.append(a*D+j); vals.append(1)
    A = coo_matrix((vals, (rows, cols)), shape=(S+D, S*D)).tocsr()
    sup = net[src]; dem = -net[dst]
    # ship everything the importers need from the cheapest exporters
    b_ub = np.concatenate([sup, -dem])
    A_ub = vstack([A[:S], -A[S:]]).tocsr()
    res = linprog(c.ravel(), A_ub=A_ub, b_ub=b_ub, bounds=(0, None), method='highs')
    if res.status != 0:
        raise ValueError(f'freight problem failed: {res.message}')
    x = res.x.reshape(S, D)
    edge_of = {}
    for k, e in enumerate(edges):
        key = tuple(sorted((index[e['a']], index[e['b']])))
        if key not in edge_of or e['km']*MODE_COST[e['mode']] < edges[edge_of[key]]['km']*MODE_COST[edges[edge_of[key]]['mode']]:
            edge_of[key] = k
    pairs = []
    for a in range(S):
        for j in range(D):
            q = x[a, j]
            if q <= tol*10:
                continue
            pairs.append((src[a], dst[j], q))
            node = dst[j]
            while node != src[a]:
                p = pred[a][node]
                k = edge_of[tuple(sorted((p, node)))]
                flows[k] += q if index[edges[k]['a']] == p else -q     # positive runs from a to b
                node = p
    return flows, pairs


# ---------------------------------------------------------------------------
# 4. Build
# ---------------------------------------------------------------------------
def build_economy(sites, realms, people, species, glat, glon, global_species, world, graph, GW, GH,
                  ca, ct, cr, ch, cland, cb, fine, rail, marine, dark_routes, corridors, navigation=None):
    """fine: dict of the 0.36° arrays (lon, lat, land, liquid, ice, height, temp, rain,
    stellar, flow, dry_basin, collision, arc, rift, windx, windy)."""
    n = len(sites)
    by = {s['name']: s for s in sites}
    H, W = fine['land'].shape
    co = Coarse(H, W, GH, GW)
    area_ha = (KM_PER_DEG**2*np.cos(np.radians(glat)))[:, None]*np.ones((1, GW))*100
    pop = world_population(sites, people, species, glat, global_species, world)
    market = market_areas(sites, graph, GH, GW)
    if pop[market < 0].sum() > 0:
        raise ValueError('Every resident needs a market')
    m_ok = market >= 0
    def by_market(values):
        return np.bincount(market[m_ok], weights=np.asarray(values)[m_ok], minlength=n)
    mpop = by_market(pop)
    wt = lambda field: by_market(field*pop)/np.maximum(mpop, 1)
    m_temp, m_alt = wt(ct), wt(ca)

    # --- land: seed staple and dark beds --------------------------------------
    cflow = co.max(fine['flow'])
    masks = district_mask(sites, glon, glat, cland)
    district = np.any(masks, axis=0)
    shaded = masks[1]                                               # the Varesh terraces, in the escarpment's shade
    seed_suit, irr = seed_suitability(ca, np.where(shaded, np.minimum(ct, 28), ct), cr, ch, cland, cflow, district)
    inhabited = pop > 0
    seed_pot = area_ha*ARABLE*seed_suit*SEED_YIELD*(1+IRRIGATED_BONUS*irr)*inhabited
    dark_suit = dark_suitability(ca, ct, cr, cland, cflow)*inhabited
    # Dark beds need no light. Darkward of the terminator a town can keep them in
    # heated halls on imported organic matter, as Dareth and the cold coasts do.
    dark_ok = ((by_market(dark_suit*pop)/np.maximum(mpop, 1) > .08) & (m_temp < 24)) | (m_alt < 1.5)

    # --- water: catch -----------------------------------------------------------
    fish = fishery_potential(fine['stellar'], fine['height'], fine['temp'], fine['liquid'], fine['ice'], fine['land'])
    coastal_sites = [i for i, s in enumerate(sites)
                     if s.get('dock') or s.get('portType') or _near_water(s, fine)]
    xyz = lambda lon, lat: np.stack([np.cos(np.radians(lat))*np.cos(np.radians(lon)),
                                     np.cos(np.radians(lat))*np.sin(np.radians(lon)), np.sin(np.radians(lat))], -1)
    tree = cKDTree(xyz(np.array([sites[i]['lon'] for i in coastal_sites]), np.array([sites[i]['lat'] for i in coastal_sites])))
    wy, wx = np.nonzero(fish > 0)
    d, k = tree.query(xyz(fine['lon'][wx], fine['lat'][wy]), k=min(8, len(coastal_sites)))
    size = np.array([sites[i]['residents'] for i in coastal_sites])
    pull = 1+.45*np.log10(np.maximum(size, 20_000)/20_000)          # a port of 600k draws catch from about 1.7 times as far
    effective = d/pull[k]
    pick = np.argmin(effective, axis=1)
    rows = np.arange(len(pick))
    reach = d[rows, pick] < math.radians(4.5)
    landing = np.array(coastal_sites)[k[rows, pick]]
    cell_area = (360/W*KM_PER_DEG)**2*np.cos(np.radians(fine['lat'][wy]))
    fish_pot = np.bincount(landing[reach], weights=(fish[wy, wx]*cell_area)[reach], minlength=n)
    # Lake Varesh: the lake's catch lands at Varesh and its shore towns (Silt.md, "Varesh and the Ashal Reach").
    lake_cells = float(fine['varesh_lake'].sum())
    lake_area = lake_cells*(360/W*KM_PER_DEG)**2*math.cos(math.radians(-12))
    for name, share in LAKE_LANDINGS.items():
        fish_pot[[s_['name'] for s_ in sites].index(name)] += LAKE_PRODUCTIVITY*share*lake_area
    coastal = fish_pot > 0

    # --- diets --------------------------------------------------------------------
    cold = m_temp < 2
    dark_share = np.where(dark_ok, np.where(cold, DIET['dark_cold'], DIET['dark']), 0.)
    aquatic_share = np.where(coastal, np.where(cold, DIET['aquatic_cold_coast'], DIET['aquatic_coast']), DIET['aquatic_inland'])
    seed_share = 1-dark_share-aquatic_share-FRESH_SHARE
    energy = mpop*ADULT_EQUIVALENT*DIET_MJ*YEAR_DAYS                     # MJ/yr
    grain_need = energy*seed_share/STAPLE_MJ_KG/1000/(1-SEED_AND_LOSSES)   # t gross
    dark_gross = energy*dark_share/STAPLE_MJ_KG/1000/(1-SEED_AND_LOSSES)
    substrate_need = dark_gross/DARK_CONVERSION
    catch_need = energy*aquatic_share/CATCH_MJ_KG/1000                     # t landed

    grain_use = grain_need.sum()/seed_pot.sum()
    grain_cells = seed_pot*grain_use
    grain = by_market(grain_cells)
    residue = RESIDUE*grain+WASTE_T*mpop
    litter_pot = litter_potential(ca, ct, cr, cland, cb)*area_ha*inhabited
    litter_need = max(0., substrate_need.sum()-residue.sum())
    litter_use = litter_need/litter_pot.sum()
    if litter_use > 1:
        raise ValueError('Not enough organic matter on Silt for its dark beds')
    # residue and waste are collected first; litter makes up any shortfall, and
    # where residue alone would do, only what the beds need is collected
    collect = min(1., substrate_need.sum()/residue.sum())
    feedstock = residue*collect+by_market(litter_pot*litter_use)
    catch = fish_pot*catch_need.sum()/fish_pot.sum()

    # --- minerals -------------------------------------------------------------------
    salt_fine = fine['dry_basin'] & (fine['stellar'] > 0)
    pans = fine['liquid'] & (fine['temp'] > 22) & (fine['rain'] < 450) & nd.maximum_filter(fine['land'], 3, mode=('nearest', 'wrap'))
    salt_c = co.sum(salt_fine*1.0+pans*.6)
    salt_pot = by_market(salt_c*_reach(market, sites, GH, GW, 6))
    for name, works in SALT_WORKS.items():
        salt_pot[[s_['name'] for s_ in sites].index(name)] += works*salt_pot.sum()/100
    salt_need = mpop*SALT_KG/1000
    salt = salt_pot*salt_need.sum()/salt_pot.sum()
    uplift = (fine['collision']+fine['arc'])*fine['land']*clip(fine['height']/1500, 0, 2)
    ore_cells = co.sum(uplift)
    ore_pot = by_market(ore_cells*_reach(market, sites, GH, GW, 5))**.6
    for name, works in ORE_WORKS.items():
        ore_pot[[s_['name'] for s_ in sites].index(name)] += works*ore_pot.sum()/100
    weight = np.array([_industry_weight(s, corridors) for s in sites])
    goods_supply_w = np.array([s['residents'] for s in sites])*weight
    goods_need = mpop*MANUFACTURES_KG/1000
    goods = (TOWN_INDUSTRY*goods_supply_w/goods_supply_w.sum()+(1-TOWN_INDUSTRY)*mpop/mpop.sum())*goods_need.sum()
    ore_need_total = world*ORE_KG/1000
    ore_need = .4*ore_need_total*mpop/mpop.sum()+.6*ore_need_total*goods/goods.sum()
    ore = ore_pot*ore_need.sum()/ore_pot.sum()

    # --- energy -----------------------------------------------------------------------
    watts = POWER_BASE_W+POWER_HEAT_W*np.maximum(0, 14-m_temp)+POWER_COOL_W*np.maximum(0, m_temp-26)
    demand_gw = mpop*watts/1e9
    cells = dict(
        geothermal=co.sum(clip(fine['rift']+fine['arc']+.5*fine['collision']-.15, 0, 2)*fine['land']),
        hydro=co.sum(fine['flow']*clip(fine['rain']/700, 0, 1.5)*clip(_relief(fine['height'])/400, 0, 3)*fine['land']),
        # cold air is dense, and the ice margins add the drainage off the ice to the lightward wind
        wind=co.sum((fine['windx']**2+fine['windy']**2)**1.5*(fine['land'] | fine['ice'])*(1+2*_ice_margin(fine['ice'], fine['land']))
                    # Silt.md: cold air drains down the slopes of the ice, a steady wind at its margins
                    +KATABATIC*_ice_margin(fine['ice'], fine['land'])*clip(_relief(fine['height'])/300, 0, 2)),
        starlight=co.sum(np.sin(np.radians(clip(fine['stellar'], 0, 60)))*(fine['stellar'] > 8)*fine['land']*clip((500-fine['rain'])/400)),
    )
    pots = {k: by_market(v) for k, v in cells.items()}
    realm_of = np.array([s['realm'] for s in sites])
    R = realm_of.max()+1
    to_state = lambda v: np.bincount(realm_of, weights=v, minlength=R)
    # Known heat fields deliver first; Dareth's 240 MW is canon (Silt.md, "Dareth and the heated benches").
    # Each state runs one grid: the mix is worked out for the state's markets together,
    # then shared out to each market by its demand.
    names = [s['name'] for s in sites]
    state_demand = to_state(demand_gw)
    state_pots = {k: to_state(v) for k, v in pots.items()}
    state_supply = {k: np.zeros(R) for k in MERIT}
    for (src, name), field_gw in KNOWN_FIELDS.items():
        i = names.index(name)
        state_supply[src][realm_of[i]] += min(field_gw, demand_gw[i])
    remaining = state_demand-sum(state_supply.values())
    for src in MERIT:
        fixed = state_supply[src].copy()
        target = ENERGY_MIX[src]*state_demand.sum()-fixed.sum()
        cap = np.maximum(ENERGY_CAP[src]*state_demand-fixed, 0)
        lo, hi = 0., 1e6
        for _ in range(100):
            mid = (lo+hi)/2
            got = np.minimum(np.minimum(state_pots[src]*mid, cap), remaining).sum()
            lo, hi = (mid, hi) if got < target else (lo, mid)
        extra = np.minimum(np.minimum(state_pots[src]*lo, cap), remaining)
        state_supply[src] = fixed+extra
        remaining = remaining-extra
    state_supply['fuel'] = remaining
    # Markets take their state's mix; where the power is made is the state's potential.
    share = demand_gw/np.maximum(state_demand[realm_of], 1e-9)
    supply = {k: v[realm_of]*share for k, v in state_supply.items()}
    made = {}
    for k in MERIT:
        w = pots[k]/np.maximum(state_pots[k][realm_of], 1e-12)
        made[k] = state_supply[k][realm_of]*w
    remaining = supply['fuel']
    fuel_need = supply['fuel']*1e9*YEAR_DAYS*86400/(FUEL_MJ_KG*1e9)                  # t/yr
    fuel_fine = fine['dry_basin'] & (fine['height'] > -3200) & (fine['height'] < -250)
    fuel_cells = co.sum(fuel_fine)
    fuel_pot = by_market(fuel_cells*_reach(market, sites, GH, GW, 5))**.7
    fuel = fuel_pot*fuel_need.sum()/fuel_pot.sum()
    # Canon: Dareth delivers 240 MW of heat from its own field.
    gw = {k: v for k, v in supply.items()}          # what each market uses
    gw_made = made                                   # where its state's power is made

    # --- freight ------------------------------------------------------------------------
    edges, ngraph, index = build_network(sites, rail, marine, dark_routes, corridors, navigation)
    produced = dict(grain=grain, feedstock=feedstock, catch=catch, salt=salt, ore=ore, fuel=fuel, goods=goods)
    needed = dict(grain=grain_need, feedstock=substrate_need, catch=catch_need, salt=salt_need, ore=ore_need, fuel=fuel_need, goods=goods_need)
    for c in produced:
        gap = produced[c].sum()-needed[c].sum()
        if abs(gap) > 1e-6*needed[c].sum():
            raise ValueError(f'{c} supply and demand do not balance: {gap}')
    edge_flows = {}
    pairs = {}
    for c in produced:
        edge_flows[c], pairs[c] = route_flows(produced[c], needed[c], ngraph, edges, index)

    return dict(fine_lon=fine['lon'], fine_lat=fine['lat'], ore_cells=ore_cells, fuel_cells=fuel_cells,
                star_cells=cells['starlight'], wind_cells=cells['wind'], hydro_cells=cells['hydro'], geo_cells=cells['geothermal'],
                pop=pop, market=market, mpop=mpop, temp=m_temp, alt=m_alt, masks=masks, district=district,
                seed_suit=seed_suit, dark_suit=dark_suit, irr=irr, grain_cells=grain_cells, fish=fish, landing=(wy, wx, landing, reach),
                shares=dict(seed=seed_share, dark=dark_share, aquatic=aquatic_share), energy_mj=energy,
                produced=produced, needed=needed, energy=gw, energy_made=gw_made, demand_gw=demand_gw, watts=watts, pots=pots,
                edges=edges, edge_flows=edge_flows, pairs=pairs, weight=weight, litter_use=litter_use, grain_use=grain_use,
                salt_cells=salt_c, fuel_fine=fuel_fine, uplift=uplift)


# Named works the atlas text gives, as a share of the world's natural potential
# added at the town (Silt.md: "Salt and ore support heavy trade" at Sovar and
# Erevan; Tirresh ships salt from the floor of the Varren Cut; Salt Gate; Eshvar Cut).
SALT_WORKS = {'Sovar Salt Road': 14, 'Tirresh': 10, 'Salt Gate': 6, 'Eshvar Cut': 5}
ORE_WORKS = {'Erevan Ore Spur': 10, 'Erevan': 6}
LAKE_LANDINGS = {'Varesh': .5, 'Westwater': .2, 'East Spill': .15, 'Seln Terrace': .15}
LAKE_PRODUCTIVITY = 2.2      # relative catch per km² of the shaded freshwater lake

MERIT = ('geothermal', 'starlight', 'hydro', 'wind')
KATABATIC = .35             # wind potential of the drainage off the ice, against the lightward wind's cube
TOWN_INDUSTRY = .6           # share of manufacturing in the named towns' trades; the rest is local crafts and small works

HEAT_FIELDS = {'Dareth': .24, 'Nereth Heat Steps': .15, 'Keth Avar': .2}   # GW of heat from known fields (Dareth: Silt.md)
# Fields the atlas text names deliver first: the heat fields, and the Icegate
# League's ice-margin turbines ("modern wind-powered services").
KNOWN_FIELDS = {**{('geothermal', k): v for k, v in HEAT_FIELDS.items()}, ('wind', 'Orresh Icegate'): 4.0}


def _ice_margin(ice, land):
    edge = nd.maximum_filter(ice, 7, mode=('nearest', 'wrap')) & nd.maximum_filter(land & ~ice, 7, mode=('nearest', 'wrap'))
    return edge.astype(float)


def _relief(height):
    local = nd.maximum_filter(height, 3, mode=('nearest', 'wrap'))-nd.minimum_filter(height, 3, mode=('nearest', 'wrap'))
    return np.maximum(local, 0)


def _near_water(s, fine):
    H, W = fine['land'].shape
    y = int((90-s['lat'])/180*H); x = int((s['lon']+180)/360*W) % W
    win = (fine['liquid'] | fine['ice'])[max(0, y-2):y+3, :][:, [(x+d) % W for d in range(-2, 3)]]
    return bool(win.any())


def _reach(market, sites, GH, GW, degrees):
    """Weight cells by closeness to their market town: works cluster near towns and lines."""
    LAT = (89.5-np.arange(GH))[:, None]*np.ones((1, GW))
    LON = (np.arange(GW)+.5-180)[None, :]*np.ones((GH, 1))
    w = np.zeros((GH, GW))
    ok = market >= 0
    lon_s = np.array([s['lon'] for s in sites])[market[ok]]
    lat_s = np.array([s['lat'] for s in sites])[market[ok]]
    d = np.hypot(((LON[ok]-lon_s+180) % 360-180)*np.cos(np.radians(lat_s)), LAT[ok]-lat_s)
    w[ok] = clip(1-d/degrees)
    return w


def _industry_weight(site, corridors):
    text = site['text'].lower()
    for c in corridors:
        role = c.get('roles', {}).get(site['name'])
        if role:
            text += ' '+role.lower()
    w = .25+sum(v for k, v in INDUSTRY_WORDS.items() if k in text)
    if site['residents'] >= 1_000_000:
        w += .5
    return w


# ---------------------------------------------------------------------------
# 5. Summary for the atlas and the canon checks
# ---------------------------------------------------------------------------
def _slim(points, step=3):
    if len(points) <= 6:
        return [[round(x, 3), round(y, 3)] for x, y in points]
    out = points[::step]
    if out[-1] != points[-1]:
        out = out+[points[-1]]
    return [[round(x, 3), round(y, 3)] for x, y in out]


def _centroid(mask_w, glon, glat, market, i, site=None, within=5):
    """Weighted centre of a market's cells on the 1° grid, within a few degrees of its town."""
    w = np.where(market == i, mask_w, 0.)
    if site is not None:
        LON, LAT = np.meshgrid(glon, glat)
        near = np.hypot(((LON-site['lon']+180) % 360-180)*math.cos(math.radians(site['lat'])), LAT-site['lat']) < within
        w = np.where(near, w, 0.)
    if w.sum() <= 0:
        return None
    ys, xs = np.nonzero(w)
    ww = w[ys, xs]
    lon0 = glon[xs[np.argmax(ww)]]
    dl = ((glon[xs]-lon0+180) % 360-180)
    return [round(float((lon0+np.average(dl, weights=ww)+180) % 360-180), 3), round(float(np.average(glat[ys], weights=ww)), 3)]


def summarize(E, sites, realms, corridors, glon, glat):
    from measure import contours
    n = len(sites)
    mt = lambda v: round(float(v)/1e6, 3)
    prod, need = E['produced'], E['needed']
    markets = []
    for i in range(n):
        markets.append(dict(
            pop=int(round(E['mpop'][i], -2)), temp=round(float(E['temp'][i]), 1), alt=round(float(E['alt'][i]), 1),
            diet={k: round(float(v[i]), 3) for k, v in E['shares'].items()},
            produced={c: mt(prod[c][i]) for c in prod}, needed={c: mt(need[c][i]) for c in need},
            energy={k: round(float(v[i]), 3) for k, v in E['energy'].items()},
            demandGW=round(float(E['demand_gw'][i]), 3), watts=int(round(E['watts'][i], -1))))
    states = []
    for r in range(len(realms)):
        idx = [i for i, s in enumerate(sites) if s['realm'] == r]
        pr = {c: mt(prod[c][idx].sum()) for c in prod}
        nd_ = {c: mt(need[c][idx].sum()) for c in need}
        en = {k: round(float(v[idx].sum()), 2) for k, v in E['energy'].items()}
        states.append(dict(realm=r, pop=int(round(E['mpop'][idx].sum(), -3)), produced=pr, needed=nd_, energy=en,
                           demandGW=round(float(E['demand_gw'][idx].sum()), 2)))
    edges = []
    for k, e in enumerate(E['edges']):
        flows = {c: round(float(E['edge_flows'][c][k])/1e6, 3) for c in prod}
        rec = dict(name=e['name'], a=e['a'], b=e['b'], mode=e['mode'], km=e['km'], points=_slim(e['points']),
                   flows=flows, total=round(sum(abs(v) for v in flows.values()), 3))
        if e.get('text'):
            rec['text'] = e['text']
        edges.append(rec)
    by_pair = {}
    for e in edges:
        by_pair.setdefault((frozenset((e['a'], e['b'])), e['mode']), e)
    corr = []
    for c in corridors:
        legs = []
        for leg in c['legs']:
            a, b = leg['name'].split(' · ')
            e = by_pair.get((frozenset((a, b)), leg['mode']))
            total = e['total'] if e else 0
            sign = 1 if (e and e['a'] == a) else -1
            legs.append(dict(name=leg['name'], mode=leg['mode'], km=leg['km'], total=total,
                             flows={k: round(v*sign, 3) for k, v in (e['flows'] if e else {}).items()},
                             branch=bool(leg.get('branch', False))))
        main = [l for l in legs if not l['branch']]
        busiest = max(main, key=lambda l: l['total'])
        tkm = sum(l['total']*l['km'] for l in legs)
        corr.append(dict(id=c['id'], name=c['name'], legs=legs, busiest=dict(name=busiest['name'], total=busiest['total']),
                         tkm=round(tkm/1e3, 1)))          # billion tonne-km
    # A port's throughput: what it loads, lands or tranships between sea routes, counted once.
    sea_in, sea_out = {}, {}
    for e in edges:
        if e['mode'] != 'shipping':
            continue
        for c, v in e['flows'].items():
            frm, to = (e['a'], e['b']) if v > 0 else (e['b'], e['a'])
            sea_out[(frm, c)] = sea_out.get((frm, c), 0)+abs(v)
            sea_in[(to, c)] = sea_in.get((to, c), 0)+abs(v)
    # Sum in a fixed order: set order follows string hashing, which changes with every Python run.
    ports = {}
    for (site, c) in sorted(set(sea_in) | set(sea_out)):
        ports[site] = ports.get(site, 0)+max(sea_in.get((site, c), 0), sea_out.get((site, c), 0))
    # Settle floating-point noise before ranking, so equal totals rank by name and a total on a
    # rounding edge rounds the same way on every machine.
    ports = {k: round(v, 9) for k, v in ports.items()}
    ports = [dict(site=k, total=round(v, 2)) for k, v in sorted(ports.items(), key=lambda kv: (-kv[1], kv[0]))]
    districts = []
    for (name, anchors, reach, text), mask in zip(IRRIGATION, E['masks']):
        field = nd.gaussian_filter(np.pad(mask.astype(float), 2), .6)
        xs = np.concatenate([[glon[0]-2, glon[0]-1], glon, [glon[-1]+1, glon[-1]+2]])
        ys = np.concatenate([[glat[0]+2, glat[0]+1], glat, [glat[-1]-1, glat[-1]-2]])
        outline = [l for l in contours(field, .5, xs, ys) if len(l) > 4]
        grain = float((E['grain_cells']*mask).sum())
        hectares = float((E['grain_cells']*mask/(SEED_YIELD*(1+IRRIGATED_BONUS))).sum())
        districts.append(dict(name=name, anchors=anchors, text=text, outline=outline, grain=round(grain/1e6, 2),
                              ha=int(round(hectares, -3))))
    return dict(
        parameters=dict(dietMJ=DIET_MJ, adultEquivalent=ADULT_EQUIVALENT, stapleMJkg=STAPLE_MJ_KG, seedAndLosses=SEED_AND_LOSSES,
                        seedYield=SEED_YIELD, arable=ARABLE, irrigatedBonus=IRRIGATED_BONUS, darkConversion=DARK_CONVERSION,
                        freshShare=FRESH_SHARE, catchMJkg=CATCH_MJ_KG, residue=RESIDUE, wasteT=WASTE_T, saltKg=SALT_KG, oreKg=ORE_KG,
                        goodsKg=MANUFACTURES_KG, fuelMJkg=FUEL_MJ_KG, powerBaseW=POWER_BASE_W, powerHeatW=POWER_HEAT_W,
                        powerCoolW=POWER_COOL_W, mix=ENERGY_MIX, cap=ENERGY_CAP, modeCost=MODE_COST, diet=DIET),
        world=_world(E, edges), commodities=COMMODITIES, sources=SOURCES, markets=markets, states=states, edges=edges,
        corridors=corr, ports=ports[:16], districts=districts, sites=_resource_sites(E, sites, glon, glat),
        biotech=[dict(site=s, name=nm, text=t) for s, nm, t in BIOTECH],
        heatFields=dict(HEAT_FIELDS), knownFields=[dict(source=k[0], site=k[1], gw=v) for k, v in KNOWN_FIELDS.items()])


def _world(E, edges):
    prod, need = E['produced'], E['needed']
    pop = float(E['mpop'].sum())
    energy = float(E['energy_mj'].sum())
    diet = {k: round(float((v*E['energy_mj']).sum()/energy), 3) for k, v in E['shares'].items()}
    diet['fresh'] = FRESH_SHARE
    irrigated = float((E['grain_cells']*E['irr']).sum())
    return dict(
        population=int(round(pop, -3)), foodPJ=round(energy/1e9, 1), diet=diet,
        grainMt=round(float(prod['grain'].sum())/1e6, 1),
        grainMha=round(float((E['grain_cells']/(SEED_YIELD*(1+IRRIGATED_BONUS*E['irr']))).sum())/1e6, 1),
        irrigatedShare=round(irrigated/float(prod['grain'].sum()), 3),
        darkFoodMt=round(float((need['feedstock']*DARK_CONVERSION).sum())/1e6, 1),
        feedstockMt=round(float(prod['feedstock'].sum())/1e6, 1),
        catchMt=round(float(prod['catch'].sum())/1e6, 1), saltMt=round(float(prod['salt'].sum())/1e6, 1),
        oreMt=round(float(prod['ore'].sum())/1e6, 1), fuelMt=round(float(prod['fuel'].sum())/1e6, 1),
        goodsMt=round(float(prod['goods'].sum())/1e6, 1),
        energyGW=round(float(E['demand_gw'].sum()), 1),
        mix={k: round(float(v.sum()), 1) for k, v in E['energy'].items()},
        tradedMt={c: round(float(np.maximum(prod[c]-need[c], 0).sum())/1e6, 1) for c in prod},
        freightGtkm=round(sum(e['total']*e['km'] for e in edges)/1e3, 1))


KIND_TEXT = {
    'fish': 'Lands about {v} Mt of catch a year.',
    'salt': 'Works about {v} Mt of salt a year.',
    'mineral': 'Raises about {v} Mt of ore a year.',
    'fuel': 'Draws about {v} Mt of fuel a year from organic beds under the old seabed.',
    'starlight': 'Collectors on the lightward benches give about {v} GW, steady because the star never sets.',
    'wind': 'Turbines give about {v} GW from the lightward wind.',
    'hydro': 'Dams and races give about {v} GW of water power.',
    'geothermal': 'Ground heat gives about {v} GW.',
    'industry': 'Makes about {v} Mt of manufactures a year.',
}
CANON_SITES = {
    ('fish', 'Ildren'): ('Ildren fisheries', 'An inshore fishery and pilotage zone around the sheltered routes.'),
    ('fish', 'Eshvar'): ('Eshvar fishing grounds', 'Cold current edges and sheltered docks support a maritime food economy.'),
    ('fish', 'Varan Iceharbor'): ('Varan shelf fisheries', 'Adjacent open water feeds the broader cold-side fishery. Other working grounds lie under shelf ice.'),
    ('fish', 'Varesh'): ('Lake Varesh fishery', 'The lake’s catch, shared under the lake charter with the shore towns.'),
    ('mineral', 'Nareth'): ('Nareth stone belt', 'Uplifted high ground supplies building stone and ore. Quarries cluster within rail reach of the passes.'),
    ('mineral', 'Erevan'): ('Erevan quarries', 'An older hard-rock district that supplies the coastal workshops of Sovar.'),
    ('mineral', 'Erevan Ore Spur'): ('Erevan ore spur', 'The ore branch of the Erevan district, at the end of its rail spur.'),
    ('salt', 'Sovar Salt Road'): ('Sovar salt works', 'Salt and ore support heavy trade on the shelf, in places with modest residential carrying capacity.'),
    ('salt', 'Tirresh'): ('Varren Cut salt floor', 'Ships carry salt from the floor of the Varren Cut, the bare salt trough below Tirresh.'),
    ('industry', 'Veirnith'): ('Veirnith utility works', 'Pumps, thermal controls and maintenance across a densely built floodplain.'),
    ('industry', 'Sovar'): ('Sovar freight works', 'Processing and fabrication for the nearby shore and the river routes into the shelf.'),
    ('geothermal', 'Dareth'): ('Dareth thermal works', 'Geothermal heat keeps a city deep on the darkward side: 240 MW of heat and 1.8 GWh of hot-water storage.'),
    ('geothermal', 'Keth Avar'): ('Keth heat exchange', 'Shared stores and heat rights underpin distant coldward settlements along the rail line.'),
    ('geothermal', 'Nereth Heat Steps'): ('Nereth heat field', 'Heat for the cold shore’s housing and the repair yards of the Inner Sound Line.'),
    ('wind', 'Orresh Icegate'): ('Orresh ice-margin turbines', 'The league uses exposed wind sites and stored energy to run the protected shore settlements.'),
}
SITE_NAMES = {'fish': '{} fishing grounds', 'salt': '{} salt works', 'mineral': '{} mines', 'fuel': '{} fuel field',
              'starlight': '{} starlight benches', 'wind': '{} wind field', 'hydro': '{} water power',
              'geothermal': '{} heat field', 'industry': '{} works'}


def _resource_sites(E, sites, glon, glat):
    market = E['market']
    names = [s['name'] for s in sites]
    by = {s['name']: s for s in sites}
    out = []

    def place(kind, i, value, unit, w=None):
        canon = CANON_SITES.get((kind, names[i]))
        name = canon[0] if canon else SITE_NAMES[kind].format(names[i])
        pos = _centroid(w, glon, glat, market, i, by[names[i]]) if w is not None else None
        if pos is None:
            pos = [by[names[i]]['lon'], by[names[i]]['lat']]
        v = round(value, 2) if value < 10 else round(value, 1)
        text = (canon[1]+' ' if canon else '')+KIND_TEXT[kind].format(v=v)
        out.append(dict(name=name, kind=kind, site=names[i], lon=pos[0], lat=pos[1], value=v, unit=unit, text=text))

    prod = E['produced']
    for kind, c, top, w in (('fish', 'catch', 9, None), ('salt', 'salt', 6, E['salt_cells']), ('mineral', 'ore', 6, E['ore_cells']),
                            ('fuel', 'fuel', 6, E['fuel_cells']), ('industry', 'goods', 8, None)):
        chosen = [int(i) for i in np.argsort(-prod[c])[:top]]
        for (kk, nm) in CANON_SITES:
            if kk == kind and names.index(nm) not in chosen and prod[c][names.index(nm)] > 0:
                chosen.append(names.index(nm))
        for i in chosen:
            if prod[c][i] > 0:
                place(kind, i, prod[c][i]/1e6, 'Mt/yr', w)
    for kind, top, w in (('starlight', 4, E['star_cells']), ('wind', 4, E['wind_cells']), ('hydro', 4, E['hydro_cells']),
                         ('geothermal', 3, E['geo_cells'])):
        made = E['energy_made'][kind]
        chosen = [int(i) for i in np.argsort(-made)[:top]]
        for (kk, nm) in CANON_SITES:
            if kk == kind and names.index(nm) not in chosen:
                chosen.append(names.index(nm))
        for i in chosen:
            value = float(KNOWN_FIELDS[(kind, names[i])]) if (kind, names[i]) in KNOWN_FIELDS else float(made[i])
            if value > 0:
                place(kind, i, value, 'GW', None if (kind, names[i]) in KNOWN_FIELDS else w)
    # fishing grounds sit at sea: the catch-weighted centre of each port's best waters
    wy, wx, landing, reach = E['landing']
    for rec in out:
        if rec['kind'] != 'fish' or rec['site'] in LAKE_LANDINGS:
            continue
        i = names.index(rec['site'])
        sel = reach & (landing == i)
        if sel.any():
            w = E['fish'][wy[sel], wx[sel]]
            lons = np.asarray(E['fine_lon'])[wx[sel]]
            lats = np.asarray(E['fine_lat'])[wy[sel]]
            top = np.argsort(-w)[:max(1, len(w)//8)]
            lon0 = float(lons[top[0]])
            rec['lon'] = round(float((lon0+np.average((lons[top]-lon0+180) % 360-180, weights=w[top])+180) % 360-180), 3)
            rec['lat'] = round(float(np.average(lats[top], weights=w[top])), 3)
    return out


def report(econ, realms):
    w = econ['world']
    print(f"Economy: {w['population']/1e6:.0f}M people, {w['foodPJ']:.0f} PJ of food; grain {w['grainMt']} Mt on {w['grainMha']} Mha "
          f"({w['irrigatedShare']*100:.0f}% irrigated); dark food {w['darkFoodMt']} Mt from {w['feedstockMt']} Mt feedstock; "
          f"catch {w['catchMt']}; salt {w['saltMt']}; ore {w['oreMt']}; fuel {w['fuelMt']}; goods {w['goodsMt']} Mt")
    print(f"  energy {w['energyGW']} GW: {w['mix']}; traded {w['tradedMt']}; freight {w['freightGtkm']} Gtkm")
    for c in econ['corridors']:
        print(f"  {c['name']:24s} busiest {c['busiest']['name']} {c['busiest']['total']} Mt; {c['tkm']} Gtkm")
    print('  ports', [(p['site'], p['total']) for p in econ['ports'][:8]])


# ---------------------------------------------------------------------------
# 6. Rasters for the belt chart
# ---------------------------------------------------------------------------
def economy_rasters(E, econ, paint, pj_y, pj_x, land_px):
    """Two thematic images on the belt chart: where grain is grown beyond local
    needs or short of them, and which source leads each market's energy."""
    market, pop = E['market'], E['pop']
    n = len(econ['markets'])
    need_per_person = np.array([m['needed']['grain']*1e6/max(m['pop'], 1) for m in econ['markets']])
    cons = np.where(market >= 0, pop*need_per_person[np.maximum(market, 0)], 0)
    prod = E['grain_cells']
    area = np.cos(np.radians(89.5-np.arange(pop.shape[0])))[:, None]*KM_PER_DEG**2
    balance = (prod-cons)/area                                   # t per km² a year
    b = balance[pj_y, pj_x]
    lived = ((pop > 0) | (prod > 0))[pj_y, pj_x] & land_px
    t = np.clip(np.abs(b)/60, 0, 1)**.6
    surplus = np.array([120, 196, 112]); deficit = np.array([214, 110, 82]); even = np.array([222, 214, 172])
    tint = np.where((b >= 0)[..., None], even*(1-t[..., None])+surplus*t[..., None], even*(1-t[..., None])+deficit*t[..., None])
    base = paint*.52+np.array([14, 20, 22])
    food = np.where(lived[..., None], base*(1-.72)+tint*.72, base)
    colors = {x['id']: np.array(tuple(bytes.fromhex(x['color'][1:]))) for x in SOURCES}
    order = ['geothermal', 'hydro', 'wind', 'starlight', 'fuel']
    lead = np.array([max(order, key=lambda k: m['energy'][k]) for m in econ['markets']])
    lead_rgb = np.array([colors[k] for k in lead])
    per_cap = np.array([m['watts'] for m in econ['markets']])
    strength = np.clip((per_cap-1100)/2600, .25, 1)
    mk = market[pj_y, pj_x]
    inhabited = (pop > 0)[pj_y, pj_x] & land_px & (mk >= 0)
    rgb = lead_rgb[np.maximum(mk, 0)]
    st = (.35+.4*strength[np.maximum(mk, 0)])[..., None]
    energy = np.where(inhabited[..., None], base*(1-st)+rgb*st, base)
    return {'economy-food': food, 'economy-energy': energy}
