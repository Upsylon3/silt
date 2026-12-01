from pathlib import Path
import base64, heapq, io, json, math, sys
sys.path.insert(0, str(Path(__file__).parent/'deps'))
import numpy as np
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image

ROOT = Path(__file__).resolve().parent
RADIUS = 6200
W,H = 1000,500
MAP_W,MAP_H = 2400,1200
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
sea=area_quantile(crust,.61)
land=crust>=sea

plate_centers=[(-140,64),(-145,0),(-159,-52),(-91,-7),(-66,-62),(-50,48),(-29,-17),
               (18,17),(47,-43),(62,62),(105,10),(132,56),(126,-48),(173,-12),(8,82)]
plate_xyz=np.stack([sphere(*point) for point in plate_centers])
drift=rng.normal(0,.55,(len(plate_centers),3))
affinity=np.einsum('ij,jkl->ikl',plate_xyz,xyz)
nearest=np.argsort(affinity,axis=0)[-2:]
plate,adjacent=nearest[1],nearest[0]
margin=np.take_along_axis(affinity,nearest,axis=0)
gap=margin[1]-margin[0]
normal=plate_xyz[adjacent]-plate_xyz[plate]
normal/=np.linalg.norm(normal,axis=2,keepdims=True)
convergence=np.sum(np.cross(drift[plate]-drift[adjacent],xyz.transpose(1,2,0))*normal,axis=2)
tectonic=np.exp(-(gap/.064)**2)
ridge=tectonic*np.clip(.4+convergence,0,1.5)*(0.70+0.39*noise[2])
# Interior variations stay subordinate to plate-driven uplift and rock age.
uplift=95+2550*np.maximum(crust-sea,0)**.86+3400*np.maximum(ridge,0)*(0.35+np.clip((crust-sea)*2,0,.65))
uplift+=np.maximum(0,noise[1]+.15)*np.maximum(crust-sea,0)*2300
uplift+=np.maximum(crust-sea,0)*(510*noise[3]+260*noise[4])
depth=-np.maximum(0,sea-crust)**.7*7400+900*tectonic*np.maximum(-convergence,.05)
height=np.where(land,np.maximum(12,uplift),np.minimum(-8,depth))
height=np.clip(height,-7300,7100).astype(np.float32)
light=np.einsum('i,ijk->jk',sphere(-70,0),xyz)
angle=np.degrees(np.arccos(np.clip(light,-1,1)))
# A bounded energy-balance proxy. Ocean thermal smoothing and shaped circulation
# perturb the insolation field. Precipitation follows evaporation, onshore fetch and relief.
sea_neighbors=smooth((~land).astype(float),12)
air= 9+40*np.tanh(light*1.48)+6*np.tanh(light*4)
warm_current=(5.8*np.sin(np.radians(P*2.4+L*.65))+2.7*np.sin(np.radians(L*2.7-P)))*sea_neighbors
temp=air+warm_current-0.0055*np.maximum(height,0)+2.2*smooth(noise[1],6)
temp=np.where(land,temp,air*.77+warm_current+1.2)
refuge_distance=np.hypot(((L-107+180)%360-180)*.62,P+48)
temp+=land*23*np.exp(-(refuge_distance/4.4)**2)
windx=-np.sin(np.radians(L+70))*.85+.36*np.cos(np.radians(P*2))
windy=-.62*np.sin(np.radians(P*2))+.22*np.sin(np.radians(L+40))
yy,xx=np.indices((H,W))
fetch=np.zeros_like(temp)
for distance in (5,13,26,48,76):
    yi=np.clip(np.round(yy+windy*distance).astype(int),0,H-1)
    xi=np.round(xx-windx*distance).astype(int)%W
    fetch+=(~land[yi,xi])*np.clip((temp[yi,xi]+28)/65,.06,1)/5
gy,gx=np.gradient(smooth(np.maximum(height,0),4))
upslope=np.clip((gx*windx-gy*windy)*3,-165,190)
rain=np.clip(90+1550*fetch+410*np.maximum(light,0)**.55+2.15*upslope+160*noise[1],35,2850)
rain*=np.clip((temp+48)/37,.23,1)
habit=(temp>=-9)&(temp<=29)&(rain>=275)&land
ice=(temp<-10.5+2.7*smooth(noise[2],3)+1.7*np.sin(np.radians(P*5+L)))&(~land)
biome=np.select([~land & ~ice,ice,land&(temp<-15),land&(height>2200),land&(rain<290),
                 land&(temp>31),land&(temp<1),land&(rain>850)], [0,1,2,3,4,5,6,7], default=8).astype(np.uint8)

# Fill enclosed depressions and route each land cell to a lower outlet. A
# weighted contributing area and runoff determine which channels are drawn.
def drainage():
    edge=land & (~np.roll(land,1,0)|~np.roll(land,-1,0)|~np.roll(land,1,1)|~np.roll(land,-1,1))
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
    flow=(weights*np.clip(rain/760,.10,2.2)*np.clip((temp+19)/17,.20,1)).ravel()
    for i in reversed(order):
        j=parent[i]
        if j>=0: flow[j]+=flow[i]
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
                paths.append([[round(float(lon[k%W]),3),round(float(lat[k//W]),3)] for k in chain])
        return paths
    return flow.reshape(H,W),trace(67),trace(275)
flow,rivers,major=drainage()
# Settlement anchors are editorial search regions. The actual sites are selected
# for viable temperatures, slope, water and access to a shore or drainage.
realms=[
 ["Veirnith","City-state","#d19a5d","The old floodplain city commands the inner sound. Its water and air systems tie neighboring districts to the capital."],
 ["Ashal Reach","Watershed league","#d4785c","Warm valleys share irrigation standards and cooling works. Upland and lowland towns disagree over water allocations."],
 ["Thesiri Basin","River compact","#88ab8c","Floodplain towns govern the basin jointly. Seasonal releases and grain traffic give the headwater councils leverage."],
 ["Nareth Uplands","Terraced communes","#b39b72","Terraces and spring lines carry settlement into difficult relief. Pass communities bargain collectively for rail access."],
 ["Eshvar Sound","Maritime federation","#78acaa","Sheltered harbors trade dried food, salt and glass. Port councils control sea passage and compete over quarantine rules."],
 ["Keth Marches","Heat-rights confederacy","#92aac1","Cold-margin communities pool heat, winter stores and tunnel upkeep. Membership follows shared utilities across valleys."],
 ["Orresh Coil","Coastal republic","#a49ac9","A chain of harbors faces the belt from across the ocean. Its navigators keep old migration bearings in ordinary speech."],
 ["Ruveth Corridor","Rail compact","#ba8e9d","A string of refuges grew into control points on a longitudinal trade route. Old transit rights survive as political enclaves."],
 ["Ildren Shoals","Island assemblies","#74aa99","Soundings, pilotage and sheltered anchorages matter more than land area. Port dialects overlap across the straits."],
 ["Sovar Shelf","Industrial charter","#bf8863","Shallow ores and a navigable shelf support workshops and port services. Older communities dispute industrial water rights."],
 ["Dareth Fjords","Utility districts","#8597b3","Settlement depends on thermal refuges and a chain of maintained reservoirs. Districts share repair crews and stored fuel."],
 ["Vesh Coast","Pass-and-port councils","#c7ae79","Cross-belt routes meet deepwater anchorages. Inland valleys and coastal councils share little beyond tariff agreements."]
]
spec=[
 # name, preferred lon, lat, realm, type, description
 ["Veirnith",19,18,0,"seat","Largest known Fahri city. Its successive settlements held a difficult boundary by linking reservoirs, terraces, drains and ventilation. The city survey follows those systems into the buried districts."],
 ["Esrath",6,4,0,"town","Flood-relief junction. The old diversion corridor still fixes the edge of the modern district."],
 ["Havreth",21,28,0,"town","Upland reservoir keeper and inspection town. Water here feeds the lower city under a negotiated release schedule."],
 ["Varesh",0,-9,1,"seat","Warmward terraces and humid valleys feed a league of water-sharing towns."],
 ["Ashal Var",7,-20,1,"town","Waterworks and heat-exchange workshops occupy the edge of the upper orchards."],
 ["Selath",-9,-26,1,"town","An old transfer market where loaded craft give way to grade rail."],
 ["Thesir",15,-30,2,"seat","Controls a low crossing and the lower-basin spoil banks. River access links farming districts to the coast."],
 ["Meresh",23,-23,2,"town","Raised granaries and flood gauges stand above the river plain."],
 ["Irith",32,-28,2,"town","A river assembly meets at the first all-weather crossing beyond the lower floodplain."],
 ["Nareth",12,46,3,"seat","Pass town above the humid lowlands. Habitation follows springs and wind-sheltered slopes."],
 ["Rashen",16,53,3,"town","Maintenance settlement for the ridge routes and their snow sheds."],
 ["Tavren",13,35,3,"town","Terrace market at the foot of older roadworks. Its upper neighborhood has an abandoned stair intake."],
 ["Eshvar",34,-51,4,"seat","A deep sound offers storm shelter. Pilotage and fisheries support a federation of docks and service towns."],
 ["Shelen",22,-51,4,"town","Cold-water fishery and staging harbor at the end of the coast road."],
 ["Varethi",43,-55,4,"town","Outer pilot station with a repair yard on the protected shore."],
 ["Keth Avar",37,42,5,"seat","Coldward foothill service center built where spring-fed water survives persistent cold."],
 ["Nereth",30,28,5,"town","Reservoir roads survive as property lines. Thermal pipes run beside the early embankment."],
 ["Khiren",47,50,5,"town","Small coldward station with an insulated link to the pass stores."],
 ["Orresh",-148,10,6,"seat","Harbor chain at the second crossing of the Twilight Belt. Facing shores support long-distance navigation."],
 ["Tharel",-155,0,6,"town","A ferry town serving farms on the opposite margin of the basin."],
 ["Ashren",-142,25,6,"town","A low saddle connects coastal storehouses with communities farther around the belt."],
 ["Ruveth",-159,-24,7,"seat","Dry land route through a gap in the high ground connects two river basins."],
 ["Iresh",-156,-33,7,"town","Rail relay and grain stop where the old route rises out of the headwater basin."],
 ["Velan",-166,-45,7,"town","Abandoned embankments survive above a modern rail curve."],
 ["Ildren",-172,51,8,"seat","Assembly port grouping several protected anchorages. Its old beacons still fix channel rights."],
 ["Hesh",-156,56,8,"town","Protected anchorage on the northern migration route. Repair and salvage are major trades."],
 ["Sovar",-131,-20,9,"seat","A gentler coastal shelf supports processing plants and a freight route inland."],
 ["Erevan",-123,-28,9,"town","Quarry and manufacturing settlement tied to the shelf government by rail."],
 ["Dareth",107,-48,10,"seat","Coldward refuge built around a narrow geothermal service corridor and pooled utilities."],
 ["Kelvar",111,-48,10,"town","Small darkward repair settlement supplied by stored food and imported fuel."],
 ["Vesh",-99,62,11,"seat","High-latitude junction where the coast turns into a reliable route across the belt."],
 ["Arven",-107,55,11,"town","Old pass-and-port camp with a shared customs station."],
]
dist_coast=nd.distance_transform_edt(land)*40
slope=np.hypot(gx,gy)
sites=[]
for name,x,y,realm,rank,description in spec:
    coslat=max(.32,np.cos(np.radians(y)))
    dist=np.hypot(((L-x+180)%360-180)*coslat,P-y)
    desire=np.abs(temp-(6 if realm in (5,10) else 14))
    coast=np.minimum(dist_coast/155,7)
    bonus=np.minimum(5,np.log1p(flow)/2)
    historic_cold = realm in (5,10)
    score=dist*.73+desire*(.33 if name=='Veirnith' else .16)+slope*.063+coast-bonus-(rain/1100)
    if name=='Veirnith':
        # A lightward-facing, normally clouded site near a river or tidal reach.
        score += .19*np.abs(angle-87)+np.maximum(0,angle-90)*.8
    score+=np.where(land,0,1000)+np.where((temp>-15 if historic_cold else temp>-9)&(temp<38),0,38)
    for other in sites:
        local=np.hypot(((L-other['lon']+180)%360-180)*coslat,P-other['lat'])
        score+=np.maximum(0,2.9-local)*17
    sy,sx=np.unravel_index(np.argmin(score),score.shape)
    sites.append(dict(name=name,lon=round(float(lon[sx]),3),lat=round(float(lat[sy]),3),
         realm=realm,kind=rank,text=description,z=int(round(height[sy,sx])),t=round(float(temp[sy,sx]),1),rain=int(rain[sy,sx])))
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
ch=coarse(height); ct=coarse(temp); cr=coarse(rain)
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
            allowed &= ocean
            cost=step*(1+np.maximum(0,-8-ct)*.15)
        else:
            if mode=='land': allowed &= island
            cost=step*(1+steep/660+discomfort+np.where(island,0,np.where(ocean,5,11)))
        src.extend((GY*GW+GX)[allowed]); dst.extend((ny*GW+nx)[allowed]); costs.extend(cost[allowed])
    return coo_matrix((costs,(src,dst)),shape=(GW*GH,GW*GH)).tocsr()
land_graph=graph('land')
travel_graph=graph('travel')
marine_graph=graph('ocean')
from scipy.sparse.csgraph import connected_components
_,ocean_ids=connected_components(marine_graph,directed=False)
open_ocean=(ocean_ids==np.argmax(np.bincount(ocean_ids))).reshape(GH,GW)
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
def path_between(g,a,b):
    distances,previous=dijkstra(g,indices=a,return_predecessors=True)
    if not np.isfinite(distances[b]): return None,math.inf
    chain=[int(b)]
    while chain[-1]!=a: chain.append(int(previous[chain[-1]]))
    return [cellpoint(i) for i in reversed(chain)],float(distances[b])
cost_to_seat=dijkstra(land_graph,indices=np.array([node(s['lon'],s['lat'],True) for s in seat]))
# City-state jurisdiction stops near its core. Other seats can still claim
# reachable hinterland beyond it. Cold settlements have shorter service ranges.
for i,limit in enumerate([10,36,42,38,44,33,48,40,34,41,13,42]):
    cost_to_seat[i,cost_to_seat[i]>limit]=np.inf
owner=np.argmin(cost_to_seat,axis=0)
owner[(~np.isfinite(np.min(cost_to_seat,axis=0)))|(ct.ravel()<-22)|(ct.ravel()>42)]=-1
realmap=owner.reshape(GH,GW)
rail=[]; marine=[]; migration=[]
site={s['name']:s for s in sites}
def traced(names, output, mode):
    g={'land':land_graph,'travel':travel_graph,'ocean':marine_graph}[mode]
    for a,b in zip(names,names[1:]):
        aa=site[a]; bb=site[b]
        anchor=(mode!='ocean')
        start=node(aa['lon'],aa['lat'],anchor); end=node(bb['lon'],bb['lat'],anchor)
        path,cost=path_between(g,start,end)
        if path and len(path)>2:
            points=path
            if mode!='ocean': points=[[aa['lon'],aa['lat']],*path[1:-1],[bb['lon'],bb['lat']]]
            output.append(dict(name=f'{a} · {b}',points=points))
for chain in [
 ['Nareth','Tavren','Veirnith','Esrath','Varesh','Ashal Var','Thesir','Meresh','Irith'],
 ['Veirnith','Havreth','Nereth','Keth Avar','Khiren'],
 ['Eshvar','Shelen'],['Ashren','Orresh','Tharel'],['Ruveth','Iresh','Velan'],
 ['Sovar','Erevan'],['Vesh','Arven'],['Dareth','Kelvar'],['Ildren','Hesh']]:
    traced(chain,rail,'land')
for chain in [['Veirnith','Eshvar','Orresh','Ildren'],['Sovar','Tharel'],['Vesh','Ildren'],['Eshvar','Dareth']]:
    traced(chain,marine,'ocean')
for chain in [['Rashen','Tavren','Havreth','Veirnith','Varesh','Selath','Thesir','Shelen'],
 ['Ildren','Hesh','Ashren','Orresh','Tharel','Ruveth','Iresh','Velan'],['Nereth','Keth Avar','Khiren']]:
    traced(chain,migration,'travel')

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
        points,cost=path_between(marine_graph,node(*a,False),node(*b,False))
        if points:
            if len(path) and path[-1]!=points[0]: break
            path.extend(points if not path else points[1:])
    if len(path)>8: currents.append(dict(name=name,kind=kind,points=path))

marker_specs=[
 ["South Terrace","ruin",19,14,"Veirnith’s buried agricultural system. The manuscript puts the newly exposed building inside the lower terraces."],
 ["First Irrigation Steps","ruin",1,-20,"Abandoned terraces mark an early move away from exhausted ground."],
 ["Old Ashren Ford","ruin",-145,19,"A chain of flood-worn channels and foundation lines near a former crossing."],
 ["Varren Stores","ruin",-162,-37,"An unfinished move left goods in paired store pits along a former rail grade."],
 ["Nareth Stone Array","ruin",18,44,"Repeated shadow marks and reservoir inscriptions outlast the original settlement."],
 ["Three Banks","ruin",16,-36,"Relocation remains appear in three successive water levels."],
 ["Veirnith · House of Measures","known",19,18,"Known in the draft. The building stands above older monitoring works. The lost instrument was associated with this site."],
 ["Havreth rain recorder","known",24,28,"Proposed location for a surviving recorder on an upstream supply corridor."],
 ["Orresh tide vault","known",-153,9,"Proposed coastal marker. Function inferred from paired water and pressure records."],
 ["Keth intake","uncertain",43,43,"Proposed location. A modern utility register repeats an older Measure number."],
 ["Ruveth gauge line","uncertain",-157,-29,"Proposed location. Stone sockets survive with no identified recorder."],
 ["Outer shelf · projection contact","uncertain",85,-24,"An illustrative search area for the manuscript’s subseafloor contact. Its coordinates and function remain unresolved."],
 ["Darkward relay","uncertain",96,-49,"Proposed station or reused control node. Reports disagree on whether it is still active."],
 ["Ildren trench","uncertain",-173,45,"Proposed marine station inferred from a mismatch between two tide series."],
]
markers=[]
for name,kind,x,y,description in marker_specs:
    if name.startswith('Veirnith'):
        x,y=site['Veirnith']['lon'],site['Veirnith']['lat']
    elif kind=='ruin' or kind=='known':
        x,y=cellpoint(node(x,y,True))
    elif 'shelf' in name: x,y=cellpoint(node(x,y,False))
    markers.append(dict(name=name,kind=kind,lon=x,lat=y,text=description))

resources=[]
resource_specs=[
 ("Varesh terraces","food","Varesh","Water-sharing rules grew out of the irrigated slopes. The old contour terraces are still productive."),
 ("Thesiri floodplain","food","Thesir","The lower river deposits silt between engineered releases. Grain and flood-control work bind the basin towns together."),
 ("Nareth stone belt","mineral","Nareth","Uplifted high ground supplies building stone. Quarries cluster within rail reach of the passes."),
 ("Erevan quarries","mineral","Erevan","An older hard-rock extraction district now supplies the coastal workshops of Sovar."),
 ("Sovar freight works","industry","Sovar","Processing and fabrication serve the nearby shore and the river routes into the shelf."),
 ("Veirnith utility works","industry","Veirnith","The city’s workshops specialize in pumps, thermal controls and maintenance across a densely built floodplain."),
 ("Ildren fisheries","fish","Ildren","A proposed inshore fishery and pilotage zone around the sheltered routes."),
 ("Eshvar fishing grounds","fish","Eshvar","Cold current edges and sheltered docks support a maritime food economy."),
 ("Dareth thermal works","energy","Dareth","Geothermal heat maintains a small enclave on the darkward side."),
 ("Keth heat exchange","energy","Keth Avar","Shared stores and heat rights underpin distant coldward settlements along the rail line.")]
for name,kind,anchor,description in resource_specs:
    s=site[anchor]
    dy=np.radians(P-s['lat']); dx=np.radians(((L-s['lon']+180)%360-180)*np.cos(np.radians(s['lat'])))
    distance=np.hypot(dx,dy)/np.radians(1)
    suitability={
       'food':np.clip(rain/730,0,1.4)*2+np.clip(np.log1p(flow)/2,0,2)-slope*.025,
       'mineral':np.clip(height/620,0,5)+tectonic*2,
       'industry':np.minimum(np.log1p(flow),3)-slope*.038-np.minimum(dist_coast/240,5),
       'fish':np.clip((height+3100)/1500,0,2)+.45*np.sin(np.radians(L*2.8+P)),
       'energy':(temp-nd.gaussian_filter(temp,15))*1.3+tectonic*2,
    }[kind]
    designated=~land if kind=='fish' else land
    score=np.where(designated&(distance<6),suitability-distance*.55,-1e6)
    sy,sx=np.unravel_index(np.argmax(score),score.shape)
    resources.append(dict(name=name,kind=kind,lon=round(float(lon[sx]),3),lat=round(float(lat[sy]),3),text=description))

# Pre-render equal-area Mollweide raster layers. Overlays reuse its forward transform.
X,Y=np.meshgrid((np.arange(MAP_W)+.5-MAP_W/2)/(MAP_W/2), (MAP_H/2-np.arange(MAP_H)-.5)/(MAP_H/2))
mask=X*X+Y*Y<=1
theta=np.arcsin(np.clip(Y,-1,1))
phi=np.arcsin(np.clip((2*theta+np.sin(theta*2))/np.pi,-1,1))
lam=np.pi*X/np.maximum(np.cos(theta),.0001)
iy=np.clip(((.5-phi/np.pi)*H).astype(int),0,H-1)
ix=np.clip(((.5+lam/(2*np.pi))*W).astype(int),0,W-1)
pj_y=np.clip(((.5-phi/np.pi)*GH).astype(int),0,GH-1)
pj_x=np.clip(((.5+lam/(2*np.pi))*GW).astype(int),0,GW-1)
def color(values,stops):
    a=np.asarray(values)
    return np.stack([np.interp(a,[p[0] for p in stops],[p[1][i] for p in stops]) for i in range(3)],axis=-1)
relief=np.where(land[...,None],
                 color(height,[(0,(173,186,152)),(650,(160,174,133)),(1450,(153,147,117)),(2500,(151,116,94)),(3650,(178,158,139)),(5600,(224,217,201)),(6950,(244,239,224))]),
                 color(height,[(-7300,(14,32,45)),(-4500,(23,51,66)),(-2000,(36,74,90)),(-700,(50,100,112)),(0,(84,140,144))]))
a=np.gradient(smooth(height,1.05))
shade=np.clip((a[0]*.53-a[1]*.75)*.145,-38,39)
shade+=np.clip(noise[4]*2.7+noise[5]*1.2,-7,7)
relief+=shade[...,None]*np.where(land[...,None],1,.36)
cold=(land*(np.clip((-temp-3)/21,0,1)*.57)+ice*(.22+np.clip((-temp-9)/18,0,1)*.55))[...,None]
relief=relief*(1-cold)+np.array([192,211,212])*cold
clim=color(temp,[(-40,(76,101,157)),(-21,(126,163,198)),(-9,(168,202,210)),(4,(192,215,180)),(15,(218,211,149)),(29,(225,160,100)),(47,(193,96,70)),(58,(147,59,60))])
clim+=shade[...,None]*.39
clim=np.where(land[...,None],clim,clim*.68+np.array([8,22,28]))
bio_colors=np.array([[37,77,95],[101,137,159],[181,198,205],[158,151,133],[186,148,112],[195,133,99],[138,168,153],[89,134,103],[170,183,128]])
bio=bio_colors[biome].astype(float)+shade[...,None]*.47
bio=np.where((biome==0)[...,None],relief*.90,bio)
climate_shore=np.where(land[...,None],clim,clim*.87)
plate_palette=np.array([[88,123,130],[133,120,107],[94,125,117],[130,111,127],[136,104,91],
                        [112,128,101],[92,118,146],[147,128,95],[99,126,137],[113,126,103],
                        [122,109,129],[119,139,124],[134,110,103],[89,127,132],[129,139,124]])
geo=relief*.50+plate_palette[plate]*.50
edge_plate=(plate!=np.roll(plate,1,axis=0))|(plate!=np.roll(plate,1,axis=1))
geo=np.where(edge_plate[...,None],np.where((convergence>0)[...,None],np.array([245,164,110]),np.array([142,210,214])),geo)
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
pol=realmap[pj_y,pj_x]
has_pol=(pol>=0)&land[iy,ix]
pol_colors=np.array([tuple(bytes.fromhex(data[2][1:])) for data in realms])[np.maximum(pol,0)]
# The edges follow land travel friction. They are generalized political claims.
edge_pol=(pol!=np.roll(pol,1,axis=0))|(pol!=np.roll(pol,1,axis=1))
pol_img=np.where(has_pol[...,None],paint*.37+pol_colors*.63,paint*.76)
pol_img=np.where((edge_pol&has_pol&~coast[iy,ix])[...,None],pol_img*.43+np.array([230,220,202])*.57,pol_img)
raster_modes={'relief':paint,'climate':atlas_raster(climate_shore),'ecology':atlas_raster(bio),
              'tectonics':atlas_raster(geo),'political':pol_img}
# Mask for the modeled ecological belt and a sparse wind field.
hband=nd.binary_closing(habit,iterations=2)
ix2=np.clip(ix,0,W-1); iy2=np.clip(iy,0,H-1)
belt=hband[iy2,ix2]
belt_edge=belt&~nd.binary_erosion(belt,iterations=3)
belt_img=np.dstack([np.broadcast_to(np.array([176,232,164],dtype=np.uint8),(MAP_H,MAP_W,3)),np.where(belt_edge&mask,206,np.where(belt&mask,43,0)).astype(np.uint8)])
belt_file=io.BytesIO()
Image.fromarray(belt_img,'RGBA').save(belt_file,format='WEBP',lossless=True)
wind=[]
for la in range(-60,71,20):
    for lo in range(-165,180,30):
        yn=int((90-la)/180*H); xn=int((lo+180)/360*W)
        wind.append([lo,la,round(float(windx[yn,xn]),2),round(float(windy[yn,xn]),2)])
def slim(paths):
    # Keep junction endpoints while downsampling the 0.36° source grid.
    return [p if len(p)<7 else p[::2]+([] if len(p)%2 else [p[-1]]) for p in paths]
samples=np.stack([np.round(ch/45).clip(-127,127)+128,np.round(ct).clip(-80,80)+100,
                  np.round(cr/12).clip(0,255),coarse(biome),realmap+1],axis=2).astype(np.uint8)
data=dict(images={key:webp(value) for key,value in raster_modes.items()},
          belt='data:image/webp;base64,'+base64.b64encode(belt_file.getvalue()).decode(),
          sites=sites,realms=realms,markers=markers,resources=resources,river=slim(rivers),majorRiver=slim(major),rail=rail,shipping=marine,
          migrations=migration,currents=currents,wind=wind,
          sample=base64.b64encode(samples.tobytes()).decode(),area=float(weights[~land].sum()/weights.sum()),
          high=int(height.max()),deep=int(height.min()))
(ROOT/'planet.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
Image.fromarray(np.clip(paint,0,255).astype('uint8')).resize((1000,500)).save(ROOT/'terrain-check.png')
print(f'Water {data["area"]:.3%}; {len(sites)} sites; {len(rail)} land routes; {len(marine)} sea routes; {len(migration)} historical links; {len(major)} major drainage segments')
print('Veirnith:',site['Veirnith'])
print('Settlements:',[(s['name'],s['lon'],s['lat']) for s in seat])

