"""Scene journeys on the surveyed Inner Sea rail and ferry network."""

from math import asin, cos, radians, sin, sqrt


# Effective passenger speeds for planning scenes. Check-in, queues, missed
# departures and time on local streets are excluded from the estimates.
SPEED_KMH = {'rail': 72, 'sea': 42}

JOURNEYS = [
    dict(
        id='avar-crossing', title='Crossing to Veirnith',
        purpose='A passenger from the ocean route has reached Avar Quays on a through ticket.',
        standard=dict(
            label='Cross-sound ferry open', mode='sea', transferHours=0,
            summary='The crossing boards from the West berth district. Arrivals at Veirnith Outer Quays can take the feeder train to the capital.',
            stops=[
                ('Avar Quays', 'Wait in the cool concourse or ask for a bench in the smaller warmed room. Lower-cost rentals uphill cluster along the Quays housing spine.'),
                ('Veirnith Outer Quays', 'Passengers leave through the rail concourse. Sealed freight goes to the bonded warehouses for release.'),
            ],
        ),
        disrupted=dict(
            label='Cross-sound ferry suspended', mode='rail', transferHours=3,
            closed=('sea', 'Avar Quays', 'Veirnith Outer Quays'),
            summary='High winds stop the crossing. Through-ticket passengers can ask the berth desk for a bed or a rail transfer. Waiting for a confirmed sailing can beat the long rail detour.',
            stops=[
                ('Avar Quays', 'For a hold through a sleep watch, ask the berth office for a lodging voucher. A harbor-wide hold opens the town’s reserve waiting rooms to everyone.'),
                ('Keth Avar', 'Change below the Covered Market. Through-ticket clerks route passengers, while the bonded yard holds sealed consignments.'),
                ('Nereth', 'The Inner Sound Line passes the heated exchange yards. Cold-chain loads and repair crews still use this trunk.'),
                ('Havreth', 'Local water crews board near the release works. The line here also carries the city’s intake maintenance traffic.'),
                ('Veirnith', 'Change to the quay feeder. A traveler bound for the core can leave the railway here.'),
                ('Veirnith Outer Quays', 'The inland train reaches the same terminal. Checked freight may still be across the sound.'),
            ],
        ),
    ),
    dict(
        id='avedh-hearing', title='A water-deed hearing',
        purpose='A witness from the Havreth release works must appear at Avedh Spring Court. The original deed travels separately under seal.',
        standard=dict(
            label='Inland crossing open', mode='rail', transferHours=.75,
            summary='Travel through the bridge market and market gardens. At Avedh, agreement copies are read at the spring court and witnesses are called in person.',
            stops=[
                ('Havreth', 'Board by the release works. Bring the copy tied to the witness’s name and the date of the hearing.'),
                ('Lethren Gate', 'Change at the bridge market. Carriers and repair crews share the forecourt with people waiting for a crossing.'),
                ('Maren Cloisters', 'The rail stop sits below a ridge of hospices and hearing rooms. Lodging fees support the keepers who maintain them.'),
                ('Edrin Fields', 'The garden stop feeds the inland market. Workers meet at the shared washhouse and works depot.'),
                ('Othar Granaries', 'The freight stop loads from raised floors. Co-op members can show wagon accounts to the spring courts.'),
                ('Avedh Ford', 'Walk from the station to the spring court’s covered platform. A clerk checks the witness against the copy kept there.'),
            ],
        ),
        disrupted=dict(
            label='Lethren–Maren rail span closed', mode='rail', transferHours=2,
            closed=('rail', 'Lethren Gate', 'Maren Cloisters'),
            summary='From Havreth, take the railway through Veirnith and Tavren. Travelers already at the span wait on their own side or backtrack. Lethren’s market lodgings and Maren’s ridge hospices each serve their bank.',
            stops=[
                ('Havreth', 'Get a witnessed interruption receipt before turning toward the capital. A court clerk can use it to hold the hearing place.'),
                ('Veirnith', 'Change onto the Tavren line. The signed notice can go ahead of the sealed deed.'),
                ('Tavren', 'Change for Avedh. The older lodging courts on the terraces can put up travelers who miss the last feeder.'),
                ('Avedh Ford', 'The clerk can keep the hearing place and hold the proof open until the original deed arrives.'),
            ],
        ),
    ),
    dict(
        id='salen-yard-shift', title='A stint in the Salen yards',
        purpose='A seasonal worker from Tavren is going to Salen Reach to sign onto a haulout crew and arrange a bed.',
        standard=dict(
            label='Salen passenger berth open', mode='sea', transferHours=0,
            summary='A repair worker boards at Tavren’s east ferry ward. In Salen, the old toll room signs crews onto shifts, and harbor dues help fund the landing hostel.',
            stops=[
                ('Tavren', 'Buy passage in the east ferry ward below the assembly terraces. Clay quay shops send repair workers and fittings across.'),
                ('Salen Reach', 'Book a short stay in the landing wards or take a cheaper room by the haulout yards for a longer stint. The longer lease requires a local heat share.'),
            ],
        ),
        disrupted=dict(
            label='Tavren ferry to Salen suspended', mode='rail', transferHours=2.5,
            closed=('sea', 'Tavren', 'Salen Reach'),
            summary='A heat fault pulls the crew from the berth used by the Tavren ferry. The railway and haulout yards stay open. With a cancellation receipt, a worker can ask the labor exchange to hold a place on the crew list.',
            stops=[
                ('Tavren', 'Check the notice in the ferry ward. Rail can take workers and their hand tools. Larger fittings stay consigned at the quay.'),
                ('Veirnith', 'Change onto the quay feeder. The low-cost lodging along the Western Approaches serves travelers waiting out a missed connection.'),
                ('Veirnith Outer Quays', 'Change to the shore train. It gets the worker to Salen without using the closed gangway.'),
                ('Salen Reach', 'Approach the haulout yards from the siding and sign in at the labor exchange. Hostel beds and longer-term heat accounts have separate rolls.'),
            ],
        ),
    ),
]


def _length(points, radius):
    radians_points = [tuple(map(radians, point)) for point in points]
    length = 0.0
    for (lon_a, lat_a), (lon_b, lat_b) in zip(radians_points, radians_points[1:]):
        chord = (sin((lat_b - lat_a) / 2) ** 2
                 + cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2)
        length += 2 * radius * asin(sqrt(min(1.0, chord)))
    return length


def _build_branch(spec, routes, radius):
    mode = spec['mode']
    stops = [dict(name=name, note=note) for name, note in spec['stops']]
    legs = []
    total_km = 0.0
    for start, end in zip(stops, stops[1:]):
        names = (start['name'], end['name'])
        route = routes[mode, frozenset(names)]
        km = _length(route['points'], radius)
        total_km += km
        legs.append(dict(route=route['name'], mode=mode, start=names[0], end=names[1],
                         km=round(km), hours=round(km / SPEED_KMH[mode], 1)))

    closed = None
    if 'closed' in spec:
        closed_mode, *ends = spec['closed']
        closed_route = routes[closed_mode, frozenset(ends)]
        closed = dict(route=closed_route['name'], mode=closed_mode)

    transfer_hours = spec['transferHours']
    return dict(label=spec['label'], summary=spec['summary'], stops=stops, legs=legs,
                transferHours=transfer_hours, hours=round(total_km / SPEED_KMH[mode] + transfer_hours, 1),
                km=round(total_km), closed=closed)


def build_journeys(routes, radius=6200):
    """Give each scenario routes, stop notes and geometry-based travel estimates."""
    routes_by_pair = {(route['mode'], frozenset(route['name'].split(' · '))): route for route in routes}
    return [dict(id=spec['id'], title=spec['title'], purpose=spec['purpose'],
                 standard=_build_branch(spec['standard'], routes_by_pair, radius),
                 disrupted=_build_branch(spec['disrupted'], routes_by_pair, radius))
            for spec in JOURNEYS]
