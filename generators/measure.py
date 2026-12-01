"""The Measure: the stations, lines and periods of Silt's environmental network.

After Silt.md, "The Measure and the Keepers", the working plot sequence,
"Resolved continuity" and its author-only resolution. Silt.md is the master
text; this module is the atlas's copy of the station inventory, and
check_canon.py compares the two.

The manuscript fixes the frame: the planetary projection in the Buried Gardens
shows 38 stations, Cahleth and Sera knew of 12 (the modern municipal register),
and all of them are linked to a control junction under the Inner Sea shelf. One
branch of that junction serves Veirnith; another once kept pressure and
freshwater seepage along the cold coast used by darkward shore communities.
Everything below that frame (which stations, where, who recorded them, and how
each stood in each period) is the atlas's proposal, written as canon in Silt.md.

Each station has one source, the best record of it before the projection:
  register    the municipal register, surveyed and public
  keeper      Keeper maintenance logs
  oren        Oren's forty years of following outlying records and markers
  projection  the Gardens projection only
A source sets how far a reader can trust the mapped position. The atlas draws
each uncertain station where its source puts it, inside a ring of that radius,
and the author's key shows where it really is.
"""

import math

import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

RADIUS_KM = 6200
KM_PER_DEGREE = math.pi*RADIUS_KM/180
CITY_UNIT_KM = .06           # the Veirnith city survey: 1600 x 1000 units, 96 x 60 km
CITY_CENTRE = (800, 500)     # the Veirnith site sits at the middle of the survey
JUNCTION_BELOW_FLOOR = 420   # design value: metres of rock between the sea floor and the junction galleries
RESERVE_SHELF_DEPTH = 750    # the confined aquifer underlies sea floor shallower than this, and the coast
STAR_LON = -70

# ---------------------------------------------------------------------------
# Vocabulary
# ---------------------------------------------------------------------------
CLASSES = [
    dict(id='water', name='Water and rain', color='#8fd3e6',
         text='Intakes, releases, rain and the flow that crosses the divide.'),
    dict(id='ground', name='Groundwater and pressure', color='#7fb0e8',
         text='Head and flow in the confined reserve and the lines that carry it.'),
    dict(id='sea', name='Sea level and salinity', color='#6fd1c0',
         text='Salinity, level and exchange where fresh and salt water meet.'),
    dict(id='air', name='Air and fog', color='#d9d3b4',
         text='The lightward wind, fog and the air the city draws.'),
    dict(id='soil', name='Soil and crops', color='#c3d290',
         text='Soil moisture and salt under fields and gardens.'),
    dict(id='life', name='Living indicators', color='#b7e39a',
         text='Membrane beds whose mineral bands record wetting and salt.'),
    dict(id='account', name='Settlement accounts', color='#f0c789',
         text='What a settlement draws and how many it can receive.'),
    dict(id='reference', name='Survey references', color='#e4a8d8',
         text='Baselines and marks that record where the belt stands, so the Measure can tell the swing from the deep change.'),
    dict(id='relay', name='Relays and control', color='#c5b8f0',
         text='Controllers and relays that pass signals and orders on.'),
]

SOURCES = [
    dict(id='register', name='Municipal register', short='Register', radius=0,
         text='Surveyed and public. These are the twelve stations Cahleth and Sera knew.'),
    dict(id='keeper', name='Keeper logs', short='Keeper logs', radius=5,
         text='Located from maintenance logs. The Keepers kept their own numbers and do not publish them.'),
    dict(id='oren', name='Oren’s survey', short='Oren', radius=35,
         text='Traced from outlying records and migration markers. Oren spent forty years on it after a southern pressure failure left him an obsolete reference station.'),
    dict(id='projection', name='The Gardens projection', short='Projection', radius=95,
         text='Seen only on the planetary projection in the Buried Gardens. A wall-sized projection of a whole planet cannot place a point much better than a degree.'),
]

# Readings are cumulative: each adds a source to the one before it. The last
# shows the author's key (true positions, the lines and the reserve).
READINGS = [
    dict(id='register', name='Municipal register', sources=['register'],
         text='What any citizen can look up: twelve numbered stations in Veirnith and its catchment.'),
    dict(id='keeper', name='With Keeper logs', sources=['register', 'keeper'],
         text='The stations the Keepers maintain or have lost, from their own logs. Their positions are good to a few kilometres.'),
    dict(id='oren', name='With Oren’s survey', sources=['register', 'keeper', 'oren'],
         text='Stations Oren traced from outlying records and migration markers. He could name a town, rarely a building.'),
    dict(id='projection', name='The Gardens projection', sources=['register', 'keeper', 'oren', 'projection'],
         text='All 38 stations and the point deep under the sea floor, as the projection draws them (plot step 5).'),
    dict(id='key', name='Author’s key', sources=['register', 'keeper', 'oren', 'projection'],
         text='Where each station really is, the lines that join them, the shelf reserve and the coast it once fed.'),
]

PERIODS = [
    dict(id='charter', name='The charter network', date='About 2,100 years ago',
         text='The charter joins the three settlements and sets up the Office of Measure. The shelf junction keeps pressure along the cold coast, where seeps hold water for travelers who return. Survey crews carry records around the circuit between the belt references.'),
    dict(id='override', name='After the override', date='About 650 years ago',
         text='The shelf reserve crosses the charter’s withdrawal limit and the Measure judges that a phased departure must begin. Coastal hosts cannot take the first wave. The continuation order suppresses the exit trigger and holds the coast branch shut, and a flood repair isolates the lower survey station.'),
    dict(id='opening', name='The story opening', date='Present',
         text='Twelve stations are on the municipal register and the Keepers log eight more. The coast branch is still held, Esren stands empty, and the belt references record unvisited. An older pressure channel is waking the lower survey station.'),
    dict(id='front', name='The front moves', date='Plot step 6',
         text='The recovery sequence hands control from station to station, away from Veirnith and toward the cold coast. Almost every station stays where it is: the projection follows the active control front, and buoy crews move two sea relays.'),
]

STATUSES = {
    'none': ('Not yet built', '#6c7775'),
    'active': ('In service', '#a6e3c4'),
    'held': ('Held by the continuation order', '#f0a86b'),
    'isolated': ('Isolated', '#d38f8f'),
    'waking': ('Waking', '#ffd36e'),
    'retired': ('Struck from the register', '#a99d8b'),
    'unvisited': ('Unvisited, recording on its own', '#8fb7cc'),
    'sealed': ('Sealed', '#bba0dc'),
    'abandoned': ('Host settlement abandoned', '#d58c6c'),
    'city': ('City sequence', '#e8c27a'),
    'recovery': ('Recovery sequence', '#76dbd2'),
}

FOUNDED = {
    'route': 'Route surveys, about 9,000–7,000 years ago',
    'terrace': 'The three settlements, before the charter',
    'charter': 'The charter, about 2,100 years ago',
    'program': 'The adaptation program, after the charter',
}

# Physical lines. `shown` is the first reading that draws a line: the public
# sees none, the Keepers know the city and catchment lines, Oren followed the
# survey circuit, and only the author's key draws the shelf, coast and sea.
LINES = [
    dict(id='city', name='City lines', kind='pressure', shown='keeper', route='straight',
         text='Pressure channels and later wire under Veirnith, all reporting to the House of Measures.'),
    dict(id='catchment', name='Catchment lines', kind='wire', shown='keeper', route='land',
         text='Old pressure channels up the feeder valleys, later wire along the rail approaches.'),
    dict(id='circuit', name='Survey circuit', kind='survey', shown='oren', route='circuit',
         text='Records carried around the migration road by survey crews, copied station to station by an old convention. Later, wire along rail and shipping lines.'),
    dict(id='shelf', name='Shelf branch', kind='pressure', shown='key', route='shelf',
         text='The pressure main from the junction to Veirnith. The adaptation program enlarged it to draw on the reserve.'),
    dict(id='gallery', name='Service gallery', kind='gallery', shown='key', route='shelf',
         text='A walkable gallery from the junction to the shore under the old Pilgrims’ Landing.'),
    dict(id='coast', name='Coast branch', kind='pressure', shown='key', route='coast',
         text='The branch that kept pressure and freshwater seepage along the cold coast. Held shut since the continuation order.'),
    dict(id='sea', name='Sea relays', kind='acoustic', shown='key', route='sea',
         text='Moored acoustic relays across the Inner Sea, keyed in a hull-knock code.'),
]

# ---------------------------------------------------------------------------
# The junction and the 38 stations
# ---------------------------------------------------------------------------
JUNCTION = dict(
    name='The shelf junction', lon=24.30, lat=27.20,
    text='The point deep under the sea floor to which the projection links every station: the shelf intake and control junction of the Inner Sea.',
    key='It draws on a confined freshwater aquifer under the western shelf. One branch serves Veirnith; the other once kept pressure and seepage along the cold coast. Its old service gallery holds the Instrument of Continuous Measure, moved here for calibration shortly after the override and sealed behind a repair bulkhead.')

# where: ('city', x, y) in Veirnith survey units; ('site', name, km_east, km_north);
# ('between', a, b, fraction); ('coast', name, km_east, km_north); ('sea', lon, lat);
# ('land', lon, lat); ('sacred', name).
# status: the station in the charter, override and opening periods. In the last
# period every station turns from 'city' to 'recovery' when the front reaches it.
STATIONS = [
    # Veirnith: the city survey
    dict(name='House of Measures', cls='account', source='register', line='city', via='North works pressure station',
         founded='charter', where=('city', 530, 483), status=('active', 'held', 'active'),
         text='The Office of Measure’s historic building and records complex. Readings from the register are posted and audited here, and older installations open off its lower floors. The Instrument of Continuous Measure was expected beneath it.',
         key='The city controller below it carried the charter’s exit trigger, which the continuation order suppressed about 650 years ago.'),
    dict(name='Upper reservoir gauge', cls='water', source='register', line='city', via='House of Measures',
         founded='terrace', where=('city', 206, 189), status=('active', 'active', 'active'),
         text='Measures releases from the upper store toward the city. The uppermost of the three founding settlements kept a gauge on this intake before the charter.'),
    dict(name='Spring intake', cls='water', source='register', line='city', via='Upper reservoir gauge',
         founded='terrace', where=('city', 432, 116), status=('active', 'active', 'active'),
         text='The second intake inside the old watershed. Its feeder from the springs under the divide now runs low through most of the swing.'),
    dict(name='Divide recorder', cls='water', source='keeper', line='city', via='Spring intake',
         founded='charter', where=('city', 318, 40), status=('active', 'active', 'active'),
         text='A recorder on the ridge at the head of the old catchment. Keeper logs follow the meltwater that once reached either intake and now crosses here into another basin.',
         key='Its record is the plainest evidence of the deep change: neither half of the swing brings the water back.'),
    dict(name='Southern flood gates', cls='water', source='register', line='city', via='House of Measures',
         founded='charter', where=('city', 850, 600), status=('active', 'active', 'active'),
         text='One of the southern gate complexes. Its gauges report flood levels in the southern quarter, and earlier directives warn against closing both gates together.'),
    dict(name='Southern gate chamber', cls='relay', source='keeper', line='city', via='Southern flood gates',
         founded='terrace', where=('city', 780, 612), status=('active', 'active', 'active'),
         text='An older controller chamber behind the southern gates, on the boundary of an earlier settlement. Keepers service its pressure channels to the lower terraces.'),
    dict(name='Lower survey station', cls='reference', source='keeper', line='city', via='Southern gate chamber',
         founded='terrace', where=('city', 901, 749), status=('active', 'isolated', 'waking'),
         text='The pressure-sealed building in the Buried Gardens. It holds preserved samples, the living membrane and the planetary projection, and it predates the charter’s citywide network.',
         key='A flood repair isolated it about 650 years ago, and its unpowered local controller kept the old thresholds. An older pressure channel wakes it in the story.'),
    dict(name='South lines reference station', cls='reference', source='oren', line='city', via='House of Measures',
         founded='charter', where=('city', 553, 846), status=('active', 'active', 'retired'),
         text='Oren’s obsolete reference station in the rail suburbs south of the historic city. After a southern pressure failure it was struck from the register, and Oren spent forty years following the outlying records and migration markers it named.'),
    dict(name='Harbor regulator', cls='sea', source='register', line='city', via='North works pressure station',
         founded='charter', where=('city', 1230, 645), status=('active', 'active', 'active'),
         text='Separates the sea’s high-water season from much of the city’s drainage and records the salinity of water backing into the harbor.'),
    dict(name='North air tower', cls='air', source='register', line='city', via='House of Measures',
         founded='program', where=('city', 982, 300), status=('none', 'active', 'active'),
         text='One of the tall ventilation and atmospheric monitoring structures. It records the lightward wind, fog and the air the city draws through its trunks.'),
    dict(name='North works pressure station', cls='ground', source='keeper', line='shelf', via='junction',
         founded='program', where=('city', 1130, 283), status=('none', 'active', 'active'),
         text='A trunk pressure station on the slope behind the north quay. To the public it is a utility pump house. Keeper logs record it as the landfall of a branch from the sea.',
         key='Water from the shelf reserve enters the city mains here.'),
    # Veirnith's catchment and state
    dict(name='Havreth rain recorder', cls='water', source='register', line='catchment', via='House of Measures',
         founded='terrace', where=('between', 'Veirnith', 'Havreth', .6), place='the release ridge above Veirnith', status=('active', 'active', 'active'),
         text='A surviving rain recorder on the release ridge above Veirnith’s supply corridor. Havreth’s court still reads it before ordering releases.'),
    dict(name='Esth Bank intake line', cls='water', source='register', line='catchment', via='House of Measures',
         founded='charter', where=('site', 'Esth Bank', -9, -6), status=('active', 'active', 'active'),
         text='Flow gauges where the intake line meets the inland rail approach. Water-board families live uphill of the works.'),
    dict(name='Poren Flats soil plots', cls='soil', source='register', line='catchment', via='Esth Bank intake line',
         founded='program', where=('site', 'Poren Flats', 8, 9), status=('none', 'active', 'active'),
         text='Soil-moisture and salt plots among the market gardens that supply the western shore.'),
    dict(name='Edrin Fields drain beds', cls='soil', source='register', line='catchment', via='Havreth rain recorder',
         founded='program', where=('site', 'Edrin Fields', -10, 7), status=('none', 'active', 'active'),
         text='Drain-fed beds on the inland shelf, gauged for flow and salt. The shared washhouse keeps the record book.'),
    dict(name='Outer Quays sea gauge', cls='sea', source='register', line='catchment', via='House of Measures',
         founded='charter', where=('dock', 'Veirnith Outer Quays'), status=('active', 'active', 'active'),
         text='Sea level and salinity at the cargo and ferry quays.'),
    dict(name='Rashe Underwall air station', cls='air', source='register', line='catchment', via='House of Measures',
         founded='terrace', where=('site', 'Rashe Underwall', 10, -8), status=('active', 'active', 'active'),
         text='An air and shade station under the starward wall, on the terminator itself. It records the lightward wind where it crosses the terminator and the shade the wall keeps on the town.'),
    dict(name='Senreth hinge stones', cls='reference', source='keeper', line='circuit', via='circuit',
         founded='route', where=('site', 'Senreth Crossing', -12, 8), status=('active', 'active', 'active'),
         text='Reference stones set by the route surveyors near the belt’s equatorial hinge, where the 590-year swing barely moves the belt. Keepers still copy its record.',
         key='With the arc references it lets the Measure tell the swing from the deep change.'),
    # The shelf, the gallery and the sea relays
    dict(name='Landing gallery head', cls='ground', source='projection', line='gallery', via='junction',
         founded='charter', where=('coast', 'Salen Reach', 0, 0), status=('active', 'active', 'sealed'),
         text='The shore end of the service gallery to the shelf junction, under the old Pilgrims’ Landing at Salen Reach.',
         key='The Instrument of Continuous Measure lies sealed in this gallery behind a repair bulkhead.'),
    dict(name='Sea-centre relay', cls='relay', source='keeper', line='sea', via='junction',
         founded='charter', where=('sea', 26.6, 30.6), place='mid Inner Sea', move=('sea', 27.6, 27.6), status=('active', 'active', 'active'),
         text='A moored acoustic relay in the middle of the Inner Sea. It passes signals between the junction and the far shores. Keeper buoy crews still tend it.'),
    dict(name='Sea-head relay', cls='relay', source='projection', line='sea', via='Sea-centre relay',
         founded='charter', where=('sea', 29.6, 28.4), place='off the head of the Inner Sea', move=('sea', 31.0, 27.0), status=('active', 'active', 'unvisited'),
         text='A moored relay off the head of the sea, linking the junction with the cold-coast stations.'),
    dict(name='Strait relay', cls='sea', source='projection', line='sea', via='Sea-centre relay',
         founded='charter', where=('sea', 22.0, 36.4), place='the Keth strait', status=('active', 'active', 'unvisited'),
         text='Records salinity and flow through the strait between the Inner Sea and the outer ocean.'),
    dict(name='Keth intake', cls='water', source='oren', line='sea', via='Strait relay',
         founded='charter', where=('coast', 'Keth Avar', 6, -10), status=('active', 'active', 'unvisited'),
         text='Keth Avar’s old water intake. A modern utility register there repeats an older Measure number, which is how Oren found it.'),
    # The coast branch, in the Keth Marches
    dict(name='Nereth heat-house gauge', cls='ground', source='keeper', line='coast', via='junction',
         founded='charter', where=('site', 'Nereth', -8, 9), status=('active', 'held', 'held'),
         text='Gauges at the old Nereth Heat Houses, where seeps a few degrees above the sea’s freezing point first made the cold shore a refuge. Keeper logs record no visit since crews were reassigned to supply the city.'),
    dict(name='Torven pressure station', cls='ground', source='keeper', line='coast', via='Nereth heat-house gauge',
         founded='charter', where=('site', 'Torven Pumphouses', 7, -7), status=('active', 'held', 'held'),
         text='The intermediate pump station that Torven Pumphouses grew around. The Keth Marches run its heat and water mains, and Keeper logs still list it as a Measure station.',
         key='Its valves have been held shut since the continuation order.'),
    dict(name='Ithren seep beds', cls='life', source='projection', line='coast', via='Torven pressure station',
         founded='charter', where=('coast', 'Ithren Head', 9, 4), status=('active', 'held', 'held'),
         text='Living membrane beds on the seeps at the head of the sea. Their mineral bands record each wetting and each rise in salt.'),
    dict(name='Esren host station', cls='account', source='projection', line='coast', via='Ithren seep beds',
         founded='route', where=('land', 32.55, 26.35), place='Esren, at the head of the Inner Sea', status=('active', 'held', 'abandoned'),
         text='The reception station of Esren, an abandoned host settlement on the cold coast. Its people moved in stages to a better route and left stocks and records for arrivals who never came.',
         key='Esren was to take the first wave of Veirnith’s departure. With its seeps failing it could not, and after the coast branch was held its households left.'),
    dict(name='Baren Bench membrane beds', cls='life', source='projection', line='coast', via='Esren host station',
         founded='charter', where=('site', 'Baren Bench', -6, -8), status=('active', 'held', 'held'),
         text='Membrane beds and seep gauges on the cold bench where the outer crossings meet a safer route. The beds have been dry since the seeps failed.'),
    dict(name='Lower Nereth reception stones', cls='account', source='projection', line='coast', via='Baren Bench membrane beds',
         founded='charter', where=('site', 'Lower Nereth', 6, 8), status=('active', 'held', 'held'),
         text='The far end of the coast branch, where the charter routed its warnings to settlements expected to move. Esren’s households followed them here.'),
    # Belt references around the circuit
    dict(name='Meresh gauge house', cls='reference', source='oren', line='circuit', via='circuit',
         founded='route', where=('sacred', 'Meresh gauge house'), status=('active', 'active', 'unvisited'),
         text='The gauge house that audits releases from the Meresh headwaters, and the Old Balance’s most visited record. Oren matched its oldest numbers to the Measure’s.'),
    dict(name='Eshvar reference stones', cls='reference', source='projection', line='circuit', via='circuit',
         founded='route', where=('site', 'Eshvar', -30, 12), status=('active', 'active', 'unvisited'),
         text='Reference stones at the circuit’s first long occupation, on the southern arc. They record where the planting margin stands.'),
    dict(name='Varethi frost reference', cls='reference', source='projection', line='circuit', via='circuit',
         founded='route', where=('site', 'Varethi', 8, 0), status=('active', 'active', 'unvisited'),
         text='Records the frost margin on the darkward side of the southern arc, opposite the Eshvar stones.'),
    dict(name='Darkward relay', cls='reference', source='projection', line='circuit', via='circuit',
         founded='charter', where=('land', 96.0, -49.0), place='the dark country west of Dareth', status=('active', 'active', 'unvisited'),
         text='A station deep in the dark country west of Dareth. It records the ice margin, which moves with the deep change. Reports disagree on whether it is still active.'),
    dict(name='Rim Steps reference', cls='reference', source='projection', line='circuit', via='circuit',
         founded='route', where=('site', 'Rim Steps', 12, 6), status=('active', 'active', 'unvisited'),
         text='Reference stones on the lightward land road near the northern arc, where the swing moves the belt furthest.'),
    dict(name='Inlet Watch frost reference', cls='reference', source='oren', line='circuit', via='circuit',
         founded='route', where=('site', 'Inlet Watch', -8, -6), status=('active', 'active', 'unvisited'),
         text='Records the frost margin on the darkward side of the northern arc, at the head of the portage inlet.'),
    dict(name='Ildren trench', cls='sea', source='oren', line='circuit', via='circuit',
         founded='charter', where=('sea', -161.6, 46.6), place='offshore of Ildren', status=('active', 'active', 'unvisited'),
         text='A marine station in the trench off Ildren, inferred from a mismatch between two sea-level series. It records the deep water that carries the ocean side of the deep change.'),
    dict(name='Orresh level vault', cls='reference', source='oren', line='circuit', via='circuit',
         founded='route', where=('coast', 'Orresh', 0, 0), status=('active', 'active', 'unvisited'),
         text='A coastal vault near the far equatorial hinge, the counterpart of the Senreth stones. Its function was inferred from paired water and pressure records.'),
    dict(name='Ruveth gauge line', cls='reference', source='oren', line='circuit', via='circuit',
         founded='route', where=('site', 'Ruveth', 30, -25), status=('active', 'active', 'unvisited'),
         text='Stone sockets in a line across the Ruveth gap. No recorder has been identified, but their spacing matches the route surveyors’ gauges.'),
]

# Sea relays that the recovery sequence turns toward the cold coast.
TOWARD_COAST = ('Sea-centre relay', 'Sea-head relay')

# Abandoned settlements the network explains, drawn with the History layer's archaeology.
RUINS = [
    dict(name='Esren stores', station='Esren host station',
         text='The host settlement Esren, on the cold coast at the head of the Inner Sea. Its people moved in stages to Lower Nereth and left sealed stocks and records for arrivals who never came.'),
]


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def stellar(lon, lat):
    """Belt bearing and stellar altitude of a point, as the atlas draws them."""
    p, l = math.radians(lat), math.radians(lon-STAR_LON)
    cp = math.cos(p)
    return (math.degrees(math.atan2(math.sin(p), cp*math.sin(l))) % 360,
            math.degrees(math.asin(max(-1, min(1, cp*math.cos(l))))))


def gc_km(a, b):
    (x1, y1), (x2, y2) = a, b
    p1, p2 = math.radians(y1), math.radians(y2)
    h = math.sin((p2-p1)/2)**2+math.cos(p1)*math.cos(p2)*math.sin(math.radians(x2-x1)/2)**2
    return 2*RADIUS_KM*math.asin(min(1, math.sqrt(h)))


def offset(lon, lat, east_km, north_km):
    return ((lon+east_km/(KM_PER_DEGREE*math.cos(math.radians(lat)))+180) % 360-180,
            lat+north_km/KM_PER_DEGREE)


def path_km(points):
    return sum(gc_km(a, b) for a, b in zip(points, points[1:]))


class Grid:
    """The generator's 0.36° grid, with the lookups the Measure needs."""

    def __init__(self, lon, lat, land, liquid, height):
        self.lon, self.lat, self.land, self.liquid, self.height = lon, lat, land, liquid, height
        self.h, self.w = land.shape
        self.coastal_land = land & nd.maximum_filter(liquid, 3, mode=('nearest', 'wrap'))

    def cell(self, lon, lat):
        x = int((lon+180)/360*self.w) % self.w
        y = max(0, min(self.h-1, int((90-lat)/180*self.h)))
        return y, x

    def point(self, y, x):
        return [round(float(self.lon[x]), 3), round(float(self.lat[y]), 3)]

    def nearest(self, lon, lat, mask):
        y, x = self.cell(lon, lat)
        if mask[y, x]:
            return y, x
        j, i = np.where(mask)
        d = np.hypot(((self.lon[i]-lon+180) % 360-180)*math.cos(math.radians(lat)), self.lat[j]-lat)
        k = int(np.argmin(d))
        return int(j[k]), int(i[k])


def place(spec, sites, grid, veirnith, sacred):
    kind = spec[0]
    if kind == 'city':
        _, x, y = spec
        return offset(veirnith['lon'], veirnith['lat'], (x-CITY_CENTRE[0])*CITY_UNIT_KM, (CITY_CENTRE[1]-y)*CITY_UNIT_KM)
    if kind == 'site':
        _, name, east, north = spec
        lon, lat = offset(sites[name]['lon'], sites[name]['lat'], east, north)
        y, x = grid.nearest(lon, lat, grid.land)
        return grid.point(y, x) if (y, x) != grid.cell(lon, lat) else (round(lon, 3), round(lat, 3))
    if kind == 'between':
        _, a, b, t = spec
        A, B = sites[a], sites[b]
        return (round(A['lon']+t*(B['lon']-A['lon']), 3), round(A['lat']+t*(B['lat']-A['lat']), 3))
    if kind == 'dock':
        lon, lat = sites[spec[1]].get('dock') or (sites[spec[1]]['lon'], sites[spec[1]]['lat'])
        return round(lon, 3), round(lat, 3)
    if kind == 'coast':
        _, name, east, north = spec
        s = sites[name]
        lon, lat = offset(s['lon'], s['lat'], east, north)
        # the coastal cell nearest the offset point, then halfway to its water
        y, x = grid.nearest(lon, lat, grid.coastal_land)
        wy, wx = grid.nearest(*grid.point(y, x), grid.liquid)
        a, b = grid.point(y, x), grid.point(wy, wx)
        return round(a[0]+.35*((b[0]-a[0]+180) % 360-180), 3), round(a[1]+.35*(b[1]-a[1]), 3)
    if kind == 'sea':
        y, x = grid.nearest(spec[1], spec[2], grid.liquid)
        return tuple(grid.point(y, x))
    if kind == 'land':
        y, x = grid.nearest(spec[1], spec[2], grid.land)
        return (round(spec[1], 3), round(spec[2], 3)) if (y, x) == grid.cell(spec[1], spec[2]) else tuple(grid.point(y, x))
    if kind == 'sacred':
        r = sacred[spec[1]]
        return r['lon'], r['lat']
    raise ValueError(f'Unknown station placement {spec}')


class Router:
    """Least-cost lines on the fine grid inside a window around the Inner Sea."""

    def __init__(self, grid, bounds=(8, 44, 0, 44)):
        west, east, south, north = bounds
        self.grid = grid
        self.y0, self.x0 = grid.cell(west, north)
        y1, x1 = grid.cell(east, south)
        self.y1, self.x1 = y1+1, x1+1
        self.graphs = {}

    def costs(self, mode):
        g = self.grid
        sl = np.s_[self.y0:self.y1, self.x0:self.x1]
        land, liquid, height = g.land[sl], g.liquid[sl], g.height[sl]
        coastal = g.coastal_land[sl]
        near_land = liquid & nd.maximum_filter(land, 3)
        if mode == 'land':
            return np.where(land, 1.0, 30.0)
        if mode == 'coastline':
            return np.where(coastal, 1.0, 40.0)
        if mode == 'sea':
            # relays stay at sea; the last step to a shore station crosses the beach
            return np.where(liquid, 1.0+np.maximum(0, -height-RESERVE_SHELF_DEPTH)/2500, 25.0)
        # shelf and coast lines run under the shallow sea floor and along the shore
        shallow = liquid & (height > -RESERVE_SHELF_DEPTH)
        cost = np.where(shallow, 1.0, np.where(liquid, 4.0, np.where(coastal, 1.3, 3.0)))
        if mode == 'coast':
            cost = np.where(coastal | (near_land & shallow), .8, cost*1.6)
        return cost

    def graph(self, mode):
        if mode in self.graphs:
            return self.graphs[mode]
        c = self.costs(mode)
        h, w = c.shape
        idx = np.arange(h*w).reshape(h, w)
        src, dst, wt = [], [], []
        lat = self.grid.lat[self.y0:self.y1]
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = idx[max(0, -dy):h-max(0, dy), max(0, -dx):w-max(0, dx)]
            b = idx[max(0, dy):h+min(0, dy) or h, max(0, dx):w+min(0, dx) or w]
            ca = c.ravel()[a]
            cb = c.ravel()[b]
            ry = a//w
            step = np.hypot(dy, dx*np.cos(np.radians(lat[ry])))
            cost = step*(ca+cb)/2
            ok = np.isfinite(cost)
            for p, q in ((a, b), (b, a)):
                src.append(p[ok]); dst.append(q[ok]); wt.append(cost[ok])
        m = coo_matrix((np.concatenate(wt), (np.concatenate(src), np.concatenate(dst))), shape=(h*w, h*w)).tocsr()
        self.graphs[mode] = (m, w)
        return self.graphs[mode]

    def route(self, mode, a, b):
        m, w = self.graph(mode)
        ya, xa = self.grid.cell(*a)
        yb, xb = self.grid.cell(*b)
        start = (ya-self.y0)*w+(xa-self.x0)
        end = (yb-self.y0)*w+(xb-self.x0)
        _, prev = dijkstra(m, indices=start, return_predecessors=True)
        if prev[end] < 0 and start != end:
            raise ValueError(f'No {mode} line between {a} and {b}')
        chain = [end]
        while chain[-1] != start:
            chain.append(prev[chain[-1]])
        cells = [self.grid.point(c//w+self.y0, c % w+self.x0) for c in reversed(chain)]
        return smooth([list(a), *cells[1:-1], list(b)])


def smooth(points, rounds=2):
    """Chaikin corner cutting, keeping the ends."""
    for _ in range(rounds):
        if len(points) < 3:
            break
        out = [points[0]]
        for p, q in zip(points, points[1:]):
            out.append([.75*p[0]+.25*q[0], .75*p[1]+.25*q[1]])
            out.append([.25*p[0]+.75*q[0], .25*p[1]+.75*q[1]])
        out.append(points[-1])
        points = out
    return [[round(x, 3), round(y, 3)] for x, y in points]


def contours(field, level, xs, ys):
    """Marching squares: closed and open lines where `field` crosses `level`."""
    h, w = field.shape
    segs = []
    def interp(y0, x0, y1, x1):
        a, b = field[y0, x0], field[y1, x1]
        t = .5 if a == b else (level-a)/(b-a)
        return (round(float(xs[x0]+t*(xs[x1]-xs[x0])), 4), round(float(ys[y0]+t*(ys[y1]-ys[y0])), 4))
    for y in range(h-1):
        for x in range(w-1):
            c = [field[y, x] > level, field[y, x+1] > level, field[y+1, x+1] > level, field[y+1, x] > level]
            code = c[0]*8+c[1]*4+c[2]*2+c[3]
            if code in (0, 15):
                continue
            top = lambda: interp(y, x, y, x+1)
            right = lambda: interp(y, x+1, y+1, x+1)
            bottom = lambda: interp(y+1, x, y+1, x+1)
            left = lambda: interp(y, x, y+1, x)
            table = {1: [(left, bottom)], 2: [(bottom, right)], 3: [(left, right)], 4: [(top, right)],
                     5: [(left, top), (bottom, right)], 6: [(top, bottom)], 7: [(left, top)], 8: [(top, left)],
                     9: [(top, bottom)], 10: [(top, right), (left, bottom)], 11: [(top, right)], 12: [(left, right)],
                     13: [(bottom, right)], 14: [(left, bottom)]}
            for p, q in table[code]:
                segs.append((p(), q()))
    # chain the segments
    ends = {}
    for i, (p, q) in enumerate(segs):
        ends.setdefault(p, []).append(i)
        ends.setdefault(q, []).append(i)
    used = set()
    lines = []
    for i in range(len(segs)):
        if i in used:
            continue
        used.add(i)
        chain = list(segs[i])
        for forward in (True, False):
            while True:
                tip = chain[-1] if forward else chain[0]
                nxt = [j for j in ends[tip] if j not in used]
                if not nxt:
                    break
                j = nxt[0]
                used.add(j)
                p, q = segs[j]
                other = q if p == tip else p
                if forward:
                    chain.append(other)
                else:
                    chain.insert(0, other)
        lines.append([list(p) for p in chain])
    return lines


def _seeded(name, radius_km, lat):
    """A fixed recorded-position error for an uncertain station."""
    r = np.random.default_rng(sum(map(ord, name))*7919)
    angle = r.uniform(0, 2*math.pi)
    dist = radius_km*r.uniform(.35, .75)
    return dist*math.cos(angle), dist*math.sin(angle)


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build_measure(sites, lon, lat, land, liquid, height, temp, sacred, hoop):
    by_name = {s['name']: s for s in sites}
    grid = Grid(lon, lat, land, liquid, height)
    sacred_by_name = {r['name']: r for r in sacred}
    veirnith = by_name['Veirnith']
    names = [s['name'] for s in STATIONS]
    if len(STATIONS) != 38 or len(set(names)) != 38:
        raise ValueError('The projection shows 38 distinct stations')
    if sum(s['source'] == 'register' for s in STATIONS) != 12:
        raise ValueError('The municipal register keeps twelve stations')

    # the junction under the western shelf
    jy, jx = grid.nearest(JUNCTION['lon'], JUNCTION['lat'], grid.liquid & (grid.height > -RESERVE_SHELF_DEPTH))
    junction = dict(JUNCTION, lon=grid.point(jy, jx)[0], lat=grid.point(jy, jx)[1],
                    water=int(round(-float(height[jy, jx]), -1)), belowFloor=JUNCTION_BELOW_FLOOR)
    junction['depth'] = junction['water']+JUNCTION_BELOW_FLOOR
    jr = SOURCES[-1]['radius']
    de, dn = _seeded(junction['name'], jr, junction['lat'])
    junction['rlon'], junction['rlat'] = [round(v, 3) for v in offset(junction['lon'], junction['lat'], de, dn)]
    junction['radius'] = jr

    radius = {s['id']: s['radius'] for s in SOURCES}
    stations = []
    for no, spec in enumerate(STATIONS, 1):
        lo, la = place(spec['where'], by_name, grid, veirnith, sacred_by_name)
        rec = dict(no=no, name=spec['name'], cls=spec['cls'], source=spec['source'], line=spec['line'],
                   via=spec['via'], founded=spec['founded'], status=list(spec['status']), text=spec['text'],
                   lon=round(lo, 3), lat=round(la, 3), radius=radius[spec['source']])
        if spec.get('key'):
            rec['key'] = spec['key']
        if spec['where'][0] == 'city':
            rec['city'] = [spec['where'][1], spec['where'][2]]
        if rec['radius']:
            de, dn = _seeded(rec['name'], rec['radius'], la)
            rec['rlon'], rec['rlat'] = [round(v, 3) for v in offset(lo, la, de, dn)]
        if spec.get('move'):
            rec['moveTo'] = list(place(spec['move'], by_name, grid, veirnith, sacred_by_name))
        b, a = stellar(rec['lon'], rec['lat'])
        rec['bearing'], rec['altitude'] = round(b, 2), round(a, 2)
        # nearest named settlement and its state
        near = min(sites, key=lambda s: gc_km((s['lon'], s['lat']), (rec['lon'], rec['lat'])))
        rec['near'] = near['name']
        rec['nearKm'] = round(gc_km((near['lon'], near['lat']), (rec['lon'], rec['lat'])))
        # a short place for tables, and a phrase for the atlas card
        rec['where'] = spec.get('place') or ('Veirnith' if spec['where'][0] == 'city' else near['name'])
        rec['place'] = spec.get('place') or ('in the Veirnith survey' if spec['where'][0] == 'city'
                                             else ('at ' if rec['nearKm'] < 8 else 'near ')+near['name'])
        # open water belongs to no state
        rec['realm'] = -1 if spec['where'][0] == 'sea' else near['realm']
        y, x = grid.cell(rec['lon'], rec['lat'])
        rec['t'] = round(float(temp[y, x]), 1)
        stations.append(rec)
    by_station = {s['name']: s for s in stations}
    for s in stations:
        if s['via'] not in ('junction', 'circuit') and s['via'] not in by_station:
            raise ValueError(f"{s['name']} hangs off an unknown station {s['via']}")
        if s['line'] == 'circuit' and s['via'] != 'circuit':
            raise ValueError(f"{s['name']} is a belt reference and must hang off the circuit")

    # physical lines
    router = Router(grid)
    line_kind = {l['id']: l['route'] for l in LINES}
    paths = []
    for s in stations:
        if s['via'] == 'circuit':
            continue
        parent = junction if s['via'] == 'junction' else by_station[s['via']]
        a, b = [parent['lon'], parent['lat']], [s['lon'], s['lat']]
        mode = line_kind[s['line']]
        # city lines are short and drawn straight; the rest follow the ground or the sea floor
        pts = [a, b] if mode == 'straight' else router.route(mode, a, b)
        paths.append(dict(line=s['line'], to=s['name'], start=s['via'], points=pts, km=round(path_km(pts))))

    # network distance from the House of Measures and from the junction
    parent_of = {s['name']: s['via'] for s in stations}
    edge_km = {p['to']: p['km'] for p in paths}
    def chain(name):
        out = [name]
        while out[-1] in parent_of and parent_of[out[-1]] not in ('junction', 'circuit'):
            out.append(parent_of[out[-1]])
        return out
    def to_junction(name):
        c = chain(name)
        if parent_of[c[-1]] != 'junction':
            return None
        return sum(edge_km[n] for n in c)
    for s in stations:
        dj = to_junction(s['name'])
        s['junctionKm'] = None if dj is None else dj
        c = chain(s['name'])
        s['branch'] = parent_of[c[-1]] if parent_of[c[-1]] == 'circuit' else by_station[c[-1]]['line'] if parent_of[c[-1]] == 'junction' else None

    # The recovery sequence: the city side stands down first, nearest the House
    # first; the junction takes the sequence; then the sea and the cold coast,
    # nearest the junction first. The belt references are assigned with the junction.
    city_side = [s for s in stations if s['branch'] == 'shelf']
    coast_side = [s for s in stations if s['branch'] == 'coast' or s['name'] in TOWARD_COAST]
    def from_house(s):
        # tree distance through the nearest common station
        mine, theirs = chain(s['name']), chain('House of Measures')
        common = next(n for n in mine if n in theirs)
        return (sum(edge_km[n] for n in mine[:mine.index(common)])+
                sum(edge_km[n] for n in theirs[:theirs.index(common)]))
    far = max(from_house(s) for s in city_side) or 1
    reach = max(s['junctionKm'] for s in coast_side) or 1
    junction_t = .45
    for s in stations:
        if s['branch'] == 'circuit':
            t = junction_t
        elif s in city_side:
            t = .4*from_house(s)/far
        elif s in coast_side:
            t = .5+.5*s['junctionKm']/reach
        else:
            t = junction_t+.02   # the gallery and the outer sea line are told when the junction turns
        s['handoff'] = round(t, 3)
    junction['handoff'] = junction_t
    order = sorted(stations, key=lambda s: (s['handoff'], s['no']))
    for i, s in enumerate(order, 1):
        s['handoffRank'] = i

    # the shelf reserve: a confined aquifer under the shallow western shelf and its coast
    box = (20.2, 34.4, 24.4, 29.8)
    y0, x0 = grid.cell(box[0], box[3])
    y1, x1 = grid.cell(box[1], box[2])
    sl = np.s_[y0:y1+1, x0:x1+1]
    shallow = liquid[sl] & (height[sl] > -RESERVE_SHELF_DEPTH)
    shore = land[sl] & nd.maximum_filter(liquid[sl], 3)
    reserve = nd.binary_closing(shallow | shore, iterations=1)
    labels, n = nd.label(reserve)
    jl = labels[jy-y0, jx-x0]
    if not jl:
        raise ValueError('The junction must sit inside the shelf reserve')
    reserve = labels == jl
    weights = np.cos(np.radians(lat[y0:y1+1]))[:, None]*np.ones_like(reserve, dtype=float)
    cell_km2 = (360/grid.w*KM_PER_DEGREE)**2
    reserve_km2 = int(round(float((weights*reserve).sum()*cell_km2), -3))
    field = nd.gaussian_filter(np.pad(reserve.astype(float), 2), .8)
    xs = np.concatenate([[lon[x0]-2*360/grid.w, lon[x0]-360/grid.w], lon[x0:x1+1], [lon[x1]+360/grid.w, lon[x1]+2*360/grid.w]])
    ys = np.concatenate([[lat[y0]+2*180/grid.h, lat[y0]+180/grid.h], lat[y0:y1+1], [lat[y1]-180/grid.h, lat[y1]-2*180/grid.h]])
    outline = [l for l in contours(field, .5, xs, ys) if len(l) > 6]

    # the seepage coast: the shore of the reserve that the coast branch served,
    # from the Nereth heat houses past Esren to Baren Bench
    anchors = [by_station['Nereth heat-house gauge'], by_station['Torven pressure station'],
               by_station['Ithren seep beds'], by_station['Esren host station'], by_station['Baren Bench membrane beds']]
    seep = []
    for a, b in zip(anchors, anchors[1:]):
        part = router.route('coastline', [a['lon'], a['lat']], [b['lon'], b['lat']])
        seep.extend(part if not seep else part[1:])
    seep_km = round(path_km(seep), -1)

    # the downstream coast: settlements whose seeps and food came from the coast branch
    coast_names = ['Nereth', 'Nereth Heat Steps', 'Torven Pumphouses', 'Ithren Head', 'Baren Bench', 'Lower Nereth']
    downstream = [dict(name=n, residents=by_name[n]['residents'], realm=by_name[n]['realm']) for n in coast_names]

    # the 590-year swing at Veirnith against the deep change
    vb, _ = stellar(veirnith['lon'], veirnith['lat'])
    swing = math.degrees(math.atan(math.tan(math.radians(hoop))*abs(math.sin(math.radians(vb)))))

    lines = []
    for l in LINES:
        members = [p for p in paths if p['line'] == l['id']]
        lines.append(dict(l, km=sum(p['km'] for p in members)))
    shelf_km = sum(edge_km[n] for n in chain('House of Measures'))
    coast_km = to_junction('Lower Nereth reception stones')

    ruins = []
    for r in RUINS:
        st = by_station[r['station']]
        ruins.append(dict(name=r['name'], kind='ruin', lon=st['lon'], lat=st['lat'], text=r['text']))

    return dict(
        classes=CLASSES, sources=SOURCES, readings=READINGS, periods=PERIODS,
        statuses={k: dict(label=v[0], color=v[1]) for k, v in STATUSES.items()},
        founded=FOUNDED, lines=lines, junction=junction, stations=stations, paths=paths,
        reserve=dict(outline=outline, km2=reserve_km2, shelfDepth=RESERVE_SHELF_DEPTH),
        seepage=dict(points=seep, km=int(seep_km)),
        downstream=dict(settlements=downstream, residents=sum(d['residents'] for d in downstream)),
        swing=dict(bearing=round(vb, 2), degrees=round(swing, 2), km=int(round(swing*KM_PER_DEGREE)),
                   deepChange=[2, 3], deepChangeKm=[int(round(2*KM_PER_DEGREE)), int(round(3*KM_PER_DEGREE))]),
        branches=dict(shelfKm=int(shelf_km), coastKm=int(coast_km)),
    ), ruins


def report(m):
    from collections import Counter
    st = m['stations']
    print('Measure:', len(st), 'stations;', dict(Counter(s['source'] for s in st)), dict(Counter(s['cls'] for s in st)))
    j = m['junction']
    print(f"  junction at {j['lon']},{j['lat']} under {j['water']} m of water, galleries {j['depth']} m down")
    print(f"  shelf branch {m['branches']['shelfKm']} km to the House of Measures; coast branch {m['branches']['coastKm']} km")
    print(f"  reserve {m['reserve']['km2']:,} km2 in {len(m['reserve']['outline'])} outline(s); seepage coast {m['seepage']['km']} km")
    print(f"  downstream coast {m['downstream']['residents']:,} residents")
    print(f"  swing at Veirnith ±{m['swing']['degrees']}° ({m['swing']['km']} km) at bearing {m['swing']['bearing']}")
    for s in sorted(st, key=lambda s: s['handoffRank']):
        print(f"   {s['handoffRank']:2d} t={s['handoff']:.2f} #{s['no']:2d} {s['name']:32s} {s['source']:10s} {s['cls']:9s} "
              f"{s['near']:22s} {s['nearKm']:4d} km  alt {s['altitude']:6.1f} t {s['t']:6.1f}")
