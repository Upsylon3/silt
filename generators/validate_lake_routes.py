from pathlib import Path
import json,base64,numpy as np
import varesh_geography as v
d=json.loads(Path('work/planet.json').read_text(encoding='utf-8'))
def xy(lon,lat):
    l,p=np.radians([lon+70,lat]);c=np.cos(p)
    b=(np.degrees(np.arctan2(np.sin(p),c*np.sin(l)))-v.BEARING+180)%360-180
    a=np.degrees(np.arcsin(c*np.cos(l)))
    return b*v.ALONG_SCALE,(a-v.ALTITUDE)*v.KM_PER_DEG
def lake(lon,lat):
    x,y=xy(lon,lat)
    return abs(x)<v.HALF_LENGTH and np.interp(x,v.X,v.SOUTH)+1<y<np.interp(x,v.X,v.NORTH)-1
for j in d['journeys']:
 for g in j['legs']:
  crosses=any(lake(a[0]+f*((b[0]-a[0]+180)%360-180),a[1]+f*(b[1]-a[1])) for a,b in zip(g['points'],g['points'][1:]) for f in np.linspace(0,1,9))
  if crosses: print('crosses',g['name'],g['mode'])
for s in d['sites']:
 if s['name'] in ['Varesh','Westwater','Seln Terrace','East Spill']:
  print(s['name'],xy(s['lon'],s['lat']),lake(s['lon'],s['lat']))
print('fresh grid',base64.b64decode(d['sample'])[3::8].count(10))

