from pathlib import Path
import base64, heapq, io, json, math, sys
sys.path.insert(0, str(Path(r'D:\Silt-Atlas-work-20261119\deps')))
import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image
from settlement_geography import build_cases
from darkward_geography import add_dark_sites, species_distribution
from varesh_geography import FEATURES, LEVEL as LAKE_LEVEL, geo as varesh_geo, patch_basin, shore_route, survey as varesh_survey
from settlement_census import CENTRAL_HUBS, civilization_census, settlement_estimates
from corridors import CORRIDORS
from cultures import SACRED, build_culture, culture_rasters, webp_rgba, report as culture_report
from measure import build_measure, report as measure_report
from veirnith import build_veirnith, report as veirnith_report
from economy import build_economy, economy_rasters, summarize as economy_summary, report as economy_report
from navigation import Navigation
from inner_sea import SHORE_TOWNS, SHORE_PLACES, SHORE_PHASES, SHORE_RAIL, SHORE_SHIPPING, SHORE_ROLES, build_shore_survey
from inner_sea_journeys import build_journeys

ROOT = Path(__file__).resolve().parent
RADIUS = 6200
W,H = 1000,500
MAP_W,MAP_H = 3000,1350
STAR_LON=-70
BELT_CENTER=80
BELT_STRETCH=2.7
rng = np.random.default_rng(71640)
lon = (np.arange(W)+.5)/W*360-180
lat = 90-(np.arange(H)+.5)/H*180
L,P = np.meshgrid(lon,lat)
def sphere(lon, lat):
    l,p = np.radians(lon),np.radians(lat)
    return np.array([np.cos(p)*np.cos(l),np.cos(p)*np.sin(l),np.sin(p)])
xyz = sphere(L,P)
def smooth(a, width):
    return nd.gaussian_filter(a,width,mode=('nearest','wrap'))
def solid_noise(scale, offset):
    grid = rng.normal(size=(42,42,42))
    return nd.map_coordinates(grid, xyz*scale+offset,order=3,mode='wrap')
noise = [solid_noise(s,19+i*.7) for i,s in enumerate((3,7,15,33,71,150))]
# Start with crustal provinces, with gently warped edges and submerged shelves.
# Each entry is longitude, latitude, width, height, rotation (degrees), weight.
cratons = [
 (-36,32,53,27,-30,1.18),(-6,15,31,36,19,1.18),(24,-10,23,38,42,1.16),
 (37,-44,37,20,23,1.03),(56,40,29,20,-25,.92),(82,48,27,25,8,.98),
 (115,32,37,20,32,1.02),(135,14,19,16,-36,.89),
 (-148,2,26,34,-35,1.10),(-129,-21,34,22,36,1.15),(-151,-46,37,18,17,1.06),
 (-117,56,32,19,6,1.07),(-88,63,29,18,31,.92),
 (-65,-24,24,17,-14,.88),(-44,-42,21,21,36,.93),
 (95,-39,24,19,-29,.95),(124,-58,24,13,23,.96),(177,22,12,18,-21,.87),
 (152,-12,12,8,-34,.78),(-171,55,10,14,12,.86),(-93,5,11,7,30,.74),
 (54,1,9,6,24,.72),(64,-12,10,5,-16,.76),(73,-23,9,6,-30,.77),
 (-33,-71,35,10,22,.91),(20,74,35,10,-10,.96)]
crust = np.full((H,W),-1.)
for x,y,a,b,angle,weight in cratons:
    normal=sphere(x,y)
    east=sphere(x+90,0)
    north=np.cross(normal,east)
    ang=np.radians(angle)
    u=np.degrees(np.arcsin(np.clip(np.einsum('i,ijk->jk',east,xyz),-1,1)))
    v=np.degrees(np.arcsin(np.clip(np.einsum('i,ijk->jk',north,xyz),-1,1)))
    d=((u*np.cos(ang)+v*np.sin(ang))/a)**2+((-u*np.sin(ang)+v*np.cos(ang))/b)**2
    lens=weight*np.exp(-d*.68)-np.maximum(0,-np.einsum('i,ijk->jk',normal,xyz))*2
    crust=np.maximum(crust,lens)
crust += .123*noise[0]+.09*noise[1]+.056*noise[2]+.028*noise[3]+.012*noise[4]+.006*noise[5]
weights=np.broadcast_to(np.cos(np.radians(P)),crust.shape)
def area_quantile(a,q):
    order=np.argsort(a,axis=None)
    return a.ravel()[order[np.searchsorted(np.cumsum(weights.ravel()[order]),weights.sum()*q)]]
# Reconstruction starts at the solid surface. Continental platforms, arc
# uplift and stretching along plate boundaries shape the same heightfield.
plate_centers=[(-140,64),(-145,0),(-159,-52),(-91,-7),(-66,-62),(-50,48),(-29,-17),
               (18,17),(47,-43),(62,62),(105,10),(132,56),(126,-48),(173,-12),(8,82)]
plate_xyz=np.stack([sphere(*point) for point in plate_centers])
drift=rng.normal(0,.55,(len(plate_centers),3))
affinity=np.einsum('ij,jkl->ikl',plate_xyz,xyz)
# Perturb the boundary network itself so arcs and rifts need not be straight.
for i in range(len(plate_centers)):
    affinity[i]+=.014*solid_noise(7,14+i*.47)
nearest=np.argsort(affinity,axis=0)[-2:]
plate,adjacent=nearest[1],nearest[0]
margin=np.take_along_axis(affinity,nearest,axis=0)
gap=margin[1]-margin[0]
normal=plate_xyz[adjacent]-plate_xyz[plate]
normal/=np.linalg.norm(normal,axis=2,keepdims=True)
convergence=np.sum(np.cross(drift[plate]-drift[adjacent],xyz.transpose(1,2,0))*normal,axis=2)
tectonic=np.exp(-(gap/.043)**2)
compression=np.clip((convergence-.12)*1.18,0,1.3)
extension=np.clip((-convergence-.12)*1.1,0,1.25)
foundation_level=area_quantile(crust,.56)
platform=smooth(crust,5)
continental=np.clip(.5+(platform-foundation_level)/.32,0,1)
other_index=np.clip((np.arange(H)[:,None]+np.round(normal[:,:,2]*11)).astype(int),0,H-1)
other_lon=(np.arange(W)[None,:]+np.round(10*(-normal[:,:,0]*np.sin(np.radians(L))+normal[:,:,1]*np.cos(np.radians(L)))).astype(int))%W
other_crust=continental[other_index,other_lon]
collision=tectonic*compression*np.minimum(continental,other_crust)
shelf_margin=tectonic*compression*np.abs(continental-other_crust)
arc=np.exp(-((gap-.035)/.028)**2)*compression*np.clip((platform-foundation_level+.12)/.20,0,1)
rift=tectonic*extension
ridge=np.exp(-(gap/.023)**2)*extension*(1-continental)
warp=.105*collision+.10*arc-.072*rift*continental+.071*ridge-.065*shelf_margin*(1-continental)
crust=crust+warp
sea=area_quantile(crust,.56)
marginal=crust-sea
basin=marginal<0
uplift=88+2620*np.maximum(marginal,0)**.83+2650*collision+1850*arc
uplift+=np.maximum(0,noise[1]+.12)*np.maximum(marginal,0)*1850
uplift+=np.maximum(marginal,0)*(500*noise[3]+260*noise[4])
depth=-np.maximum(0,-marginal)**.72*6900-1550*shelf_margin+770*ridge
bed=np.where(basin,np.minimum(-8,depth),np.maximum(10,uplift))
star=sphere(STAR_LON,0)
along=sphere(STAR_LON+90,0)
light=np.einsum('i,ijk->jk',star,xyz)
stellar=np.degrees(np.arcsin(np.clip(light,-1,1)))
angle=90-stellar
# Exposed salt basins occupy the old lightward seafloor. The shore bends around
# shelves, basins, and regional moisture; only a narrow belt carries open water.
evap_edge=15+4.5*smooth(noise[1],4)+2.6*np.sin(np.radians(P*3-L)) + np.clip(-bed/1250,0,3.6)
wet=basin & (stellar<=evap_edge) & (stellar<=17)
# Warmward arms must connect to water on the belt; isolated pans run dry.
seed=np.tile(wet&(stellar<=0)&(stellar>=-12),(1,3))
connected_seas=nd.binary_propagation(seed,mask=np.tile(wet,(1,3)),structure=np.ones((3,3),dtype=bool))[:,W:2*W]
wet&=connected_seas|(stellar<=0)
# Silt.md: "On the headland, a portage between Varan Hook and Inlet Watch links
# waters that an open boat route would have to go far around to join." A
# sheltered inlet of the northern ocean reaches south toward the Outer Sea and
# stops two cells short of it, leaving a neck of about 80 km for the portage.
# The geographic pole lies on the terminator, so the inlet runs darkward, from
# about -3° stellar altitude at its mouth to about -8° at its head.
INLET_COLUMN,INLET_HEAD=617,62
for row in range(24,INLET_HEAD+1):
    half=1+round(2*(INLET_HEAD-row)/(INLET_HEAD-24))
    shift=round(1.2*np.sin(row/5.5))
    cols=[(INLET_COLUMN+shift+c)%W for c in range(-half,half+1)]
    bed[row,cols]=np.minimum(bed[row,cols],-90-12*(INLET_HEAD-row))
    basin[row,cols]=True; wet[row,cols]=True
stellar_bearing=np.degrees(np.arctan2(xyz[2],np.einsum('i,ijk->jk',along,xyz)))
bed,basin,wet,varesh_lake=patch_basin(stellar,stellar_bearing,bed,basin,wet)
dry_basin=basin & ~wet
land=~(wet|varesh_lake)
# The open sea stands at 0 m, so exposed seabed below that level can stay dry
# only behind a sill. Raise a continuous rim along every shore where dry land
# would otherwise sit below the sea next to it. The basins behind it keep
# their depth, like sealed depressions, and the shoreline itself is unchanged.
sea_steps=nd.distance_transform_cdt(~np.tile(wet,(1,3)),metric='chessboard')[:,W:2*W]
sill=40.-700.*(sea_steps-1)
bed=np.where(land&(bed<0)&(bed<sill),sill,bed)
height=np.clip(bed,-7300,9400).astype(np.float32)
# Study the great-circle horizon toward the star using nearby terrain and curvature.
surface=np.maximum(height,0)
target_direction=(star[:,None,None]-xyz*light)/np.maximum(np.sqrt(1-light**2),1e-6)
horizon=np.full_like(light,-90.)
starward_relief=np.zeros_like(light)
for distance in (25,45,72,115,175):
    d=distance/RADIUS
    p=xyz*np.cos(d)+target_direction*np.sin(d)
    ray_lat=np.arcsin(np.clip(p[2],-1,1))
    ray_lon=np.arctan2(p[1],p[0])
    sy=np.clip(((.5-ray_lat/np.pi)*H).astype(int),0,H-1)
    sx=((.5+ray_lon/(2*np.pi))*W).astype(int)%W
    rock=RADIUS+surface[sy,sx]/1000
    up=rock*np.cos(d)-(RADIUS+surface/1000)
    candidate=np.degrees(np.arctan2(up,rock*np.sin(d)))
    horizon=np.maximum(horizon,candidate)
    if distance<=72:
        starward_relief=np.maximum(starward_relief,surface[sy,sx]-surface)
shadow=land & (stellar>0) & (stellar<horizon) & (horizon>.22)
# The planetary grid resolves broad horizons. It cannot resolve steep cliff
# faces. Screen warmer foothills below starward cliffs for useful local shade separately.
# Relief is only a proxy for a cliff's height. The length is a feasibility
# threshold at the fixed stellar altitude, not a footprint prediction.
relief_span=nd.maximum_filter(surface,5,mode=('nearest','wrap'))-nd.minimum_filter(surface,5,mode=('nearest','wrap'))
cliff_relief=np.minimum(starward_relief,.65*relief_span)
shade_reach=cliff_relief/np.tan(np.radians(np.clip(stellar,5,85)))
cliff_search=land & ~shadow & (stellar>=6)&(stellar<=42)&(cliff_relief>=400)&(shade_reach>=900)
# Use open water and the near-ice margin for maritime heat redistribution.
ice_edge=-17+3.8*smooth(noise[1],3)+1.8*np.sin(np.radians(P*4+L))
ice=wet & (stellar<ice_edge)
liquid=wet & ~ice
sea_neighbors=smooth((liquid|varesh_lake).astype(float),12)
air=10+48*np.tanh(light*1.65)+8*np.tanh(light*4)
warm_current=(4.2*np.sin(np.radians(P*2.4+L*.65))+2.1*np.sin(np.radians(L*2.7-P)))*sea_neighbors
temp=air+warm_current-0.0055*surface+2.2*smooth(noise[1],6)
temp=np.where(land,temp,air*.72+warm_current+1.5)
temp-=smooth(shadow.astype(float),1.0)*8
refuge_search=np.hypot(((L-107+180)%360-180)*.62,P+48)
refuge_continent=np.where(land & (stellar<-24),refuge_search+surface/850,-1)
ry,rx=np.unravel_index(np.argmin(np.where(refuge_continent>=0,refuge_continent,1e4)),land.shape)
refuge_distance=np.hypot(((L-lon[rx]+180)%360-180)*.62,P-lat[ry])
temp+=land*39*np.exp(-(refuge_distance/5.1)**2)
cliff_search &= temp>=19
# Surface wind (windx east, windy north). Silt is tidally locked, so there are
# no trade winds or westerlies. Air rises over the lit side and sinks over the
# dark side, so near the ground it flows lightward: out of the antistellar
# point, across the terminator and in toward the substellar point. The flow
# follows the gradient of `light`, whose size is cos(stellar altitude): calm
# under the star and at the antistellar point, strongest across the terminator.
# Over the dark side a stable cold layer damps it, and cold air drains down the
# slopes of the ice and the highlands. Silt turns once in 110 days, so near the
# ground friction (a drag time of about two days) outweighs the Coriolis force,
# which turns the flow only about 14° at the poles and less toward the equator:
# to the right north of the equator and to the left south of it.
gy,gx=np.gradient(smooth(surface,4))
toward_east=-np.sin(np.radians(L-STAR_LON))
toward_north=-np.sin(np.radians(P))*np.cos(np.radians(L-STAR_LON))
damping=.42+.58*np.clip((stellar+32)/40,0,1)
fall=np.hypot(gx,gy)
cold_air=np.clip((-stellar-4)/14,0,1)*np.clip((4-temp)/10,0,1)
drain=.34*cold_air*np.tanh(fall/55)/np.maximum(fall,1e-6)
calm_x=toward_east*damping-gx*drain
calm_y=toward_north*damping+gy*drain
turn=np.radians(-14*np.sin(np.radians(P)))
windx=calm_x*np.cos(turn)-calm_y*np.sin(turn)
windy=calm_x*np.sin(turn)+calm_y*np.cos(turn)
yy,xx=np.indices((H,W))
fetch=np.zeros_like(temp)
for distance in (5,13,26,48,76):
    yi=np.clip(np.round(yy+windy*distance).astype(int),0,H-1)
    xi=np.round(xx-windx*distance).astype(int)%W
    fetch+=liquid[yi,xi]*np.clip((temp[yi,xi]+24)/54,.05,1)/5
upslope=np.clip((gx*windx-gy*windy)*3,-165,190)
rain=np.clip(55+1500*fetch+540*sea_neighbors+2.6*upslope+111*noise[1],20,2850)
rain*=np.clip((temp+47)/33,.13,1)
# Silt.md: on the lit side "heat and evaporation dominate the interior", and on
# the lightward rim "drinkable water occurs in pockets and runoff fans". On a
# tidally locked world the air over the lit side rises (it sinks on the dark
# side), so the drying is not Earth-style subsidence. Beyond about 10° the star
# never sets on low ground: evaporation outruns the rain, and sea air reaching
# that hot ground has its cloud base lifted too high to rain much. High ground
# is cooler and lifts the air, so it keeps its rain and feeds the runoff fans.
# Lake Varesh keeps the moisture its massif intercepts. (A version driven only
# by the wind and the upwind sea temperature soaked Vesh's harbor and dried
# Thesir and Dareth, against the text, so the rule stays keyed to stellar
# altitude and height.)
lake_km=nd.distance_transform_edt(~np.tile(varesh_lake,(1,3)))[:,W:2*W]*40
aridity=np.clip((stellar-10)/3,0,1)*np.clip(1-np.maximum(height,0)/1600,0,1)*np.clip((lake_km-250)/150,0,1)
rain=np.where(land,np.maximum(rain*(1-.85*aridity),np.minimum(rain,25)),rain)   # even hyper-arid ground gets about 25 mm
habit=(temp>=-8)&(temp<=28)&(rain>=235)&land
land_ice=land & (temp<-17.5+np.clip(surface/1200,0,3)+2*noise[1])
biome=np.select([varesh_lake,liquid,ice,land_ice,land&(surface>2200),dry_basin,land&(temp>31),
                 land&(temp<1),land&(rain>720),land&(rain<230)], [10,0,1,2,3,9,5,6,7,4], default=8).astype(np.uint8)

# Fill enclosed depressions and route each land cell to a lower outlet. A
# weighted contributing area and runoff determine which channels are drawn.
def drainage():
    edge=land & (~np.roll(land,1,0)|~np.roll(land,-1,0)|~np.roll(land,1,1)|~np.roll(land,-1,1))
    # Exposed basins are sinks where water can collect and evaporate.
    # Keeping them as outlets avoids routing desert runoff over a divide to sea.
    local_low=(height==nd.minimum_filter(height,size=27,mode=('nearest','wrap')))
    dry_sinks=dry_basin & (stellar>19) & local_low
    edge |= dry_sinks
    filled=height.copy().ravel()
    seen=(~land).ravel().copy()
    parent=np.full(H*W,-1,np.int32)
    queue=[]
    for i in np.flatnonzero(edge.ravel()):
        seen[i]=True
        heapq.heappush(queue,(float(filled[i]),int(i)))
    order=[]
    for _ in range(int(land.sum())):
        if not queue: break
        z,i=heapq.heappop(queue)
        order.append(i)
        y,x=divmod(i,W)
        for dy,dx in ((0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            ny=y+dy
            if not 0<=ny<H: continue
            nx=(x+dx)%W
            j=ny*W+nx
            if seen[j]: continue
            seen[j]=True
            parent[j]=i
            nz=max(z+.045*(1.4 if dy and dx else 1),float(filled[j]))
            filled[j]=nz
            heapq.heappush(queue,(nz,j))
    runoff=np.clip((rain-120)/740,0,2.2)*np.clip((temp+19)/17,.08,1)
    runoff*=np.where(dry_basin,.17,1)
    flow=(weights*runoff).ravel()
    half_loss=(dry_basin&(rain<320)).ravel()
    for i in reversed(order):
        j=parent[i]
        if j>=0: flow[j]+=flow[i]*(.92 if half_loss[i] else 1)
    def trace(threshold):
        keep=(flow>=threshold)&(parent>=0)
        upstream=np.bincount(parent[keep],minlength=H*W)
        paths=[]
        for i in np.flatnonzero(keep & (upstream!=1)):
            chain=[i]
            while parent[i]>=0:
                i=parent[i]
                chain.append(i)
                if upstream[i]!=1: break
            if len(chain)>1:
                points=[[round(float(lon[k%W]),3),round(float(lat[k//W]),3)] for k in chain]
                if parent[i]<0:
                    y,x=divmod(i,W)
                    wet_neighbors=[(j,k%W) for j,k in ((y-1,x),(y+1,x),(y,x-1),(y,x+1))
                                   if 0<=j<H and not land[j,k%W]]
                    if wet_neighbors:
                        j,k=min(wet_neighbors,key=lambda cell:height[cell])
                        delta=(lon[k]-lon[x]+180)%360-180
                        points.append([round(float((lon[x]+delta*.5+180)%360-180),5),
                                       round(float((lat[y]+lat[j])*.5),5)])
                paths.append(points)
        return paths
    return flow.reshape(H,W),trace(67),trace(275),parent
flow,rivers,major,flow_parent=drainage()
# Settlement anchors are editorial search regions. The actual sites are selected
# for viable temperatures, slope, water and access to a shore or drainage.
realms=[
 ["Veirnith","City-state","#d19a5d","The old floodplain city commands the inner sound. Its water and air systems tie neighboring districts to the capital, and chartered road towns keep the long southern approach open as far as Esrath."],
 ["Ashal Reach","Lake and watershed league","#d4785c","Varesh is the Ashal Reach’s lightward stronghold. Shore towns, upland water users and historic caravan posts share a single lake charter."],
 ["Thesiri Basin","River compact","#88ab8c","Floodplain towns govern the basin jointly. Seasonal releases and grain traffic give the headwater councils leverage."],
 ["Nareth Uplands","Terraced communes","#b39b72","Terraces and spring lines carry settlement into difficult relief. Pass communities bargain collectively for rail access."],
 ["Eshvar Sound","Maritime federation","#78acaa","Sheltered harbors trade dried food, salt and glass. Port councils control sea passage and compete over quarantine rules."],
 ["Keth Marches","Heat-rights confederacy","#92aac1","Cold-margin communities pool heat, stores and tunnel upkeep. Keth Avar and Avar Quays share a port authority linking the Outer Sea routes and the Varan portage to Veirnith."],
 ["Orresh Coil","Coastal republic","#a49ac9","A chain of harbors faces the belt from across the ocean. Its navigators keep old migration bearings in ordinary speech."],
 ["Ruveth Corridor","Rail compact","#ba8e9d","A string of refuges grew into control points on a longitudinal trade route. Old transit rights survive as political enclaves, and the compact’s cold-side depots reach as far as Velan Iceworks."],
 ["Ildren Shoals","Island assemblies","#74aa99","Soundings, pilotage and sheltered anchorages matter more than land area. Port dialects overlap across the straits."],
 ["Sovar Shelf","Industrial charter","#bf8863","Shallow ores and a navigable shelf support workshops and port services. Older communities dispute industrial water rights."],
 ["Dareth Highlands","Utility districts","#8597b3","Settlement depends on a deep geothermal field in the frozen highlands. The Old Spring Court adjudicates heat shares, and the freight benches share repair crews and stored fuel."],
 ["Vesh Coast","Pass-and-port councils","#c7ae79","Cross-belt routes meet deepwater anchorages. Inland valleys and coastal councils share little beyond tariff agreements."],
 ["Veyr Water Compact","Cistern and right-of-way league","#c4a174","A chain of well councils grew where the old road turned lightward around the open Outer Sea. Crossing and water rights survive across its thin, discontinuous territory."],
 ["Varan Shelf Commons","Ice-harbor commons","#87bada","Shore fisheries and wind power support a chain of darkward settlements. Access rights attach to safe approaches and maintained shelters."],
 ["Orresh Icegate League","Ice transport and fishing league","#94afcc","Coastal councils maintain access to the grounded shelf and trade preserved fish with the lagoon cities. Ice routes and open-water routes have different operators."]
]
spec=[
 # name, preferred lon, lat, realm, type, description
 ["Veirnith",19,18,0,"seat","Largest city on Silt, a megalopolis on the illuminated edge of the terminator. About 2,100 years ago it became the first city to stay through a complete swing, when its charter joined three earlier settlements. Their successors held a difficult boundary by linking reservoirs, terraces, drains and ventilation. The city survey follows those systems into the buried districts."],
 ["Esrath",6,4,0,"town","Upland junction on the Esrath road. A stone-lined channel diverts the rare flash floods around the town, and the old diversion corridor still fixes the edge of the modern district."],
 ["Havreth",21,28,0,"town","Upstream release town that has kept the spring basins since the early gatherings. Water here feeds Veirnith under a negotiated release schedule, which gives the town leverage over a much larger city. A landing below the basins keeps a ferry link around the head of the sound."],
 ["Varesh",*varesh_geo(*FEATURES[0][1:3]),1,"seat","Deep-lightward capital on the largest freshwater lake in Silt. Founders sought land and water outside the crowded belt. The city became an inland food and water market."],
 ["Varesh Gate",14.58,-18.90,1,"town","Belt-side watering and transfer point on the old Eshvar–Ruveth road. The later inland expedition departed from here."],
 ["Upper Varesh",2.34,-10.98,1,"town","Old lightward water market and caravan depot between the belt and the inland Varesh settlements."],
 ["Seln Wells",*varesh_geo(-130,-250),1,"town","Wells tap the apron aquifer on the open basin floor, the hottest stage of the inland road. Depots and repair shops work from cellars and shaded yards, and crews push on to the shadow of the lake."],
 ["Ashal Var",7,-20,1,"town","An old Ashal foothold at the usable warm edge of the Twilight Belt. The orchard and waterworks town supplied households that later founded settlements farther lightward."],
 ["Thesir",15,-30,2,"seat","Controls a low crossing and the lower-basin spoil banks. River access links farming districts to the coast."],
 ["Meresh",23,-23,2,"town","Raised granaries and a gauge house overlook the upper basin. Its council audits the releases that leave the Meresh headwaters."],
 ["Irith",32,-28,2,"town","A river assembly meets at the first all-weather crossing beyond the lower floodplain."],
 ["Nareth",12,46,3,"seat","Pass town above the humid lowlands. Habitation follows springs and wind-sheltered slopes."],
 ["Rashen",16,53,3,"town","Island harbor off the Nareth coast. Pilots and repair crews serve the ferry lane to Keth Landing."],
 ["Tavren",13,35,3,"town","Secondary market and ferry city below the old assembly terraces. Clay quay workshops build and repair boats, and the upper neighborhood keeps an abandoned stair intake."],
 ["Eshvar",34,-51,4,"seat","A deep sound offers storm shelter. Pilotage and fisheries support a federation of docks and service towns."],
 ["Shelen",22,-51,4,"town","Fishery and staging harbor at the end of the coast road."],
 ["Varethi",43,-55,4,"town","Outer pilot station with a repair yard on the protected shore."],
 ["Keth Avar",21.78,39.06,5,"seat","The old spring and storehouse city occupies the benches behind a sheltered cove. Ocean cargo clears customs here after coming in through Keth Landing. Avar Quays handles the Inner Sea crossing to Veirnith."],
 ["Nereth",30,28,5,"town","Cold-shore city grown around heat distribution, sidings and repair yards on the Inner Sound Line. Reservoir roads survive as property lines, and thermal pipes run beside the early embankment."],
 ["Khiren",47,50,5,"town","Small offshore coldward station. Its sea link to Keth Landing carries crews and stores. Mainland traffic for the ice stores goes through Khiren Relay."],
 ["Orresh",-148,10,6,"seat","Lagoon city at the second major stretch of the Twilight Belt. Local boats serve the lagoon, and the overland route to Ashren reaches the open sea."],
 ["Tharel",-155,0,6,"town","An inland junction on the original Sovar railway. Farm and lagoon freight turns off here for Ternbank and the newer Ruveth ferry terminal."],
 ["Ashren",-142,25,6,"town","A low saddle connects coastal storehouses with communities farther around the belt."],
 ["Ruveth",-159,-24,7,"seat","Mainland rail junction in a dry gap through the high ground. Ground that Ruveth Bay floods in its high-water season confined the old approaches to a few firm crossings."],
 ["Iresh",-156,-33,7,"town","Rail relay and grain stop where the old route rises out of the headwater basin."],
 ["Velan",-166,-45,7,"town","An old rail relay now handles trains for Serev and the ocean crossing to Eshvar. Former embankments survive above the modern line."],
 ["Ildren",-172,51,8,"seat","Assembly port grouping several protected anchorages. Its old beacons still fix channel rights."],
 ["Hesh",-156,56,8,"town","Protected anchorage on the northern migration route. Repair and salvage are major trades."],
 ["Sovar",-146.7,-15.106,9,"seat","A gentler coastal shelf supports processing plants and a freight route inland."],
 ["Erevan",-123,-28,9,"town","Quarry and manufacturing settlement tied to the shelf government by rail."],
 ["Dareth",107,-48,10,"seat","Deep-darkward town where a dependable geothermal field made permanent heated housing and workshops possible. Repair, cold storage and heat services pay for supplies hauled over land and ice."],
 ["Kelvar",111,-48,10,"town","Small darkward repair settlement supplied by stored food and imported fuel."],
 ["Vesh",-124.38,65.146,11,"seat","High-latitude junction where the coast turns into a reliable route across the belt."],
 ["Arven",-125.46,62.1,11,"town","Old pass-and-port camp with a shared customs station."],
]
harbor_sites=[
 ['Avar Quays',21.06,37.98,5,'town','Rail from Keth Avar meets the Veirnith ferry at the sheltered West Berth. On ordinary holds the berth office rebooks through passengers and buys beds for those stranded through a sleep watch. The town opens reserve waiting rooms when weather closes the harbor.'],
 ['Keth Landing',23.22,38.34,5,'town','The outer approach to Keth Avar. Deepwater berths, bonded yards and rail loading occupy the exposed sea side, with a weather station governing arrivals at the docks.'],
 ['Ternbank',-157.5,-7.5,6,'town','A service and housing town between inland Tharel and its harbor. It keeps the ferry’s rail approaches and gathers farm freight for the coast.'],
 ['Tharel Harbor',-159.5,-11.5,6,'town','A sheltered loading port on Ruveth Bay, east of inland Tharel on the belt chart. Roll-on ferries carry trailers, passengers and coastal freight across the bay.'],
 ['Ruveth Quays',-159.5,-27.5,7,'town','Mainland ferry terminal and sorting yards for Ruveth Bay. The new quays were built on the rail side, where freight can reach Ruveth without detouring through the old landing.'],
 ['Serev',-155.5,-60.5,7,'town','The counterpart to Eshvar across the ocean at the chart seam. Serev’s sheltered entrance, reliable runoff and rail connection through Velan made an old pilot stop into a major ocean port.'],
]
spec.extend(harbor_sites)
surveyed_harbors={s[0] for s in harbor_sites}
dist_coast=nd.distance_transform_edt(land)*40
slope=np.hypot(gx,gy)
port_names={"Veirnith","Eshvar","Shelen","Varethi","Orresh","Tharel","Ildren","Hesh","Sovar","Vesh"}
navigation_distance=nd.distance_transform_edt(~liquid)*40
shade_distance=nd.distance_transform_edt(~shadow)*40
shade_access=np.exp(-(shade_distance/145)**2)
cliff_access=nd.distance_transform_edt(~cliff_search)*40
# Coarse grid access distinguishes the Ruveth mainland from a nearby island.
grid_j=np.clip(((np.arange(180)+.5)/180*H).astype(int),0,H-1)
grid_i=((np.arange(360)+.5)/360*W).astype(int)%W
coarse_land_set=land[np.ix_(grid_j,grid_i)]
connected, _=nd.label(coarse_land_set,structure=np.ones((3,3)))
is_on_trunk=connected==np.bincount(connected.ravel())[1:].argmax()+1
main_walk=is_on_trunk[np.clip(((90-P)/180*180).astype(int),0,179),((L+180)/360*360).astype(int)%360]
sites=[]
for name,x,y,realm,rank,description in spec:
    if name=='Dareth': x,y=float(lon[rx]),float(lat[ry])
    if name=='Kelvar': x,y=float(lon[rx])+4,float(lat[ry])-2
    coslat=max(.32,np.cos(np.radians(y)))
    dist=np.hypot(((L-x+180)%360-180)*coslat,P-y)
    desire=np.abs(temp-(6 if realm in (5,10) else 14))
    coast=np.minimum(navigation_distance/135,12) if name in port_names else np.minimum(dist_coast/190,5)
    bonus=np.minimum(5,np.log1p(flow)/2)
    historic_cold = realm in (5,10)
    score=dist*.72+desire*(.33 if name=='Veirnith' else .19)+slope*.058+coast-bonus-rain/740-shade_access*(11 if name=='Veirnith' else 4.2)
    if name=='Veirnith':
        # A lightward-facing, normally clouded site near a river or tidal reach.
        score += .34*np.abs(stellar-1.15)+.36*np.maximum(0,-stellar)+navigation_distance/280
    score+=np.where(land,0,1000)+np.where((temp>-15 if historic_cold else temp>-9)&(temp<38),0,38)
    if name in port_names:
        score+=np.maximum(0,90-rain)/90
    if name=='Dareth':score+=refuge_distance*.72+np.maximum(0,stellar+21)*3
    if name=='Ruveth':score+=np.where(main_walk,0,1000)
    # Vesh, Arven and Sovar keep their surveyed harbors; their satellite towns are laid out around them.
    surveyed=name in ('Varesh','Seln Wells','Keth Avar','Vesh','Arven','Sovar') or name in surveyed_harbors
    if surveyed: score+=dist*200
    for other in sites:
        local=np.hypot(((L-other['lon']+180)%360-180)*coslat,P-other['lat'])
        score+=np.maximum(0,2.9-local)*17
    sy,sx=np.unravel_index(np.argmin(score),score.shape)
    local_lon,local_lat=(x,y) if surveyed else (lon[sx],lat[sy])
    sites.append(dict(name=name,lon=round(float(local_lon),3),lat=round(float(local_lat),3),
         realm=realm,kind=rank,text=description,z=LAKE_LEVEL+15 if name=='Varesh' else int(round(height[sy,sx])),
         t=27.5 if name=='Varesh' else round(float(temp[sy,sx]),1),rain=int(rain[sy,sx]), shade=name=='Varesh' or bool(shadow[sy,sx]),
         refuge=bool(shade_distance[sy,sx]<=145)))
    if name in surveyed_harbors and name!='Ternbank': sites[-1]['overview']=True
for name,x,y,kind,description in FEATURES:
    if kind!='town':continue
    lon0,lat0=varesh_geo(x,y)
    distance=np.hypot((L-lon0)*np.cos(np.radians(lat0)),P-lat0)
    sy,sx=np.unravel_index(np.argmin(np.where(land,distance,1e6)),land.shape)
    shore_temp=.8*27.5+.2*np.clip(temp[sy,sx],12,47)
    sites.append(dict(name=name,lon=round(lon0,3),lat=round(lat0,3),realm=1,kind='town',
         text=description,z=LAKE_LEVEL+25,t=round(float(shore_temp),1),rain=int(rain[sy,sx]),shade=False,refuge=True,
         form='Varesh lakeshore'))
# Small refuges are sited directly in the most useful independent pockets.
# Existing capitals can draw on nearby refuges without relocating their cores.
refuge_names=['Karreth Steps','Avern Ledge','Selven Foot','Rashe Underwall']
refuge_descriptions=[
 "A cliff cuts off direct light at the foot of the slope. Storehouses and dwellings occupy the shaded bench, with gardens on ground that still receives light.",
 "Settlement occupies a bench in the lee of a high scarp. Its freshwater works and cooler streets make it a useful relief stop along the belt.",
 "A dark-facing rise keeps direct insolation off the lower terrace. Paths link the shelter to the lighter ground used for drying and cultivation.",
 "Reservoir crews maintain a strung-out settlement below the escarpment. The approach climbs into direct light before reaching the ridge."
]
candidate=shadow & (temp>-7)&(temp<25)&(rain>180)
used=[]
for name,description in zip(refuge_names,refuge_descriptions):
    feasible=candidate.copy()
    for x,y in used:
        sep=np.hypot(((L-x+180)%360-180)*np.maximum(.25,np.cos(np.radians(y))),P-y)
        feasible &= sep>8
    if not feasible.any(): break
    proximity=np.ones_like(temp)*180
    for st in sites:
        proximity=np.minimum(proximity,np.hypot(((L-st['lon']+180)%360-180)*np.maximum(.25,np.cos(np.radians(st['lat']))),P-st['lat']))
    feasible &= proximity>1.35
    if not feasible.any(): break
    rank=rain/420+np.minimum(3,np.log1p(flow)/1.9)-np.abs(10-temp)*.13-proximity*.20
    sy,sx=np.unravel_index(np.argmax(np.where(feasible,rank,-1e8)),rank.shape)
    x,y=float(lon[sx]),float(lat[sy]); used.append((x,y))
    nearest_town=min(sites,key=lambda st:np.hypot(((x-st['lon']+180)%360-180)*max(.25,np.cos(np.radians(y))),y-st['lat']))
    sites.append(dict(name=name,lon=round(x,3),lat=round(y,3),realm=nearest_town['realm'],kind='town',
         text=description,z=int(round(height[sy,sx])),t=round(float(temp[sy,sx]),1),rain=int(rain[sy,sx]),
         shade=True,refuge=True))
# Silt.md lists Karreth Steps with Nareth's upland terraces, keeping "its own
# council and stores at the approaches": it is the Nareth communities' station
# at the eastern foot of the high ground, on the route up from the Avar cities.
for s in sites:
    if s['name']=='Karreth Steps': s['realm']=3
build_cases(sites,lon,lat,L,P,height,land,liquid,temp,rain,flow,slope,shade_access,biome,
            np.exp(-(refuge_distance/5.1)**2),main_walk)
add_dark_sites(sites,lon,lat,L,P,stellar,height,land,biome,temp,rain,slope,shade_access)
# Some entries tie a town to a particular channel, confluence or shore. Survey
# those positions from the drainage network instead of the regional search.
flat_flow=flow.ravel()
tributaries=np.flatnonzero(flow_parent>=0)
tributaries=tributaries[np.lexsort((flat_flow[tributaries],flow_parent[tributaries]))]
main_child=np.full(H*W,-1)
main_child[flow_parent[tributaries]]=tributaries   # the largest inflow wins
site_by_name={s['name']:s for s in sites}
def cell_index(x,y):
    return min(H-1,max(0,int((90-y)/180*H)))*W+int((x+180)/360*W)%W
def cell_point(i):
    y,x=divmod(int(i),W)
    return [round(float(lon[x]),3),round(float(lat[y]),3)]
def upstream(i,min_flow):
    chain=[i]
    while main_child[chain[-1]]>=0 and flat_flow[main_child[chain[-1]]]>=min_flow and len(chain)<400:
        chain.append(main_child[chain[-1]])
    return chain
def downstream(i,stop=lambda a,b:False):
    chain=[i]
    while flow_parent[chain[-1]]>=0 and not stop(chain[-1],flow_parent[chain[-1]]) and len(chain)<400:
        chain.append(flow_parent[chain[-1]])
    if flow_parent[chain[-1]]>=0: chain.append(flow_parent[chain[-1]])
    return chain
def resurvey(name,i):
    s=site_by_name[name]; y,x=divmod(int(i),W)
    s.update(lon=round(float(lon[x]),3),lat=round(float(lat[y]),3),z=int(round(height[y,x])),
             t=round(float(temp[y,x]),1),rain=int(rain[y,x]),shade=bool(shadow[y,x]),
             refuge=bool(shade_distance[y,x]<=145))
# The towns keep their surveyed sites when the climate model changes. The
# lightward wind (2026-12-01) moved enough rain to shift the regional search for
# these ten, but each surveyed site still has the water its form needs: Voren
# Basin sits on a large river, and Shelen Portage is the dry crossing.
SURVEYED_SITES={'Irith':(21.78,-32.94),'Nereth':(26.82,27.18),'Tharel':(-158.22,-2.7),'Meresh':(20.34,-26.46),
                'Upper Varesh':(2.34,-10.62),'Shelen Portage':(13.5,-54.54),
                'Senreth Crossing':(13.86,3.42),'Voren Basin':(-160.38,1.98),
                'Selven Foot':(19.98,-15.66),'Avern Ledge':(19.62,-28.26)}
for name,(x,y) in SURVEYED_SITES.items():
    resurvey(name,cell_index(x,y))
local_streams=[]
# Silt.md: at the Esrath junction "upper catchment flows and routes toward
# Veirnith intersect near flood ground". The town stood on a tributary; move it
# down to where that tributary joins the larger river, and draw the tributary.
start=cell_index(site_by_name['Esrath Confluence']['lon'],site_by_name['Esrath Confluence']['lat'])
reach=downstream(start,lambda a,b:flat_flow[b]-flat_flow[a]>25)
if len(reach)>1 and flat_flow[reach[-1]]-flat_flow[reach[-2]]>25:
    resurvey('Esrath Confluence',reach[-1])
    local_streams.append(upstream(start,12)[::-1]+reach[1:])
# Silt.md: in the Meresh headwaters "a restricted set of channels supplies
# downstream plots". The intake sits where the Irith river splits into them.
# The whole Irith river lies just past the terminator (about -1.5°), so the
# intake does too; within the yearly swing it still sees the star for part of
# each year. (Keeping it on the lit side would leave it off any river.)
# The split is where the main stem falls below half of Irith's own flow.
irith_cell=cell_index(site_by_name['Irith']['lon'],site_by_name['Irith']['lat'])
headwater=upstream(irith_cell,.5*flat_flow[irith_cell])
if len(headwater)>3:
    resurvey('Meresh Intake',headwater[-1])
    # Its channels are smaller than the drawn rivers; draw them down to Irith.
    local_streams.append(upstream(headwater[-1],12)[::-1]+headwater[::-1][1:])
# The Varan portage runs from the head of the northern inlet to Varan Hook.
head_shift=round(1.2*np.sin(INLET_HEAD/5.5))
resurvey('Inlet Watch',(INLET_HEAD+1)*W+(INLET_COLUMN+head_shift)%W)
head_cell=(INLET_HEAD+1,(INLET_COLUMN+head_shift)%W)
outer_shore=land&(np.roll(wet,1,0)|np.roll(wet,-1,0)|np.roll(wet,1,1)|np.roll(wet,-1,1))
outer_shore[:INLET_HEAD+2]=False
gap=np.hypot((np.arange(H)[:,None]-head_cell[0]),((np.arange(W)[None,:]-head_cell[1]+W//2)%W-W//2)*np.cos(np.radians(67)))
resurvey('Varan Hook',int(np.argmin(np.where(outer_shore,gap,1e9))))
# Veirnith's own stream is smaller than the drawn rivers but feeds its floodplain.
veirnith_cell=cell_index(site_by_name['Veirnith']['lon'],site_by_name['Veirnith']['lat'])
local_streams.append(upstream(veirnith_cell,6)[::-1]+downstream(veirnith_cell)[1:])
rivers.extend([cell_point(i) for i in chain] for chain in local_streams if len(chain)>2)
# Silt.md makes Havreth the upstream release town that feeds Veirnith, but the
# raw field leaves its coastal strip below the city. The surveyed terrain adds
# a ridge that climbs north from Veirnith to the Havreth spring basins. It is
# applied after climate, siting, census and routing, so the figures the text
# quotes stay put, and it fades out before the city and the shore.
def release_ridge(start=(19.98,24.66), end=(21.06,27.54), rise=330, width=.75):
    coslat=np.cos(np.radians((start[1]+end[1])/2))
    ax,ay=(end[0]-start[0])*coslat,end[1]-start[1]
    dx,dy=((L-start[0]+180)%360-180)*coslat,P-start[1]
    along=(dx*ax+dy*ay)/(ax*ax+ay*ay)
    side=np.abs(dx*ay-dy*ax)/np.hypot(ax,ay)
    ramp=np.clip((along-.12)/.88,0,1)
    ramp=ramp*ramp*(3-2*ramp)*np.exp(-np.maximum(0,along-1)**2/.08)
    return rise*ramp*np.exp(-(side/width)**2)
ridge=np.where(land,release_ridge(),0).astype(np.float32)
shown_height=height+ridge
for s in sites:
    cy=min(H-1,int((90-s['lat'])/180*H)); cx=int((s['lon']+180)/360*W)%W
    if ridge[cy,cx]>=.5: s['z']=int(round(s['z']+ridge[cy,cx]))
# Varesh is narrower than a terrain cell. Its surveyed vector defines the
# shoreline locally, while its mapped road uses the surveyed shore alignment.
navigation=Navigation(lon,lat,land|varesh_lake,liquid,ice,height,temp,rain,stellar)
survey_fields=dict(z=np.rint(shown_height).astype(int),t=np.round(temp,1),rain=rain.astype(int),shade=shadow)
for name,x,y,realm,kind,description in SHORE_TOWNS:
    index=navigation.cell(x,y)
    if not land.flat[index]:
        raise ValueError(f'Inner Sea settlement {name} must be on land')
    sites.append(dict(name=name,lon=x,lat=y,realm=realm,kind=kind,text=description,
                      refuge=bool(shade_distance.flat[index]<=145),
                      **{key:field.flat[index].item() for key,field in survey_fields.items()}))
navigation.survey(sites,survey_fields)
# The Thesir quays snap to their ice edge above. Keep Meresh Outer Lead on its
# own stretch of coast instead of beside them.
tiq,mol=site_by_name['Thesir Ice Quays'],site_by_name['Meresh Outer Lead']
cos_mol=np.cos(np.radians(mol['lat']))
if np.hypot(((mol['lon']-tiq['lon']+180)%360-180)*cos_mol,mol['lat']-tiq['lat'])<1.2:
    apart=np.hypot(((L-tiq['lon']+180)%360-180)*cos_mol,P-tiq['lat'])
    here=np.hypot(((L-mol['lon']+180)%360-180)*cos_mol,P-mol['lat'])
    cold_shore=land&nd.maximum_filter(liquid|ice,3,mode=('nearest','wrap'))
    resurvey('Meresh Outer Lead',int(np.argmin(np.where(cold_shore&(apart>1.4),here,1e9))))
for s in sites:
    if s['name'] in SHORE_ROLES:
        s['overview']=True
seat=[s for s in sites if s['kind']=='seat']

# Coarser routing graph, with costs measured along the sphere.
GW,GH=360,180
glon=np.arange(GW)+.5-180
glat=89.5-np.arange(GH)
GY,GX=np.indices((GH,GW))
grid_y=np.clip(((90-glat)/180*H).astype(int),0,H-1)
grid_x=((glon+180)/360*W).astype(int)%W
def coarse(a): return a[np.ix_(grid_y,grid_x)]
cland=coarse(land)
cnavigable=coarse(liquid)
ch=coarse(height); ct=coarse(temp); cr=coarse(rain)
cb=coarse(biome); ca=coarse(stellar)
ice_travel=(cb==1)&(ch>-1600)
def graph(mode):
    src=[]; dst=[]; costs=[]
    for dy,dx in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)]:
        ny=(GY+dy).clip(0,GH-1); nx=(GX+dx)%GW
        allowed=ny!=GY if dy else np.ones_like(GY,dtype=bool)
        island=cland & cland[ny,nx]; ocean=~cland & ~cland[ny,nx]
        steep=np.abs(ch-ch[ny,nx])
        step=np.hypot(dy,dx*np.cos(np.radians(glat[:,None]+dy*.5)))
        discomfort=(np.maximum(0,-6-ct)+np.maximum(0,ct-27))*.052
        if mode=='ocean':
            allowed &= cnavigable & cnavigable[ny,nx]
            cost=step*(1+np.maximum(0,-8-ct)*.15)
        else:
            cost=step*(1+steep/660+discomfort+np.where(island,0,np.where(ocean,7,13)))
            if mode=='land':
                allowed &= island
            else:
                access=cland|cnavigable|ice_travel
                allowed &= access & access[ny,nx]
                shelf=(cland|ice_travel)&(cland[ny,nx]|ice_travel[ny,nx])
                cost=np.where(shelf&~island,step*(3+steep/850+discomfort),cost)
        src.extend((GY*GW+GX)[allowed]); dst.extend((ny*GW+nx)[allowed]); costs.extend(cost[allowed])
    return coo_matrix((costs,(src,dst)),shape=(GW*GH,GW*GH)).tocsr()
land_graph=graph('land')
marine_graph=graph('ocean')
from scipy.sparse.csgraph import connected_components
_,ocean_ids=connected_components(marine_graph,directed=False)
ocean_sizes=np.bincount(ocean_ids)
open_ocean=cnavigable & (ocean_sizes[ocean_ids].reshape(GH,GW)>5)
def node(x,y, target=None):
    ix=int(np.floor(x+180))%GW; iy=max(0,min(GH-1,int(np.floor(90-y))))
    valid=cland if target else open_ocean
    if target is None or valid[iy,ix]: return iy*GW+ix
    dy,dx=np.where(valid)
    best=np.argmin((dy-iy)**2+((((dx-ix+GW//2)%GW)-GW//2)*max(.25,np.cos(np.radians(y))))**2)
    return int(dy[best]*GW+dx[best])
def cellpoint(i):
    iy,ix=divmod(int(i),GW)
    return [float(glon[ix]),float(glat[iy])]
cost_to_seat=dijkstra(land_graph,indices=np.array([node(s['lon'],s['lat'],True) for s in seat]))
# City-state jurisdiction stops near its core. Other seats can still claim
# reachable hinterland beyond it. Cold settlements have shorter service ranges.
reach=[10,32,37,30,36,31,35,40,30,35,13,32,45,22,23]
for i,s in enumerate(seat):
    limit=reach[s['realm']]
    cost_to_seat[i,cost_to_seat[i]>limit]=np.inf
best_seat=np.argmin(cost_to_seat,axis=0)
owner=np.array([s['realm'] for s in seat])[best_seat]
owner[(~np.isfinite(np.min(cost_to_seat,axis=0)))|((ct.ravel()<-22)&~np.isin(owner,[10,13,14]))|(ct.ravel()>42)]=-1
realmap=owner.reshape(GH,GW)
# Small islands belong to their own treaty port networks, not a mainland polygon.
for s in sites:
    if s.get('form')!='Island and landing': continue
    start=node(s['lon'],s['lat'],True)
    island_access=dijkstra(land_graph,indices=start)
    patch=np.isfinite(island_access)&(island_access<9)
    realmap.ravel()[patch]=s['realm']
rail=[]; marine=[]; migration=[]
site={s['name']:s for s in sites}
def traced(names, output, mode):
    for a,b in zip(names,names[1:]):
        aa=site[a]; bb=site[b]
        name=f'{a} · {b}'
        cache_key=(mode,a,b)
        if cache_key in navigation.connections:
            route=navigation.connections[cache_key]
            if route:output.append(dict(route))
            continue
        surveyed=shore_route(aa,bb) if mode!='ocean' else None
        if surveyed:
            route=dict(points=surveyed)
        elif mode=='ocean':
            route=navigation.ocean_route(aa,bb)
        else:
            points=navigation.surface_route(mode,[aa['lon'],aa['lat']],[bb['lon'],bb['lat']])
            route=dict(points=points) if points else None
        if route:
            route['name']=name
            output.append(dict(route))
        navigation.connections[cache_key]=route
for chain in [
 ['Nareth','Tavren','Veirnith','Esrath','Varesh Gate','Ashal Var','Thesir','Meresh','Irith'],
 ['Veirnith','Havreth','Nereth','Keth Avar'],
 ['Eshvar','Shelen'],['Ashren','Orresh','Tharel'],['Ruveth','Iresh','Velan'],
 ['Sovar','Erevan'],['Vesh','Arven'],['Dareth','Kelvar'],['Ildren','Hesh'],
 ['Varesh Gate','Upper Varesh','Seln Wells','Varesh'],['Westwater','Varesh','East Spill'],
 ['Esrath Confluence','Senreth Crossing'],['Orresh','Voren Basin'],['Sovar','Tharven Quays'],
 ['Veyr Wells','Rim Steps','Twin Cisterns','Sarn Exchange','High Vesh Wells','Vesh Rain Stair'],
 ['Esrath Confluence','Veirnith','Veirnith Outer Quays'],['Orresh','Orresh Transshipment','Ashren'],*SHORE_RAIL]:
    traced(chain,rail,'land')
for chain in [['Veirnith','Havreth','Tavren','Nereth'],['Sovar','Ruveth','Iresh'],
              ['Ashren','Ildren','Vesh'],['Eshvar','Shelen','Varethi'],['Thesir','Irith'],
              ['Rashen','Keth Landing','Khiren'],*SHORE_SHIPPING]:
    traced(chain,marine,'ocean')
dark_routes=[]
for chain in [
 ['Thesir','Thesir Ice Quays','Meresh Outer Lead'],
 ['Ashal Icefoot','Rashe Underwall'],['Selven Foot','Selven Sound'],
 ['Nereth','Lower Nereth'],['Khiren Relay','Khiren Ice Stores'],
 ['Varan Hook','Sarn Coldbank','Varan Iceharbor','Varan Outer Stores'],
 ['Mareth South Banks','Orresh Icegate','Tharel Drift Station','Tharel'],
 ['Velan','Velan Iceworks'],['Kelvar','Dareth','Dareth Outer Bench']]:
    traced(chain,dark_routes,'ice')
for chain in [['Tavren','Havreth','Veirnith','Varesh Gate','Thesir','Shelen'],
 ['Ildren','Hesh','Ashren','Orresh','Tharel','Ruveth','Iresh','Velan'],['Nereth','Keth Avar','Khiren']]:
    traced(chain,migration,'travel')
for name in refuge_names:
    if name not in site: continue
    refuge=site[name]
    x,y=refuge['lon'],refuge['lat']
    nearby=sorted((s for s in sites if s['name'] not in refuge_names),
        key=lambda s:np.hypot(((s['lon']-x+180)%360-180)*max(.25,np.cos(np.radians(y))),s['lat']-y))
    for destination in nearby[:4]:
        old_count=len(migration)
        traced([destination['name'],name],migration,'travel')
        if len(migration)>old_count: break

# Each extant corridor is traced through explicit stopping places. The
# continuous-belt model is a later reconstruction, not one prehistoric trip.
journey_specs=[
 ("eshvar","Eshvar to Keth Avar","foot",
  ["Eshvar","Shelen","Shelen Portage","Lower Thesiri Fan","Thesir","Meresh Intake","Varesh Gate","Ashal Shade Market","Esrath Confluence","Veirnith","Havreth","Tavren","Keth Avar"],
  "Mobility concentrated at water, fords and supply benches. Later cities inherited sites already used to divide a long journey into manageable legs."),
 ("rim","Lightward detour","rim",
  ["Keth Avar","Nareth Gate","Salt Gate","Veyr Wells","Rim Steps","Twin Cisterns","Sarn Exchange","High Vesh Wells","Vesh","Vesh Rain Stair","Hesh Causeway","Ashren Toll","Ashren","Orresh Transshipment","Orresh"],
  "Beyond Keth Avar the open sea cuts across the belt. Families on foot turn lightward, where heat makes wells essential but the ground is less hostile than the darkward ice. Repeated use leaves a chain of towns around water and passes."),
 ("islands","Darkward island passage","ocean",
  ["Keth Avar","Keth Landing","Varan Hook","Inlet Watch","Sethri Skerries","Mareth Roadstead","Ildren Beacon Port","Ildren","Ashren","Orresh Transshipment","Orresh"],
  "Later crews use headlands, coldward skerries and the Ildren harbor network. Offshore legs still demand seagoing boats and stored water. At Ashren, cargo changes mode for the lagoon capital of Orresh."),
 ("ruveth","Orresh to Ruveth","foot",
  ["Orresh","Tharel","Sovar Salt Road","Ruveth Narrows","Ruveth","Iresh Store Banks"],
  "The coast and broken basin floors push travelers onto a few firm approaches. Repeated use gives ford keepers and storehouse towns influence well beyond the land they farm."),
 ("return","Ruveth to Eshvar","rim",
  ["Ruveth","Outer Ruveth Bench","Varren High Camp","Tirresh","Eshvar Outer Well","Eshvar Cut","Eshvar"],
  "The road closes the circuit across the seam. Wells on the hot benches alternate with shaded salt troughs that run down to the sea, and Tirresh grew in the largest of them, the Varren Cut. Later surveyors could establish that the two ends of their charts described the same country."),
 ("varesh","Varesh inland road","foot",
  ["Varesh Gate","Upper Varesh","Seln Wells","Varesh"],
  "This later branch leaves the crowded migration road. Reliable water and room to settle in the scarp’s lee justify a long, exposed crossing. Wells and freight depots break it into stages.")
]
def angular_distance(a,b):
    l,p=np.radians(a); m,q=np.radians(b)
    t=np.sin((q-p)/2)**2+np.cos(p)*np.cos(q)*np.sin((m-l)/2)**2
    return 2*RADIUS*np.arcsin(np.sqrt(min(1,max(0,t))))

# Silt.md, "Circuits and paired roads": the eight long occupations of a circuit.
# The first circuits keep to the lightward land road; once the sea passage opens,
# its outfitting port Keth Avar and the harbor of Ildren replace Veyr Wells and Vesh.
CIRCUIT_STAYS={
 "land":["Eshvar","Thesir","Veirnith","Veyr Wells","Vesh","Orresh","Ruveth","Tirresh"],
 "sea":["Eshvar","Thesir","Veirnith","Keth Avar","Ildren","Orresh","Ruveth","Tirresh"],
}
journeys=[]
for key,title,mode,names,description in journey_specs:
    legs=[]
    missing=[]
    for a,b in zip(names,names[1:]):
        if a not in site or b not in site: missing.append([a,b]);continue
        transport=mode
        if key=='islands':
            if a in ('Keth Avar','Varan Hook','Ildren Beacon Port'): transport='foot'
            if a in ('Ashren','Orresh Transshipment'): transport='foot'
        traced([a,b],legs,transport)
        if legs and legs[-1]['name']==f'{a} · {b}':
            record=legs[-1]
            record['mode']='sea' if transport=='ocean' else 'foot'
            record['km']=round(sum(angular_distance(x,y) for x,y in zip(record['points'],record['points'][1:])))
        else: missing.append([a,b])
    journeys.append(dict(id=key,name=title,stops=[n for n in names if n in site],text=description,legs=legs,missing=missing,
                         length=sum(part['km'] for part in legs)))

# Add missing trunk links to the modern transport network and reuse routes
# already mapped elsewhere in the atlas.
roads=[]
corridor_networks={'rail':(rail,'land'),'shipping':(marine,'ocean'),'road':(roads,'rim')}
corridors=[]
for spec in CORRIDORS:
    legs=[]
    stops=[]
    runs=spec['runs']
    for index,(mode,names) in enumerate(runs+spec.get('branch',[])):
        routes,graph_mode=corridor_networks[mode]
        stops.extend(name for name in names if name not in stops)
        for a,b in zip(names,names[1:]):
            forward=f'{a} · {b}'
            reverse=f'{b} · {a}'
            route=next((r for r in routes if r['name'] in (forward,reverse)),None)
            if route is None:
                size=len(routes)
                traced([a,b],routes,graph_mode)
                if len(routes)==size:
                    raise ValueError(f'No {mode} connection on {spec["name"]}: {forward}')
                route=routes[-1]
            points=route['points'] if route['name']==forward else route['points'][::-1]
            km=round(sum(angular_distance(p,q) for p,q in zip(points,points[1:])))
            leg=dict(name=forward,mode=mode,points=points,km=km,branch=index>=len(runs))
            if 'docks' in route:
                leg['docks']=route['docks'] if route['name']==forward else route['docks'][::-1]
                leg['approaches']=route['approaches']
            legs.append(leg)
    corridors.append(dict({('branchLabel' if key=='branch_label' else key):value for key,value in spec.items() if key not in ('runs','branch')},
                          stops=stops,legs=legs,length=sum(leg['km'] for leg in legs if not leg['branch'])))

pilgrimage=[]
for mode,places in [('foot',['Havreth','Avedh Ford','Tavren']),
                    ('ocean',['Tavren','Salen Reach']),('foot',['Salen Reach','Veirnith'])]:
    start=len(pilgrimage)
    traced(places,pilgrimage,mode)
    if len(pilgrimage)-start!=len(places)-1:
        raise ValueError(f'Missing Inner Sea pilgrimage approach: {places}')
    for route in pilgrimage[start:]:
        route['mode']='sea' if mode=='ocean' else 'foot'

# Repeated passage raises access to exchange and services. The occupation
# index still depends on water and terrain, with separate port catchments.
trace_grid=np.zeros((GH,GW),dtype=float)
stop_grid=np.zeros_like(trace_grid)
center_grid=np.zeros_like(trace_grid)
cold_grid=np.zeros_like(trace_grid)
warm_homelands=np.zeros_like(trace_grid)
lake_homeland=np.zeros_like(trace_grid)
central_hubs=np.zeros_like(trace_grid)
heritage=[np.zeros_like(trace_grid),np.zeros_like(trace_grid)]
for journey in journeys:
    # The road across the seam carries the circuit like the Eshvar road at its other end.
    traffic={'eshvar':1.5,'rim':2.45,'islands':1.15,'ruveth':1.65,'return':1.5,'varesh':.54}[journey['id']]
    for leg in journey['legs']:
        if leg['mode']=='sea': continue
        for x,y in leg['points']:
            trace_grid.flat[node(x,y)]+=traffic
    for name in journey['stops']:
        s=site[name]
        stop_grid.flat[node(s['lon'],s['lat'])]+=traffic
for s in sites:
    factor=2.1 if s['kind']=='seat' else .67
    factor*=4.8 if s['name']=='Veirnith' else .52 if s['name'].startswith(('Dareth','Kelvar')) else 1
    memberships=[j['id'] for j in journeys if s['name'] in j['stops']]
    s['corridors']=memberships
    if s['name'] in SHORE_PLACES:
        index=node(s['lon'],s['lat'],True)
        stop_grid.flat[index]+=.45
        if s['name'] in SHORE_ROLES: factor*=1.35
    index=node(s['lon'],s['lat'],True)
    if s['name'] in CENTRAL_HUBS:
        factor*=1.75
        central_hubs.flat[index]+=1.2 if s['kind']=='seat' else .9
        s['overview']=True
    if s['name'] in ('Ashal Var','Keth Avar'):
        heritage[s['name']=='Keth Avar'].flat[index]+=1
        s['overview']=True
    center_grid.flat[index]+=factor
    if s.get('cold') or s['realm']==10:cold_grid.flat[index]+=s.get('support',.85)
    if s['realm']==1 and ca.flat[index]>8:warm_homelands.flat[index]+=1.0 if s['kind']=='seat' else .65
    if s['name']=='Varesh' or s.get('form')=='Varesh lakeshore':
        lake_homeland.flat[index]+=1.35 if s['name']=='Varesh' else .67
traffic=smooth(trace_grid,2.1)
stop_influence=smooth(stop_grid,2.4)
urban=smooth(center_grid,1.7)
cold_services=smooth(cold_grid,1.7)
cold_access=np.zeros_like(cold_grid)
for route in dark_routes:
    for x,y in route['points']:
        cold_access.flat[node(x,y)]+=.45
cold_access=smooth(cold_access,1.5)
water_capacity=np.sqrt(np.clip((cr-70)/1100,0,1))
river_access=np.clip(np.log1p(coarse(flow))/5,0,1)
comfortable=np.exp(-((ct-13)/20)**2)
viable=cland&((cb!=2)|(cold_services>.004))
score=viable*((.018+.16*comfortable*water_capacity)*np.exp(-np.maximum(ch,0)/2100))
score+=viable*((.23+.50*water_capacity+.14*river_access)*np.tanh(traffic*3.2)+stop_influence*1.7+urban*5.9)
score*=np.exp(-np.maximum(ch-1400,0)/4700)
score=np.where((cb==9)&(traffic<.017),score*.13,score)
score=np.where((ct<-16)&(urban<.015)&(cold_services<.004),score*.10,score)
score+=viable*(cold_services*9.2+cold_access*1.8)
lake_access=np.clip(smooth(lake_homeland,2.1)*36,0,1)
score+=viable*lake_access*.46
network=np.clip(smooth(central_hubs,2.2)*29,0,1)*np.exp(-((ca-1)/10)**2)
score+=viable*network*(.38+.32*water_capacity+.22*river_access)
density=np.digitize(score,[.048,.11,.23,.43,.74]).astype(np.uint8)
density=np.where(urban<.100,np.minimum(density,4),density).astype(np.uint8)
density[~viable]=0
people=np.maximum(score-.015,0)*viable
ashal_homelands=np.clip(smooth(warm_homelands,3.0)*60,0,1)
keth_homelands=np.clip(cold_services*43,0,1)
legacy=np.array([np.clip(smooth(core,1.5)*(2*np.pi*1.5**2),0,1) for core in heritage])
species,global_species=species_distribution(people,ca,ct,np.cos(np.radians(glat[:,None])),urban,
    ashal_homelands,lake_access,keth_homelands,legacy,network)
for s in sites:
    i=node(s['lon'],s['lat'],True)
    s['density']=int(density.flat[i])
    s['species']=[float(p.flat[i]) for p in species]
    iy=np.searchsorted(-lat,-s['lat']).clip(0,H-1)
    ix=np.searchsorted(lon,s['lon']).clip(0,W-1)
    s['lightwardCliffs']=bool(stellar[iy,ix]>6 and cliff_access[iy,ix]<=120)
majority=np.where(species.max(axis=0)>.5,species.argmax(axis=0)+1,4)
majority=np.where((people>.038)&cland,majority,0).astype(np.uint8)
census=settlement_estimates(sites,node,people,ca,ch,cr,coarse(flow),urban,glat,rail,marine,dark_routes,roads)
# Every town of 100,000 or more is named on the world-scale relief, population,
# civilization and majority maps, as the seats are.
for s in sites:
    if s['kind']=='town' and s['residents']>=100_000: s['overview']=True
# Local spurs and service links that settlement entries describe. The resident
# model weighs the regional network, so they are traced after the census, but
# they are drawn and counted among each place's mapped links.
for a,b,mode in [('Erevan','Erevan Ore Spur','land'),('Sovar','Sovar Salt Road','land'),
                 ('Dareth','Dareth Heat Anchor','land'),('Ildren','Ildren Beacon Port','land'),
                 ('Ashren','Ashren Freshwater Neck','land'),('Hesh','Hesh Causeway','ocean')]:
    traced([a,b],marine if mode=='ocean' else rail,mode)
mapped_links={s['name']:set() for s in sites}
for routes in (rail,marine,dark_routes,roads):
    for route in routes:
        a,b=route['name'].split(' · ')
        mapped_links[a].add(b); mapped_links[b].add(a)
for s in sites: s['connections']=len(mapped_links[s['name']])

# Anchor each named settlement to its recorded government. Populated areas
# beyond directly administered territory affiliate through the least-cost route
# to an existing jurisdiction, including sea lanes and traversable shelf ice.
for s in sites:
    realmap.flat[node(s['lon'],s['lat'],True)]=s['realm']
affiliated=(people>0)&(realmap<0)
administration=np.flatnonzero(realmap>=0)
_,_,nearest=dijkstra(graph('affiliation'),indices=administration,min_only=True,return_predecessors=True)
linked=affiliated&(nearest.reshape(realmap.shape)>=0)
realmap[linked]=realmap.ravel()[nearest[linked.ravel()]]

# A few inhabited islets can fall outside the one-degree navigation graph.
# Give each an affiliation through the nearest coastal administration.
isolated=np.flatnonzero(affiliated&(realmap<0))
if isolated.size:
    coast_admin=(realmap>=0)&np.logical_or.reduce([
        np.roll(cnavigable,1,axis=0),np.roll(cnavigable,-1,axis=0),
        np.roll(cnavigable,1,axis=1),np.roll(cnavigable,-1,axis=1)
    ])
    coastal=np.flatnonzero(coast_admin)
    positions=sphere(*np.meshgrid(glon,glat)).reshape(3,-1).T
    nearest_coast=np.argmax(positions[isolated]@positions[coastal].T,axis=1)
    realmap.flat[isolated]=realmap.ravel()[coastal[nearest_coast]]
census['civilizations']=civilization_census(sites,realmap,realms,people,species,glat,global_species)
# Spheres, languages and traditions follow travel from the settlements that
# record them, over the same graph, so they can cross political borders
# (cultures.py; Silt.md, "Peoples, languages and belief").
culture_grid,culture=build_culture(sites,realmap,realms,people,species,glat,glon,global_species,graph('affiliation'),node)

# Selected marine circulation corridors are conjectural arrows constrained to
# water. They illustrate the thermal proxy rather than define transport speeds.
currents=[]
for name,kind,waypoints in [
 ("Thesir drift","warm",[(-43,-16),(-14,-44),(16,-57),(53,-48),(70,-25)]),
 ("Ashen return","cold",[(144,44),(155,18),(150,-3),(110,-21),(79,-22)]),
 ("Hest current","warm",[(-119,18),(-95,23),(-65,43),(-56,62)]),
 ("Keth return","cold",[(119,66),(93,66),(63,57),(45,29)]),
 ("Outer shoal drift","warm",[(-154,-65),(178,-60),(154,-41),(118,-31)])]:
    path=[]
    for a,b in zip(waypoints,waypoints[1:]):
        points=navigation.trace('ocean',navigation.nearest(a,liquid),navigation.nearest(b,liquid))
        if not points: break
        path.extend(points if not path else points[1:])
    if len(path)>8: currents.append(dict(name=name,kind=kind,points=path))

marker_specs=[
 ["Buried Gardens","ruin",19,14,"Ancient terraces under Veirnith’s southern quarter. When the flood drains, the public names them the Buried Gardens. The newly exposed pressure-sealed building stands inside the lower terraces."],
 ["First Irrigation Steps","ruin",1,-20,"Abandoned terraces mark an early move away from exhausted ground."],
 ["Old Ashren Ford","ruin",-145,19,"A chain of flood-worn channels and foundation lines near a former crossing."],
 ["Varren Stores","ruin",-162,-37,"An unfinished move left goods in paired store pits along a former rail grade."],
 ["Nareth Stone Array","ruin",18,44,"Repeated shadow marks and reservoir inscriptions outlast the original settlement."],
 ["Three Banks","ruin",16,-36,"Relocation remains appear in three successive water levels."],
]
# The Measure's stations, lines and junction are built by measure.py below.
markers=[]
km_per_degree=np.pi*RADIUS/180
for name,kind,x,y,description in marker_specs:
    v=site['Veirnith']
    if name=='Buried Gardens':
        # Under the southern quarter: 13 km south and 5 km east of the centre,
        # where the city survey draws the gardens.
        x=round(v['lon']+5/(km_per_degree*np.cos(np.radians(v['lat']))),3); y=round(v['lat']-13/km_per_degree,3)
    elif name=='Nareth Stone Array':
        n=site['Nareth']; x,y=cellpoint(node(n['lon']+.9,n['lat']+.6,True))
    else:
        x,y=cellpoint(node(x,y,True))
    markers.append(dict(name=name,kind=kind,lon=x,lat=y,text=description))

# The economy: food, catch, minerals, energy, industry and freight (economy.py,
# after Silt.md, "Economy and trade"). Its named works become the Economy layer's sites.
economy_fine=dict(lon=lon,lat=lat,land=land,liquid=liquid,ice=ice,height=height,temp=temp,rain=rain,stellar=stellar,
                  flow=flow,dry_basin=dry_basin,collision=collision,arc=arc,rift=rift,windx=windx,windy=windy,varesh_lake=varesh_lake)
economy_model=build_economy(sites,realms,people,species,glat,glon,global_species,census['world'],graph('affiliation'),GW,GH,
                            ca,ct,cr,ch,cland,cb,economy_fine,rail,marine,dark_routes,corridors,navigation)
economy=economy_summary(economy_model,sites,realms,corridors,glon,glat)
resource_kind={'starlight':'energy','wind':'energy','hydro':'energy','geothermal':'energy'}
resources=[dict(name=r['name'],kind=resource_kind.get(r['kind'],r['kind']),source=r['kind'],lon=r['lon'],lat=r['lat'],
                site=r['site'],value=r['value'],unit=r['unit'],text=r['text']) for r in economy['sites']]
for d in economy['districts']:
    anchor=[site[n] for n in d['anchors']]
    resources.append(dict(name=d['name'],kind='food',source='irrigation',lon=round(float(np.mean([s['lon'] for s in anchor])),3),
                          lat=round(float(np.mean([s['lat'] for s in anchor])),3),site=d['anchors'][0],value=d['grain'],unit='Mt/yr',
                          text=d['text']+f" About {d['grain']} Mt of grain a year from {d['ha']/1e6:.1f} million irrigated hectares."))
for b in economy['biotech']:
    resources.append(dict(name=b['name'],kind='biotech',source='biotech',lon=site[b['site']]['lon'],lat=site[b['site']]['lat'],
                          site=b['site'],value=0,unit='',text=b['text']))

# Fahri belt chart: x is a full circuit along the terminator; the y-axis
# expands the stellar horizon and compresses the lightward/darkward extremes.
beta=np.radians(BELT_CENTER+(np.arange(MAP_W)+.5)/MAP_W*360-180)
vertical=1-2*(np.arange(MAP_H)+.5)/MAP_H
illum=np.sinh(vertical*np.arcsinh(BELT_STRETCH))/BELT_STRETCH
belt_cos=np.sqrt(1-illum**2)
rotated=(star[:,None,None]*illum[None,:,None]+
         along[:,None,None]*belt_cos[None,:,None]*np.cos(beta)[None,None,:])
rotated[2]+=belt_cos[:,None]*np.sin(beta)[None,:]
phi=np.arcsin(np.clip(rotated[2],-1,1));lam=np.arctan2(rotated[1],rotated[0])
mask=np.ones((MAP_H,MAP_W),dtype=bool)
iy=np.clip(((.5-phi/np.pi)*H).astype(int),0,H-1)
ix=((.5+lam/(2*np.pi))*W).astype(int)%W
pj_y=np.clip(((.5-phi/np.pi)*GH).astype(int),0,GH-1)
pj_x=((.5+lam/(2*np.pi))*GW).astype(int)%GW
def color(values,stops):
    a=np.asarray(values)
    return np.stack([np.interp(a,[p[0] for p in stops],[p[1][i] for p in stops]) for i in range(3)],axis=-1)
relief=np.where(land[...,None],
                 color(shown_height,[(0,(173,186,152)),(650,(160,174,133)),(1450,(153,147,117)),(2500,(151,116,94)),(3650,(178,158,139)),(5600,(224,217,201)),(6950,(223,217,201)),(9250,(246,240,225))]),
                 color(height,[(-7300,(14,32,45)),(-4500,(23,51,66)),(-2000,(36,74,90)),(-700,(50,100,112)),(0,(84,140,144))]))
a=np.gradient(smooth(shown_height,1.05))
shade=np.clip((a[0]*.53-a[1]*.75)*.145,-38,39)
shade+=np.clip(noise[4]*2.7+noise[5]*1.2,-7,7)
rock_heat=np.clip((stellar-9)/49,0,1)*land
relief=relief*(1-.61*rock_heat[...,None])+np.array([186,111,73])*.61*rock_heat[...,None]
salt_rock=color(height,[(-7200,(146,103,90)),(-4100,(167,114,86)),(-2100,(195,143,99)),(0,(228,186,129))])
salt_rock+= (noise[3]*5.5+noise[4]*3.5)[...,None]
relief=np.where(dry_basin[...,None],salt_rock,relief)
relief+=shade[...,None]*np.where(land[...,None],1,.36)
relief-=np.array([12,9,4])*shadow[...,None]*.72
cold=(land_ice*(.53+np.clip((-temp-14)/18,0,1)*.42)+ice*(.68+np.clip((-temp-6)/20,0,1)*.26))[...,None]
frozen_tint=np.where(ice[...,None],np.array([161,192,206]),np.array([200,217,211]))
frozen_tint=frozen_tint+np.clip(4.4*noise[2]+3.1*noise[3]+2.0*noise[4],-13,13)[...,None]
relief=relief*(1-cold)+frozen_tint*cold
clim=color(temp,[(-40,(76,101,157)),(-21,(126,163,198)),(-9,(168,202,210)),(4,(192,215,180)),(15,(218,211,149)),(29,(225,160,100)),(47,(193,96,70)),(58,(147,59,60))])
clim+=shade[...,None]*.39
clim=np.where(land[...,None],clim,clim*.68+np.array([8,22,28]))
bio_colors=np.array([[37,77,95],[101,137,159],[181,198,205],[158,151,133],[186,148,112],[195,133,99],[138,168,153],[89,134,103],[170,183,128],[205,161,112],[75,165,168]])
bio=bio_colors[biome].astype(float)+shade[...,None]*.47
bio=np.where((biome==0)[...,None],relief*.90,bio)
climate_shore=np.where(land[...,None],clim,clim*.87)
plate_palette=np.array([[88,123,130],[133,120,107],[94,125,117],[130,111,127],[136,104,91],
                        [112,128,101],[92,118,146],[147,128,95],[99,126,137],[113,126,103],
                        [122,109,129],[119,139,124],[134,110,103],[89,127,132],[129,139,124]])
geo=relief*.50+plate_palette[plate]*.50
edge_plate=(plate!=np.roll(plate,1,axis=0))|(plate!=np.roll(plate,1,axis=1))
edge_plate=nd.maximum_filter(edge_plate,size=3)
geo=np.where(edge_plate[...,None],np.where((convergence>.16)[...,None],np.array([245,164,110]),np.where((convergence<-.16)[...,None],np.array([142,210,214]),np.array([228,209,164]))),geo)
coast=land&((~np.roll(land,1,0))|(~np.roll(land,1,1))|(~np.roll(land,-1,0))|(~np.roll(land,-1,1)))
def atlas_raster(rgb, shoreline=(208,222,194), opacity=.50):
    raster=rgb[iy,ix]
    raster=np.where(coast[iy,ix,None],raster*(1-opacity)+np.array(shoreline)*opacity,raster)
    return raster
def webp(rgb):
    rgb=np.clip(rgb,0,255).astype(np.uint8)
    alpha=np.where(mask,255,0).astype(np.uint8)
    out=io.BytesIO()
    Image.fromarray(np.dstack([rgb,alpha]),'RGBA').save(out,format='WEBP',quality=92,method=4)
    return 'data:image/webp;base64,'+base64.b64encode(out.getvalue()).decode()
paint=atlas_raster(relief)
if varesh_lake.any():
    nearest_land=nd.distance_transform_edt(~land,return_distances=False,return_indices=True)
    local=varesh_lake[iy,ix]
    paint[local]=relief[nearest_land[0,iy[local],ix[local]],nearest_land[1,iy[local],ix[local]]]
pol=realmap[pj_y,pj_x]
has_pol=(pol>=0)&land[iy,ix]
pol_colors=np.array([tuple(bytes.fromhex(data[2][1:])) for data in realms])[np.maximum(pol,0)]
# The edges follow land travel friction. They are generalized political claims.
edge_pol=(pol!=np.roll(pol,1,axis=0))|(pol!=np.roll(pol,1,axis=1))
pol_strength=np.where(affiliated[pj_y,pj_x],.38,.63)[...,None]
pol_img=np.where(has_pol[...,None],paint*(1-pol_strength)+pol_colors*pol_strength,paint*.76)
pol_img=np.where((edge_pol&has_pol&~coast[iy,ix])[...,None],pol_img*.43+np.array([230,220,202])*.57,pol_img)
density_colors=np.array([[84,106,104],[100,119,102],[122,145,110],[178,165,104],[230,179,103],[255,222,142]])
model_density=density[pj_y,pj_x]
pop_img=paint*.55+density_colors[0]*.18
pop_img=np.where((land[iy,ix]&(model_density>0))[...,None],
    paint*.29+density_colors[model_density]*.71,pop_img)
raster_modes={'relief':paint,'climate':atlas_raster(climate_shore),'ecology':atlas_raster(bio),
              'tectonics':atlas_raster(geo),'political':pol_img,'population':pop_img}
for i,(key,light_color) in enumerate([
    ('central',(235,215,148)),('warmward',(240,157,98)),('darkward',(119,201,239))
]):
    weight=(species[i]*people)[pj_y,pj_x]
    strength=np.clip(np.sqrt(weight/(.36 if i==0 else .13)),0,1)*.95
    strength=np.where(land[iy,ix],strength,0)[...,None]
    faint=paint*.43+np.array([88,110,111])*.18
    raster_modes[key]=faint*(1-strength)+np.array(light_color)*strength
majority_palette=np.array([[0,0,0],[163,215,157],[243,162,97],[115,187,236],[190,179,204]])
mapped=majority[pj_y,pj_x]
coverage=(mapped>0)&land[iy,ix]
background=paint*.53+np.array([15,20,22])
strength=np.where(coverage,.68+np.minimum(4,model_density)*.044,0)[...,None]
raster_modes['majority']=background*(1-strength)+majority_palette[mapped]*strength
culture_images,dispute_overlay=culture_rasters(culture_grid,paint,pj_y,pj_x,land[iy,ix],coast[iy,ix])
raster_modes.update({'culture-'+key:value for key,value in culture_images.items()})
culture['overlay']=webp_rgba(dispute_overlay)
raster_modes.update(economy_rasters(economy_model,economy,paint,pj_y,pj_x,land[iy,ix]))
# Mask for the modeled ecological belt and a sparse wind field.
hband=nd.binary_closing(habit,iterations=2)
ix2=np.clip(ix,0,W-1); iy2=np.clip(iy,0,H-1)
belt=hband[iy2,ix2]
belt_edge=belt&~nd.binary_erosion(belt,iterations=3)
belt_img=np.dstack([np.broadcast_to(np.array([176,232,164],dtype=np.uint8),(MAP_H,MAP_W,3)),np.where(belt_edge&mask,206,np.where(belt&mask,43,0)).astype(np.uint8)])
belt_file=io.BytesIO()
Image.fromarray(belt_img,'RGBA').save(belt_file,format='WEBP',lossless=True)
shadow_file=io.BytesIO()
shadow_mask=(nd.binary_dilation(shadow,iterations=1))[iy,ix]
cliff_mask=cliff_search[iy,ix]
shadow_rgb=np.where(shadow_mask[...,None],np.array([128,225,218]),np.array([207,165,245]))
shadow_alpha=np.where(shadow_mask,194,np.where(cliff_mask,123,0)).astype(np.uint8)
shadow_img=np.dstack([shadow_rgb,shadow_alpha]).astype(np.uint8)
Image.fromarray(shadow_img,'RGBA').save(shadow_file,format='WEBP',lossless=True)
wind=[]
for la in range(-60,71,20):
    for lo in range(-165,180,30):
        yn=int((90-la)/180*H); xn=int((lo+180)/360*W)
        wind.append([lo,la,round(float(windx[yn,xn]),2),round(float(windy[yn,xn]),2)])
def slim(paths):
    # Keep junction endpoints while downsampling the 0.36° source grid.
    return [p if len(p)<7 else p[::2]+([] if len(p)%2 else [p[-1]]) for p in paths]
samples=np.stack([np.round(coarse(shown_height)/45).clip(-127,127)+128,np.round(ct).clip(-80,80)+100,
                  np.round(cr/12).clip(0,255),coarse(biome),realmap+1,
                  np.where(coarse(shadow),1,np.where(coarse(cliff_search),2,0)),density,majority,
                  *(culture_grid[k]+1 for k in ('sphere','lang1','lang2','faith1','faith2','dispute')),
                  economy_model['market']+1],axis=2).astype(np.uint8)
nav_biome=np.where(varesh_lake,8,biome).ravel()
nav_surface=nav_biome[::2]|(nav_biome[1::2]<<4)
shore_survey=build_shore_survey(sites,navigation)
shore_names=set(shore_survey['settlements'])
inner_routes=[dict(r,mode=mode) for mode,routes in [('rail',rail),('sea',marine)]
              for r in routes if all(n in shore_names for n in r['name'].split(' · '))]
for networks,routes in ((SHORE_RAIL,rail),(SHORE_SHIPPING,marine)):
    connections={r['name'] for r in routes}
    for names in networks:
        for a,b in zip(names,names[1:]):
            if f'{a} · {b}' not in connections:
                raise ValueError(f'Missing regional connection: {a} · {b}')
plate_tracks=[]
plate_names=['Ildren','Orresh','Ruveth','Hest','Burnt Basin','Ashal','Ashal Spur','Veirnith','Eshvar','Nareth','Keth','North Dark','Dareth','Outer Basin','Vesh']
for i,(lo,la) in enumerate(plate_centers):
    center=sphere(lo,la)
    tip=center+np.cross(drift[i],center)*.22
    tip/=np.linalg.norm(tip)
    plate_tracks.append([plate_names[i],lo,la,float(np.degrees(np.arctan2(tip[1],tip[0]))),float(np.degrees(np.arcsin(tip[2])))])
# Silt.md, "The annual arc, the 590-year swing and the deep change", after the
# worldbuilding reference PDF. The rendered climate is the yearly mean. The atlas
# draws the two planetary hoops (the growing-belt centre at opposite ends of the
# 590-year swing) and each town's annual star arc from these figures.
ORBIT=dict(yearDays=110.44,au=.40,eccentricity=.055,eccentricityRange=[.0425,.0556],
           obliquity=3.5,inclination=3.2,alignmentCycleYears=590,apsidalYears=1174,nodalYears=1186,
           hoop=1.2,deepChange=dict(years=[30000,100000],shift=[2,3]),tide=1.9,
           star=dict(mass=.70,luminosity=.171),giant=dict(massJupiter=2.8,au=1.0))
# The Measure: Silt.md, "The Measure and the Keepers". measure.py holds the
# 38 stations, the shelf junction, the lines and the four periods.
measure,measure_ruins=build_measure(sites,lon,lat,land,liquid,height,temp,SACRED,ORBIT['hoop'])
markers.extend(measure_ruins)
measure_report(measure)
economy_report(economy,realms)
# Veirnith: the city survey's wards, institutions and section, in veirnith.py.
veirnith_survey=build_veirnith(sites,ORBIT)
veirnith_report(veirnith_survey)
data=dict(images={key:webp(value) for key,value in raster_modes.items()},
          belt='data:image/webp;base64,'+base64.b64encode(belt_file.getvalue()).decode(),
          shadow='data:image/webp;base64,'+base64.b64encode(shadow_file.getvalue()).decode(),
          projection=dict(width=MAP_W,height=MAP_H,center=BELT_CENTER,stretch=BELT_STRETCH,star=STAR_LON),
          sites=sites,realms=realms,markers=markers,resources=resources,river=slim(rivers),majorRiver=slim(major),rail=rail,shipping=marine,
          migrations=migration,journeys=journeys,corridors=corridors,currents=currents,wind=wind,plates=plate_tracks,
          innerSea=dict(places={name:dict(landmark=landmark,phase=phase,text=description)
                               for name,(landmark,phase,description) in SHORE_PLACES.items()},
                        phases=SHORE_PHASES,pilgrimage=pilgrimage,routes=inner_routes,
                        journeys=build_journeys(inner_routes,RADIUS),**shore_survey),
          darkRoutes=dark_routes,demography=dict(zip(('central','warmward','darkward'),map(float,global_species))),varesh=varesh_survey(),veirnith=veirnith_survey,census=census,
          navigation=dict(width=W,height=H,surface=base64.b64encode(nav_surface.tobytes()).decode()),
          sample=base64.b64encode(samples.tobytes()).decode(),sampleChannels=int(samples.shape[2]),culture=culture,measure=measure,economy=economy,area=float(weights[wet].sum()/weights.sum()),liquid=float(weights[liquid].sum()/weights.sum()),
          seaIce=float(weights[ice].sum()/weights.sum()),dry=float(weights[dry_basin].sum()/weights.sum()),
          warmOcean=float(weights[liquid & (stellar>0)].sum()/weights.sum()),openSeaMaxStellar=float(stellar[liquid].max()),shadowCells=int(shadow.sum()),
          cliffCandidateCells=int(cliff_search.sum()),cliffAltitude=[float(stellar[cliff_search].min()),float(stellar[cliff_search].max())],
          high=int(height.max()),deep=int(height.min()),orbit=ORBIT,circuitStays=CIRCUIT_STAYS)
(ROOT/'planet.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
Image.fromarray(np.clip(paint,0,255).astype('uint8')).resize((1000,500)).save(ROOT/'terrain-check.png')
print(f'Water {data["area"]:.3%}; {len(sites)} sites; {len(rail)} land routes; {len(marine)} sea routes; {len(migration)} historical links; {len(major)} major drainage segments')
print('Veirnith:',site['Veirnith'])
print('Settlements:',[(s['name'],s['lon'],s['lat']) for s in seat])
print('Migration:',[(j['name'],len(j['legs']),j['missing']) for j in journeys])
print('Fahri species:',global_species,'Darkward settlements:',len([s for s in sites if s.get('cold')]),'Cold routes:',len(dark_routes))
culture_report(culture,realms)
print('Political affiliation:',int(linked.sum()),'routed inhabited grid cells;',isolated.size,'coastal affiliations')
print('Population estimates:',[(s['name'],s['residents'],[round(p*100) for p in s['species']]) for s in sites if s['kind']=='seat' or s['name'] in CENTRAL_HUBS|{'Ashal Var'}])


