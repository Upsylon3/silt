import json,sys,base64
sys.path.insert(0,r'D:\Silt-Atlas-work-20261119\deps')
import numpy as np
from scipy import ndimage as nd
j=json.load(open('work/planet.json',encoding='utf-8'))
g=np.frombuffer(base64.b64decode(j['sample']),dtype=np.uint8).reshape(180,360,7)
y,x=np.indices(g.shape[:2]);lo=x+.5-180;la=89.5-y
l,p=np.radians(lo+70),np.radians(la)
b=np.degrees(np.arctan2(np.sin(p),np.cos(p)*np.sin(l)))%360; a=np.degrees(np.arcsin(np.cos(p)*np.cos(l)))
t=g[:,:,1].astype(int)-100; z=(g[:,:,0].astype(int)-128)*45
wet=g[:,:,3]<2; ocean=g[:,:,3]==0
shelf=nd.distance_transform_edt(~ocean); ice=nd.distance_transform_edt(~(g[:,:,3]==1))
for start,end in [(303,331),(338,360),(1,21),(25,49),(59,81),(100,123),(147,169),(175,192),(200,229),(234,255),(270,283)]:
 print(start,end)
 for aa in [-12,-17,-23,-31,-39]:
  selection=(b>=start)&(b<end)&(abs(a-aa)<4)&(~wet)&(z<2500)
  if selection.any():
   value=z*.0015+shelf*.12+abs(a-aa)*.43+abs(b-(start+end)/2)*.10
   iy,ix=np.unravel_index(np.argmin(np.where(selection,value,1e9)),value.shape)
   print(aa,round(b[iy,ix],1),round(a[iy,ix],1),lo[iy,ix],la[iy,ix],t[iy,ix],z[iy,ix],round(shelf[iy,ix],1),g[iy,ix,2]*12)
