from pathlib import Path
import base64,json,math,re,sys
sys.path.insert(0,r'D:\Silt-Atlas-work-20261119\deps')
import numpy as np
project=Path('outputs/Silt-Atlas.html').read_text(encoding='utf-8')
pack=json.loads(re.search(r'<script id="planet-data" type="application/json">(.*?)</script>',project,re.S)[1])
sites=pack['sites']
assert len({x['name'] for x in sites})==len(sites)>=67
assert len(set((x['lon'],x['lat']) for x in sites))==len(sites)
assert all(0<=s['realm']<len(pack['realms']) for s in sites)
navigation=pack['navigation']
w,h=navigation['width'],navigation['height']
packed=np.frombuffer(base64.b64decode(navigation['surface']),dtype=np.uint8)
surface=np.empty(w*h,dtype=np.uint8)
surface[::2]=packed&15
surface[1::2]=packed>>4
lake=pack['varesh']['lakeGeo']
min_lon,max_lon=min(p[0] for p in lake),max(p[0] for p in lake)
min_lat,max_lat=min(p[1] for p in lake),max(p[1] for p in lake)
def at(lon,lat):
    if min_lon<lon<max_lon and min_lat<lat<max_lat:
        inside=False
        for (a,b),(c,d) in zip(lake,lake[1:]+lake[:1]):
            if (b>lat)!=(d>lat) and lon<(c-a)*(lat-b)/(d-b)+a:
                inside=not inside
        if inside:return 10
    return surface[min(h-1,int((90-lat)*h/180))*w+int((lon+180)*w/360)%w]
def land(value): return 2<=value<10
def wet(value): return value==0
def shelf(value): return land(value) or value==1
def between(a,b,f):
    return [(a[0]+((b[0]-a[0]+180)%360-180)*f+180)%360-180,a[1]+(b[1]-a[1])*f]
def trace_surface(points,allowed,name):
    for a,b in zip(points,points[1:]):
        steps=max(1,math.ceil(max(abs((b[0]-a[0]+180)%360-180),abs(b[1]-a[1]))/.035))
        assert all(allowed(at(*between(a,b,(k+.5)/steps))) for k in range(steps)),(name,a,b)

by_name={s['name']:s for s in sites}
for s in sites:
    assert land(at(s['lon'],s['lat'])),s['name']
    if 'dock' in s:
        pin=[s['lon'],s['lat']]
        assert math.hypot(*np.subtract(s['dock'],pin))<.03,s['name']
        beyond=at(*between(pin,s['dock'],2))
        assert beyond in ({0,1} if s['portType']=='ice' else {0}),s['name']

def check_leg(leg,mode):
    from_site,to_site=[by_name[name] for name in leg['name'].split(' · ')]
    from_point,to_point=[[s['lon'],s['lat']] for s in (from_site,to_site)]
    points=leg['points']
    if mode in ('sea','shipping'):
        assert [points[0],points[-1]]==leg['docks'],leg['name']
        trace_surface(points,wet,leg['name'])
        for path in leg['approaches']:
            assert path[0] in (from_point,to_point) and path[-1] in leg['docks'],leg['name']
            trace_surface(path,land,leg['name']+' approach')
    else:
        assert [points[0],points[-1]]==[from_point,to_point],leg['name']
        trace_surface(points,shelf if mode=='ice' else land,leg['name'])

for group,mode in [('rail','rail'),('shipping','shipping'),('darkRoutes','ice')]:
    for leg in pack[group]:check_leg(leg,mode)
for corridor in pack['corridors']:
    for leg in corridor['legs']:check_leg(leg,leg['mode'])
for key in ('pilgrimage','routes'):
    for leg in pack['innerSea'][key]:check_leg(leg,leg['mode'])
inner_sea=pack['innerSea']
regional_routes={(leg['mode'],leg['name']):leg for leg in inner_sea['routes']}
for trip in inner_sea['journeys']:
    open_trip,detour=trip['standard'],trip['disrupted']
    closed=detour['closed']
    closed_key=closed['mode'],closed['route']
    assert not open_trip['closed']
    for branch in (open_trip,detour):
        stops=[stop['name'] for stop in branch['stops']]
        assert set(stops)<=set(inner_sea['settlements']),trip['id']
        assert len(branch['legs'])==len(stops)-1,trip['id']
        for leg,(start,end) in zip(branch['legs'],zip(stops,stops[1:])):
            assert (leg['start'],leg['end'])==(start,end),trip['id']
            route=regional_routes[leg['mode'],leg['route']]
            assert set(route['name'].split(' · '))=={start,end},trip['id']
        assert abs(sum(leg['hours'] for leg in branch['legs'])+branch['transferHours']-branch['hours'])<.4
    for i in (0,-1):
        assert open_trip['stops'][i]['name']==detour['stops'][i]['name'],trip['id']
    assert closed_key in {(leg['mode'],leg['route']) for leg in open_trip['legs']}
    assert closed_key not in {(leg['mode'],leg['route']) for leg in detour['legs']}
west,east,dark,light=inner_sea['bounds']
def inner_coordinates(site):
    p,l=math.radians(site['lat']),math.radians(site['lon']-pack['projection']['star'])
    return (math.degrees(math.atan2(math.sin(p),math.cos(p)*math.sin(l)))%360,
            math.degrees(math.asin(math.cos(p)*math.cos(l))))
in_region={s['name'] for s in sites if west<=inner_coordinates(s)[0]<=east and dark<=inner_coordinates(s)[1]<=light}
assert in_region==set(inner_sea['settlements'])
assert inner_sea['surveyResidents']==sum(by_name[n]['residents'] for n in in_region)
for metro in inner_sea['metros']:
    assert set(metro['anchors'])<=in_region and metro['residents']==sum(by_name[n]['residents'] for n in metro['anchors'])
    for district in metro['built']:
        assert district['anchor'] in metro['anchors']
        assert land(at(*district['center'])) and all(land(at(*corner)) for corner in district['shape']), district['name']
for current in pack['currents']:trace_surface(current['points'],wet,current['name'])
all_km=0
for j in pack['journeys']:
    print(j['id'],len(j['legs']),j['length'],'km',j['missing'])
    assert not j['missing'], j['missing']
    assert len(j['legs'])==len(j['stops'])-1
    for k,leg in enumerate(j['legs']):
        assert leg['name']==f"{j['stops'][k]} · {j['stops'][k+1]}"
        check_leg(leg,leg['mode'])
        points=leg['points']
        assert all(abs(p[1]-q[1])<3 and abs((p[0]-q[0]+180)%360-180)<4 for p,q in zip(points,points[1:])),leg['name']
    all_km+=j['length']
rim=next(j for j in pack['journeys'] if j['id']=='rim')
ret=next(j for j in pack['journeys'] if j['id']=='return')
rim_score=sum(by_name[s]['density'] for s in rim['stops'])/len(rim['stops'])
return_score=sum(by_name[s]['density'] for s in ret['stops'])/len(ret['stops'])
assert rim_score>return_score,(rim_score,return_score)
assert by_name['Veirnith']['density']==5
assert by_name['Nareth Gate']['z']<by_name['Nareth']['z']
assert by_name['Ruveth']['lon'] != by_name['Old Ruveth Landing']['lon'] or by_name['Ruveth']['lat']!=by_name['Old Ruveth Landing']['lat']
print(len(sites),'settlements',len([x for x in sites if 'form' in x]),'geographic cases',sum(len(j['legs']) for j in pack['journeys']),'legs')
print('Relative density at rim/return stops:',round(rim_score,2),round(return_score,2))
print('Validated transport endpoints, berth locations and route surfaces on the terrain grid')

