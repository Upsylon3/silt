"""Settlement cases keyed to the continuous belt chart and actual relief."""
import numpy as np
from scipy import ndimage as nd

def to_geographic(bearing, altitude):
    b,a=np.radians([bearing,altitude])
    lon=(-70+np.degrees(np.arctan2(np.cos(a)*np.cos(b),np.sin(a)))+180)%360-180
    lat=np.degrees(np.arcsin(np.cos(a)*np.sin(b)))
    return float(lon),float(lat)

# Name, belt bearing, stellar altitude, siting rule, jurisdiction of influence,
# and the historical consequence. All coordinates are search centers.
CASES=[
 ("Nareth Gate",50.2,8.1,"pass",3,"Below Nareth’s upland crest, the migration road uses a gentler shoulder. Haulers kept a second town here to change loads before the climb."),
 ("Salt Gate",59,18,"well",12,"The Outer Sea closes the belt ahead. This was the last dependable place to fill vessels before families committed to the hotter detour."),
 ("Veyr Wells",70,16,"well",12,"Repeated traffic made the linked wells and cisterns a political center. Stewardship grants confer power over water and spacing between caravans."),
 ("Rim Steps",76,14,"river",12,"Runoff leaves the high coastal tongue here. Tents occupied the terrace above the wash, and later courts preserved the old right to cross its channel."),
 ("Twin Cisterns",88,16,"well",12,"Two storage basins let caravans decouple travel from the unreliable rain. Permanent households grew around inspection and repairs."),
 ("Sarn Exchange",99,15,"river",12,"Two dry-road streams of traffic meet the approach to the northern shore. Heavy cargo stops here while travelers continue on the old foot road."),
 ("High Vesh Wells",109,18,"well",11,"When wells closer to the sea flood with brine, caravans take the high road. Many of this town’s poorest plots are on the cheaper dry side."),
 ("Hesh Causeway",126,13,"shore",8,"The lightward road touches a firmer coastal shelf again. Freshwater carts and island cargo trade here without forcing every caravan out to sea."),
 ("Ashren Toll",146,18,"pass",6,"Where routes descend toward Ashren, an old right-of-way squeezes between slopes and dry basin floor. The toll station grew into a town of competing guides."),
 ("Varan Hook",72,-7,"shore",5,"The darkward tip of the long headland shortens the first exposed passage from Keth Landing. Outfitters and the western terminal of the Varan portage give crews a last chance to provision or turn back."),
 ("Inlet Watch",80,-1,"shore",5,"Ocean-side terminal of the Varan portage. Ships from Ildren call in the sheltered inlet, and the headland railway carries through passengers and sealed freight across to Varan Hook. The old lookout still watches crews leave on the offshore leg to the Sethri Skerries. When the head of the inlet freezes, ice boats keep a channel open to the quay."),
 ("Sethri Skerries",112.6,-7.3,"island",8,"Cool islands shelter small stations that repair hulls and collect freshwater. The sea passage stops here, but crossing to the skerries still requires offshore vessels and substantial stores."),
 ("Mareth Roadstead",115.7,-7.2,"island",8,"A separate group near the ice margin offers sheltered anchorages. The settled harbors cluster by landings and rain stores, with little room for inland growth."),
 ("Orresh Transshipment",160,7,"pass",6,"Sea cargo leaves the coast before reaching the lagoon capital. The overland break in the route created warehouses and competing carriage contracts."),
 ("Ruveth Narrows",205.5,3.2,"river",7,"The final coast narrows travel toward the Ruveth basin. Keepers of the low-water fords controlled access to the interior long before the modern rail compact."),
 ("Old Ruveth Landing",203.2,-0.7,"island",7,"A detached shore explains why an old landing can preserve the basin’s name. Bulk travel consolidated at the mainland settlement, leaving the island useful to pilots, fishing crews and light ferries."),
 ("Outer Ruveth Bench",224,14,"well",7,"Caravans rounding the other end of the inhabited belt used the raised bench above low salt beds. Sparse wells favor relay stations and leave long stretches empty."),
 ("Varren High Camp",242,18,"well",7,"The last wells on the high bench before the road drops into the Varren Cut. Heat keeps the camp small, but every circuit stops here to fill its stores."),
 ("Tirresh",246.5,17.5,"shore",7,"The Varren Cut, a trough of bare salt floor, runs down from the benches to the head of a sea inlet. The star stands about 17° up and barely moves, so the trough’s lightward wall throws a band of shade across its floor that never lifts. Seepage collects where the trough meets the water. The shade, the springs and the harbor made Tirresh the city of the seam, the stop between Ruveth and Eshvar where travellers settle for a generation."),
 ("Eshvar Outer Well",280,15,"well",4,"A reliable stop sits between the seam-side dry road and the Eshvar approaches. Port traffic can fill it at irregular peaks without creating a major city."),
 ("Eshvar Cut",283.5,13,"well",4,"A second salt trough reaches the coast short of Eshvar. A spring line at its foot and the shade of its lightward wall give caravans a cool stage before the Eshvar approaches."),
 ("Shelen Portage",307,3,"pass",4,"A short cut crosses between the Eshvar-side approaches and the interior valley. Porters and repairers earn more from transshipment than surrounding farms do from crops."),
 ("Lower Thesiri Fan",320,5,"river",2,"Water and fine sediment spread where streams leave steeper terrain. Dense garden settlement stops at the edges of the usable fan."),
 ("Meresh Intake",334,3,"river",2,"The cultivable land depends on headwater releases. Maintenance rights kept this canal town politically important even after freight moved to lower ground."),
 ("Ashal Shade Market",342,4,"shelter",1,"In the warm margin, houses gather on the cooler footslopes and cultivation occupies nearby open ground. The market links settlements with very different water and shade needs. Its name marks the road into the Ashal Reach; most residents are Central Fahri."),
 ("Esrath Confluence",8,9,"river",0,"A junction can exchange upland storage, lowland food and traffic moving toward Veirnith. Flood exposure keeps warehouses uphill of the working crossing."),
 ("Veirnith Outer Quays",23,2,"shore",0,"The largest city can distribute its harbor risk. Outer quays take cargo that does not need to enter the urban reservoirs and flood-control district."),
 ("Nereth Heat Steps",28,-7,"shelter",5,"The darkward valley needs reliable heat before it can sustain much settlement. Buildings cluster by a service line and leave unused land between it and the next intake."),
 ("Khiren Relay",53,-10,"shelter",5,"The early detour favored the hotter flank. Modern service towns on the colder side stayed small, even when engineering made the road passable. Mainland traffic for the Khiren Ice Stores leaves the road here."),
 ("Vesh Rain Stair",113,13,"river",11,"Rain descending from the high ground supports an elongated horticultural strip above the harbor. A narrow road and a finite catchment cap expansion."),
 ("Ildren Beacon Port",128,3,"island",8,"Protected harbors, repair capacity and pilots make this the place where coasting families become through-traders. Larger ships need the deeper side of the island."),
 ("Ashren Freshwater Neck",152,10,"river",6,"The last reliable water on the coast gives Ashren’s carrier families leverage over inland merchants. A drier competing port never acquired the same traffic."),
 ("Iresh Store Banks",211,2,"river",7,"A lower basin stores food for Ruveth and for travelers on the return side. Local building follows the edge of reliable floodwater instead of the nearest straight road."),
 ("Sovar Salt Road",193,12,"well",9,"The warm shelf supplies salt and raw material but needs food from wetter districts. Freight grows along a narrow service road while most of the basin stays empty."),
 ("Erevan Ore Spur",215,25,"mine",9,"Ore can justify a higher, hotter site than households would choose. A mining spur supplies it, while its workforce and services cluster lower down."),
 ("Dareth Heat Anchor",273,-36,"shelter",10,"Darkward support is concentrated around engineered heat. The well-watered appearance of thawed ground masks the cost of fuel, storage and outside supplies."),
 ("Senreth Crossing",358,6,"river",0,"Central Fahri market city on the dry Esrath road. Raised warehouses and deep cisterns keep trade moving through drought years."),
 ("Voren Basin",176,1,"river",6,"Central Fahri basin city. Freshwater, inland carriage and access to Orresh's lagoon economy support several adjoining towns."),
 ("Tharven Quays",194,5,"shore",9,"Central Fahri shore city on the Sovar–Ruveth approaches. Freight shifts between shallow-water routes, inland work sites and lower-belt service towns."),
]

RULES={
 "pass": "Pass and portage", "well": "Wells and storage", "river": "River and alluvial ground",
 "shore": "Harbor and shore access", "island": "Island and landing",
 "shelter": "Thermal shelter", "mine": "Mineral access"
}

def build_cases(sites, lon, lat, L, P, elevation, land, liquid, temp, rain, flow,
                slope, shadow_access, biome, warm_refuge, main_walk):
    relief=np.maximum(0,elevation)
    dr=np.clip(rain/600,0,2.5)
    water=np.minimum(5,np.log1p(flow))
    steps=nd.distance_transform_edt(~liquid)
    coast=np.exp(-(steps/5.0)**2)
    dryness=biome==9
    scores={
      "pass": water*.20 + dr*.18 - np.abs(relief-280)/780 - slope*.065,
      "well": dr*.60 + water*.64 - slope*.041 + (dryness*.27),
      "river": dr*.78 + water*.98 - slope*.063 - relief/1900,
      "shore": 4.2*coast + dr*.39 + water*.29 - slope*.047 - relief/1100,
      "island": 4.6*coast + dr*.28 - relief/1250 - slope*.032,
      "shelter": 3.3*shadow_access + warm_refuge*2.1 + dr*.39 + water*.39 - slope*.04,
      "mine": relief/2100 + slope*.027 + dr*.17,
    }
    valid_base=land & (biome!=2)
    for name,b,a,form,realm,description in CASES:
        x,y=to_geographic(b,a)
        cos=max(.23,np.cos(np.radians(y)))
        dist=np.hypot(((L-x+180)%360-180)*cos,P-y)
        max_dist=.80 if form=="island" else 6 if form=="river" or name=="Nareth Gate" else 4.3
        footprint=dist<(9 if name=="Dareth Heat Anchor" else max_dist)
        near=np.zeros_like(L)
        local_lon=L[footprint]
        local_lat=P[footprint]
        nearest=np.full(local_lon.shape,180.)
        for place in sites:
            nearest=np.minimum(nearest,np.hypot(((local_lon-place["lon"]+180)%360-180)*cos,local_lat-place["lat"]))
        near[footprint]=nearest
        valid=valid_base & (dist<max_dist) & (near>(.33 if form=="island" else .60))
        if name=="Dareth Heat Anchor":
            valid=land&(dist<9)&(near>.70)&(temp>-13)
        elif form=="island":
            valid&=(steps<7)&(temp>-17)
        else:
            valid&=(temp>-16)&(temp<62)
        if form=="shore": valid&=steps<(3 if name=="Hesh Causeway" else 16)
        if name=="Ruveth Narrows": valid&=main_walk
        if name=="Nareth Gate": valid&=(relief<2100)&main_walk
        if name=="Varren High Camp": valid&=relief>600
        if form=="river":
            water_supply=valid&((rain>225)|(flow>8))
            if water_supply.any(): valid=water_supply
        if not valid.any():
            continue
        score=scores[form]-dist*(2.45 if form=="island" else .85)
        if form!="shelter":
            # Silt.md: "Smaller shadows farther lightward can matter more to a
            # settlement because they cut direct radiation in hotter country."
            # Under a star that never sets, hot towns favor terrain shade.
            score=score+2.2*shadow_access*np.clip((temp-34)/8,0,1)
        iy,ix=np.unravel_index(np.argmax(np.where(valid,score,-1e9)),score.shape)
        sites.append(dict(name=name,lon=round(float(lon[ix]),3),lat=round(float(lat[iy]),3),
                         realm=realm,kind="seat" if name=="Veyr Wells" else "town",
                         text=description,z=int(elevation[iy,ix]),t=round(float(temp[iy,ix]),1),
                         rain=int(rain[iy,ix]),shade=bool(shadow_access[iy,ix]>.97),
                         refuge=bool(shadow_access[iy,ix]>.38),form=RULES[form]))
    return sites
