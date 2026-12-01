from pathlib import Path
p=Path('work/generate.py')
s=p.read_text(encoding='utf-8')
def edit(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b)
edit('wet=basin & (stellar<=evap_edge) & (stellar<23)','''wet=basin & (stellar<=evap_edge) & (stellar<=17)
# Warmward arms must connect to water on the belt; isolated pans run dry.
seed=np.tile(wet&(stellar<=0)&(stellar>=-12),(1,3))
connected_seas=nd.binary_propagation(seed,mask=np.tile(wet,(1,3)),structure=np.ones((3,3),dtype=bool))[:,W:2*W]
wet&=connected_seas|(stellar<=0)''')
edit('height=np.clip(bed,-7300,7100)','height=np.clip(bed,-7300,9400)')
edit('Capital of the Ashal Reach on a Great Lake-sized freshwater basin. The escarpment shades most of the lake and the city commands its outlet.','Deep-lightward capital on the largest freshwater lake in Silt. Founders sought land and water outside the crowded belt. The city became an inland food and water market.')
edit(' ["Upper Varesh",2.34,-10.98,1,"town","The old inland water-market retains the historic Varesh district name. The modern capital and lake charter are on the lower shore."],',''' ["Varesh Gate",14.58,-18.90,1,"town","Belt-side watering and transfer point on the old Eshvar–Ruveth road. The later inland expedition departed from here."],
 ["Upper Varesh",2.34,-10.98,1,"town","Old lightward water market and caravan depot between the belt and the inland Varesh settlements."],
 ["Seln Wells",*varesh_geo(-130,-690),1,"town","Protected wells and repair depots divide a long, exposed inland journey into stages."],''')
edit('Coldward refuge built around a narrow geothermal service corridor and pooled utilities. Long-distance supply comes across land and ice rather than by open-water shipping.','Deep-darkward town where a dependable geothermal field made permanent heated housing and workshops possible. Repair, cold storage and heat services pay for supplies hauled over land and ice.')
edit("shore_temp=.8*np.mean(temp[varesh_lake])+.2*np.clip(temp[sy,sx],8,31)","shore_temp=.8*27.5+.2*np.clip(temp[sy,sx],12,47)")
edit("    sites.append(dict(name=name,lon=round(float(lon[sx]),3),lat=round(float(lat[sy]),3),\n         realm=realm,kind=rank,text=description,z=int(round(height[sy,sx])),t=round(float(temp[sy,sx]),1),rain=int(rain[sy,sx]), shade=bool(shadow[sy,sx]),","""    local_lon,local_lat=(x,y) if name=='Varesh' else (lon[sx],lat[sy])
    sites.append(dict(name=name,lon=round(float(local_lon),3),lat=round(float(local_lat),3),
         realm=realm,kind=rank,text=description,z=LAKE_LEVEL+15 if name=='Varesh' else int(round(height[sy,sx])),
         t=27.5 if name=='Varesh' else round(float(temp[sy,sx]),1),rain=int(rain[sy,sx]), shade=name=='Varesh' or bool(shadow[sy,sx]),""")
edit("'Veirnith','Esrath','Varesh','Ashal Var'","'Veirnith','Esrath','Varesh Gate','Ashal Var'")
edit("['Varesh','Upper Varesh'],['Westwater','Varesh','East Spill']", "['Varesh Gate','Upper Varesh','Seln Wells','Varesh'],['Westwater','Varesh','East Spill']")
edit("'Havreth','Veirnith','Varesh','Selath'","'Havreth','Veirnith','Varesh Gate','Selath'")
edit('"Thesir","Meresh Intake","Westwater","Varesh","Ashal Shade Market"','"Thesir","Meresh Intake","Varesh Gate","Ashal Shade Market"')
edit('described the same country.")','''described the same country."),
 ("varesh","Varesh inland road","foot",
  ["Varesh Gate","Upper Varesh","Seln Wells","Varesh"],
  "This later branch leaves the crowded migration road. Reliable water and room to settle in the scarp’s lee justify a long, exposed crossing. Wells and freight depots break it into stages.")''')
edit("'ruveth':1.65,'return':.47}","'ruveth':1.65,'return':.47,'varesh':.54}")
edit('(6950,(244,239,224))','(6950,(223,217,201)),(9250,(246,240,225))')
edit('warmOcean=float(weights[liquid & (stellar>0)].sum()/weights.sum()),','warmOcean=float(weights[liquid & (stellar>0)].sum()/weights.sum()),openSeaMaxStellar=float(stellar[liquid].max()),')
p.write_text(s,encoding='utf-8')
