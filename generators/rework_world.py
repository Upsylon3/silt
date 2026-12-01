from pathlib import Path
p=Path('work/generate.py')
s=p.read_text(encoding='utf-8-sig')
s=s.replace('MAP_W,MAP_H = 2400,1200','MAP_W,MAP_H = 3000,1350\nSTAR_LON=-70\nBELT_CENTER=80\nBELT_STRETCH=2.7')
a=s.index('sea=area_quantile')
b=s.index('# Fill enclosed depressions')
s=s[:a]+'''# Reconstruction starts at the solid surface. Continental platforms, arc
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
wet=basin & (stellar<=evap_edge) & (stellar<23)
dry_basin=basin & ~wet
land=~wet
height=np.clip(bed,-7300,7100).astype(np.float32)
# Study the great-circle horizon toward the star using nearby terrain and curvature.
surface=np.maximum(height,0)
target_direction=(star[:,None,None]-xyz*light)/np.maximum(np.sqrt(1-light**2),1e-6)
horizon=np.full_like(light,-90.)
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
shadow=land & (stellar>0) & (stellar<horizon) & (horizon>.22)
# Use open water and the near-ice margin for maritime heat redistribution.
ice_edge=-17+3.8*smooth(noise[1],3)+1.8*np.sin(np.radians(P*4+L))
ice=wet & (stellar<ice_edge)
liquid=wet & ~ice
sea_neighbors=smooth(liquid.astype(float),12)
air=10+48*np.tanh(light*1.65)+8*np.tanh(light*4)
warm_current=(4.2*np.sin(np.radians(P*2.4+L*.65))+2.1*np.sin(np.radians(L*2.7-P)))*sea_neighbors
temp=air+warm_current-0.0055*surface+2.2*smooth(noise[1],6)
temp=np.where(land,temp,air*.72+warm_current+1.5)
temp-=smooth(shadow.astype(float),1.0)*8
refuge_distance=np.hypot(((L-107+180)%360-180)*.62,P+48)
temp+=land*23*np.exp(-(refuge_distance/4.4)**2)
windx=-np.sin(np.radians(L+70))*.85+.36*np.cos(np.radians(P*2))
windy=-.62*np.sin(np.radians(P*2))+.22*np.sin(np.radians(L+40))
yy,xx=np.indices((H,W))
fetch=np.zeros_like(temp)
for distance in (5,13,26,48,76):
    yi=np.clip(np.round(yy+windy*distance).astype(int),0,H-1)
    xi=np.round(xx-windx*distance).astype(int)%W
    fetch+=liquid[yi,xi]*np.clip((temp[yi,xi]+24)/54,.05,1)/5
gy,gx=np.gradient(smooth(surface,4))
upslope=np.clip((gx*windx-gy*windy)*3,-165,190)
rain=np.clip(55+1500*fetch+540*sea_neighbors+2.6*upslope+111*noise[1],20,2850)
rain*=np.clip((temp+47)/33,.13,1)
habit=(temp>=-8)&(temp<=28)&(rain>=235)&land
land_ice=land & (temp<-17.5+np.clip(surface/1200,0,3)+2*noise[1])
biome=np.select([liquid,ice,land_ice,land&(surface>2200),dry_basin,land&(temp>31),
                 land&(temp<1),land&(rain>720),land&(rain<230)], [0,1,2,3,9,5,6,7,4], default=8).astype(np.uint8)

'''+s[b:]
s=s.replace('coast=np.minimum(dist_coast/155,7)','coast=np.minimum(navigation_distance/135,12) if name in port_names else np.minimum(dist_coast/190,5)')
s=s.replace('sites=[]\nfor name', '' 'port_names={"Veirnith","Eshvar","Shelen","Varethi","Orresh","Tharel","Ildren","Hesh","Sovar","Vesh"}\n' 'navigation_distance=nd.distance_transform_edt(~liquid)*40\n' 'shade_access=smooth(shadow.astype(float),4)\n' 'sites=[]\nfor name')
s=s.replace('score=dist*.73+desire*(.33 if name==\'Veirnith\' else .16)+slope*.063+coast-bonus-(rain/1100)', 'score=dist*.72+desire*(.33 if name==\'Veirnith\' else .19)+slope*.058+coast-bonus-rain/740-shade_access*15')
s=s.replace('score += .19*np.abs(angle-87)+np.maximum(0,angle-90)*.8','score += .34*np.abs(stellar-1.15)+.36*np.maximum(0,-stellar)+navigation_distance/280')
s=s.replace('rain=int(rain[sy,sx])))','rain=int(rain[sy,sx]), shade=bool(shadow[sy,sx]),\n         refuge=bool(shade_access[sy,sx]>.085)))')
s=s.replace('cland=coarse(land)','cland=coarse(land)\ncnavigable=coarse(liquid)')
s=s.replace('allowed &= ocean\n            cost=step*(1+np.maximum(0,-8-ct)*.15)','allowed &= cnavigable & cnavigable[ny,nx]\n            cost=step*(1+np.maximum(0,-8-ct)*.15)')
s=s.replace('cost=step*(1+steep/660+discomfort+np.where(island,0,np.where(ocean,5,11)))','cost=step*(1+steep/660+discomfort+np.where(island,0,np.where(ocean,7,13)))\n            if mode==\'travel\':\n                allowed &= islan d | ((cland|cnavigable)&(cland[ny,nx]|cnavigable[ny,nx]))'.replace('islan d','island'))
s=s.replace('open_ocean=(ocean_ids==np.argmax(np.bincount(ocean_ids))).reshape(GH,GW)', "ocean_sizes=np.bincount(ocean_ids)\nopen_ocean=cnavigable & (ocean_sizes[ocean_ids].reshape(GH,GW)>5)")
s=s.replace('designated=~land if kind==\'fish\' else land','designated=liquid if kind==\'fish\' else land')
a=s.index('# Pre-render equal-area')
b=s.index('def color(',a)
s=s[:a]+'''# Fahri belt chart: x is a full circuit along the terminator; the y-axis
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
'''+s[b:]
s=s.replace('relief+=shade[...,None]*np.where(land[...,None],1,.36)','''rock_heat=np.clip((stellar-9)/49,0,1)*land
relief=relief*(1-.61*rock_heat[...,None])+np.array([186,111,73])*.61*rock_heat[...,None]
salt_rock=color(height,[(-7200,(146,103,90)),(-4100,(167,114,86)),(-2100,(195,143,99)),(0,(228,186,129))])
salt_rock+= (noise[3]*5.5+noise[4]*3.5)[...,None]
relief=np.where(dry_basin[...,None],salt_rock,relief)
relief+=shade[...,None]*np.where(land[...,None],1,.36)
relief-=np.array([12,9,4])*shadow[...,None]*.72''')
s=s.replace('cold=(land*(np.clip((-temp-3)/21,0,1)*.57)+ice*(.22+np.clip((-temp-9)/18,0,1)*.55))[...,None]','cold=(land_ice*(.53+np.clip((-temp-14)/18,0,1)*.42)+ice*(.68+np.clip((-temp-6)/20,0,1)*.26))[...,None]')
s=s.replace('+(ice', '+(ice')
s=s.replace('[170,183,128]])','[170,183,128],[205,161,112]])')
s=s.replace('np.where((convergence>0)[...,None],np.array([245,164,110]),np.array([142,210,214]))','np.where((convergence>.16)[...,None],np.array([245,164,110]),np.where((convergence<-.16)[...,None],np.array([142,210,214]),np.array([228,209,164])))')
s=s.replace("atlas_raster(geo),'political':pol_img","atlas_raster(geo),'political':pol_img")
s=s.replace("wind=[]","""shadow_file=io.BytesIO()
shadow_mask=(nd.binary_dilation(shadow,iterations=1))[iy,ix]
shadow_img=np.dstack([np.broadcast_to(np.array([128,225,218],dtype=np.uint8),(MAP_H,MAP_W,3)),np.where(shadow_mask,156,0).astype(np.uint8)])
Image.fromarray(shadow_img,'RGBA').save(shadow_file,format='WEBP',lossless=True)
wind=[]""")
s=s.replace('np.round(cr/12).clip(0,255),coarse(biome),realmap+1]','np.round(cr/12).clip(0,255),coarse(biome),realmap+1,coarse(shadow)]')
s=s.replace("belt='data:image/webp;base64,'+base64.b64encode(belt_file.getvalue()).decode(),","belt='data:image/webp;base64,'+base64.b64encode(belt_file.getvalue()).decode(),\n          shadow='data:image/webp;base64,'+base64.b64encode(shadow_file.getvalue()).decode(),\n          projection=dict(width=MAP_W,height=MAP_H,center=BELT_CENTER,stretch=BELT_STRETCH,star=STAR_LON),")
s=s.replace("area=float(weights[~land].sum()/weights.sum()),","area=float(weights[wet].sum()/weights.sum()),liquid=float(weights[liquid].sum()/weights.sum()),\n          seaIce=float(weights[ice].sum()/weights.sum()),dry=float(weights[dry_basin].sum()/weights.sum()),\n          warmOcean=float(weights[liquid & (stellar>0)].sum()/weights.sum()),shadowCells=int(shadow.sum()),")
p.write_text(s,encoding='utf-8')
