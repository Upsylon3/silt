"""Independent cold-side economies and the three-species population model."""
import numpy as np
from scipy import ndimage as nd
from settlement_geography import to_geographic

# Name, belt bearing, altitude, realm, seat, reason for permanent occupation.
DARK_NETWORK=[
 ("Thesir Ice Quays",327.8,-17.6,2,False,"A narrow cold coast lets Thesiri farms trade bulk food for fish and cold storage. Crews work the ice edge from shore."),
 ("Meresh Outer Lead",329.8,-23.3,2,False,"Coldward crews time short trips around recurring leads near the shelf. Icehouses, gear storage and an inland grain agreement let households stay."),
 ("Ashal Icefoot",346.9,-17.1,2,False,"Ashal growers from the warm margin first traded grain here for preserved catch, and the landing kept their name. The permanent ice-edge crews are mostly Keth."),
 ("Selven Sound",14.8,-12.1,0,False,"The sound gives darkward households a nearby market in Veirnith. Workshops specialize in winter hulls and high-insulation clothing."),
 ("Lower Nereth",28.8,-16.3,5,False,"The darkward coast uses surplus power from modern turbines and regular supply from the inner sea. Heat runs along the utility route rather than collecting around a spring."),
 ("Khiren Ice Stores",46.4,-23.7,5,False,"Cold storage and repair crews serve sheltered sled traffic. The ice stays an obstacle beyond the maintained route."),
 ("Varan Iceharbor",63.8,-16.3,13,True,"Shore-based under-ice fishing and sheltered lifts at the grounded margin support a permanent darkward port. Modern wind power extends a much older economy."),
 ("Sarn Coldbank",68.6,-12.2,13,False,"Shelf currents bring food from the open belt toward the ice margin. Ice-edge crews send preserved catch and exchange goods at inland transfer points."),
 ("Varan Outer Stores",59.4,-22.8,13,False,"Repair depots store food and line equipment landward of the shelf. Households share supply with the Iceharbor through managed winter roads."),
 ("Orresh Icegate",164.9,-16.0,14,True,"A sheltered margin supplies an inland lagoon economy. Fishing and ice transport grew together, followed by modern wind-powered services."),
 ("Mareth South Banks",149.8,-23.3,14,False,"A short stretch of shelf brings the current close to shore. Permanent crews work sheltered access points and import growing staples."),
 ("Tharel Drift Station",176.4,-15.5,14,False,"A local cold supply chain joins landing crews to warehouses uproute. Unlike the deep interior it can draw on more than one shipment path."),
 ("Iresh Snowbank",217.9,-18.9,7,False,"A ridge shields housing from the harshest flow while exposed slopes power machinery. Stored food and regular freight support a predominantly Keth town."),
 ("Velan Iceworks",242.9,-18.6,7,False,"Cold-side works and warehouses serve the Ruveth approaches. Economy depends on freight storage and imported raw materials rather than a thermal spring."),
 ("Dareth Outer Bench",276.9,-39.0,10,False,"A defensible ice margin gives the existing geothermal network a storage and relay town. Heat, fuel and food are brought along the maintained corridor."),
]

def add_dark_sites(sites,lon,lat,L,P,stellar,elevation,land,biome,temp,rain,slope,shade_access):
    shore=nd.distance_transform_edt(land)
    open_distance=nd.distance_transform_edt(biome!=0)
    for name,b,a,realm,seat,description in DARK_NETWORK:
        x,y=to_geographic(b,a)
        px=np.maximum(.24,np.cos(np.radians(y)))
        dist=np.hypot(((L-x+180)%360-180)*px,P-y)
        valid=land & (abs(stellar-a)<3.9) & (dist<4.2)
        for s in sites:
            d=np.hypot(((L-s['lon']+180)%360-180)*px,P-s['lat'])
            valid &= d>.70
        if not valid.any(): continue
        soil=-(biome==2).astype(float)*.9
        economics=soil-np.minimum(shore,15)*.13-np.minimum(open_distance,30)*.04
        economics+=np.clip((temp+37)/13,0,2)-np.maximum(elevation,0)/1400-slope*.025
        iy,ix=np.unravel_index(np.argmax(np.where(valid,economics-dist*.63,-1e8)),valid.shape)
        sites.append(dict(name=name,lon=round(float(lon[ix]),3),lat=round(float(lat[iy]),3),
            realm=realm,kind='seat' if seat else 'town',text=description,z=int(elevation[iy,ix]),
            t=round(float(temp[iy,ix]),1),rain=int(rain[iy,ix]),shade=False,
            refuge=bool(shade_access[iy,ix]>.38),form='Darkward settlement network',
            cold=True,overview=name in {'Thesir Ice Quays','Selven Sound','Ashal Icefoot','Iresh Snowbank','Velan Iceworks'},
            support=1.35 if seat else .68))
    return sites

def species_distribution(habitation,altitude,temp,cell_area,urban_access,ashal_homelands,
                         lake_ashal,keth_homelands,heritage,central_network):
    """Global calibration preserves local totals and the requested species shares."""
    mass=habitation*cell_area
    mass/=mass.sum()
    deep_cold=np.clip((-altitude-25)/13,0,1)
    migration=np.clip(urban_access,0,.35)
    warm_exposure=np.exp(-.075*np.maximum(altitude-8,0))
    # The lake weight is calibrated so Varesh stays about 91% Ashal, as Silt.md gives it.
    affinity=np.stack([
        .10-.065*deep_cold+1.35*central_network+warm_exposure*np.exp(-((altitude-1.8)/14.7)**2),
        .014+.63*migration+3.95*lake_ashal+10.0*heritage[0]+(1+1.85*ashal_homelands)*
        np.exp(-((altitude-20)/7.4)**2)*np.clip((temp+6)/36,.15,1.25),
        .021+.68*migration+30.0*heritage[1]+(.28*deep_cold+
        np.exp(-((altitude+17.5)/10.3)**2)*np.clip((31-temp)/36,.21,1.35))*(1+3.4*keth_homelands)
    ])
    target=np.array([.80,.15,.05])
    distribution=affinity*mass
    for _ in range(36):
        distribution*= (target/distribution.sum(axis=(1,2)))[:,None,None]
        total=distribution.sum(axis=0)
        distribution*=np.divide(mass,total,out=np.zeros_like(mass),where=total>0)
    local=np.divide(distribution,mass,out=np.zeros_like(distribution),where=mass>0)
    return local,distribution.sum(axis=(1,2))

