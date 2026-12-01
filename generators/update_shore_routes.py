import json, math
from pathlib import Path
from varesh_geography import shore_route
p=Path('work/planet.json')
d=json.loads(p.read_text(encoding='utf-8'))
sites={s['name']:s for s in d['sites']}
def distance(a,b):
    l,p=map(math.radians,a); q,r=map(math.radians,b)
    h=math.sin((r-p)/2)**2+math.cos(p)*math.cos(r)*math.sin((q-l)/2)**2
    return 12400*math.asin(math.sqrt(min(1,h)))
for group in [d['rail'],d['migrations'],*(j['legs'] for j in d['journeys'])]:
    for leg in group:
        a,b=leg['name'].split(' · ')
        if a not in sites or b not in sites:continue
        path=shore_route(sites[a],sites[b])
        if path:
            leg['points']=path
            if 'km' in leg:leg['km']=round(sum(distance(x,y) for x,y in zip(path,path[1:])))
for j in d['journeys']:j['length']=sum(l['km'] for l in j['legs'])
p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
