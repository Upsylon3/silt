"""Working present-day settlement estimates; a scenario rather than a headcount."""
import math
from collections import defaultdict
import numpy as np
from inner_sea import SHORE_ROLES

WORLD_RESIDENTS=300_000_000
VEIRNITH_METRO=4_600_000
CENTRAL_HUBS={'Eshvar','Thesir','Orresh','Ruveth','Ildren','Senreth Crossing','Voren Basin','Tharven Quays'}
SPECIALIZED_ROLES={'Avar Quays':3.0,'Keth Landing':1.35,'Tharel Harbor':1.65,'Ternbank':.72,
                   # Silt.md fixes Serev at about 230,000 and Tirresh at about 200,000.
                   # Their roles allow for the mobility the Serev–Tirresh coastal link adds
                   # (one more connection each), so the link does not move either figure.
                   'Ruveth Quays':1.35,'Serev':2.8/1.0652,
                   # Silt.md: Tirresh, in the Varren Cut, is the city of the seam.
                   'Tirresh':2.6/1.0676,**SHORE_ROLES}
KETH_TWIN_CITIES=('Keth Avar','Avar Quays')
# Silt.md quotes these sizes, but each city's score also reads its local rain,
# so a change to the climate model moves them. Refit on 2026-12-01, when the
# surface wind became lightward: each factor returns a city to its quoted size.
# Veirnith's lowlands now get little rain (its water comes from the upper
# catchment, as Silt.md says), and its factor keeps the unquoted towns at their
# earlier sizes on average. Nareth and Salen Reach hold the Inner Sea's 8.72 million.
QUOTED_SIZE_FIT={'Veirnith':1.0193,'Eshvar':1.1128,'Thesir':.9361,'Ruveth':.9681,'Ildren':.9713,
                 'Keth Avar':.9639,'Varesh':.9662,'Dareth':.9792,'Tavren':.8971,'Serev':1.0318,
                 'Tharel Harbor':.9705,'Ruveth Quays':.9823,'Ashal Var':1.0913,
                 'Nareth':1.0358,'Salen Reach':1.0694}

def settlement_estimates(sites,node,people,altitude,terrain,rain,drainage,urban,latitude,
                         rail,shipping,dark_routes,roads=()):
    # Facilities and transport add to the resident base. Historic corridors
    # matter for durable centrality, while modern connections affect trade.
    connections=defaultdict(set)
    for routes in (rail,shipping,dark_routes,roads):
        for route in routes:
            a,b=route['name'].split(' · ')
            connections[a].add(b)
            connections[b].add(a)
    scores=[]
    for site in sites:
        i=node(site['lon'],site['lat'],True)
        biome_alt=abs(float(altitude.flat[i]))
        elevation=max(float(terrain.flat[i]),0)
        rain_access=min(1,max(0,float(rain.flat[i]))/1050)
        river_access=min(1,math.log1p(float(drainage.flat[i]))/6)
        # Take a local average over a fixed physical neighborhood. These
        # are access ratios, not direct assumptions about farm output.
        iy,ix=divmod(i,people.shape[1])
        span=max(1,round(2/max(.3,math.cos(math.radians(latitude[iy])))))
        local=people[max(0,iy-2):min(people.shape[0],iy+3),[(ix+x)%people.shape[1] for x in range(-span,span+1)]]
        carrying=min(1.2,float(local.mean())*2.1)
        # The ambient climate baseline is moderated by fisheries, upland
        # diversion, water/heat infrastructure and established freight.
        climate=.58+.42*math.exp(-(biome_alt/23)**2)
        elevation_factor=math.exp(-elevation/10500)
        support=.48+.22*rain_access+.20*river_access+.40*carrying
        role=SPECIALIZED_ROLES.get(site['name'],3.2 if site['kind']=='seat' else .57)
        if site['name'] in CENTRAL_HUBS:role*=1.75
        if site['name']=='Varesh':role*=1.29
        if site['name'] in ('Keth Avar','Ashal Var'):role*=1.3
        if site['name']=='Veirnith':role*=2.85
        role*=QUOTED_SIZE_FIT.get(site['name'],1)
        links=len(connections[site['name']])
        mobility=1+.075*links+.11*min(len(site['corridors']),3)
        score=role*climate*elevation_factor*support*mobility*(.92+min(.4,float(urban.flat[i])))
        scores.append(score)
    anchor=next(x for x,s in zip(scores,sites) if s['name']=='Veirnith')
    resident_total=0
    for site,score in zip(sites,scores):
        raw=VEIRNITH_METRO*(score/anchor)**1.42
        rounded=500 if raw<30_000 else 5_000 if raw<300_000 else 25_000
        residents=round(raw/rounded)*rounded
        site['residents']=residents
        spread=.12 if site['name']=='Veirnith' else .25 if site['kind']=='seat' else .36
        low=math.floor(raw*(1-spread)/rounded)*rounded
        high=math.ceil(raw*(1+spread)/rounded)*rounded
        site['residentRange']=[low,high]
        site['residentTier']='Metropolitan area' if site['name']=='Veirnith' else 'Major urban area' if residents>=900_000 else 'City' if residents>=50_000 else 'Town' if residents>=12_000 else 'Small settlement'
        site['connections']=len(connections[site['name']])
        resident_total+=residents
    twin_cities=sum(site['residents'] for site in sites if site['name'] in KETH_TWIN_CITIES)
    return dict(world=WORLD_RESIDENTS,mapped=resident_total,veirnith=VEIRNITH_METRO,
                kethTwinCities=dict(members=KETH_TWIN_CITIES,residents=twin_cities))


def civilization_census(sites, ownership, realms, people, species, latitude, worldwide_shares):
    """Allocate residents outside the register using area-weighted settlement geography."""
    populated = people > 0
    groups = ownership[populated]
    if np.any((groups < 0) | (groups >= len(realms))):
        raise ValueError('Every populated cell needs a civilization affiliation')
    mapped = np.zeros((len(realms), len(worldwide_shares)))
    for site in sites:
        mapped[site['realm']] += site['residents'] * np.asarray(site['species'])

    weighted_people = people * np.cos(np.radians(latitude[:, None]))
    weights = np.column_stack([
        np.bincount(groups, weights=(weighted_people * share)[populated], minlength=len(realms))
        for share in species
    ])
    outside_register = WORLD_RESIDENTS * np.asarray(worldwide_shares) - mapped.sum(axis=0)
    if np.any(outside_register < 0):
        raise ValueError('Mapped species count exceeds its worldwide estimate')
    worldwide = mapped + weights / weights.sum(axis=0) * outside_register
    return [dict(realm=i, mapped=mapped[i].tolist(), world=worldwide[i].tolist())
            for i in range(len(realms))]
