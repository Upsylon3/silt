import json, base64, math, numpy as np
from scipy.ndimage import label, distance_transform_edt
from settlement_geography import to_geographic
d=json.load(open('work/planet.json',encoding='utf-8'))
g=np.frombuffer(base64.b64decode(d['sample']),dtype=np.uint8).reshape(180,360,8)
labels,n=label(g[:,:,3]==0,np.ones((3,3)))
for y in range(180):
 e=labels[y,0]
 if e:
  for z in range(max(0,y-1),min(180,y+2)):
   w=labels[z,-1]
   if w and w!=e: labels[labels==w]=e
for z in range(180): assert not (labels[z,0] and labels[z,-1]) or labels[z,0]==labels[z,-1]
lons,lats=np.meshgrid(np.arange(360)-179.5,89.5-np.arange(180))
p=np.pi/180*lats;q=np.pi/180*(lons+70)
b=np.degrees(np.arctan2(np.sin(p),np.cos(p)*np.sin(q)))%360
a=np.degrees(np.arcsin(np.cos(p)*np.cos(q)))
land=g[:,:,3]>1
site={s['name']:s for s in d['sites']}
def oceans(lo,la,rad=2.4):
    dist=np.hypot((lons-lo+180)%360*np.cos(math.radians(la))-180*np.cos(math.radians(la)),lats-la)
    return {int(i):round(float(dist[labels==i].min()),2) for i in set(labels[(dist<rad)&(labels>0)])}
for key in ['Veirnith','Veirnith Outer Quays','Keth Avar','Keth Landing','Nereth','Ildren','Ashren','Orresh','Tharel','Tharven Quays','Ruveth','Old Ruveth Landing','Iresh','Sovar','Velan','Eshvar','Varan Hook','Inlet Watch','Vesh']:
 st=site[key]; print(key,oceans(st['lon'],st['lat']))
for title,bmin,bmax,amin,amax in [('Avar Quays',33,38,-4.5,-.2),('Tharel Harbor',186,194,-6,3),('Serev',234,249,-4,10),('Ruveth Quays',201,208,-4,4)]:
 print(title)
 candidates=[]
 for y,x in zip(*np.where(land&(b>=bmin)&(b<=bmax)&(a>=amin)&(a<=amax))):
  lo,la=lons[y,x],lats[y,x]
  water=oceans(lo,la,1.48)
  if water:
   candidates.append((round(b[y,x],1),round(a[y,x],1),lo,la,int((int(g[y,x,0])-128)*45),water,int(g[y,x,2])*12))
 print(*candidates,sep='\n')
