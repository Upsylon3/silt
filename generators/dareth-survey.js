const darethLayers=[
 ['dareth-survey','Regional survey','Dareth and the outer benches'],
 ['dareth-heat','City & heat','Dareth city and its heat network'],
 ['dareth-section','Geothermal section','From deep brine to district heat']
];
const darethProjection={
 'dareth-survey':'Regional survey · 848 × 530 km',
 'dareth-heat':'City plan · 32 × 20 km',
 'dareth-section':'Schematic section · heights exaggerated'
};
const darethOverlays={
 'dareth-survey':[['places','Place names'],['routes','Freight lines'],['thermal','Thermal fields']],
 'dareth-heat':[['places','Place names'],['fabric','Building footprints'],['network','Heat network']],
 'dareth-section':[['flow','Fluid movement'],['faults','Fault corridors']]
};
const darethLegend={
 'dareth-survey':[['s','#809fae','Permanent frost terrain'],['s','#b18c57','Thermal field location'],['l','#d6bd8a','Rail'],['d','#b0d1d9','Maintained freight road'],['p','#fae0a4','Regional seat']],
 'dareth-heat':[['s','#aca582','Heated blocks'],['s','#476b7e','Stream & storage'],['l','#efb46e','Heat supply'],['d','#81c7dc','District return'],['l','#b7c4bd','Rail & freight']],
 'dareth-section':[['s','#a87856','Geothermal reservoir'],['l','#efb46e','Production & hot-water supply'],['d','#81c7dc','Reinjection & cooled return'],['s','#adccd3','Frozen ground']]
};
const darethCity={unit:.02,heat:240,storage:1.8};
const darethRegion={unit:.53,lon:107,lat:-49.38};
const darethAnchor=sitesByName.get('Dareth');
const darethLatitudeUnit=6200*radians;
const darethLongitudeUnit=darethLatitudeUnit*Math.cos(darethRegion.lat*radians);
function darethRegionPoint(lon,lat){
 return [800+(lon-darethRegion.lon)*darethLongitudeUnit/darethRegion.unit,
         500-(lat-darethRegion.lat)*darethLatitudeUnit/darethRegion.unit];
}
const darethRegionSites=atlas.sites.filter(site=>site.realm===darethAnchor.realm).map(site=>{
 const [x,y]=darethRegionPoint(site.lon,site.lat);
 const detail={
   'Dareth':'The original wellhead and spring court grew into the city. Heat-intensive workshops and compact residential benches are concentrated where the utility can serve them.',
   'Kelvar':'Rail freight comes in through Kelvar. Wheel shops, insulated warehouses and heated rest shelters let the city hold supplies through a closure.',
   'Dareth Heat Anchor':'An outlying thermal pocket with a separate small loop. Crews keep the local springs and a reserve depot in service. The city mains serve the Dareth basin.',
   'Dareth Outer Bench':'Cargo is broken into smaller loads at the outer road bench. Archived shelter allotments still determine which carriers get access to the warm rooms during a closure.'
 };
 return {...site,x,y,surveyText:detail[site.name]??site.text};
});
const darethSites=[
 {name:'Old Spring Court',kind:'town',x:604,y:558,text:'The first permanent shelter stood on a basalt ledge over seep water. Its court now administers heat shares, keeps the original well register and hears disputes over access to the refuge halls.'},
 {name:'Bench Housing',kind:'town',x:805,y:508,text:'Dense insulated courtyards are connected by indoor galleries. Shared entrances and short pipe runs keep the serviceable housing area compact.'},
 {name:'North Lodge',kind:'town',x:870,y:343,text:'The northern housing terraces sit above flood channels. The lodge doubles as a heated shelter during maintenance closures.'},
 {name:'Foundry Bench',kind:'town',x:1018,y:636,text:'Vehicle repair, ceramic kilns and casting occupy the freight side of the valley. The utility can isolate these industrial branches while maintaining the residential loop.'},
 {name:'Reserve Yards',kind:'town',x:1202,y:590,text:'Insulated sheds hold imported staples beside the rail sidings. Shops use low-grade heat for drying and curing. Unheated chambers provide cold storage.'},
 {name:'Production well pads',kind:'known',x:526,y:710,text:'Wells tap hot fracture water beneath the bench. A separate fluid circuit carries its heat through exchangers. Operators alternate pads and monitor pressure and temperature.'},
 {name:'Plate Exchange',kind:'known',x:688,y:655,text:'The municipal heat utility transfers energy from geothermal brine into a clean, sealed district circuit. Drinking water has its own source and pipes.'},
 {name:'North hot-water tanks',kind:'known',x:1007,y:328,text:'Insulated tanks store around 1.8 GWh of usable heat in the working model. That is about seven and a half hours at a 240 MW draw. Shelter circuits get priority during a prolonged outage.'},
 {name:'Reinjection pads',kind:'known',x:1294,y:752,text:'Cooled geothermal fluid is returned through a separate well field. The separation helps maintain reservoir pressure while delaying the arrival of cooled water at the producing fractures.'},
 {name:'Kelvar rail approach',kind:'known',x:1480,y:672,text:'The freight line enters over the higher bench so switchyards and heated maintenance sheds sit above the thawwater channels. Routes to Kelvar and the Outer Bench appear on the regional survey.'}
];
function darethGazetteer(){
 if(layer==='dareth-survey')return darethRegionSites;
 if(layer==='dareth-heat')return darethSites;
 return [];
}

const darethRasterCache=new Map();
const darethDistricts=[
 {outline:[[457,558],[493,498],[548,470],[611,467],[682,478],[728,503],[708,551],[697,582],[641,616],[572,635],[474,608]],color:'#9c977b',grid:[8.3,7.8],id:11},
 {outline:[[656,462],[712,430],[796,416],[882,431],[937,458],[965,494],[944,548],[901,565],[846,584],[788,579],[733,553],[708,506]],color:'#8e987e',grid:[7.5,7],id:20},
 {outline:[[731,337],[753,307],[804,280],[877,282],[932,302],[986,322],[998,352],[960,382],[901,405],[826,406],[756,380]],color:'#8e9a84',grid:[8.6,7.5],id:30},
 {outline:[[863,620],[914,597],[985,574],[1075,570],[1147,589],[1181,622],[1139,654],[1058,685],[978,688],[911,661]],color:'#a68c71',grid:[16,11],id:44},
 {outline:[[1086,555],[1144,520],[1211,505],[1272,522],[1320,566],[1294,619],[1221,641],[1162,609],[1119,602]],color:'#8a897d',grid:[17,14],id:53}
];
const darethRails=[[142,716],[362,707],[585,689],[807,672],[1019,662],[1219,645],[1478,670],[1600,693]];
const darethCityRoads=[
 [[385,608],[527,592],[688,566],[897,558],[1088,559],[1192,578],[1385,615]],
 [[552,649],[584,571],[658,474],[776,405],[905,379],[1011,358]],
 [[695,650],[784,606],[915,600],[1078,616],[1241,621]],
 [[813,403],[858,470],[918,552],[999,641]]
];
const darethHeatSupply=[
 [[688,655],[716,585],[886,553],[950,486],[1007,328]],
 [[716,585],[642,567],[580,554],[499,555]],
 [[886,553],[812,485],[825,381],[870,343]],
 [[886,553],[996,598],[1127,616],[1202,590],[1300,602]]
];
const darethHeatReturn=[
 [[1007,328],[975,478],[909,569],[725,600],[704,655]],
 [[499,566],[583,568],[646,580],[725,600]],
 [[870,356],[838,385],[826,484],[909,569]],
 [[1300,616],[1202,609],[1125,630],[985,610],[909,569]]
];
function darethCityStream(x){
 return 844-36*Math.sin(x/258)+23*Math.sin(x/96)+6*Math.sin(x/33);
}
function darethRegionTerrain(){
 if(darethRasterCache.has('region'))return darethRasterCache.get('region');
 const map=document.createElement('canvas');map.width=640;map.height=400;
 const c=map.getContext('2d'),pixels=c.createImageData(map.width,map.height);
 const navWidth=atlas.navigation.width,navHeight=atlas.navigation.height;
 const heightAt=(lon,lat)=>{
   const x=lon+179.5,y=89.5-lat,i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j;
   const z=(a,b)=>(packed[(b*360+a)*8]-128)*45;
   return z(i,j)*(1-u)*(1-v)+z(i+1,j)*u*(1-v)+z(i,j+1)*(1-u)*v+z(i+1,j+1)*u*v;
 };
 const groundColor=(lon,lat)=>{
   const x=(lon+180)*navWidth/360-.5,y=(90-lat)*navHeight/180-.5;
   const i=Math.floor(x),j=Math.floor(y),u=x-i,v=y-j;
   const color=(column,row)=>{
     const k=row*navWidth+column,bio=(navSurface[k>>1]>>((k&1)*4))&15;
     return bio===2?[108,137,151]:bio===1?[81,118,141]:bio===0?[53,94,111]:[73,105,115];
   };
   const nw=color(i,j),ne=color(i+1,j),sw=color(i,j+1),se=color(i+1,j+1);
   return nw.map((value,c)=>value*(1-u)*(1-v)+ne[c]*u*(1-v)+sw[c]*(1-u)*v+se[c]*u*v);
 };
 for(let y=0;y<map.height;y++)for(let x=0;x<map.width;x++){
   const lo=darethRegion.lon+(x/map.width*1600-800)*darethRegion.unit/darethLongitudeUnit;
   const la=darethRegion.lat-(y/map.height*1000-500)*darethRegion.unit/darethLatitudeUnit;
   // Average the surface classes over about one grid cell so their edges blend.
   const z=heightAt(lo,la),hue=[0,0,0];
   for(const [a,b] of [[0,0],[.22,0],[-.22,0],[0,.16],[0,-.16],[.16,.12],[-.16,.12],[.16,-.12],[-.16,-.12]]){
     const sample=groundColor(lo+a,la+b);for(let k=0;k<3;k++)hue[k]+=sample[k]/9;
   }
   const slope=heightAt(lo+.065,la+.065)-heightAt(lo-.065,la-.065);
   const streak=(Math.sin(29*lo+17*la)+Math.cos(8*lo-22*la))*.8;
   const contour=Math.abs(z/180-Math.round(z/180))<.019?-8:0;
   const accent=(z-530)*.045+slope*.32+streak+contour;
   const p=(y*map.width+x)*4;
   for(let channel=0;channel<3;channel++)pixels.data[p+channel]=hue[channel]+accent;
   pixels.data[p+3]=255;
 }
 c.putImageData(pixels,0,0);
 darethRasterCache.set('region',map);return map;
}
function darethCityTerrain(fabric){
 const key=fabric?'city-fabric':'city-terrain';
 if(darethRasterCache.has(key))return darethRasterCache.get(key);
 const map=document.createElement('canvas');map.width=2240;map.height=1400;
 const c=map.getContext('2d');c.scale(1.4,1.4);
 const bg=c.createLinearGradient(0,0,0,1000);
 bg.addColorStop(0,'#9eb6bd');bg.addColorStop(.23,'#708e9a');bg.addColorStop(.47,'#697d83');
 bg.addColorStop(.66,'#6d7a78');bg.addColorStop(.82,'#4f707a');bg.addColorStop(1,'#a1b7bb');
 c.fillStyle=bg;c.fillRect(0,0,1600,1000);
 const ridge=y=>Array.from({length:90},(_,i)=>{
   const x=i*1600/89;
   return [x,y+52*Math.sin(.003*x+1.1)+26*Math.sin(.012*x+y/159)+13*Math.sin(x/39)];
 });
 for(let i=0;i<34;i++)flatLine(c,ridge(3+i*29),i%4===0?'#233b4781':'#304a4f49',i%4===0?1.3:.8);
 const tributaries=[[[374,174],[408,271],[479,318],[498,464],[467,616],[410,765]],
  [[1073,119],[1057,236],[1014,287],[1048,424],[1071,493],[1084,609],[1120,829]],
  [[201,617],[309,646],[372,702],[410,765],[449,826]]];
 for(const creek of tributaries){flatLine(c,creek,'#b5c5bb91',3.1);flatLine(c,creek,'#3f6878',1.85);}
 const stream=Array.from({length:164},(_,i)=>[i*1600/163,darethCityStream(i*1600/163)]);
 polygon(c,[...stream.map(([x,y])=>[x,y-7]),...stream.slice().reverse().map(([x,y])=>[x,y+8])],'#4b8497','#c6deda',1);
 for(const [x,y,rx,ry] of [[344,734,63,28],[959,825,45,22],[1412,863,81,27]]){
   c.beginPath();c.ellipse(x,y,rx,ry,.2,0,2*Math.PI);c.fillStyle='#487283';c.fill();c.strokeStyle='#a1c4cb';c.stroke();
 }
 for(const district of darethDistricts){
   const xs=district.outline.map(p=>p[0]),ys=district.outline.map(p=>p[1]),[sx,sy]=district.grid;
   c.save();c.beginPath();c.moveTo(...district.outline[0]);
   for(const point of district.outline.slice(1))c.lineTo(...point);
   c.closePath();c.fillStyle=district.color;c.fill();c.clip();
   if(fabric){
     const firstRow=Math.floor(Math.min(...ys)/sy),rowLimit=Math.ceil(Math.max(...ys)/sy);
     const firstColumn=Math.floor(Math.min(...xs)/sx),columnLimit=Math.ceil(Math.max(...xs)/sx);
     for(let row=firstRow;row<rowLimit;row++){
       for(let col=firstColumn;col<columnLimit;col++){
         if(row%5===0||col%6===0)continue;
         const mix=(Math.sin(36.63*col+79.18*row+district.id)*9352.17)%1;
         const fraction=Math.abs(mix);
         if(fraction<.085)continue;
         const offset=(row%2)*sx*.13;
         const left=col*sx+offset,top=row*sy;
         const bw=sx*(.32+fraction*.43),bh=sy*(.33+fraction*.4);
         c.fillStyle='#253940c5';c.fillRect(left+.7,top+.7,bw,bh);
         c.fillStyle=fraction>.63?'#e3d1a6':'#babaa2';c.fillRect(left,top,bw,bh);
         if(fraction>.7){c.fillStyle='#ebe2c080';c.fillRect(left,top,bw,.6);}
       }
     }
   }
   c.restore();
 }
 for(const road of darethCityRoads){flatLine(c,road,'#354344',4);flatLine(c,road,'#c1b698',1.6);}
 for(const lift of [-4,0,4])flatLine(c,darethRails.map(([x,y])=>[x,y+lift]),'#273c48',1.9);
 for(const station of [[688,655,59,28],[1007,328,47,23],[1202,614,90,27],[526,711,36,22],[1294,751,33,19]]){
   const [x,y,rx,ry]=station;
   c.fillStyle='#494a43';c.strokeStyle='#d6bd8f';c.lineWidth=2;
   c.fillRect(x-rx/2,y-ry/2,rx,ry);c.strokeRect(x-rx/2,y-ry/2,rx,ry);
   for(let i=x-rx/2+5;i<x+rx/2-2;i+=6)flatLine(c,[[i,y-ry/2+4],[i,y+ry/2-4]],'#c9b28f',1.05);
 }
 darethRasterCache.set(key,map);return map;
}

function drawDareth(f){
 if(layer==='dareth-section'){drawDarethSection(f);return;}
 const region=layer==='dareth-survey',options=flags[layer];
 const P=point=>toScreen(...point,f);
 const trace=(path,color,size,dash=[])=>flatLine(ctx,path.map(P),color,size,dash);
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 ctx.drawImage(region?darethRegionTerrain():darethCityTerrain(options.has('fabric')),f.x,f.y,1600*f.scale,1000*f.scale);
 if(region){
   if(options.has('thermal')){
     for(const [name,extent] of [['Dareth',145],['Dareth Heat Anchor',56]]){
       const field=darethRegionSites.find(site=>site.name===name);
       if(!field)continue;
       const [x,y]=P([field.x,field.y]),radius=extent*f.scale;
       const halo=ctx.createRadialGradient(x,y,3*f.scale,x,y,radius);
       halo.addColorStop(0,'#f0c77ba0');halo.addColorStop(.45,'#d3ae665e');halo.addColorStop(1,'#b6873b00');
       ctx.fillStyle=halo;ctx.fillRect(x-radius,y-radius,radius*2,radius*2);
     }
   }
   if(options.has('routes')){
     const inRegion=route=>route.name.split(' · ').every(name=>darethRegionSites.some(s=>s.name===name));
     for(const route of atlas.darkRoutes.filter(inRegion)){
       const path=route.points.map(p=>darethRegionPoint(...p));
       trace(path,'#263d48',3.6);trace(path,'#c5e1df',1.4,[6,4]);
     }
     for(const route of atlas.rail.filter(inRegion))trace(route.points.map(p=>darethRegionPoint(...p)),'#e9c98f',1.25);
   }
   if(width>620){
     geoLabel('D A R E T H   H I G H L A N D S',...P([642,184]),{color:'#e7e9db',size:11});
     geoLabel('F R O S T   U P L A N D S',...P([1314,156]),{color:'#d4e3e3',size:10});
   }
 }else{
   if(options.has('network')){
     for(const path of darethHeatSupply){trace(path,'#442c2b',4.6);trace(path,'#f3b36e',2);}
     for(const path of darethHeatReturn)trace(path,'#aacfe1',1.65,[4,3]);
     trace([[526,710],[599,679],[688,655]],'#ffe0a4',2.15);
     trace([[688,655],[833,698],[1081,713],[1294,752]],'#73a9b9',1.85,[5,4]);
   }
   if(width>620){
     geoLabel('N O R T H   B E N C H',...P([723,180]),{color:'#e7ede4',size:10});
     geoLabel('T H A W W A T E R   C H A N N E L',...P([757,928]),{color:'#d3e8e9',size:10});
   }
 }
 for(const site of darethGazetteer()){
   if(!options.has('places')&&site!==selected)continue;
   const [x,y]=P([site.x,site.y]);
   marker(site,x,y,selected===site,site.kind);
   if(width>475||site===selected){
     const nearRight=site.x>1380;
     geoLabel(site.name,x+(nearRight?-8:8),y-9,{align:nearRight?'right':'left',size:site.kind==='seat'?14:11,color:site.kind==='known'?'#f3d7a9':'#f1e5c8',force:site===selected,halo:3.3});
   }
 }
 ctx.restore();
 ctx.strokeStyle='#a7bec3';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,1600*f.scale,1000*f.scale);
 const unit=region?darethRegion.unit:darethCity.unit;
 const scaleKm=region?(camera.zoom>2.4?25:100):(camera.zoom>2.6?1:4);
 const x=Math.max(18,f.x+14),y=Math.min(height-14,f.y+1000*f.scale-16),bar=scaleKm/unit*f.scale;
 if(bar>12&&x+bar+60<width){
   gridline(x,y,x+bar,y,'#dde6dc');gridline(x,y-4,x,y+4,'#dde6dc');gridline(x+bar,y-4,x+bar,y+4,'#dde6dc');
   geoLabel(scaleKm+' km',x+bar+7,y,{align:'left',size:11,color:'#deebe6'});
 }
 // Dareth lies beyond the terminator, so lightward is toward the south pole here.
 if(width>475)geoLabel('LIGHTWARD ↓',Math.max(64,f.x+64),Math.max(21,f.y+24),{size:11,color:'#e1edeb'});
}

function drawDarethSection(f){
 const P=point=>toScreen(...point,f);
 const surface=(path,color,stroke)=>polygon(ctx,path.map(P),color,stroke,1.15);
 const trace=(path,color,size,dash=[])=>flatLine(ctx,path.map(P),color,size,dash);
 const upper=[[0,346],[138,323],[252,293],[354,297],[454,341],[571,366],[709,344],[837,345],[934,374],[1054,350],[1141,313],[1262,286],[1393,310],[1600,342]];
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 ctx.fillStyle='#223a48';ctx.fillRect(f.x,f.y,1600*f.scale,1000*f.scale);
 surface([...upper,[1600,1000],[0,1000]],'#51545e','#b2c9d0');
 surface([[0,490],[243,460],[458,489],[663,514],[891,482],[1118,452],[1351,432],[1600,478],[1600,1000],[0,1000]],'#66605f');
 surface([[0,720],[180,672],[364,674],[568,717],[740,699],[947,673],[1112,653],[1292,701],[1468,698],[1600,713],[1600,1000],[0,1000]],'#60504e');
 surface([[245,744],[392,716],[557,711],[686,733],[807,696],[959,674],[1088,700],[1218,756],[1148,853],[998,890],[782,879],[586,906],[419,891],[271,842]],'#bc805a','#dca16a');
 for(const [x,y,rx,ry] of [[350,792,120,28],[603,817,172,38],[936,760,173,29],[1040,833,110,21]]){
   const [cx,cy]=P([x,y]);ctx.beginPath();ctx.ellipse(cx,cy,rx*f.scale,ry*f.scale,-.12,0,2*Math.PI);ctx.strokeStyle='#e6ba8da0';ctx.lineWidth=.9;ctx.stroke();
 }
 surface([...upper,...upper.slice().reverse().map(([x,y])=>[x,y+(x>460&&x<1100?30:42)])],'#94bac8','#cce1e0');
 if(flags[layer].has('faults')){
   trace([[287,309],[376,489],[472,681],[532,951]],'#e8cfab80',2,[6,4]);
   trace([[1115,326],[1065,488],[1013,700],[963,989]],'#e8cfab80',2,[6,4]);
 }
 for(const [x,y,w,h] of [[482,339,41,17],[613,322,58,33],[765,307,43,37],[817,319,29,27],[1021,328,49,21]]){
   const [sx,sy]=P([x,y]);ctx.fillStyle='#e1c192';ctx.strokeStyle='#283d47';ctx.lineWidth=1;
   ctx.fillRect(sx,sy,w*f.scale,h*f.scale);ctx.strokeRect(sx,sy,w*f.scale,h*f.scale);
 }
 const production=[[460,793],[476,634],[498,520],[502,360],[550,341],[613,341]];
 const reinjection=[[641,354],[698,409],[823,419],[1030,417],[1044,571],[1095,790]];
 const supply=[[667,337],[702,322],[766,322],[816,333],[909,341]];
 const cooled=[[909,354],[810,350],[738,341],[671,350]];
 for(const path of [production,reinjection,supply,cooled])trace(path,'#2b333a',5);
 if(flags[layer].has('flow')){
   trace(production,'#efb46e',2.8);trace(supply,'#efb46e',2.4);
   trace(reinjection,'#82bfd4',2.7,[5,3]);trace(cooled,'#82bfd4',2.1,[4,3]);
   for(const [end,start,color] of [[4,2,'#efb46e'],[5,4,'#82bfd4']]){
     const path=end===4?production:reinjection;
     const [x,y]=P(path[end]),[u,v]=P(path[start]);
     const len=Math.hypot(x-u,y-v);
     if(len>0)arrow(x,y,(x-u)/len*15,(y-v)/len*15,color,1.6);
   }
 }
 const annotate=(name,x,y,color='#f1e8d8',size=11)=>geoLabel(name,...P([x,y]),{size,color,halo:3.2});
 annotate('PRODUCTION WELLS',436,273);annotate('PLATE EXCHANGE',648,257);annotate('HEATED WARDS',842,258);
 annotate('REINJECTION',1082,260);annotate('FROZEN GROUND',1351,272,'#d7e5e6');
 annotate('FRACTURED GEOTHERMAL RESERVOIR',754,807,'#ffdfaa',12);
 annotate('District loop',853,386,'#e6e9dc',10);
 annotate('0 km',119,349,'#e6e9dc',10);annotate('1 km',119,496,'#e6e9dc',10);
 annotate('2 km',119,646,'#e6e9dc',10);annotate('3 km',119,797,'#e6e9dc',10);
 for(const y of [349,496,646,797])trace([[151,y],[176,y]],'#d1dcd5',.85);
 ctx.restore();ctx.strokeStyle='#a6bfc4';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,1600*f.scale,1000*f.scale);
}

function renderDarethInspector(box){
 const region=layer==='dareth-survey',section=layer==='dareth-section';
 if(selected){
   addText(box,'div',region?'Regional gazetteer':selected.kind==='known'?'Heat & freight infrastructure':'City district','eyebrow');
   addText(box,'h2',selected.name);
   addText(box,'p',selected.surveyText??selected.text);
   if(selected.residents)addText(box,'p',peopleLabel(selected.residents)+' estimated residents · '+selected.z.toLocaleString('en')+' m elevation','meta');
   if(region&&selected.name==='Dareth'){
     const city=addText(box,'button','Open city & heat plan','action');city.type='button';city.onclick=()=>setLayer('dareth-heat');
   }
   return;
 }
 if(section){
   addText(box,'div','Geothermal section','eyebrow');addText(box,'h2','Two water circuits');
   addText(box,'p','Deep wells bring hot brine up the fractures. Heat passes across plates into a separate district loop. Cooled brine returns through distant wells that help hold reservoir pressure.');
   addText(box,'p','The fault geometry and depths shown are a working section. City heating draws from multiple wells. Drinking water has a separate intake.','small');
 }else if(region){
   addText(box,'div','Darkward stronghold','eyebrow');addText(box,'h2','Dareth');
   addText(box,'p','Warm springs made a permanent refuge possible in the dark. Dareth now anchors a set of settlements along freight routes, with a separate thermal pocket at the Heat Anchor.');
   addText(box,'p',peopleLabel(darethAnchor.residents)+' in the city · '+peopleLabel(darethRegionSites.reduce((sum,p)=>sum+p.residents,0))+' across the four named places','meta');
   const city=addText(box,'button','Open city & heat plan','action');city.type='button';city.onclick=()=>setLayer('dareth-heat');
 }else{
   addText(box,'div','City and utilities','eyebrow');addText(box,'h2','The heated benches');
   addText(box,'p','Dareth packs housing and shelter halls along the short residential loops. Freight and workshops occupy the outer bench, where the utility can trim industrial demand during a closure.');
   addText(box,'p',darethCity.heat+' MW thermal delivery · '+darethCity.storage+' GWh usable heat storage','meta');
   addText(box,'p','The city plan shows proposed street blocks. The heat and storage figures are working engineering estimates.','small');
   const sectionButton=addText(box,'button','Open geothermal section','action');sectionButton.type='button';sectionButton.onclick=()=>setLayer('dareth-section');
 }
}
function darethReadout(x,y){
 if(layer==='dareth-section')return 'Geothermal section · schematic';
 const unit=layer==='dareth-survey'?darethRegion.unit:darethCity.unit;
 const origin=layer==='dareth-survey'?[800,500]:[0,1000];
 return ((x-origin[0])*unit).toFixed(1)+' km E · '+((origin[1]-y)*unit).toFixed(1)+' km N';
}
