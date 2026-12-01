"""Varesh's continental escarpment and its lee-side freshwater basin."""
import numpy as np
from settlement_geography import to_geographic

BEARING=340.0
ALTITUDE=33.0
PLANET_RADIUS=6200
KM_PER_DEG=np.pi*PLANET_RADIUS/180
ALONG_SCALE=KM_PER_DEG*np.cos(np.radians(ALTITUDE))
LEVEL=420
AREA=24000
HALF_LENGTH=1300
X=np.linspace(-HALF_LENGTH,HALF_LENGTH,261)
T=X/HALF_LENGTH
CENTER=1.45*np.sin(X/340)-1.0*np.sin(X/110)+.48*np.sin(X/53)
SHAPE=np.sqrt(np.maximum(0,1-T*T))*(1+.14*np.cos(X/180)+.08*np.sin(X/62)+.035*np.cos(X/23))
HALF=SHAPE*AREA/(2*np.trapezoid(SHAPE,X))
NORTH=CENTER+HALF
SOUTH=CENTER-HALF
RIM_X=np.linspace(-1510,1510,303)
CREST=np.interp(RIM_X,X,NORTH)+1.2+.45*np.sin(RIM_X/182)
RELIEF=7.8+.62*np.cos(RIM_X/520)+.38*np.sin(RIM_X/180)
FEATURES=[
 ('Varesh',490,-8.3,'capital','The Ashal Reach capital stands on a sheltered shore above the outlet. The first refuge eventually grew into a major inland food and water market.'),
 ('Westwater',-960,-6.8,'town','The western shore receives caravans from the approach wells. Boats connect farm terraces and landing towns along the basin.'),
 ('Seln Terrace',-290,-10.5,'town','A terrace settlement facing an upland gorge across the lake. Its residents build away from the rockfall apron and use sunlit benches for some cultivation.'),
 ('East Spill',1060,-7.0,'town','A freight and irrigation town that grew where the easier basin road reaches the narrow eastern end.'),
 ('Selath',-540,3.0,'town','An old transfer market where loaded craft give way to grade rail. Lake boats unload at the mouth of Seln Gorge, and a graded line climbs through the gap to the upland catchment works.'),
 ('Seln Gorge',-560,19,'water','A river from the high catchment cuts through the escarpment. The gap admits a small patch of direct light.'),
 ('Varesh sill',490,-17,'water','The lake drains through a lower fault saddle. Downstream, water infiltrates and evaporates in the dry basin, carrying salts out of the lake.'),
]

def geo(x,y):
    return to_geographic(BEARING+x/ALONG_SCALE,ALTITUDE+y/KM_PER_DEG)

def shore_route(a,b):
    if {a['name'],b['name']}=={'Seln Wells','Varesh'}:
        way=[(-130,-250),(-93,-202),(16,-126),(181,-65),(376,-31),(478,-22),(490,-8.3)]
        if a['name']=='Varesh': way.reverse()
        return [[a['lon'],a['lat']],*[list(geo(x,y)) for x,y in way[1:-1]],[b['lon'],b['lat']]]
    names={record[0]:record for record in FEATURES}
    if 'Varesh' not in (a['name'],b['name']) or not {a['name'],b['name']}<={'Varesh','Westwater','East Spill'}:
        return None
    x0=names[a['name']][1]
    x1=names[b['name']][1]
    way=np.linspace(x0,x1,max(4,abs(x0-x1)//15))
    return [[a['lon'],a['lat']],*[list(geo(x,np.interp(x,X,SOUTH)-8)) for x in way],
            [b['lon'],b['lat']]]

def patch_basin(stellar,bearing,bed,basin,wet):
    dx=((bearing-BEARING+180)%360-180)*ALONG_SCALE
    dy=(stellar-ALTITUDE)*KM_PER_DEG
    north=np.interp(dx,X,NORTH)
    south=np.interp(dx,X,SOUTH)
    lake=(abs(dx)<HALF_LENGTH)&(dy>south)&(dy<north)
    drop=np.interp(dx,RIM_X,RELIEF)*1000
    end=np.clip((1570-np.abs(dx))/240,0,1)
    cliff=np.clip((dy-north+1)/12,0,1)
    crest_to_plateau=np.clip(1-(dy-north-24)/420,.0,1)
    massif=cliff*crest_to_plateau*end
    # The front looks up from a down-faulted apron. Height varies along the
    # margin; narrow faults and terraces are drawn at survey scale.
    lowland=(abs(dx)<HALF_LENGTH+50)&(dy<0)&(dy>-38)
    bed=np.where(lowland,np.minimum(np.maximum(bed,LEVEL+6),LEVEL+190),bed)
    bed=np.where(massif>.015,np.maximum(bed,LEVEL+massif*drop),bed)
    bed=np.where(lake,LEVEL,bed)
    return bed,basin&~lake,wet&~lake,lake

def survey():
    edge=np.interp(X,RIM_X,CREST)
    top=np.interp(X,RIM_X,RELIEF)
    fractions=np.linspace(0,1,161)
    y=SOUTH[None,:]+(NORTH-SOUTH)[None,:]*fractions[:,None]
    distance=np.maximum(0,edge[None,:]-y)
    angle=distance/(PLANET_RADIUS+LEVEL/1000)
    rock=PLANET_RADIUS+LEVEL/1000+top[None,:]
    horizon=np.degrees(np.arctan2(rock*np.cos(angle)-PLANET_RADIUS-LEVEL/1000,
                                 np.maximum(.01,rock*np.sin(angle))))
    gaps=(np.abs(X+560)<13)|(np.abs(X-865)<12)
    shaded=np.trapezoid(((horizon>ALTITUDE+y/KM_PER_DEG)&~gaps[None,:]).astype(float),fractions,axis=0)
    shaded_area=float(np.trapezoid(shaded*(NORTH-SOUTH),X))
    minimum_shade=NORTH-(NORTH-SOUTH)*shaded
    def points(xs,ys):return [[round(float(a),3),round(float(b),3)] for a,b in zip(xs,ys)]
    outline=points(X,NORTH)+points(X[::-1],SOUTH[::-1])
    return dict(level=LEVEL,area=AREA,length=2*HALF_LENGTH,stellarAltitude=ALTITUDE,shadowShare=shaded_area/AREA,
                width=float((NORTH-SOUTH).max()),relief=[float(RELIEF.min()),float(RELIEF.max())],areaCatchment=220000,
                water=dict(rain=2.4,runoff=19.8,evaporation=16.8,outflow=5.4),
                shoreline=outline,shaded=points(X,NORTH)+points(X[::-1],minimum_shade[::-1]),
                scarp=points(RIM_X,CREST),positions=[dict(name=n,x=x,y=y,kind=k,text=t) for n,x,y,k,t in FEATURES],
                lakeGeo=[list(geo(x,y)) for x,y in outline],
                faceGeo=[list(geo(x,y)) for x,y in zip(RIM_X,CREST)])
