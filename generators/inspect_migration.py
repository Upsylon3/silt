import sys,math,base64,json
from pathlib import Path
sys.path.insert(0,r'D:\Silt-Atlas-work-20261119\deps')
import numpy as np
from scipy import ndimage as nd
j=json.loads(Path('work/planet.json').read_text(encoding='utf-8'))
grid=np.frombuffer(base64.b64decode(j['sample']),dtype='uint8').reshape(180,360,6)
def gl(b,a):
 b,a=map(math.radians,(b,a))
 return (-70+math.degrees(math.atan2(math.cos(a)*math.cos(b),math.sin(a)))+180)%360-180,math.degrees(math.asin(math.cos(a)*math.sin(b)))
def bl(l,p):
 L,P=map(math.radians,(l+70,p));return math.degrees(math.atan2(math.sin(P),math.cos(P)*math.sin(L)))%360,math.degrees(math.asin(math.cos(P)*math.cos(L)))
def cell(lon,lat):
 return int(90-lat),int(lon+180)%360
def at(b,a): return grid[cell(*gl(b,a))]
for a in range(42,-32,-3):
 print(f'{a:3} '+''.join('~*#^:d,+:s'[at(b,a)[3]] for b in range(-100,260,4)))
print('     260              320            20              80             140            200')
for s in j['sites']:
 b,a=bl(s['lon'],s['lat']);print(f"{s['name']:17} {b:6.1f} {a:6.1f} {s['lat']:7.2f} {s['lon']:7.2f} T{s['t']:5.1f} r{s['rain']:4} z{s['z']:4}")
print('                '+' '.join(f'{b:03}' for b in range(40,151,5)))
for a in range(19,-22,-2):
 print(f'{a:+3} '+' '.join(f"  {'~*#^:d,+:s'[at(b,a)[3]]}" for b in range(40,151,5)))
for start,end in [(55,132),(135,170),(170,202),(323,382)]:
 print('Ground options',start,end)
 for b in range(start,end,6):
  row=[]
  for a in range(-16,29):
   v=at(b,a);z=(int(v[0])-128)*45
   if v[3]>1 and -12<int(v[1])-100<45 and z<2300: row.append(a)
  print(b,row)
terrain=grid[:,:,3]>1
idx,n=nd.label(terrain,np.ones((3,3)));z=np.bincount(idx.ravel())
cluster={}
for y,x in zip(*np.where(terrain)):
 lo,la=x+.5-180,89.5-y
 b,a=bl(lo,la)
 if 48<b<155 and -20<a<9:
  cluster.setdefault(idx[y,x],[]).append((round(b,1),round(a,1),int(grid[y,x,1])-100,int(grid[y,x,2])*12))
for k,p in sorted(cluster.items(),key=lambda item:np.median(np.array(item[1])[:,0])):
 if len(p)>1 or 75<p[0][0]<136: print(k,z[k],len(p),np.round(np.min(p,axis=0),1),np.round(np.max(p,axis=0),1),p[:4])
