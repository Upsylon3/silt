'use strict';
const atlas = JSON.parse(document.getElementById('planet-data').textContent);
const byId = id => document.getElementById(id);
const canvas = byId('map');
const stage = byId('stage');
let ctx = canvas.getContext('2d');
const radians = Math.PI / 180;
const survey=atlas.projection;
const WORLD_W=survey.width, WORLD_H=survey.height;
const stretch=Math.asinh(survey.stretch);
const wrap=n=>((n+180)%360+360)%360-180;
const CITY_UNIT_KM=.06;
const palette = { ink:'#e9e4d3', rule:'#a4c4c6', sea:'#193641', amber:'#f0c789' };
// Silt.md, "The annual arc, the 590-year swing and the deep change", written by
// generate.py into atlas.orbit after the worldbuilding reference PDF.
const orbit = atlas.orbit || {hoop:0,eccentricity:0,obliquity:0};
const imageFrom = url => { const image = new Image(); image.onload = schedule; image.src = url; return image; };
const worldLayers = [
 ['relief','Relief','Physical survey'], ['climate','Climate','Insolation and circulation'],
 ['ecology','Ecology','Ecological provinces'], ['tectonics','Tectonics','Crustal plates and uplift'],
 ['political','Civilization','Territories and networks'], ['population','Population','Relative settlement density'],
 ['majority','Majorities','Local majorities by form'], ['culture','Culture','Spheres, languages and traditions'],
 ['resources','Economy','Resources and exchange'], ['corridors','Corridors','Major transport corridors'], ['history','History','Migration and abandoned settlements'],
 ['measure','Measure','The Measure · stations and lines']
];
const cityLayers = [['survey','City survey','Veirnith metropolitan survey'],['core','Old city','The old city · institutions and story places'],['systems','Water & air','Water, heat and ventilation'],['buried','Buried city','Lower terraces and older works'],['section','Section','Vertical section across the city'],['measure','Measure','Measure stations under the city']];
const lakeLayers = [['lake','Basin survey','Lake Varesh and its escarpment'],['profile','Cliff profile','Varesh Escarpment cross-section']];
const innerSeaLayers = [['inner-sea-survey','Shore survey','Inner Sea shore and hinterland'],['inner-sea-metros','Metropolitan areas','Inner Sea metropolitan areas'],['inner-sea-journeys','Journeys','Inner Sea passenger journeys'],['inner-sea-pilgrimage','Pilgrimage','Routes of return'],['inner-sea-gatherings','Early hearth','Earliest gathering sites'],['inner-sea-measure','Measure','The Measure on the Inner Sea']];
const basin=atlas.varesh;
const innerSea=atlas.innerSea;
const lakeAlong=.5, lakeAcross=8;
const lakeSites=basin.positions.map(s=>({...s,x:800+s.x*lakeAlong,y:500-s.y*lakeAcross}));
const worldFlags = [
 ['grid','Graticule'],['rivers','Rivers'],['belt','Twilight Belt'],['swing','Belt hoops'],['places','Settlements'],
 ['network','Rail and shipping'],['cold','Darkward links'],['currents','Ocean currents'],['wind','Prevailing wind'],['shadow','Cliff-shadow candidates'],['crops','Crop families'],
 ['labels','Region names'],['sacred','Sacred sites'],['disputes','Disputed borders'],
 ['mlines','Network lines'],['reserve','Shelf reserve and seeps'],['rings','Uncertainty rings'],['circuit','Survey circuit'],
 ['freight','Freight flows'],['districts','Irrigation districts'],['sites','Works and grounds'],['ports','Ports']
];
const layerDefaults = {
 relief:['grid','rivers','places'], climate:['grid','belt','swing'], ecology:['grid','belt','rivers'],
 tectonics:['grid'], political:['grid','places','rivers','network','cold','disputes'], culture:['grid','places','labels','sacred'],
 resources:['grid','places','freight','ports','sites','districts'], corridors:['grid','places','rivers'], history:['grid','places','rivers'], measure:['grid','places','mlines','reserve','rings','circuit'],
 population:['grid','places','cold'],majority:['grid','places']
};
// The overlays each planet layer offers; its defaults are a subset.
const layerOverlays = {
 relief:['grid','rivers','places','network','belt'], climate:['grid','belt','swing','currents','wind','shadow','places'],
 ecology:['grid','belt','rivers','places'], tectonics:['grid','places'], political:['grid','places','rivers','network','cold','disputes'],
 population:['grid','places','network','cold'], majority:['grid','places'], culture:['grid','places','rivers','labels','sacred'],
 resources:['grid','places','rivers','network','cold','crops','freight','districts','sites','ports'], corridors:['grid','places','rivers'],
 history:['grid','places','rivers'], measure:['grid','places','rivers','mlines','reserve','rings','circuit']
};
const cityFlags = [['districts','District names'],['streets','Local streets'],['transit','Tram and rail']];
const cityDefaults = {survey:['districts','streets','transit'],systems:['districts','streets'],buried:['districts','streets'],measure:['districts','streets','rings'],core:['districts','streets','transit','routes','story'],section:['light','strata','systems','story']};
const lakeFlags=[['lakeShade','Modeled shade'],['lakeRoad','Roads and ferries'],['lakeNames','Place names']];
const legends = {
 relief:[['s','#b6bf9b','Lowlands'],['s','#a0876a','Uplands'],['s','#d0c6b4','High ranges'],['s','#235064','Open sea'],['s','#407c93','Freshwater lake'],['s','#be9269','Dry seabeds'],['s','#adc2c8','Ice'],['l','#a0d2de','Major rivers']],
 climate:[['s','#c46454','Warmward · 45 °C'],['s','#d7ca91','Temperate · 15 °C'],['s','#9fbfce','Coldward · −10 °C'],['s','#697fae','Deep cold · −35 °C'],['d','#dce9df','Terminator'],['d','#f2a36b','Belt centre · northern warmth'],['d','#7fd3d6','Belt centre · southern warmth'],['l','#b3e3a6','Modeled belt'],['s','#80e1da','Terrain shadow'],['s','#cfa5f5','Lightward cliff terrain'],['p','#a5f4e0','Sheltered towns']],
 ecology:[['s','#628a69','Wet twilight'],['s','#aab77d','Open twilight'],['s','#8aa898','Cold steppe'],['s','#b99470','Dry interior'],['s','#c48563','Hot margins'],['s','#9e9785','Highlands'],['s','#b6cad2','Ice & dark barren'],['s','#cda170','Exposed basin']],
 tectonics:[['l','#f5a46e','Convergent edges'],['l','#8ed2d6','Divergent edges'],['l','#e4d1a4','Transform / oblique'],['s','#758e85','Plate provinces']],
 political:[['p','#f3dbaf','Regional seat'],['p','#cdd6c2','Town'],['l','#dfb77e','Land corridor'],['d','#83ced1','Sea route'],['d','#9ac8e6','Darkward links'],['s','#a196ac','Proposed jurisdiction']],
 resources:[['p','#c3d290','Agriculture'],['p','#e6ad79','Minerals'],['p','#e8d2a8','Industry'],['p','#9ad2de','Fisheries'],['p','#d5a0ab','Energy'],['l','#dfb77e','Rail'],['d','#83ced1','Sea route']],
 population:[['s','#647766','Sparse'],['s','#7a916e','Scattered'],['s','#b2a568','Settled corridor'],['s','#e6b367','Dense network'],['s','#ffde8e','Urban concentration'],['p','#eed4a5','Dot size · residents'],['d','#9ac8e6','Darkward links']],
 majority:[['s','#a3d79d','Central majority'],['s','#f3a261','Ashal · warmward majority'],['s','#73bbec','Keth · darkward majority'],['s','#beb3cc','No majority'],['s','#485d63','Sparse / unclassified']],
 history:[['l','#efc88d','Walking road'],['d','#83dbe2','Sea passage'],['d','#f39d72','Later Varesh road'],['p','#e7a273','Archaeological site']],
 profile:[['s','#6e8aa3','Permanent direct-light shade'],['l','#f0d0a2','Stellar ray'],['s','#5ba4b6','Freshwater'],['s','#a68361','Rock']],
 lake:[['s','#3c758b','Freshwater'],['s','#30556e','Cliff shade'],['l','#e9b17f','Escarpment crest'],['l','#93c6c9','River and outlet'],['d','#e4ce93','Shore road / ferry']],
 circuits:[['l','#ecc68e','Circuit road · heat on the left'],['d','#e3a061','Route 1 · weave not to scale'],['d','#8fd0cc','Route 2 · weave not to scale'],['p','#ffe0a0','Long occupation · eight a circuit'],['p','#f4a86a','Travelling population A'],['p','#8fd8d2','Population B · half a circuit away'],['d','#ecc68e','Belt centre this year'],['s','#ffd98a','Lightward planting favoured']],
 survey:[['s','#aeb490','Civic & residential'],['s','#a59278','Industrial fabric'],['s','#748c8d','Water'],['l','#dfc58e','Tram / rail'],['l','#d3d1b0','Primary road']],
 systems:[['l','#8ed8e6','Water mains'],['d','#ebad73','Ventilation trunk'],['p','#8ed8e6','Reservoir / intake'],['p','#ebad73','Air tower'],['d','#efe0b6','The divide']],
 buried:[['l','#eac989','Terrace walls'],['d','#eab078','Older service tunnels'],['p','#cce6d5','Measure site'],['s','#978362','Earlier city footprint']]
};
const cropLegend=[['s','#e2b45a','Lightward seed crops'],['s','#7f90d8','Darkward dark beds']];
const bioNames=['Open ocean','Sea ice','Dark barren','Highlands','Dry interior','Hot margins','Cold steppe','Wet twilight','Open twilight','Exposed salt basin','Freshwater lake'];
const densityNames=['Very sparse','Sparse','Scattered settlement','Settled corridor','Dense network','Urban concentration'];
const compactPeople=new Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:2});
const peopleLabel=n=>compactPeople.format(n);
const speciesNames={central:'Central Fahri',warmward:'Ashal · warmward',darkward:'Keth · darkward'};
const speciesColors={central:'#ebd794',warmward:'#f09d62',darkward:'#77c9ef'};
const corridorModes={rail:{name:'Rail',dash:[]},road:{name:'Pass road',dash:[2,4]},shipping:{name:'Sea passage',dash:[8,4]}};
const majorityNames=['Sparse or unclassified','Central Fahri majority','Ashal majority','Keth majority','No form above 50%'];
const majorityColors=legends.majority.map(item=>item[1]);
const images={};
const packed=Uint8Array.from(atob(atlas.sample),v=>v.charCodeAt(0));
const navSurface=Uint8Array.from(atob(atlas.navigation.surface),v=>v.charCodeAt(0));
const cliffGuidePoints=selectCliffGuidePoints();
const records = [...atlas.sites,...atlas.markers,...atlas.resources];
const sitesByName=new Map(atlas.sites.map(site=>[site.name,site]));
const resourceNames={food:'Irrigation district',fish:'Fisheries',salt:'Salt works',mineral:'Ore and stone',fuel:'Fuel field',energy:'Power works',industry:'Manufacturing',biotech:'Biotechnology'};
const resourceColors={food:'#c3d290',fish:'#9ad2de',salt:'#f2ede0',mineral:'#e6ad79',fuel:'#c78bd8',energy:'#ffd36e',industry:'#e8d2a8',biotech:'#9fe0b4'};
// Spheres, languages and traditions: cultures.py, after Silt.md, "Peoples, languages and belief".
const culture=atlas.culture;
const cultureModes=[['spheres','Cultural spheres'],['languages','Languages'],['faiths','Traditions']];
let cultureMode='languages';
const familyOf=Object.fromEntries(culture.families.map(f=>[f.id,f]));
const faithIndex=Object.fromEntries(culture.faiths.map((f,i)=>[f.id,i]));
const sacredRecords=culture.sacred.map(r=>({...r,kind:'sacred'}));
const disputeRecords=culture.disputes.map(r=>({...r,kind:'dispute'}));
const cultureRecords=[...sacredRecords,...disputeRecords];
const flags = {};
for (const [key] of [...worldLayers,...cityLayers]) flags[key]=new Set(layerDefaults[key] || cityDefaults[key]);
flags.lake=new Set(lakeFlags.map(flag=>flag[0]));
flags.profile=new Set(['lakeShade']);
let view='planet', layer='relief';
let selected=atlas.sites[0], epoch=1;
let circuitYear=0,circuitPlaying=false;
let journeyChoice='',speciesChoice='',corridorChoice='';
let innerSeaPeriod=2;
let innerSeaMetro='';
let width=0,height=0,pixel=1,nextFrame=0,pointer=null,drag=null,pinch=null;
const touches=new Map();
let camera={ zoom:1, dx:0,dy:0 };
let hit=[];
let labelBoxes=[];
function schedule(){ if(!nextFrame) nextFrame=requestAnimationFrame(()=>{nextFrame=0; draw();}); }
for(const [key,url] of Object.entries(atlas.images)) images[key]=imageFrom(url);
images.belt=imageFrom(atlas.belt);
images.disputes=imageFrom(culture.overlay);
images.shadow=imageFrom(atlas.shadow);
function fitScale(){
 if(view!=='planet') return Math.min((width-38)/1600,(height-34)/1000);
 return Math.min((width-66)/WORLD_W,(height-70)/WORLD_H);
}
function frame(){
 if(view==='innersea')return innerSeaFrame();
 let [w,h]=view!=='planet'?[1600,1000]:[WORLD_W,WORLD_H];
 const scale=fitScale()*camera.zoom;
 return {scale, x:(width-w*scale)/2+camera.dx, y:(height-h*scale)/2+camera.dy,w,h};
}
// Stellar altitude of a place with the star shifted east or west by `shift` degrees.
function starAltitude(lon,lat,shift=0){
 return Math.asin(Math.max(-1,Math.min(1,Math.cos(lat*radians)*Math.cos((lon-survey.star-shift)*radians))))/radians;
}
// The annual arc: the oval orbit moves the star east and west, the 3.5° tilt
// north and south. The range covers every phase of the 590-year swing.
function starChips(rec){
 if(!orbit.eccentricity||rec.lat===undefined)return [];
 const e=orbit.eccentricity,tilt=orbit.obliquity*radians,p=rec.lat*radians,l=rec.lon*radians;
 let low=90,high=-90;
 for(let phase=0;phase<360;phase+=45)for(let k=0;k<72;k++){
   const M=2*Math.PI*k/72;let E=M;
   for(let i=0;i<8;i++)E-=(E-e*Math.sin(E)-M)/(1-e*Math.cos(E));
   const nu=2*Math.atan2(Math.sqrt(1+e)*Math.sin(E/2),Math.sqrt(1-e)*Math.cos(E/2));
   const starLon=survey.star*radians+nu-M,starLat=Math.asin(Math.sin(tilt)*Math.sin(nu+phase*radians));
   const a=Math.asin(Math.sin(p)*Math.sin(starLat)+Math.cos(p)*Math.cos(starLat)*Math.cos(l-starLon))/radians;
   low=Math.min(low,a);high=Math.max(high,a);
 }
 const deg=n=>(n<0?'−':'')+Math.abs(n).toFixed(1)+'°';
 return ['star '+deg(starAltitude(rec.lon,rec.lat)),'annual arc '+deg(low)+' to '+deg(high)];
}
function stellarCoordinates(lon,lat){
 const p=lat*radians,l=(lon-survey.star)*radians,cp=Math.cos(p);
 return [Math.atan2(Math.sin(p),cp*Math.sin(l))/radians,
         Math.asin(Math.max(-1,Math.min(1,cp*Math.cos(l))))/radians];
}
function selectCliffGuidePoints(){
 const sectors=Array.from({length:9},()=>null);
 for(let cell=0;cell<360*180;cell++){
   if(packed[cell*8+5]!==2)continue;
   const lon=cell%360-179.5,lat=89.5-Math.floor(cell/360);
   const [bearing,altitude]=stellarCoordinates(lon,lat);
   const sector=Math.floor(((bearing+360)%360)/40);
   const merit=-Math.abs(altitude-20)+packed[cell*8+2]*.055;
   if(!sectors[sector]||merit>sectors[sector].merit)sectors[sector]={lon,lat,merit};
 }
 return sectors.filter(Boolean);
}
function fromStellar(bearing,altitude){
 const b=bearing*radians,a=altitude*radians;
 return [wrap(survey.star+Math.atan2(Math.cos(a)*Math.cos(b),Math.sin(a))/radians),
         Math.asin(Math.max(-1,Math.min(1,Math.cos(a)*Math.sin(b))))/radians];
}
function surveyY(altitude){
 return WORLD_H*(.5-Math.asinh(Math.sin(altitude*radians)*survey.stretch)/(2*stretch));
}
function project(lon,lat) {
 const [b,a]=stellarCoordinates(lon,lat);
 return [WORLD_W*(.5+wrap(b-survey.center)/360),surveyY(a)];
}
function inverse(x,y){
 if(x<0||x>WORLD_W||y<0||y>WORLD_H)return null;
 const b=survey.center+360*(x/WORLD_W-.5);
 const a=Math.asin(Math.max(-1,Math.min(1,Math.sinh((1-2*y/WORLD_H)*stretch)/survey.stretch)))/radians;
 return fromStellar(b,a);
}
function toScreen(a,b,f){return [f.x+a*f.scale,f.y+b*f.scale];}
function worldPoint(lo,la,f){return toScreen(...project(lo,la),f);}
function stageLoc(evt) {const r=canvas.getBoundingClientRect();return [evt.clientX-r.left,evt.clientY-r.top];}
function sample(lon,lat){
 const x=Math.max(0,Math.min(359,Math.floor(lon+180)));
 const y=Math.max(0,Math.min(179,Math.floor(90-lat)));
 const i=(y*360+x)*atlas.sampleChannels;
 const cultural={sphere:packed[i+8]-1,lang:packed[i+9]-1,lang2:packed[i+10]-1,faith:packed[i+11]-1,faith2:packed[i+12]-1,dispute:packed[i+13]-1,market:packed[i+14]-1};
 if(lon>basinBounds.w&&lon<basinBounds.e&&lat>basinBounds.s&&lat<basinBounds.n&&insideBasin(lon,lat))
   return {z:basin.level,t:packed[i+1]-100,rain:0,bio:10,realm:-1,shade:0,density:0,majority:0,...cultural};
 const {width:w,height:h}=atlas.navigation;
 const cell=Math.min(h-1,Math.max(0,Math.floor((90-lat)*h/180)))*w+Math.floor((lon+180)*w/360)%w;
 const bio=(navSurface[cell>>1]>>((cell&1)*4))&15;
 return {z:(packed[i]-128)*45,t:packed[i+1]-100,rain:packed[i+2]*12,bio,realm:packed[i+4]-1,shade:packed[i+5],density:packed[i+6],majority:packed[i+7],...cultural};
}
const basinBounds={
 w:Math.min(...basin.lakeGeo.map(p=>p[0])),e:Math.max(...basin.lakeGeo.map(p=>p[0])),
 s:Math.min(...basin.lakeGeo.map(p=>p[1])),n:Math.max(...basin.lakeGeo.map(p=>p[1]))
};
function insideBasin(x,y){
 let inside=false;
 const outline=basin.lakeGeo;
 for(let i=0,j=outline.length-1;i<outline.length;j=i++){
   const [a,b]=outline[i],[c,d]=outline[j];
   if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)inside=!inside;
 }
 return inside;
}
function coords(lon,lat){
 const [b,a]=stellarCoordinates(lon,lat);
 return ((b+360)%360).toFixed(1)+'° belt · '+Math.abs(a).toFixed(1)+'° '+(a>=0?'lightward':'darkward');
}
function zoomAt(factor,x=width/2,y=height/2){
 const previous=camera.zoom;
 camera.zoom=Math.min(view==='planet'||view==='innersea'?12:9,Math.max(.83,previous*factor));
 const ratio=camera.zoom/previous;
 camera.dx=(camera.dx+width/2-x)*ratio+x-width/2;
 camera.dy=(camera.dy+height/2-y)*ratio+y-height/2;
 clampPan();
 schedule();
}
function clampPan(){
 if(view==='innersea'){
   const x=width*.5*camera.zoom,y=height*.5*camera.zoom;
   camera.dx=Math.min(x,Math.max(-x,camera.dx));
   camera.dy=Math.min(y,Math.max(-y,camera.dy));
   return;
 }
 const basis=fitScale()*camera.zoom;
 const [w,h]=view!=='planet'?[1600,1000]:[WORLD_W,WORLD_H];
 const limitX=Math.max(width*.26,(width+basis*w)/2-60);
 const limitY=Math.max(height*.26,(height+basis*h)/2-50);
 camera.dx=Math.min(limitX,Math.max(-limitX,camera.dx));
 camera.dy=Math.min(limitY,Math.max(-limitY,camera.dy));
}
function resize(){
 const bounds=stage.getBoundingClientRect();
 const changed=width!==bounds.width||height!==bounds.height;
 width=bounds.width; height=bounds.height; pixel=Math.min(2,window.devicePixelRatio||1);
 canvas.width=Math.round(width*pixel); canvas.height=Math.round(height*pixel);
 if(changed&&layer==='corridors'&&corridorChoice&&!selected&&width>0&&height>0)fitCorridor();
 if(changed&&view==='innersea'&&!selected&&width>0&&height>0)fitInnerSea();
 schedule();
}
new ResizeObserver(resize).observe(stage);

function line(points,f,color,weight=1,dash=[]){
 if(points.length<2)return;
 ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=weight;
 let last;
 const span=WORLD_W*f.scale;
 for(const p of points){
   const next=worldPoint(...p,f);
   if(!last)ctx.moveTo(...next);
   else if(Math.abs(last[0]-next[0])>span/2){
     const forward=next[0]<last[0],start=forward?f.x+span:f.x,end=forward?f.x:f.x+span;
     const shift=forward?span:-span;
     const length=next[0]+shift-last[0];
     const y=length?last[1]+(next[1]-last[1])*(start-last[0])/length:last[1];
     ctx.lineTo(start,y);ctx.moveTo(end,y);ctx.lineTo(...next);
   }else ctx.lineTo(...next);
   last=next;
 }
 ctx.stroke();ctx.setLineDash([]);
}
function arrow(x,y,dx,dy,color,weight){
 const angle=Math.atan2(dy,dx), size=4.6+weight;
 ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=weight;
 ctx.beginPath();ctx.moveTo(x-dx,y-dy);ctx.lineTo(x,y);ctx.stroke();
 ctx.beginPath();ctx.moveTo(x,y);
 ctx.lineTo(x-Math.cos(angle-.53)*size,y-Math.sin(angle-.53)*size);
 ctx.lineTo(x-Math.cos(angle+.53)*size,y-Math.sin(angle+.53)*size);
 ctx.closePath();ctx.fill();
}
function geoLabel(text,x,y,style={}){
 if(x<5||x>width-5||y<8||y>height-8) return;
 const size=style.size||12;
 ctx.font=style.font||'500 '+size+'px "Segoe UI", sans-serif';
 ctx.textAlign=style.align||'center';ctx.textBaseline='middle';
 const w=ctx.measureText(text).width+6;
 const left=ctx.textAlign==='left'?x-2:ctx.textAlign==='right'?x-w+2:x-w/2;
 const box=[left,y-size*.62,left+w,y+size*.62];
 if(!style.force && labelBoxes.some(other=>box[0]<other[2]&&box[2]>other[0]&&box[1]<other[3]&&box[3]>other[1])) return false;
 if(left<-4||left+w>width+4) return false;
 labelBoxes.push(box);
 ctx.lineWidth=style.halo||3;ctx.lineJoin='round';ctx.strokeStyle=style.outline||'#17272cd9';ctx.strokeText(text,x,y);
 ctx.fillStyle=style.color||palette.ink;ctx.fillText(text,x,y);
 return true;
}
function cultureGroups(){return culture[cultureMode]}
function cultureLabels(f){
 const groups=cultureGroups(),points=culture.labels[cultureMode];
 const order=groups.map((g,i)=>i).sort((a,b)=>sumPopulation(groups[b].world)-sumPopulation(groups[a].world));
 for(const i of order){
   if(!points[i])continue;
   const [x,y]=worldPoint(...points[i],f);
   const big=sumPopulation(groups[i].world)>8e6;
   geoLabel(groups[i].name.toUpperCase(),x,y,{size:big?11:10,font:(big?'600 11px':'600 10px')+' Georgia,serif',color:groups[i].color,halo:3.4,outline:'#10191cdd'});
 }
}
function gridline(x1,y1,x2,y2,color,dash=[]){
 ctx.beginPath();ctx.setLineDash(dash);ctx.lineWidth=.7;ctx.strokeStyle=color;
 ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();ctx.setLineDash([]);
}
function beltX(bearing,f){return f.x+WORLD_W*(.5+wrap(bearing-survey.center)/360)*f.scale;}
function geodeticGrid(f){
 for(let b=0;b<360;b+=30)gridline(beltX(b,f),f.y,beltX(b,f),f.y+WORLD_H*f.scale,'#e3e5d94e');
 for(const a of [-60,-30,-15,0,15,30,60]){
   const y=f.y+surveyY(a)*f.scale;
   gridline(f.x,y,f.x+WORLD_W*f.scale,y,a===0?'#e5ddd37a':'#e7e9d648');
 }
}
function worldFrame(f){
 const w=WORLD_W*f.scale,h=WORLD_H*f.scale;
 ctx.strokeStyle='#93acaf';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,w,h);
 if(camera.zoom>1.35||width<500)return;
 const ruler='#a4b7b6';
 const style={size:10,font:'10px "Cascadia Mono",monospace',color:ruler,halo:2};
 for(let b=0;b<360;b+=30){
   const x=beltX(b,f);gridline(x,f.y-4,x,f.y,ruler);
   geoLabel(b+'°',x,f.y-10,style);
 }
 for(const a of [-45,-15,0,15,45]){
   const y=f.y+surveyY(a)*f.scale;gridline(f.x-4,y,f.x,y,ruler);
   geoLabel(a===0?'0°':Math.abs(a)+'°',f.x-16,y,style);
 }
 const px=w/18,x=f.x,y=Math.min(height-8,f.y+h+18);
 gridline(x,y,x+px,y,ruler);gridline(x,y-3,x,y+3,ruler);gridline(x+px,y-3,x+px,y+3,ruler);
 geoLabel('2,200 km along terminator',x+px+7,y,{...style,align:'left'});
 if(width>630){
   geoLabel('LIGHTWARD  ↑',f.x+w-64,f.y+18,{...style,color:'#fae4ca'});
   geoLabel('DARKWARD  ↓',f.x+w-65,f.y+h-18,{...style,color:'#e6f3ef'});
 }
}
function marker(rec,x,y,active,kind){
 if(x<0||x>width||y<0||y>height)return;
 const seat=kind==='seat';
 const sizeByPopulation=layer==='population'&&rec.residents;
 const scaled=sizeByPopulation?2+8*Math.sqrt(rec.residents/atlas.census.veirnith):0;
 const radius=active?Math.max(6,scaled):sizeByPopulation?scaled:seat?3.8:kind==='town'?2.2:kind==='stop'?2.9:4;
 const major=layer==='majority'&&rec.species?majorityOf(rec.species):0;
 const color=active?'#ffda99':major?majorityColors[major-1]:kind==='sacred'?culture.faiths[faithIndex[rec.faith]].color:kind==='dispute'?'#ffe2ae':resourceColors[kind]|| (kind==='ruin'?'#f6ad77':kind==='known'?'#b5e8e2':kind==='uncertain'?'#efb47f':kind==='shelter'?'#a5f4e0':rec.cold?'#a2d8ef':seat?'#f1d8a5':'#e3e6d1');
 ctx.save();ctx.translate(x,y);
 if(active){ctx.strokeStyle='#f5d09691';ctx.lineWidth=1;ctx.beginPath();ctx.arc(0,0,11,0,Math.PI*2);ctx.stroke();}
 ctx.strokeStyle='#1c2c2d';ctx.fillStyle=color;ctx.lineWidth=1.15;ctx.beginPath();
 if(kind==='known'||kind==='uncertain') {
   ctx.moveTo(0,-radius*1.3);ctx.lineTo(radius*1.3,0);ctx.lineTo(0,radius*1.3);ctx.lineTo(-radius*1.3,0);ctx.closePath();
   if(kind==='uncertain'){ctx.strokeStyle=color;ctx.setLineDash([2,1]);ctx.stroke();}
   else {ctx.fill();ctx.stroke();}
 } else if(kind==='sacred'){
   ctx.arc(0,0,radius*1.25,0,2*Math.PI);ctx.lineWidth=2.4;ctx.strokeStyle='#1c2c2d';ctx.stroke();
   ctx.lineWidth=1.6;ctx.strokeStyle=color;ctx.stroke();ctx.beginPath();ctx.arc(0,0,radius*.45,0,2*Math.PI);ctx.fill();
 } else if(kind==='dispute'){
   const r=radius*1.2;ctx.moveTo(0,-r);ctx.lineTo(r,0);ctx.lineTo(0,r);ctx.lineTo(-r,0);ctx.closePath();
   ctx.lineWidth=2.6;ctx.stroke();ctx.lineWidth=1.4;ctx.strokeStyle=color;ctx.stroke();
   ctx.beginPath();ctx.moveTo(-r*.45,-r*.45);ctx.lineTo(r*.45,r*.45);ctx.moveTo(r*.45,-r*.45);ctx.lineTo(-r*.45,r*.45);ctx.stroke();
 } else if(kind==='ruin'){
   ctx.moveTo(0,-radius*1.3);ctx.lineTo(radius,radius);ctx.lineTo(-radius,radius);ctx.closePath();ctx.fill();ctx.stroke();
 } else if(resourceNames[kind]){
   ctx.rect(-radius,-radius,radius*2,radius*2);ctx.fill();ctx.stroke();
 } else {ctx.arc(0,0,radius,0,2*Math.PI);ctx.fill();ctx.stroke();}
 ctx.restore();
 const landmark=view==='innersea'&&innerSeaPeriod<2?innerSea.places[rec.name]?.landmark:null;
 hit.push({x,y,rec,label:landmark});
}
function drawCityOrientation() {
 const x=width<540?46:62,y=42;
 ctx.lineWidth=1;ctx.strokeStyle='#91acaf';ctx.fillStyle='#91acaf';
 ctx.beginPath();ctx.moveTo(x-10,y);ctx.lineTo(x+7,y-5);ctx.lineTo(x+3,y);ctx.lineTo(x+7,y+5);ctx.closePath();ctx.stroke();
 ctx.font='10px "Cascadia Mono",monospace';ctx.textAlign='center';ctx.textBaseline='bottom';ctx.fillText(width<540?'L':'LIGHTWARD',x,y-9);
}
function drawWorld(f){
 const base=layer==='population'&&speciesChoice?speciesChoice:layer==='culture'?'culture-'+cultureMode:layer==='resources'?economyBase():({history:'relief',measure:'relief',corridors:'relief'}[layer]||layer);
 const art=images[base];
 ctx.save();
 ctx.beginPath();ctx.rect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);ctx.clip();
 ctx.fillStyle=palette.sea;ctx.fillRect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(art.complete&&art.naturalWidth)ctx.drawImage(art,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(['history','measure','corridors'].includes(layer)||(layer==='resources'&&(economyMode==='freight'||economyMode==='works'))){
   ctx.fillStyle=layer==='corridors'||circuitView()?'#14252b87':'#14252b51';ctx.fillRect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 }
 const show=flags[layer];
 if(layer==='political'&&show.has('disputes')&&images.disputes.complete&&images.disputes.naturalWidth)
   ctx.drawImage(images.disputes,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(show.has('crops'))ctx.drawImage(cropCanvas(),f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(show.has('belt')&&images.belt.complete&&images.belt.naturalWidth) ctx.drawImage(images.belt,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(show.has('shadow')&&images.shadow.complete&&images.shadow.naturalWidth)ctx.drawImage(images.shadow,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(show.has('grid'))geodeticGrid(f);
 if(layer==='climate'||show.has('belt')){
   gridline(f.x,f.y+WORLD_H*f.scale/2,f.x+WORLD_W*f.scale,f.y+WORLD_H*f.scale/2,'#f2efdbdd',[5,5]);
 }
 if(show.has('swing')&&orbit.hoop){
   // The two planetary hoops: the centre of the growing belt at opposite ends of
   // the 590-year swing. tan(offset) = tan(hoop)·sin(bearing), with the north pole
   // at bearing 90°, so the hoops reach ±hoop° at the polar arcs and cross at the
   // equatorial hinges. A northern warmth moves the north darkward (negative).
   for(const [sign,color] of [[-1,'#f2a36bf0'],[1,'#7fd3d6f0']]){
     const points=[];
     for(let b=-180;b<=180;b+=1)points.push(fromStellar(b,Math.atan(Math.tan(sign*orbit.hoop*radians)*Math.sin(b*radians))/radians));
     line(points,f,color,1.6,[8,4]);
   }
 }
 polygon(ctx,basin.lakeGeo.map(p=>worldPoint(...p,f)),'#407c93','#a7d0cd',.75);
 if(layer==='relief'||layer==='tectonics'||layer==='climate')line(basin.faceGeo,f,'#e8a981',.9);
 if(show.has('rivers')){
   for(const r of atlas.river)line(r,f,camera.zoom>1.4||layer==='ecology'?'#79bcc7b8':'#93d0d281',camera.zoom>1.4?.78:.54);
   for(const r of atlas.majorRiver)line(r,f,'#bddfe1b8',camera.zoom>2?1.5:.78);
 }
 if(show.has('network')){
   for(const route of atlas.shipping) line(route.points,f,'#93d8d9c0',1.05,[3,5]);
   for(const route of atlas.rail) line(route.points,f,'#2c3835cb',2.7);
   for(const route of atlas.rail) line(route.points,f,'#efc486e9',1.28);
   drawHarborApproaches(atlas.shipping,f);
 }
 if(show.has('shadow')&&camera.zoom<2.7){
   for(const place of cliffGuidePoints){
     const [x,y]=worldPoint(place.lon,place.lat,f);
     ctx.beginPath();ctx.moveTo(x,y-4);ctx.lineTo(x+4,y);ctx.lineTo(x,y+4);ctx.lineTo(x-4,y);ctx.closePath();
     ctx.lineWidth=3;ctx.strokeStyle='#30253b';ctx.stroke();
     ctx.lineWidth=1.4;ctx.strokeStyle='#e4bbfa';ctx.stroke();
   }
 }
 if(show.has('cold')){
   for(const route of atlas.darkRoutes)line(route.points,f,'#9ac8e6d8',layer==='population'?1.45:1.05,[3,4]);
 }
 if(show.has('currents')){
   for(const route of atlas.currents){
     const color=route.kind==='warm'?'#f9b879':'#9ee7f3';
     line(route.points,f,color+'ce',1.55,[5,3]);
     for(let i=7;i<route.points.length;i+=Math.max(10,Math.floor(route.points.length/6))){
       const [x,y]=worldPoint(...route.points[i],f),[a,b]=worldPoint(...route.points[i-2],f);
       if(Math.abs(a-x)<width/3&&Math.hypot(x-a,y-b)>3)arrow(x,y,(x-a)*.8,(y-b)*.8,color,1.05);
     }
   }
 }
 if(show.has('wind')){
   for(const [lo,la,u,v] of atlas.wind){
     const [x,y]=worldPoint(lo,la,f), mag=Math.hypot(u,v);
     if(mag>.21){
       // u is an eastward speed; a degree of longitude shrinks with cos(latitude).
       const [i,j]=worldPoint(wrap(lo+u*2/Math.max(.2,Math.cos(la*Math.PI/180))),Math.max(-89,Math.min(89,la+v*2)),f);
       const len=Math.hypot(i-x,j-y);
       if(len>.01&&len<WORLD_W*f.scale/4){
         const dx=(i-x)*15*mag/len,dy=(j-y)*15*mag/len;
         arrow(x+dx/2,y+dy/2,dx,dy,'#e5ecdb99',.90);
       }
     }
   }
 }
 if(layer==='history'){if(epoch===CIRCUIT_EPOCH)drawCircuits(f);else drawJourneys(f);}
 if(layer==='corridors')drawCorridors(f);
 if(layer==='resources'){drawFreight(f);drawPorts(f);}
 if(layer==='measure')drawMeasureUnderlay(f);
 ctx.restore();
 worldFrame(f);
 if(layer==='tectonics'&&width>540){
   for(const [name,lon,lat,tipLon,tipLat] of atlas.plates||[]){
     const [x,y]=worldPoint(lon,lat,f),[tx,ty]=worldPoint(tipLon,tipLat,f);
     const length=Math.hypot(tx-x,ty-y);
     if(length>0&&Math.abs(tx-x)<WORLD_W*f.scale/4&&x>4&&x<width-4&&y>6&&y<height-8){
       const size=Math.min(19,6+length);
       arrow(x+(tx-x)*size/length,y+(ty-y)*size/length,(tx-x)*size/length,(ty-y)*size/length,'#f4ead0',1.1);
       geoLabel(name,x,y-10,{size:10,halo:3,color:'#f4ead0'});
     }
   }
 }
 if(camera.zoom<1.55&&width>=650&&['relief','climate','ecology'].includes(layer)){
     const printed=layer==='relief'?
      [['BURNT BASINS',-36,37],['EXPOSED SEAFLOOR',209,38],['DARKWARD ICE',113,-42]]:
      [['GEOMETRIC TERMINATOR',117,2],['EXPOSED BASINS',202,45],['ICE COVER',53,-45]];
   for(const [text,b,a] of printed){
     const pt=worldPoint(...fromStellar(b,a),f);
     geoLabel(text,...pt,{font:'500 10px "Cascadia Mono",monospace',size:10,color:'#f0e4cc',halo:4});
   }
 }
 if(camera.zoom<1.65&&width>=650&&['history','population'].includes(layer)){
   const waters=[['INNER SEA',53,-4],['OPEN SEA',94,-6],['ICESHEET',99,-29]];
   for(const [text,b,a] of waters){
     const pt=worldPoint(...fromStellar(b,a),f);
     geoLabel(text,...pt,{size:10,font:'500 10px "Cascadia Mono",monospace',color:'#dbded0',halo:3.5});
   }
 }
 if(layer==='culture'&&show.has('labels'))cultureLabels(f);
 let plotted=[];
 if(show.has('places')){
   plotted=atlas.sites.filter(r=>r.kind==='seat'||(r.overview&&['relief','population','political','majority'].includes(layer))||camera.zoom>1.6||r===selected);
 }
 const activeStops=new Set(layer==='history'?visibleJourneys().flatMap(j=>j.stops):[]);
 const corridorStops=new Set();
 if(layer==='corridors'&&show.has('places')){
   for(const route of visibleCorridors()){
     for(const stop of corridorChoice?route.stops:route.anchors)corridorStops.add(stop);
   }
   plotted=atlas.sites.filter(r=>corridorStops.has(r.name));
 }
 if(layer==='history'&&show.has('places')){
   plotted=[...new Set([...plotted.filter(r=>r.kind==='seat'||activeStops.has(r.name)),
     ...atlas.sites.filter(r=>activeStops.has(r.name))])];
 }
 if(layer==='population'&&show.has('places')&&camera.zoom>1.2){
   plotted=[...new Set([...plotted,...atlas.sites.filter(r=>r.density>=3)])];
 }
 if(layer==='history'&&epoch>0&&epoch!==CIRCUIT_EPOCH)plotted=plotted.concat(atlas.markers.filter(r=>r.kind==='ruin'));
 if(layer==='resources')plotted=plotted.concat(atlas.resources.filter(economySiteVisible));
 if(layer==='culture'&&cultureMode==='faiths'&&show.has('sacred'))plotted=plotted.concat(sacredRecords);
 if(layer==='political'&&show.has('disputes'))plotted=plotted.concat(disputeRecords);
 const shelters=show.has('shadow')?atlas.sites.filter(r=>r.shade&&r.kind==='town'):[];
 if(shelters.length)plotted.push(...shelters.filter(rec=>!plotted.includes(rec)));
 if(selected&&selected.lon!==undefined&&!plotted.includes(selected)&&!['station','junction','cluster'].includes(selected.kind))plotted.push(selected);
 const labelRank=r=>r===selected?3:r.kind==='seat'?2:r.residents?1:0;
 plotted.sort((a,b)=>labelRank(b)-labelRank(a)||(b.residents||0)-(a.residents||0));
 const positions=plotted.map(r=>({r,p:worldPoint(r.lon,r.lat,f)}));
 // A station or resource on top of a town is drawn just beside it, with a leader.
 const placed=positions.filter(q=>q.r.residents!==undefined),crowding=new Map();
 for(const q of positions){
   if(q.r.residents!==undefined)continue;
   const host=placed.find(s=>Math.hypot(s.p[0]-q.p[0],s.p[1]-q.p[1])<8);
   if(!host)continue;
   const turn=crowding.get(host)||0;crowding.set(host,turn+1);
   const angle=-Math.PI/2.6+turn*1.15;
   q.anchor=q.p;q.p=[host.p[0]+13*Math.cos(angle),host.p[1]+13*Math.sin(angle)];
 }
 for(const q of positions)if(q.anchor){
   ctx.strokeStyle='#e7e2cfa6';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(...q.anchor);ctx.lineTo(...q.p);ctx.stroke();
 }
 for(const {r,p} of positions.slice().reverse()){
   const siteKind=r.kind;
   marker(r,...p,r===selected,shelters.includes(r)?'shelter':siteKind==='town'&&(activeStops.has(r.name)||corridorStops.has(r.name))?'stop':siteKind);
 }
 for(const {r,p:[x,y]} of positions){
   const prominent=r===selected||r.name==='Veirnith';
   if(!prominent&&r.name==='Avar Quays'&&layer==='corridors'&&['inner-sound','keth-gateway'].includes(corridorChoice)){
     geoLabel(r.name,x-42,y+12,{size:11,color:'#f0ecdc',force:true,halo:3.7});
     continue;
   }
   if(width<500&&!prominent&&camera.zoom<1.8&&!corridorStops.has(r.name))continue;
   if(!prominent&&r.kind==='town'&&camera.zoom<2.4&&!shelters.includes(r)&&!r.overview&&!(journeyChoice&&activeStops.has(r.name))&&!corridorStops.has(r.name))continue;
   if(!prominent&&['known','uncertain','ruin','sacred'].includes(r.kind)&&camera.zoom<1.5)continue;
   if(!prominent&&r.kind==='dispute'&&camera.zoom<1.25)continue;
   const title=r.name;
   const labelStyle={size:prominent?14:11,color:prominent?'#ffe0a9':r.cold?'#b8e4f6':'#f0ecdc',force:prominent,halo:3.7,
    font:prominent?'italic 600 15px Georgia,serif':'500 11px "Segoe UI",sans-serif'};
   // Try right, left, below and above before giving up on a label.
   for(const [dx,dy,align] of [[9,prominent?-9:-7,'left'],[-9,-7,'right'],[9,9,'left'],[-9,9,'right'],[0,-14,'center']])
     if(geoLabel(title,x+dx,y+dy,{...labelStyle,align}))break;
 }
 if(layer==='measure')drawMeasureMarkers(f);
 // the circuit's numbers and notes give way to place names
 if(layer==='history'&&epoch===CIRCUIT_EPOCH)for(const job of circuitLabelQueue.splice(0))job();
}
/* The 590-year circuit, after the worldbuilding reference PDF (pages 4-9, 29) and Silt.md.
   This year's belt centre leans by atan(tan(delta)*sin(bearing)), delta = -1.2 cos(2 pi t/590):
   ±1.2° at the polar arcs, nothing at the equatorial hinges. That line mostly crosses open sea,
   so the travelling peoples do not follow it. They walk the migration road with heat on their
   left, a closed cycle: Eshvar, Keth Avar, Orresh, Ruveth, Tirresh and back to Eshvar. The first
   circuits keep to the lightward land road between Keth Avar and Orresh; later ones take the
   darkward sea passage. The eight long occupations of 50 years are canon (atlas.circuitStays,
   from Silt.md): Veyr Wells and Vesh on the land road, Keth Avar and Ildren once the sea
   passage opens. The other 190 years are spent travelling, shared between the legs by length. */
const CIRCUIT=590,TAU=Math.PI*2,SETTLED=50,ROAD_YEARS=CIRCUIT-8*SETTLED;
let circuitRoadKind='land';
const beltAlt=(b,delta)=>Math.atan(Math.tan(delta*radians)*Math.sin(b*radians))/radians;
const wrapB=b=>((b+180)%360+360)%360-180;
function arcKm([lo1,la1],[lo2,la2]){
 const p1=la1*radians,p2=la2*radians,h=Math.sin((p2-p1)/2)**2+Math.cos(p1)*Math.cos(p2)*Math.sin((lo2-lo1)*radians/2)**2;
 return 2*6200*Math.asin(Math.min(1,Math.sqrt(h)));
}
const circuitRoads={};
let circuitLabelQueue=[];
function circuitRoad(kind){
 if(circuitRoads[kind])return circuitRoads[kind];
 const trips=Object.fromEntries(atlas.journeys.map(j=>[j.id,j]));
 const points=[],km=[],modes=[],stops=[];let total=0;
 for(const trip of [trips.eshvar,kind==='sea'?trips.islands:trips.rim,trips.ruveth,trips['return']]){
   trip.legs.forEach((leg,i)=>{
     if(trip.id==='ruveth'&&i>=trip.stops.indexOf('Ruveth'))return;   // the store banks are a spur past Ruveth
     if(!stops.length||stops.at(-1).name!==trip.stops[i])stops.push({name:trip.stops[i],km:total});
     const along=[0];for(let k=1;k<leg.points.length;k++)along.push(along[k-1]+arcKm(leg.points[k-1],leg.points[k]));
     const scale=along.at(-1)?leg.km/along.at(-1):0;
     leg.points.forEach((q,k)=>{points.push(q);km.push(total+along[k]*scale);modes.push(leg.mode)});
     total+=leg.km;
   });
 }
 const stays=atlas.circuitStays[kind].map(name=>stops.find(s=>s.name===name)).filter(Boolean).sort((a,b)=>a.km-b.km);
 let clock=0;
 const legs=stays.map((s,i)=>{const next=stays[(i+1)%stays.length],d=(i+1<stays.length?next.km:total+next.km)-s.km;
   const leg={from:s,to:next,km:d,start:clock,leave:clock+SETTLED,arrive:clock+SETTLED+ROAD_YEARS*d/total};clock=leg.arrive;return leg});
 return circuitRoads[kind]={kind,points,km,modes,total,stays,legs};
}
function roadPoint(road,d){
 d=((d%road.total)+road.total)%road.total;
 let lo=0,hi=road.km.length-1;
 while(hi-lo>1){const m=(lo+hi)>>1;if(road.km[m]<=d)lo=m;else hi=m}
 const a=road.points[lo],b=road.points[hi],span=road.km[hi]-road.km[lo],u=span>0?Math.min(1,Math.max(0,(d-road.km[lo])/span)):0;
 const dl=wrap(b[0]-a[0]);
 return [wrap(a[0]+dl*u),a[1]+(b[1]-a[1])*u];
}
function circuitState(t,road=circuitRoad(circuitRoadKind)){
 const at=t0=>{const tt=((t0%CIRCUIT)+CIRCUIT)%CIRCUIT,i=road.legs.findIndex(l=>tt<l.arrive),stop=i<0?road.legs.length-1:i,leg=road.legs[stop];
   const moving=tt>=leg.leave,u=moving?Math.min(1,(tt-leg.leave)/(leg.arrive-leg.leave)):0,km=(leg.from.km+leg.km*u)%road.total;
   return{km,stop,moving,from:leg.from.name,to:leg.to.name}};
 return{delta:-orbit.hoop*Math.cos(TAU*t/CIRCUIT),A:at(t),B:at(t+CIRCUIT/2),north:Math.cos(TAU*t/CIRCUIT)}}
function drawCircuits(f){
 const road=circuitRoad(circuitRoadKind),st=circuitState(circuitYear,road),span=WORLD_W*f.scale;
 circuitLabelQueue=[];
 // this year's belt centre, for reference, and the polar arc where lightward planting is favoured
 const centre=[];for(let b=-180;b<=180;b+=.5)centre.push(fromStellar(b,beltAlt(b,st.delta)));
 const pole=st.north>=0?90:-90,strength=Math.abs(st.north),pp=worldPoint(...fromStellar(pole,beltAlt(pole,st.delta)),f),R=150*f.scale;
 const g=ctx.createRadialGradient(pp[0],pp[1],2,pp[0],pp[1],R);g.addColorStop(0,'rgba(255,217,138,'+(.42*strength)+')');g.addColorStop(1,'rgba(255,217,138,0)');
 ctx.fillStyle=g;ctx.fillRect(pp[0]-R,pp[1]-R,R*2,R*2);
 line(centre,f,'#ecc68e8c',1.1,[2,5]);
 // later circuits keep the old land road as a branch
 if(road.kind==='sea')for(const leg of atlas.journeys.find(j=>j.id==='rim').legs){line(leg.points,f,'#182a2bb0',3.2);line(leg.points,f,'#f7cb8b80',1.2,[3,4])}
 // walking runs and sea runs; at sea the parties cross together by boat, so the paired
 // routes and their weave belong to the land only
 const runs=[];
 road.points.forEach((q,i)=>{const m=road.modes[i]==='sea'?'sea':'land';
   if(!runs.length||runs.at(-1).mode!==m)runs.push({mode:m,points:i?[road.points[i-1]]:[]});
   runs.at(-1).points.push(q)});
 for(const r of runs){
   line(r.points,f,'#1a2a2ecc',r.mode==='sea'?4:5);
   if(r.mode==='sea')line(r.points,f,'#8ee6ea',1.8,[4,4]);else line(r.points,f,'#ecc68e',2.2);
 }
 // the two strands weaving across the walking road; the weave is drawn far larger than its 1.2 km
 for(const r of runs){if(r.mode==='sea')continue;
   const S=r.points.map(q=>worldPoint(...q,f)),parts=[[]];
   for(let i=0;i<S.length;i++){if(i&&Math.abs(S[i][0]-S[i-1][0])>span/2)parts.push([]);parts.at(-1).push(S[i])}
   for(const run of parts){let acc=0;const one=[],two=[];
   for(let i=0;i<run.length;i++){const a=run[Math.max(0,i-1)],c=run[Math.min(run.length-1,i+1)];let dx=c[0]-a[0],dy=c[1]-a[1];const d=Math.hypot(dx,dy)||1;dx/=d;dy/=d;
     if(i)acc+=Math.hypot(run[i][0]-run[i-1][0],run[i][1]-run[i-1][1]);const w=3.6*Math.sin(TAU*acc/34);
     one.push([run[i][0]-dy*w,run[i][1]+dx*w]);two.push([run[i][0]+dy*w,run[i][1]-dx*w])}
   flatLine(ctx,one,'#e3a061d8',1.2,[]);flatLine(ctx,two,'#8fd0ccd8',1.2,[])}}
 // direction of travel halfway along each leg
 for(const leg of road.legs){const m=leg.from.km+leg.km/2,a=worldPoint(...roadPoint(road,m-60),f),b=worldPoint(...roadPoint(road,m+60),f);
   const ang=Math.atan2(b[1]-a[1],b[0]-a[0]);
   if(Math.abs(b[0]-a[0])<span/4&&Math.hypot(b[0]-a[0],b[1]-a[1])>.5)arrow((a[0]+b[0])/2,(a[1]+b[1])/2,Math.cos(ang)*9,Math.sin(ang)*9,'#ffe0a0',1.3)}
 // the eight long occupations
 road.stays.forEach((s,k)=>{const p=worldPoint(...roadPoint(road,s.km),f);
   ctx.fillStyle='#ffe0a0';ctx.strokeStyle='#1a2a2e';ctx.lineWidth=1.4;ctx.beginPath();ctx.moveTo(p[0],p[1]-6);ctx.lineTo(p[0]+6,p[1]);ctx.lineTo(p[0],p[1]+6);ctx.lineTo(p[0]-6,p[1]);ctx.closePath();ctx.fill();ctx.stroke();
});
 if(strength>.25)circuitLabelQueue.push(()=>geoLabel((pole>0?'north':'south')+' arc · lightward planting favoured',pp[0],pp[1]+34,{size:11,color:'#ffe0a0',halo:3.5}));
 // the two travelling populations, each with the last stretch of its road
 for(const[key,pop,col]of[['A',st.A,'#f4a86a'],['B',st.B,'#8fd8d2']]){
   const trail=[];for(let d=-1400;d<=0;d+=35)trail.push(roadPoint(road,pop.km+d));
   line(trail,f,col+'88',5);
   const p=worldPoint(...roadPoint(road,pop.km),f);
   ctx.fillStyle=col;ctx.strokeStyle='#14252b';ctx.lineWidth=2;ctx.beginPath();ctx.arc(p[0],p[1],7.5,0,TAU);ctx.fill();ctx.stroke();
   ctx.fillStyle='#14252b';ctx.font='700 10px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(key,p[0],p[1]+.5);
   geoLabel(pop.moving?'on the road to '+pop.to:'occupation '+(pop.stop+1),p[0],p[1]-18,{size:11,color:col,halo:3.5,force:true})}
 // occupation numbers go last, so they step aside for the population tags
 road.stays.forEach((s,k)=>{const p=worldPoint(...roadPoint(road,s.km),f);
   circuitLabelQueue.push(()=>geoLabel(String(k+1),p[0],p[1]+16,{size:10,color:'#ffe0a0',halo:3}));
   // towns among the eight are hidden at this zoom elsewhere, so name them here
   if(sitesByName.get(s.name)?.kind!=='seat')circuitLabelQueue.push(()=>geoLabel(s.name,p[0]-9,p[1]-8,{size:11,color:'#f0ecdc',halo:3.7,align:'right'}))});
 geoLabel('YEAR '+Math.round(circuitYear)+' OF 590',f.x+18*f.scale+70,f.y+30,{size:12,color:'#ffe0a0',halo:3.5,align:'left',force:true,font:'600 12px "Cascadia Mono",monospace'});
}
/* Where each crop family can grow, from the survey grid: the lightward seed crop needs
   the low star, warmth and water; the darkward dark bed needs cold, wet, settled ground
   with organic matter. Both together mark the mixed belt. */
let cropLayer=null;
function cropCanvas(){
 if(cropLayer)return cropLayer;
 const cv=document.createElement('canvas');cv.width=WORLD_W;cv.height=WORLD_H;const k=cv.getContext('2d');
 const tile=draw=>{const c=document.createElement('canvas');c.width=c.height=8;draw(c.getContext('2d'));return k.createPattern(c,'repeat')};
 const seed=tile(g=>{g.fillStyle='rgba(226,180,90,.36)';g.fillRect(0,0,8,8);g.strokeStyle='rgba(255,228,165,.9)';g.lineWidth=1.1;g.beginPath();g.moveTo(-1,9);g.lineTo(9,-1);g.stroke()});
 const bed=tile(g=>{g.fillStyle='rgba(118,136,214,.36)';g.fillRect(0,0,8,8);g.fillStyle='rgba(214,224,255,.95)';g.fillRect(1.5,1.5,1.7,1.7);g.fillRect(5.5,5,1.7,1.7)});
 for(let j=0;j<180;j++)for(let i=0;i<360;i++){
   const lon=i-179.5,lat=89.5-j,v=sample(lon,lat);if([0,1,2,9,10].includes(v.bio)||v.density<1)continue;
   const a=stellarCoordinates(lon,lat)[1];
   const isSeed=a>=-1&&a<=10&&v.t>=6&&v.t<=34&&v.rain>=220,isBed=a<=1.5&&a>=-12&&v.t>=-8&&v.t<=16&&v.rain>=260;
   if(!isSeed&&!isBed)continue;
   const q=[[lon-.5,lat-.5],[lon+.5,lat-.5],[lon+.5,lat+.5],[lon-.5,lat+.5]].map(p=>project(...p)),xs=q.map(p=>p[0]);
   if(Math.max(...xs)-Math.min(...xs)>WORLD_W/2)continue;
   for(const pat of[isSeed&&seed,isBed&&bed]){if(!pat)continue;k.fillStyle=pat;k.beginPath();k.moveTo(...q[0]);for(const p of q.slice(1))k.lineTo(...p);k.closePath();k.fill()}}
 cropLayer=cv;return cv}
function visibleCorridors(){
 return corridorChoice?atlas.corridors.filter(route=>route.id===corridorChoice):atlas.corridors;
}
function drawHarborApproaches(routes,f){
 const approaches=new Map(),docks=new Map();
 for(const route of routes){
   for(const path of route.approaches||[])approaches.set(path[0].join(',')+'|'+path.at(-1).join(','),path);
   const names=route.name.split(' · ');
   (route.docks||[]).forEach((dock,i)=>docks.set(dock.join(','),{dock,name:names[i]}));
 }
 for(const path of approaches.values())line(path,f,'#e9d6a9bc',1.2,[2,3]);
 for(const {dock,name} of docks.values()){
   const [x,y]=worldPoint(...dock,f),r=camera.zoom>1.4?3:2.1;
   ctx.fillStyle='#c7ece6';ctx.strokeStyle='#23373c';ctx.lineWidth=1;
   ctx.fillRect(x-r,y-r,r*2,r*2);ctx.strokeRect(x-r,y-r,r*2,r*2);
   const rec=sitesByName.get(name);
   if(rec&&x>=0&&y>=0&&x<=width&&y<=height)hit.push({x,y,rec,label:name+' · berth'});
 }
}
function drawCorridors(f){
 const drawn=new Set();
 for(const route of visibleCorridors()){
   for(const leg of route.legs){
     const key=leg.mode+'|'+leg.name.split(' · ').sort().join('|');
     if(drawn.has(key))continue;
     drawn.add(key);
     const dash=corridorModes[leg.mode].dash;
     line(leg.points,f,'#13232b',5.3,dash);
     line(leg.points,f,route.color,corridorChoice?2.7:2.35,dash);
   }
 }
 drawHarborApproaches(visibleCorridors().flatMap(route=>route.legs),f);
}
function visibleJourneys(){
 if(journeyChoice)return atlas.journeys.filter(j=>j.id===journeyChoice);
 if(epoch===CIRCUIT_EPOCH)return [];
 return atlas.journeys.filter(j=>(j.id==='islands'||j.id==='varesh'||j.id==='return')?epoch>=1:true);
}
function drawJourneys(f){
 if(epoch===2&&!journeyChoice){
   for(const r of atlas.rail)line(r.points,f,'#a2c5bf6b',.8);
 }
 for(const trip of visibleJourneys()){
   for(const leg of trip.legs){
     const sea=leg.mode==='sea',inland=trip.id==='varesh';
     const color=sea?'#8ee6ea':inland?'#f39d72':'#f7cb8b';
     line(leg.points,f,'#182a2be8',4);
     line(leg.points,f,color,journeyChoice?2.3:1.65,sea?[4,4]:inland?[3,4]:[]);
   }
 }
 drawHarborApproaches(visibleJourneys().flatMap(trip=>trip.legs),f);
}
// The city survey's wards and features come from veirnith.py (atlas.veirnith).
const wards=atlas.veirnith.wards;
const citySites=[...wards.map(w=>({...w,kind:'town'})),...atlas.veirnith.sites];
const riverPoints=[[0,123],[165,234],[322,341],[464,409],[615,465],[716,528],[852,560],[971,530],[1082,569],[1199,621],[1340,646],[1600,660]];
const coastPoints=[[1355,0],[1360,102],[1316,190],[1343,255],[1299,320],[1322,395],[1268,454],[1298,527],[1275,598],[1290,659],[1254,751],[1287,840],[1256,923],[1299,1000]];
const outlet=[[872,556],[881,605],[924,620],[969,646],[1047,659],[1100,664],[1192,711],[1270,704],[1345,690]];
const streets=[
 [[120,315],[256,372],[452,445],[592,477],[715,551],[927,574],[1125,599],[1265,653]],
 [[319,161],[474,241],[585,283],[740,303],[914,336],[1090,344],[1215,295]],
 [[225,238],[368,264],[546,340],[737,380],[892,371],[1052,413],[1222,418]],
 [[280,347],[322,463],[343,546],[376,683],[529,750],[669,817],[913,851],[1117,826],[1280,764]],
 [[488,192],[470,314],[500,390],[541,511],[578,608],[629,735],[686,878]],
 [[692,179],[665,282],[690,369],[748,470],[765,565],[773,675],[746,827],[784,942]],
 [[900,218],[880,323],[844,437],[863,515],[888,611],[826,736],[879,909]],
 [[1106,191],[1053,312],[1054,430],[1110,506],[1129,597],[1121,707],[1116,907]],
 [[430,511],[566,554],[711,625],[815,650],[984,644],[1121,707],[1257,721]],
 [[498,675],[634,672],[777,730],[879,809],[1016,812],[1123,766],[1233,784]],
 [[992,230],[1084,257],[1208,249]],[[988,743],[1051,757],[1161,765],[1244,747]]
];
const transit=atlas.veirnith.tram.map(t=>t.points);
const waterLines=[
 [[181,190],[262,212],[399,324],[529,388],[617,440],[703,490],[850,600],[975,603],[1230,645]],
 [[206,189],[262,249],[329,451],[360,659],[488,683],[633,667],[850,600]],
 [[850,600],[864,669],[948,710],[1154,722],[1230,645]]
];
const airLines=[
 [[580,202],[595,323],[627,419],[736,475],[835,467],[933,381],[982,300],[1044,213]],
 [[595,323],[531,389],[545,516],[627,568],[694,664],[720,751]],
 [[982,300],[1066,375],[1071,481],[1062,569],[1117,661],[1221,691]]
];
const service=[
 [[530,483],[592,507],[640,546],[714,562],[780,612],[744,668],[791,716],[901,749],[985,759]],
 [[780,612],[841,622],[895,652],[923,724],[901,749],[927,805],[1040,827]],
 [[480,643],[524,667],[616,688],[744,668]]
];
function atLine(points,value){
 let k=0;
 while(k<points.length-2&&points[k+1][0]<value)k++;
 const a=points[k],b=points[k+1],f=Math.max(0,Math.min(1,(value-a[0])/(b[0]-a[0])));
 return a[1]+f*(b[1]-a[1]);
}
const riverY=x=>atLine(riverPoints,x);
const coastalProfile=coastPoints.map(([x,y])=>[y,x]);
const coastX=y=>atLine(coastalProfile,y);
const riverHalf=x=>3+11*(x/1600)**1.7;
function isWater(x,y){
 return x>coastX(y)||Math.abs(y-riverY(x))<riverHalf(x)+1.2 ||
     (x>875&&Math.abs(y-atLine(outlet,x))<7) ||
     Math.hypot((x-206)/1.78,y-189)<32 || Math.hypot((x-360)/1.2,y-659)<24;
}
function smoothPath(c,points){
 c.moveTo(...points[0]);
 for(let i=1;i<points.length-1;i++){
   const a=points[i],b=points[i+1];
   c.quadraticCurveTo(...a,(a[0]+b[0])/2,(a[1]+b[1])/2);
 }
 c.lineTo(...points[points.length-1]);
}
function flatLine(c,points,stroke,size,dash=[]){
 c.save();c.strokeStyle=stroke;c.lineWidth=size;c.lineJoin='round';c.lineCap='round';c.setLineDash(dash);
 c.beginPath();smoothPath(c,points);c.stroke();c.restore();
}
function polygon(c,points,fill,stroke='',w=1){
 c.fillStyle=fill;c.beginPath();c.moveTo(...points[0]);for(const p of points.slice(1))c.lineTo(...p);
 c.closePath();c.fill();
 if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.stroke();}
}
function randomStream(seed){
 let state=seed>>>0;
 return ()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296;};
}
const cityBase=new Map();
function cityRaster(streetsOn){
 if(cityBase.has(streetsOn))return cityBase.get(streetsOn);
 const out=document.createElement('canvas');out.width=4800;out.height=3000;
 const c=out.getContext('2d');c.scale(3,3);
 let footprintCount=0;
 c.fillStyle='#777e68'; c.fillRect(0,0,1600,1000);
 const rnd=randomStream(56309);
 const terrain=c.createLinearGradient(140,20,1210,930);
 terrain.addColorStop(0,'#606f63');terrain.addColorStop(.35,'#8d9378');terrain.addColorStop(.68,'#a5a284');terrain.addColorStop(1,'#6d806d');
 c.fillStyle=terrain;c.fillRect(0,0,1600,1000);
 for(let i=0;i<61000;i++){
   const x=rnd()*1600,y=rnd()*1000;
   c.fillStyle=rnd()<.52?'#1f3b2c18':'#e8e7bf1b';c.fillRect(x,y,1.5+rnd()*2,.6+rnd()*1.7);
 }
 for(const [x,y,sx,sy] of [[110,205,330,220],[376,53,410,235],[850,24,420,164],[135,780,360,305],[630,1000,420,220]]){
   for(let k=1;k<=12;k++){
     const points=[];
     for(let a=0;a<=72;a++){
       const t=a/72*Math.PI*2;
       const f=(k/12)*(1+.095*Math.sin(5*t+x)+.08*Math.cos(3*t+y));
       points.push([x+Math.cos(t)*sx*f,y+Math.sin(t)*sy*f]);
     }
     flatLine(c,points,k%4===0?'#354b405d':'#3d51423f',k%4===0?1.3:.85);
   }
 }
 for(const w of wards){
   const blend=c.createRadialGradient(w.x,w.y,w.r*.22,w.x,w.y,w.r*1.08);
   blend.addColorStop(0,w.color+'ef');blend.addColorStop(.64,w.color+'c0');blend.addColorStop(1,w.color+'00');
   c.fillStyle=blend;c.fillRect(w.x-w.r*1.1,w.y-w.r*1.1,w.r*2.2,w.r*2.2);
 }
 for(const [x,y,w,h] of [[449,240,98,39],[300,477,62,102],[940,204,86,44],[660,793,60,50],[903,729,108,83],[1190,447,66,87]]){
   c.fillStyle='#667c61b5';c.fillRect(x-w/2,y-h/2,w,h);
   c.strokeStyle='#bfd19a60';c.strokeRect(x-w/2,y-h/2,w,h);
 }
 const roofColors=['#48574d','#536253','#626c56','#6c6e59','#9b896d','#ac9979','#bda68a','#c9b58f'];
 const blockEmpty = (x,y)=>Math.hypot((x-901)*.86,y-746)<69 ||
    [[449,240,67,21],[300,477,32,50],[940,204,45,22],[660,793,26,23]].some(([cx,cy,w,h])=>Math.abs(x-cx)<w&&Math.abs(y-cy)<h);
 // Ward outlines are soft terrain settlement envelopes. Local street meshes
 // use different bearings and subdivision densities in each ward.
 for(const w of wards){
   const industrial=/works|quays|lines/.test(w.name.toLowerCase());
   const civic=w.name==='Hall of Origin'||w.name==='House of Measures';
   const angle=Math.atan2(riverY(w.x+30)-riverY(w.x-30),60)+(rnd()-.54)*1.23;
   const cs=Math.cos(angle),sn=Math.sin(angle);
   const tr=(x,y)=>[w.x+x*cs-y*sn,w.y+x*sn+y*cs];
   const stepX=industrial?19:11.5+rnd()*4,stepY=industrial?16:8.8+rnd()*3.7;
   for(let a=-w.r;a<w.r;a+=stepX){
     for(let b=-w.r;b<w.r;b+=stepY){
       const [x,y]=tr(a,b);
       const oval=(a*a+b*b)/(w.r*w.r);
       if(oval>.94||isWater(x,y)||blockEmpty(x,y))continue;
       let open=(.08+oval*.18);
       if(x>970&&y>810)open+=.14;
       if(rnd()<open||wards.some(test=>test!==w&&Math.hypot(x-test.x,y-test.y)/test.r<Math.sqrt(oval)-.012))continue;
       const hw=stepX*(.41+rnd()*.036), hh=stepY*(.37+rnd()*.065);
       const corners=[tr(a-hw,b-hh),tr(a+hw,b-hh),tr(a+hw,b+hh),tr(a-hw,b+hh)];
       if(corners.some(([x,y])=>isWater(x,y)))continue;
       polygon(c,corners,industrial?'#757f65':'#7d8467',streetsOn?'#c1b694b7':'',.54);
       if(civic&&rnd()<.08){polygon(c,corners,'#afb48b');continue;}
       const rowCount=industrial?2:Math.floor(5+rnd()*4);
       const columnCount=industrial?Math.floor(2+rnd()*2):Math.floor(6+rnd()*4);
       const strideX=2*hw/columnCount,strideY=2*hh/rowCount;
       c.save();
       c.translate(w.x,w.y);
       c.rotate(angle);
       for(let iy=0;iy<rowCount;iy++){
         for(let ix=0;ix<columnCount;ix++){
           const across=ix-(columnCount-1)/2,along=iy-(rowCount-1)/2;
           const courtyard=!industrial&&Math.abs(across)<1.2&&Math.abs(along)<.6;
           if(courtyard||rnd()<(industrial?.20:.14))continue;
           const px=a-hw+ix*strideX+strideX*(.08+rnd()*.14);
           const py=b-hh+iy*strideY+strideY*(.08+rnd()*.12);
           const bw=strideX*(.44+rnd()*.39),bh=strideY*(.42+rnd()*.40);
           c.fillStyle='#283d3489';c.fillRect(px+.14,py+.20,bw,bh);
           c.fillStyle=roofColors[Math.floor(rnd()*roofColors.length)];
           c.fillRect(px,py,bw,bh);
           footprintCount++;
           if(bw>1.1){c.fillStyle='#e0d7a84f';c.fillRect(px,py,Math.min(.24,bw/3),bh);}
         }
       }
       c.restore();
     }
   }
 }
 c.save();
 c.lineWidth=1;c.fillStyle='#526f77';c.strokeStyle='#b0c2b3';
 c.beginPath();smoothPath(c,coastPoints);c.lineTo(1600,1000);c.lineTo(1600,0);c.closePath();c.fill();
 c.beginPath();smoothPath(c,coastPoints);c.stroke();
 for(let y=15;y<1000;y+=12){
   const start=coastX(y)+9;
   c.strokeStyle=y%3===0?'#bdd2c337':'#9bb6ad2f';c.beginPath();c.moveTo(start,y);c.lineTo(1600,y+3*Math.sin(y));c.stroke();
 }
 c.restore();
 const riverChannel=Array.from({length:104},(_,i)=>{
   const x=i/103*1600;
   const wiggle=2.5*Math.sin(i*.68)+1.8*Math.cos(i*.33);
   return [x,riverY(x)+wiggle];
 });
 const upper=riverChannel.map(([x,y])=>[x,y-riverHalf(x)]);
 const lower=riverChannel.map(([x,y])=>[x,y+riverHalf(x)]).reverse();
 polygon(c,[...upper,...lower],'#547b84','#c9c9ac',.8);
 flatLine(c,riverChannel,'#b2cbbe55',.65,[4,7]);
 flatLine(c,outlet,'#c3c5a8',6);
 flatLine(c,outlet,'#678b8e',4.5);
 for(const [x,y] of [[754,410],[978,401],[1090,470],[1157,307],[606,282],[674,364]]){
   c.fillStyle='#9fa47d';c.strokeStyle='#d4caa2';c.lineWidth=1;
   c.beginPath();c.ellipse(x,y,10,8,-.2,0,2*Math.PI);c.fill();c.stroke();
 }
 for(const [x,y,rx,ry] of [[206,189,65,34],[360,659,36,24]]){
   c.fillStyle='#63868b';c.strokeStyle='#d0d0ad';c.lineWidth=1.3;
   c.beginPath();c.ellipse(x,y,rx,ry,.16,0,Math.PI*2);c.fill();c.stroke();
   c.beginPath();c.ellipse(x,y,rx*.76,ry*.65,.16,0,Math.PI*2);c.strokeStyle='#b1c9b9a0';c.stroke();
 }
 for(const y of [438,473,613,664,711,735]){
   const start=coastX(y)-9,end=start+55+Math.sin(y)*26;
   flatLine(c,[[start,y],[end,y-10]],'#394e4e',8);
   flatLine(c,[[start,y],[end,y-10]],'#a69778',5);
 }
 for(const road of streets){
   flatLine(c,road,'#484f42dd',4.1);
   flatLine(c,road,'#e2d3a8',1.9);
 }
 for(const {x,y,dx} of atlas.veirnith.bridges){
   flatLine(c,[[x-dx,y-11],[x+dx,y+11]],'#4e5550',4.35);
   flatLine(c,[[x-dx,y-11],[x+dx,y+11]],'#dcd2ae',2.3);
 }
 for(const [x,y,w,h] of [[1062,246,41,17],[1118,262,46,13],[1185,315,34,18],[1183,686,36,8],[1217,737,34,12]]){
   c.fillStyle='#596257';c.strokeStyle='#c7b998';c.lineWidth=1;
   c.fillRect(x,y,w,h);c.strokeRect(x,y,w,h);
   for(let i=3;i<w;i+=7){c.beginPath();c.moveTo(x+i,y+2);c.lineTo(x+i,y+h-2);c.stroke();}
 }
 for(const [x,y,w,h] of [[754,429,7,3.6],[531,483,5.2,3.5],[900,747,1.9,1.1],[1125,691,12,5],[982,302,2.8,2.8]]){
   c.fillStyle='#d4c49c';c.strokeStyle='#46574d';c.lineWidth=.5;c.fillRect(x-w/2,y-h/2,w,h);c.strokeRect(x-w/2,y-h/2,w,h);
 }
 out.dataset.footprints=String(footprintCount);
 cityBase.set(streetsOn,out);
 return out;
}
function cityLine(points,f,color,weight,dash=[]){
 flatLine(ctx,points.map(p=>toScreen(...p,f)),color,weight,dash);
}
function cityRegion(x,y,w,h,f){
 const [cx,cy]=toScreen(x,y,f);
 ctx.beginPath();ctx.ellipse(cx,cy,w*f.scale,h*f.scale,-.18,0,2*Math.PI);ctx.fill();ctx.stroke();
}
function drawCity(f){
 if(layer==='section'){drawVeirnithSection(f);return;}
 const options=flags[layer];
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 const basemap=cityRaster(options.has('streets'));
 canvas.dataset.footprints=basemap.dataset.footprints;
 ctx.drawImage(basemap,f.x,f.y,1600*f.scale,1000*f.scale);
 if(layer==='systems'||layer==='buried'||layer==='measure'){
   ctx.fillStyle='#17282c63';ctx.fillRect(f.x,f.y,1600*f.scale,1000*f.scale);
 }
 if(options.has('transit')){
   for(const path of transit){cityLine(path,f,'#303e36a0',4);cityLine(path,f,'#ead09a',1.65);}
   for(const {x,y} of atlas.veirnith.stops){
     ctx.fillStyle='#f7e7b6';ctx.strokeStyle='#46584d';ctx.lineWidth=1;ctx.beginPath();ctx.arc(...toScreen(x,y,f),3,0,Math.PI*2);ctx.fill();ctx.stroke();
   }
 }
 if(layer==='systems'){
   for(const path of waterLines){cityLine(path,f,'#2b545c',4);cityLine(path,f,'#a3e6ed',1.8);}
   for(const path of airLines)cityLine(path,f,'#f6bd83',1.8,[5,4]);
   // the divide: old feeders to both intakes, faded; the flow now crossing the ridge
   cityLine([[0,64],[120,40],[250,56],[318,40],[400,26],[560,34],[720,10]],f,'#2a3a34',4);
   cityLine([[0,64],[120,40],[250,56],[318,40],[400,26],[560,34],[720,10]],f,'#efe0b6',1.6,[8,5]);
   for(const path of[[[300,52],[270,110],[226,170]],[[392,34],[418,78],[432,112]]])cityLine(path,f,'#8fc7cc88',1.6,[2,5]);
   cityLine([[300,96],[312,58],[330,20]],f,'#2b545c',5);cityLine([[300,96],[312,58],[330,20]],f,'#a3e6ed',2);
   {const a=toScreen(330,20,f),b0=toScreen(324,34,f);arrow(a[0],a[1],(a[0]-b0[0])*1.6,(a[1]-b0[1])*1.6,'#a3e6ed',2)}
   {const p=toScreen(342,22,f);if(width>=475)geoLabel('flow now crossing into another basin',p[0]+8,p[1]+4,{align:'left',size:11,color:'#adf0f1',halo:3.7})}
 }
 if(layer==='buried'){
   ctx.fillStyle='#6c553a83';ctx.strokeStyle='#e6bf7d99';ctx.lineWidth=1;ctx.setLineDash([4,4]);
   for(const [x,y,w,h] of [[290,262,128,66],[757,505,157,56],[858,715,143,103]])cityRegion(x,y,w,h,f);
   ctx.setLineDash([]);
   for(let y=686;y<789;y+=10) cityLine([[813+(y-686)*.40,y+3],[868,y-7],[920,y-10],[972-(y-686)*.25,y]],f,'#e8c894c7',1.3);
   for(const path of service)cityLine(path,f,'#ffd094',1.6,[4,4]);
 }
 ctx.strokeStyle='#c7cfb38e';ctx.lineWidth=1;ctx.strokeRect(f.x+.5,f.y+.5,1600*f.scale-1,1000*f.scale-1);
 const list=layer==='measure'||layer==='core'?[]:citySites.filter(r=>layer==='systems'?r.kind==='water'||r.kind==='air':layer==='buried'?r.kind==='known'||r.kind==='uncertain'||r.kind==='footprint'||r.name==='Buried Gardens':options.has('districts')&&r.kind==='town');
 if(selected&&selected.x!==undefined&&!list.includes(selected))list.push(selected);
 list.sort((a,b)=>a===selected?-1:b===selected?1:0);
 for(const rec of list){
   const p=toScreen(rec.x,rec.y,f);
   marker(rec,...p,selected===rec,rec.kind==='water'||rec.kind==='air'?'known':rec.kind==='footprint'?'ruin':rec.kind);
   if(width>=475||rec===selected)geoLabel(rec.name,p[0]+8,p[1]-8,{align:'left',size:rec===selected?14:11,force:rec===selected,halo:3.7,color:rec.kind==='water'?'#adf0f1':rec.kind==='air'?'#f7c28d':palette.ink});
 }
 if(layer==='measure')drawMeasureCity(f);
 if(layer==='core')drawCityCore(f);
 if(layer!=='survey'&&options.has('districts')&&width>=475){
   for(const rec of wards.filter(w=>!list.some(point=>point.name===w.name))){
     const p=toScreen(rec.x,rec.y,f);
     geoLabel(rec.name,p[0],p[1]-7,{size:10,color:'#bdcbbb',halo:2.6});
   }
 }
 if(width>575){
   geoLabel('V E I R N I T H   S O U N D',...toScreen(1434,480,f),{size:10,font:'10px "Cascadia Mono",monospace',color:'#e1e6c4',halo:3.2});
   if(layer==='survey')geoLabel('UPPER RIVER',...toScreen(159,330,f),{size:10,font:'10px "Cascadia Mono",monospace',color:'#d5e7d2'});
 }
 ctx.restore();
 drawCityOrientation();
 const scaleKm=camera.zoom>3?2:5;
 const length=scaleKm/CITY_UNIT_KM*f.scale;
 ctx.fillStyle='#c5d5c4';ctx.strokeStyle='#c5d5c4';ctx.lineWidth=1;ctx.beginPath();
 if(width>420&&length>16&&length<175){
   ctx.moveTo(23,height-21);ctx.lineTo(23+length,height-21);ctx.stroke();
   ctx.textAlign='left';ctx.font='10px "Cascadia Mono",monospace';ctx.fillText(scaleKm+' km',23,height-25);
 }
}
function drawLake(f){
 if(layer==='profile'){drawCliffProfile(f);return;}
 const local=([x,y])=>toScreen(800+x*lakeAlong,500-y*lakeAcross,f);
 const trace=(path,color,size,dash=[])=>flatLine(ctx,path.map(local),color,size,dash);
 const surface=(path,fill,stroke,size)=>polygon(ctx,path.map(local),fill,stroke,size);
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 const [tX,tY]=local([-1600,62.5]),[bX,bY]=local([1600,-62.5]);
 const ground=ctx.createLinearGradient(tX,tY,bX,bY);
 ground.addColorStop(0,'#626552');ground.addColorStop(.44,'#9b8968');
 ground.addColorStop(.64,'#938b69');ground.addColorStop(1,'#5f6e59');
 ctx.fillStyle=ground;ctx.fillRect(tX,tY,bX-tX,bY-tY);
 const range=basin.scarp;
 const crest=(push,phase)=>range.map(([x,y],i)=>[
   x+(push/3)*Math.sin(i*.26+phase),y+push+Math.sin(i*.34+phase)*Math.min(Math.abs(push)*.3,3.5)
 ]);
 for(const [push,color] of [[-2,'#806851a8'],[0,'#ae815d'],[6,'#a38864'],[14,'#968763'],[23,'#7f7e5b'],[36,'#717659']]){
   const lineAbove=crest(push,1.4);
   const near=lineAbove[0][1],far=lineAbove.at(-1)[1];
   surface([[-1630,near+10],[-1550,near+5],...lineAbove,[1550,far+4],[1630,far+10],[1630,70],[-1630,70]],color);
 }
 for(let i=0;i<26;i++){
   const y=i*1.9+2;
   trace(crest(y,.8+i*1.08),i%5===0?'#403d375e':'#4b493a3d',i%5===0?.8:.50);
 }
 for(let i=2;i<range.length-1;i+=2){
   if(Math.abs(range[i][0]+560)<14||Math.abs(range[i][0]-865)<13)continue;
   const [x,y]=range[i];
   trace([[x,y],[x-3,y-1.6],[x+Math.sin(i)*12,y-2.8-(i%7)*.13]],i%6===0?'#e3bd8abd':'#43372e8a',.75);
 }
 for(let i=0;i<18;i++){
   const path=Array.from({length:73},(_,j)=>{
     const x=-1630+j*45.4;
     return [x,-13-i*3.0+Math.sin(x/200+i*.13)*3+Math.cos(x/125+i*.24)*.8];
   });
   trace(path,i%4===0?'#424f405f':'#46534343',i%4===0?.8:.52);
 }
 const rivers=[
   [[-730,64],[-685,51],[-602,36],[-569,24],[-561,14],[-560,1]],
   [[1084,65],[1031,46],[971,35],[887,22],[865,12],[865,0]],
   [[490,-1],[493,-11],[514,-21],[621,-33],[658,-44],[816,-57],[930,-67]]
 ];
 for(const channel of rivers){
   trace(channel,'#3b5d64cd',3.8);trace(channel,'#a7d7cfca',1.35);
 }
 for(const section of [range.filter(p=>p[0]<-573),range.filter(p=>p[0]>-547&&p[0]<853),range.filter(p=>p[0]>877)])trace(section,'#e6bb8a',1.15);
 surface(basin.shoreline,'#548aa0','#b1d3cc',1.35);
 if(flags.lake.has('lakeShade')){
   surface(basin.shaded,'#294e69','#aac8c896',.7);
 }
 const middle=basin.shoreline.slice(0,basin.shoreline.length/2);
 for(const factor of [.5,1.3,2.2])trace(middle.map(([x,y])=>[x*.87,y*.52-factor]),'#aacbd25e',.62);
 if(flags.lake.has('lakeRoad')){
   const shoreRoad=[[-1600,-24],[-1240,-13],[-960,-8],[-666,-14],[-290,-12],[26,-14],[490,-9],[699,-12],[1060,-8],[1315,-12],[1600,-19]];
   trace(shoreRoad,'#3d4b42b0',3.15);trace(shoreRoad,'#f0d9a2',1.25);
   trace([[-968,-1],[-701,0],[-290,0],[46,0],[490,1],[813,-.5],[1050,0]],'#efdc9ec2',.93,[4,5]);
   // Lake boats from Selath, at the mouth of Seln Gorge, join the main ferry lane.
   trace([[-540,2.4],[-505,.6],[-450,0]],'#efdc9ec2',.93,[4,5]);
 }
 const title={font:'500 11px "Cascadia Mono",monospace',size:11,halo:3.6};
 if(flags.lake.has('lakeNames')){
   for(const [name,x,y] of [['CONTINENTAL ESCARPMENT',93,19],['LAKE VARESH',-169,2],['VARESH MASSIF',-120,41],['OUTLET TO DRY BASIN',1005,-40]]){
      geoLabel(name,...local([x,y]),{...title,color:'#f1e1b9'});
   }
 }
 for(const rec of lakeSites){
   if(!flags.lake.has('lakeNames')&&rec!==selected)continue;
   const point=toScreen(rec.x,rec.y,f);
   marker(rec,...point,selected===rec,rec.kind==='capital'?'seat':rec.kind==='water'?'known':'town');
   geoLabel(rec.name,point[0]+8,point[1]+(rec.kind==='capital'?12:-8),
      {align:'left',size:rec.kind==='capital'?14:11,halo:3.5,force:rec===selected,color:'#f4e7ca'});
 }
 ctx.restore();
 ctx.strokeStyle='#b1c4ad';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,1600*f.scale,1000*f.scale);
 if(width>540&&camera.zoom<1.4){
   const scale=250*f.scale,x=f.x,y=Math.min(height-8,f.y+1000*f.scale+13);
   gridline(x,y,x+scale,y,'#aac1bd');gridline(x,y-3,x,y+3,'#aac1bd');gridline(x+scale,y-3,x+scale,y+3,'#aac1bd');
   geoLabel('500 km',x+scale+9,y,{...title,align:'left',size:10,color:'#b0c6c2'});
   geoLabel('↑ LIGHTWARD',f.x+95,f.y+17,{...title,color:'#f1d2a9'});
 }
}
function drawCliffProfile(f){
 const P=([x,z])=>toScreen(810+x*27,770-z*62,f);
 const shape=(points,fill,stroke)=>polygon(ctx,points.map(P),fill,stroke,1.2);
 const trace=(points,color,w,dash=[])=>flatLine(ctx,points.map(P),color,w,dash);
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 ctx.fillStyle='#22353d';ctx.fillRect(f.x,f.y,1600*f.scale,1000*f.scale);
 for(let z=0;z<=10;z+=2){
   trace([[-24,z],[25,z]],'#90a8ac37',.7);
   geoLabel(z+' km',...P([-26,z]),{size:10,color:'#b5c9c6'});
 }
 shape([[-29,-2],[-29,.3],[-11,.19],[-9,-.42],[-6,-.75],[-2,-.4],[0,0],[.48,1.16],[1.3,1.8],[1.65,3.62],[2.4,4.1],[2.76,6.06],[3.35,6.4],[4.1,8.4],[6.5,8.7],[10,8.35],[15,8.7],[29,8.5],[29,-2]],'#a38363','#d9b78c');
 if(flags.profile.has('lakeShade')){
   shape([[-9.3,0],[4.1,8.4],[3.35,6.4],[2.76,6.06],[2.4,4.1],[1.65,3.62],[1.3,1.8],[.48,1.16],[0,0]],'#5e87ae8c');
 }
 shape([[-9,0],[0,0],[-2,-.41],[-6,-.74],[-9,-.42]],'#59a2af','#a9d2cf');
 trace([[-9.3,0],[4.1,8.4],[13.3,14.4]],'#f1d6aa',1.15,[5,4]);
 trace([[13,-1.25],[23,-1.25]],'#f3ddba',1.1);
 for(const x of [13,23])trace([[x,-1.33],[x,-1.17]],'#f3ddba',1.1);
 const title={size:12,halo:3.5};
 geoLabel('LIGHTWARD →',...P([18,10]),{...title,color:'#f7d5a7'});
 geoLabel('VARESH MASSIF',...P([15,7.4]),{...title,color:'#f7e4be'});
 geoLabel('LAKE VARESH',...P([-6,-1.12]),{...title,color:'#c8edf3'});
 geoLabel('10 km',...P([18,-1.57]),{size:10,color:'#f3ddba'});
 geoLabel('≈33° STELLAR ALTITUDE',...P([-8,4.4]),{...title,color:'#f1d6aa'});
 geoLabel('SCHEMATIC · HEIGHT EXAGGERATED',...P([-12,9]),{...title,color:'#acbab5'});
 ctx.restore();
 ctx.strokeStyle='#9bb3ad';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,1600*f.scale,1000*f.scale);
}
function draw(target=ctx,density=pixel){
 if(width<10||height<10)return;
 const previous=ctx;
 ctx=target;
 try{
   ctx.setTransform(density,0,0,density,0,0);ctx.clearRect(0,0,width,height);
   ctx.imageSmoothingQuality='high';ctx.lineCap='round';ctx.lineJoin='round';
   hit=[];labelBoxes=[];
   viewSpecs[view].draw(frame());
 }finally{ctx=previous;}
}
const histories=['Mobile settlements','Migration and early cities','Industrial inheritance','The 590-year circuit'];
const CIRCUIT_EPOCH=3,circuitView=()=>view==='planet'&&layer==='history'&&epoch===CIRCUIT_EPOCH;
const modePanel = {
 climate:['The heat gradient','Permanent light','Orange and teal dashes show the centre of the growing belt at opposite ends of the 590-year swing: ±1.2° at the polar arcs and none at the equatorial crossings. Switch on cliff shadows, ocean currents and prevailing wind below. Turquoise then marks broad terrain shadows and lilac the warmer slopes below starward cliffs, worth surveying for smaller cliff refuges. Near the ground the wind blows lightward, out of the dark and across the belt toward the star.'],
 ecology:['Habitability survey','Ecological provinces','Temperature, moisture and height distinguish broad provinces. Complex ecosystems can persist away from the modeled belt where local conditions permit.'],
 tectonics:['Tectonic model','Crustal provinces','The same moving-plate model shapes the terrain and boundaries. Collisions uplift continental belts, mixed margins produce arc uplift and trenches, and extension lowers continental rifts or raises ocean ridges.'],
 political:['Civilization survey','Jurisdictions and affiliations','Stronger color marks direct administration. Lighter tints show outlying communities affiliated through roads, sea passages or shelf-ice routes. Local councils and treaty ports can retain their own authority within these networks.'],
 population:['Working census','Who stays where','The densest cities cluster on habitable shores and river corridors within the belt. Dot size shows estimated usual residents. Choose a place in the register for its range and links.'],
 majority:['Settlement model','Who lives where','Color identifies the form above 50% in each settled area. Lilac indicates a mix with no absolute majority. Select a town for its local estimate.'],
 culture:['Cultural survey','Speech, custom and belief','Each settlement records its cultural sphere, languages and traditions; the countryside takes those of the settlements it reaches most easily by land, sea or shelf ice. These regions cross political borders. Hatching marks a second language or tradition in everyday use.'],
 resources:['Economic survey','Resources and exchange','Agriculture follows viable, watered ground. Hatched ochre marks where the lightward seed crop can fill seed under the low star; stippled blue marks darkward dark beds fed by organic matter on cold, wet ground. Where both overlap lies the mixed belt that settlements prefer. Quarries follow uplift, ports work the shelf, and thermal enclaves depend on steady heat. Select a site for its local role.'],
 circuits:['Historical survey · the 590-year circuit','Round the migration road','Silt’s giant neighbour turns the orbit so that the brighter summer passes from one hemisphere to the other every 295 years, and the growing belt leans ±1.2° at the polar arcs (the faint dashes). That line mostly crosses open sea. The travelling peoples walked the migration road instead, heat on their left, and the road is a closed cycle: Eshvar, Veirnith, Keth Avar, Orresh, Ruveth, Tirresh in the Varren Cut, and Eshvar again. Every large city grew up on it. The first circuits kept to the lightward land road between Keth Avar and Orresh; later ones took the darkward sea passage by Ildren. Each circuit holds eight occupations of about 50 years: Eshvar, Thesir, Veirnith, Veyr Wells, Vesh, Orresh, Ruveth and Tirresh on the land road, with Keth Avar and Ildren in place of Veyr Wells and Vesh on the sea passage. The rest of the 590 years is spent travelling, longer on the longer legs. On land two paired routes weave across the road and cross it every 6 km; at sea the parties cross together by boat. Drag the year to follow two populations half a circuit apart.'],
 corridors:['Transport survey','Trade and transport','Follow the original rail corridors, the Ruveth Bay ferry and the ocean gateways. Select a route to see where passengers and freight change modes.'],
 history:['Historical survey','The endless belt','Many early Fahri traveled in the same direction with heat on their left and cold on their right. Generations repeated stages between Eshvar and Ruveth before a continuous circuit was established. Pick a journey to trace where the roads split, or choose the 590-year circuit to follow the swing that sets the pace.'],
 measure:['Hidden layer','The Measure','Thirty-eight stations linked to a junction under the Inner Sea shelf. Choose a reading to see what the register, the Keepers, Oren or the Gardens projection record, and a period to see how each station stood.'],
 systems:['Engineering survey','Water and air','Intakes, stores and flood gates work with air trunks and towers to keep the floodplain habitable. The dashed ridge at the top is the divide: water that once reached either intake now crosses it into another basin. Select a facility to inspect its role.'],
 buried:['Archaeological survey','Older Veirnith','Three settlements held the upper intake, the crossing above the floodplain and the lower agricultural terraces before the charter joined them about 2,100 years ago. Their footprints are provisional. Older service passages and the House of Measures preserve links to a different way of managing settlement.']
};
function currentLegend(){
 const berth=['s','#c7ece6','Berth'],approach=['o','#e9d6a9','Port approach'];
 if(measureLayerActive())return measureLegend();
 if(view==='city'&&(layer==='core'||layer==='section'))return veirnithLegend();
 if(view==='planet'&&layer==='resources')return economyLegend();
 if(view==='innersea')return innerSeaLegend();
 if(view==='dareth')return darethLegend[layer];
 if(circuitView())return circuitRoadKind==='sea'?legends.circuits.concat([['d','#8ee6ea','Sea crossing · by boat, no paired routes'],['d','#f7cb8b','Earlier land road']]):legends.circuits;
 if(view==='planet'&&layer==='climate'){const on=flags.climate,hide=new Set([...(on.has('shadow')?[]:['Terrain shadow','Lightward cliff terrain','Sheltered towns']),...(on.has('swing')?[]:['Belt centre · northern warmth','Belt centre · southern warmth']),...(on.has('belt')?[]:['Modeled belt'])]);return legends.climate.filter(([,,name])=>!hide.has(name))}
 if(layer==='corridors'){
   const routes=visibleCorridors().map(route=>['s',route.color,route.name]);
   const modes=new Set(visibleCorridors().flatMap(route=>route.legs.map(leg=>leg.mode)));
   const keys=routes.concat([['l','rail'],['d','shipping'],['o','road']]
     .filter(([,mode])=>modes.has(mode)).map(([kind,mode])=>[kind,'#d9d4be',corridorModes[mode].name]));
   return modes.has('shipping')||flags[layer].has('network')?keys.concat([berth,approach]):keys;
 }
 if(view==='planet'&&layer==='culture')return cultureLegend();
 if(view==='planet'&&layer==='political'&&flags.political.has('disputes'))
   return legends.political.concat([['h','#ffe2ae','Disputed border'],['m','#ffe2ae','Dispute']]);
 if(layer==='population'&&speciesChoice){
   return [['s','#485d63','Little or no settlement'],['s',speciesColors[speciesChoice],'Concentration of the form'],
           ['p','#eed4a5','Dot size · total residents'],['d','#9ac8e6','Darkward links']];
 }
 if(flags[layer].has('network')||(layer==='history'&&visibleJourneys().some(trip=>trip.legs.some(leg=>leg.docks)))){
   return withCrops(legends[layer]).concat([berth,approach]);
 }
 return withCrops(legends[layer]);
}
function cultureLegend(){
 if(cultureMode==='spheres')return culture.spheres.map(s=>['s',s.color,s.name]);
 if(cultureMode==='faiths')return culture.faiths.map(s=>['s',s.color,s.name])
   .concat([['h','#d8d2bf','Second tradition in everyday use']],flags.culture.has('sacred')?[['r','#e8c578','Sacred site']]:[]);
 // Languages: one key per family, coloured like its first language.
 return culture.families.map(fam=>{
   const langs=culture.languages.filter(l=>l.family===fam.id);
   return ['s',langs[0].color,fam.kind==='isolate'?fam.name+' (isolate)':fam.name+' · '+langs.length+' languages'];
 }).concat([['h','#d8d2bf','Second language in everyday use']]);
}
function withCrops(list){return view==='planet'&&flags[layer]?.has('crops')?list.concat(cropLegend):list}
function updateLegend(){
 byId('legend').replaceChildren(...currentLegend().map(([kind,color,name])=>{
   const row=document.createElement('span'),swatch=document.createElement('i');
   if(kind==='l'||kind==='d'||kind==='o'||kind==='h'||kind==='r'||kind==='m'){
     swatch.className={l:'line',d:'dash',o:'dotline',h:'hatch',r:'ring',m:'diamond'}[kind];swatch.style.setProperty('--key',color);
   }else{swatch.style.backgroundColor=color;if(kind==='p')swatch.className='dot';}
   swatch.setAttribute('aria-hidden','true');row.append(swatch,document.createTextNode(name));return row;
 }));
}
function updateModes(){
 const spec=viewSpecs[view],modes=spec.layers;
 byId('modes').replaceChildren(...modes.map(([key,name])=>{
   const button=document.createElement('button');button.type='button';button.className='layer';
   button.textContent=name;button.setAttribute('aria-pressed',key===layer);button.onclick=()=>setLayer(key);
   return button;
 }));
 byId('plate-name').textContent=layer==='population'&&speciesChoice?speciesNames[speciesChoice]+' concentration':
   layer==='culture'&&view==='planet'?cultureModes.find(m=>m[0]===cultureMode)[1]:
   measureLayerActive()?modes.find(m=>m[0]===layer)[2]+' · '+measureReadingSpec().name:
   view==='planet'&&layer==='resources'?'Economy · '+economyModes.find(m=>m[0]===economyMode)[1]:modes.find(m=>m[0]===layer)[2];
 byId('projection').textContent=spec.projection();
 document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===view));
 updateLegend();
 const choices=spec.overlays();
 byId('overlay-control').hidden=choices.length===0;
 byId('population-register').hidden=layer!=='population';
 byId('civilization-register').hidden=!['population','political'].includes(layer);
 if(layer==='population'){
   const register=byId('ranked-places');
   const order=[...atlas.sites].sort((a,b)=>b.residents-a.residents||a.name.localeCompare(b.name));
   register.replaceChildren(new Option('Ranked by resident estimate',''),
      ...order.map(place=>new Option(place.name+' · '+peopleLabel(place.residents),place.name)));
   register.onchange=()=>{
     const place=atlas.sites.find(item=>item.name===register.value);
     if(place)locate(place,true);
   };
 }
 byId('species-control').hidden=layer!=='population';
 updateEconomyControls();
 byId('culture-control').hidden=!(view==='planet'&&layer==='culture');
 if(view==='planet'&&layer==='culture'){
   const menu=byId('culture-mode');
   menu.replaceChildren(...cultureModes.map(([key,label])=>new Option(label,key)));
   menu.value=cultureMode;
   menu.onchange=()=>{cultureMode=menu.value;if(selected?.kind==='sacred'&&cultureMode!=='faiths')selected=null;updateModes();updateInspector();menu.focus();schedule();};
 }
 if(layer==='population'){
   const menu=byId('species');
   menu.replaceChildren(new Option('All Fahri',''),...Object.entries(speciesNames).map(([key,label])=>new Option(label,key)));
   menu.value=speciesChoice;
   menu.onchange=()=>{speciesChoice=menu.value;updateModes();menu.focus();schedule();};
 }
 updateMeasureControls();
 byId('journey-control').hidden=layer!=='history'||epoch===CIRCUIT_EPOCH;
 updateInnerSeaJourneyControls();
 byId('inner-sea-control').hidden=layer!=='inner-sea-metros';
 if(layer==='inner-sea-metros'){
   const menu=byId('inner-sea-metro');
   menu.replaceChildren(new Option('All metropolitan areas',''),...innerSea.metros.map(metro=>new Option(metro.name,metro.id)));
   menu.value=innerSeaMetro;
   menu.onchange=()=>{innerSeaMetro=menu.value;selected=null;fitInnerSeaMetro();updateModes();schedule();};
 }
 byId('corridor-control').hidden=layer!=='corridors';
 if(layer==='corridors'){
   const menu=byId('corridor');
   menu.replaceChildren(new Option('All corridors',''),...atlas.corridors.map(route=>new Option(route.name,route.id)));
   menu.value=corridorChoice;
   menu.onchange=()=>{corridorChoice=menu.value;selected=null;updateModes();fitCorridor();};
 }
 byId('gazetteer-control').hidden=['profile','dareth-section'].includes(layer)||gazetteerPlaces().length===0;
 if(layer==='history'){
   const menu=byId('journey');
   menu.replaceChildren(new Option('All routes of this period',''),
     ...atlas.journeys.map(trip=>new Option(trip.name,trip.id)));
   menu.value=journeyChoice;
   menu.onchange=()=>{journeyChoice=menu.value;selected=null;refreshGazetteer();updateInspector();resetMap();};
 }
 byId('overlays').replaceChildren(...choices.map(([key,name])=>{
   const label=document.createElement('label'),box=document.createElement('input');
   box.type='checkbox';box.checked=flags[layer].has(key);
   box.onchange=()=>{if(box.checked) flags[layer].add(key); else flags[layer].delete(key);updateLegend();schedule();};
   label.append(box,document.createTextNode(name));return label;
 }));
 if(layer==='history'){
   const divider=document.createElement('label'),menu=document.createElement('select');
   divider.className='circuit-year';divider.append(document.createTextNode('Period'));
   menu.className='gaz';menu.setAttribute('aria-label','Historical period');
   histories.forEach((name,i)=>menu.add(new Option(name,i)));
   menu.value=String(epoch);menu.onchange=()=>{
     epoch=Number(menu.value);journeyChoice='';selected=null;updateModes();schedule();
   };
   divider.append(menu);byId('overlays').append(divider);
 }
 if(circuitView()){
   const roadBox=document.createElement('label'),roads=document.createElement('select');
   roadBox.className='circuit-year';roadBox.append(document.createTextNode('Road'));
   roads.className='gaz';roads.setAttribute('aria-label','Circuit road');
   [['land','First circuits · land road'],['sea','Later circuits · sea passage']].forEach(([v,n])=>roads.add(new Option(n,v)));
   roads.value=circuitRoadKind;roads.onchange=()=>{circuitRoadKind=roads.value;updateLegend();updateInspector();schedule();};
   roadBox.append(roads);byId('overlays').append(roadBox);
   const wrap=document.createElement('label'),range=document.createElement('input'),play=document.createElement('button');
   wrap.className='circuit-year';wrap.append(document.createTextNode('Year of the swing'));
   range.type='range';range.id='circuit-year';range.min='0';range.max=String(CIRCUIT);range.step='1';range.value=String(Math.round(circuitYear));
   range.oninput=()=>{circuitYear=Number(range.value);updateInspector();schedule();};
   play.type='button';play.className='layer';play.textContent=circuitPlaying?'Pause':'Play the swing';
   play.onclick=()=>{circuitPlaying=!circuitPlaying;play.textContent=circuitPlaying?'Pause':'Play the swing';if(circuitPlaying)stepCircuit();};
   wrap.append(range);byId('overlays').append(wrap,play);
 }
 refreshGazetteer();
 updateInspector();
 updateReadout();
}
function stepCircuit(){
 if(!circuitPlaying||!circuitView()){circuitPlaying=false;return}
 circuitYear=(circuitYear+1.2)%CIRCUIT;const r=byId('circuit-year');if(r)r.value=String(Math.round(circuitYear));
 updateInspector();schedule();setTimeout(()=>requestAnimationFrame(stepCircuit),60);
}
function refreshGazetteer(){
 const gaz=byId('gazetteer'),groups=[];
 const list=gazetteerPlaces();
 gaz.replaceChildren(new Option('Locate a place…',''));
 const groupNames=view==='lake'?[['capital','Capital'],['town','Shore settlements'],['water','Waterworks and drainage']]:view==='city'?
   [['town','Districts and landmarks'],['water','Water facilities'],['air','Ventilation'],['known','Buried sites'],['uncertain','Buried evidence'],['landmark','Institutions and places'],['bridge','Bridges'],['tramstop','Tram and rail stops'],['section-station','Section stations'],['section-part','In the section'],['station','Measure stations']]:
   [['seat','Regional seats'],['town','Other settlements'],['district','Metro districts and worksites'],['sacred','Sacred sites'],['dispute','Disputed borders'],['ruin','Archaeology'],['junction','The shelf junction'],['station','Measure stations'],['food','Irrigation districts'],['fish','Fisheries'],['salt','Salt works'],['mineral','Ore and stone'],['fuel','Fuel fields'],['energy','Power works'],['industry','Manufacturing'],['biotech','Biotechnology']];
 for(const [kind,name] of groupNames){
   const group=document.createElement('optgroup');group.label=name;
   list.forEach((rec,id)=>{
     if(rec.kind!==kind)return;
     const label=rec.kind==='station'?rec.name+' · no. '+rec.no:view==='innersea'&&innerSeaPeriod<2?innerSea.places[rec.name].landmark:rec.name;
     group.append(new Option(label,id));
   });
   if(group.children.length)groups.push(group);
 }
 gaz.append(...groups);
 gaz.value=selected&&list.includes(selected)?String(list.indexOf(selected)):'';
}
function gazetteerPlaces(){
 if(view==='city')return veirnithGazetteer()||(layer==='measure'?[...citySites,...measureGazetteer()]:citySites);
 if(view==='lake')return lakeSites;
 if(view==='dareth')return darethGazetteer();
 if(view==='innersea')return [...innerSeaRegionalSites(),...innerSeaDistrictRecords(),...(layer==='inner-sea-measure'?measureGazetteer():[])];
 return [...records,...cultureRecords,...measureGazetteer()];
}
function setLayer(key){
 if(layer===key)return;
 layer=key;
 if(view==='lake'||view==='innersea'||view==='dareth'||(view==='city'&&key==='section'))camera={zoom:1,dx:0,dy:0};
 if(view==='city'&&key==='core')fitCityCore();
 innerSeaPeriod=key==='inner-sea-gatherings'?0:key==='inner-sea-pilgrimage'?1:2;
 if(key==='inner-sea-metros'&&innerSeaMetro)fitInnerSeaMetro();
 selected=null;
 if(key==='inner-sea-journeys')fitInnerSea();
 updateModes();schedule();
 if(layer==='corridors')fitCorridor();
}
function setView(next){
 if(view===next)return;
 viewState[view]={layer,selected,camera};
 view=next;camera={zoom:1,dx:0,dy:0};pointer=null;
 const previous=viewState[next];
 layer=previous?.layer??viewSpecs[next].layers[0][0];
 selected=previous?.selected??(next==='city'?citySites[2]:null);
 innerSeaPeriod=layer==='inner-sea-gatherings'?0:layer==='inner-sea-pilgrimage'?1:2;
 if(previous)camera={...previous.camera};
 updateModes();schedule();
}
function addText(to,tag,value,style){
 const item=document.createElement(tag);
 if(style)item.className=style;
 item.textContent=value;to.append(item);return item;
}
function fitCorridor(){
 if(!corridorChoice){resetMap();return;}
 const route=visibleCorridors()[0];
 const points=route.legs.flatMap(leg=>leg.points.map(point=>project(...point)));
 fitWorldPoints(points,5);
}
function fitInnerSea(){
 if(layer==='inner-sea-metros'&&innerSeaMetro)fitInnerSeaMetro();
 else if(layer==='inner-sea-journeys')fitInnerSeaJourney();
 else resetMap();
}
function fitWorldPoints(points,maxZoom){
 resetMap();
 const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
 const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
 if(right-left>WORLD_W*.67)return;
 const basis=fitScale();
 const zoom=Math.max(1,Math.min(maxZoom,width*.68/(basis*(right-left||1)),height*.62/(basis*(bottom-top||1))));
 camera={zoom,dx:(WORLD_W-left-right)*.5*basis*zoom,dy:(WORLD_H-top-bottom)*.5*basis*zoom};
 clampPan();schedule();updateReadout();
}
function renderCorridor(box,route){
 addText(box,'div',route.axis,'eyebrow');
 addText(box,'h2',route.name);
 const length=Math.round(route.length/50)*50;
 const branches=route.legs.filter(leg=>leg.branch);
 const modes=[...new Set(route.legs.filter(leg=>!leg.branch).map(leg=>corridorModes[leg.mode].name))].join(' + ');
 addText(box,'p','~'+length.toLocaleString('en')+' km'+(branches.length?' main route':'')+' · '+modes,'meta');
 if(branches.length){
   const branchLength=Math.round(branches.reduce((km,leg)=>km+leg.km,0)/50)*50;
   addText(box,'p','~'+branchLength.toLocaleString('en')+' km on '+(route.branchLabel||'its branch'),'small');
 }
 for(const [heading,text] of [['Origins',route.history],['Today',route.today],['Who controls it',route.tension]]){
   addText(box,'p',heading,'meta');
   addText(box,'p',text);
 }
 const details=addText(box,'details','');
 addText(details,'summary',route.stops.length+' stops and their roles','small');
 const list=addText(details,'ul','','corridor-stops');
 for(const name of route.stops){
   const item=addText(list,'li','');
   const stop=addText(item,'button',name);stop.type='button';
   stop.onclick=()=>locate(atlas.sites.find(place=>place.name===name),true);
   addText(item,'small',route.roles[name]);
 }
}
const sumPopulation=counts=>counts.reduce((sum,count)=>sum+count,0);
const censusPercent=new Intl.NumberFormat('en',{style:'percent',maximumFractionDigits:1});
const censusEstimate=new Intl.NumberFormat('en',{notation:'compact',maximumSignificantDigits:3});
function roundCensusCounts(counts,total){
 const rounded=counts.map(Math.floor);
 const remainder=counts.map((count,index)=>count-rounded[index]);
 const order=counts.map((_,index)=>index).sort((a,b)=>remainder[b]-remainder[a]);
 for(const index of order.slice(0,total-sumPopulation(rounded)))rounded[index]++;
 return rounded;
}
function addCensusNumbers(row,counts,scopeTotal,scope){
 row.setAttribute('role','row');
 const total=Math.round(sumPopulation(counts));
 const whole=scope==='world';
 const format=whole?count=>censusEstimate.format(count):count=>count.toLocaleString('en');
 const residents=addText(row,'td',format(total));
 addText(residents,'small',censusPercent.format(total/scopeTotal)+' of '+(whole?'Silt':'register'));
 const displayed=whole?counts:roundCensusCounts(counts,total);
 counts.forEach((count,index)=>{
   const cell=addText(row,'td',format(displayed[index]));
   cell.dataset.species=['Central Fahri','Ashal','Keth'][index];
   addText(cell,'small',total?censusPercent.format(count/total):'—');
 });
}
function renderCivilizationCensus(scope){
 const rows=byId('census-rows'),footer=byId('census-total');
 const whole=scope==='world';
 const totals=[0,0,0];
 rows.replaceChildren();footer.replaceChildren();
 document.querySelectorAll('[data-census-scope]').forEach(button=>{
   button.setAttribute('aria-pressed',String(button.dataset.censusScope===scope));
 });
 byId('census-method').textContent=whole
   ?'Modeled distribution of Silt’s 300 million residents across 15 civilizations. Outlying communities are grouped by political affiliation through land, sea and shelf-ice travel networks.'
   :atlas.sites.length+' named settlements. Each form count is weighted by the settlement’s usual residents. Rounded figures may differ by a resident.';
 const entries=[...atlas.census.civilizations].sort((a,b)=>sumPopulation(b[scope])-sumPopulation(a[scope]));
 for(const entry of entries){
   entry[scope].forEach((count,i)=>{totals[i]+=count;});
 }
 for(const entry of entries){
   const row=rows.insertRow();
   const realm=atlas.realms[entry.realm];
   const name=addText(row,'th','');name.scope='row';
   const swatch=addText(name,'i','','census-swatch');swatch.style.backgroundColor=realm[2];
   const label=addText(name,'button',realm[0],'census-realm');label.type='button';
   label.setAttribute('aria-expanded','false');
   const places=atlas.sites.filter(site=>site.realm===entry.realm).sort((a,b)=>b.residents-a.residents);
   addText(name,'small',places.length+' named settlements');
   const details=rows.insertRow();details.className='census-details';details.hidden=true;
   details.setAttribute('role','row');
   details.id='census-detail-'+entry.realm;
   label.setAttribute('aria-controls',details.id);
   label.onclick=()=>{
     details.hidden=!details.hidden;
     label.setAttribute('aria-expanded',String(!details.hidden));
   };
   const info=details.insertCell();info.colSpan=5;
   const namedTotal=Math.round(sumPopulation(entry.mapped)).toLocaleString('en');
   addText(info,'p',realm[1]+' · '+namedTotal+' residents in the settlement register');
   const list=addText(info,'div','','census-places');
   for(const place of places){
     const link=addText(list,'button',place.name+' · '+place.residents.toLocaleString('en'),'census-place');
     link.type='button';
     link.onclick=()=>{byId('civilization-census').close();locate(place,true);};
   }
   addCensusNumbers(row,entry[scope],sumPopulation(totals),scope);
 }
 const totalRow=footer.insertRow();
 const label=addText(totalRow,'th',whole?'Silt total':'Register total');label.scope='row';
 addCensusNumbers(totalRow,totals,sumPopulation(totals),scope);
}
const censusDialog=byId('civilization-census');
const censusScope=()=>censusDialog.querySelector('[data-census-scope][aria-pressed=true]').dataset.censusScope;
function renderCensus(scope){
 if(censusKind==='civilizations'){byId('census-group-head').textContent='Civilization';renderCivilizationCensus(scope);}
 else cultureCensus(scope);
}
function openCensus(kind){
 censusKind=kind;
 byId('census-title').textContent=kind==='civilizations'?'Civilization population tracker':'Culture register';
 byId('census-kind').hidden=kind==='civilizations';
 renderCensus(censusScope());
 censusDialog.showModal();
}
byId('open-census').onclick=()=>openCensus('civilizations');
byId('open-culture').onclick=()=>openCensus(cultureMode);
censusDialog.querySelectorAll('[data-census-scope]').forEach(button=>{
 button.onclick=()=>renderCensus(button.dataset.censusScope);
});
censusDialog.querySelectorAll('[data-census-kind]').forEach(button=>{
 button.onclick=()=>{censusKind=button.dataset.censusKind;renderCensus(censusScope());};
});
function majorityOf(shares){
 if(!shares.some(Boolean))return 0;
 const group=shares.findIndex(value=>value>.5);
 return group<0?4:group+1;
}
function populationChips(box,shares){
 const line=document.createElement('div');line.className='chiprow';
 const names=['Central','Ashal','Keth'];
 const percentages=shares.map(value=>Math.round(value*100));
 const total=percentages.reduce((sum,value)=>sum+value,0);
 if(total===0)return;
 const largest=shares.indexOf(Math.max(...shares));
 percentages[largest]+=100-total;
 for(let i=0;i<3;i++)addText(line,'span',names[i]+' '+percentages[i]+'%');
 box.append(line);
}
function updateInspector(){
 const box=byId('info');box.replaceChildren();
 if(view==='dareth'){renderDarethInspector(box);return;}
 if(layer==='inner-sea-journeys'){renderInnerSeaJourney(box);return;}
 if(view==='innersea'&&selected?.regionDistrict){renderInnerSeaDistrict(box,selected);return;}
 if(selected&&['station','junction','cluster'].includes(selected.kind)){measureCard(box,selected);return;}
 if(view==='city'&&selected&&veirnithCard(box,selected))return;
 if(view==='planet'&&selected&&economyRecordCard(box,selected))return;
 if(view==='planet'&&layer==='resources'&&!selected){economyOverview(box);return;}
 if(measureLayerActive()&&!selected){measureOverview(box);return;}
 if(view==='city'&&!selected&&(layer==='core'||layer==='section')){veirnithOverview(box);return;}
 if(view==='innersea'&&(!selected||innerSeaPeriod<2)){
   const metro=layer==='inner-sea-metros'&&innerSea.metros.find(m=>m.id===innerSeaMetro);
   if(metro){renderInnerSeaMetro(box,metro);return;}
   const phase=innerSea.phases[innerSeaPeriod];
   const place=selected&&innerSea.places[selected.name];
   addText(box,'div',phase.name,'eyebrow');
   addText(box,'h2',place?.landmark??'The Shore of Return');
   addText(box,'p',phase.date,'meta');
   addText(box,'p',place?.text??phase.text);
   if(place){
     const back=addText(box,'button','See the Inner Sea','action');back.type='button';
     back.onclick=()=>{selected=null;refreshGazetteer();updateInspector();fitInnerSea();};
   }
   if(innerSeaPeriod===2){
     addText(box,'p',peopleLabel(innerSea.surveyResidents)+' residents in '+innerSea.settlements.length+' named settlements','meta');
     if(layer==='inner-sea-metros')addText(box,'p','Select a metropolitan area to see its connected districts and built-up centers. The census counts each settlement once.');
   }
   return;
 }
 if(selected){
   let classification;
   if(selected.realm!==undefined) classification=selected.kind==='seat'?'Regional seat':'Settlement';
   else classification=resourceNames[selected.kind]||{capital:'Ashal Reach capital',town:view==='lake'?'Shore settlement':'District survey',water:'Water feature',air:'Ventilation',known:'Recorded or proposed site',uncertain:'Uncertain site',ruin:'Archaeological survey'}[selected.kind];
   if(selected.kind==='sacred'||selected.kind==='dispute'){cultureRecordCard(box,selected);return;}
   addText(box,'div',classification,'eyebrow');
   addText(box,'h2',selected.name);
   if(view==='planet'||view==='innersea')addText(box,'p',coords(selected.lon,selected.lat),'meta');
   addText(box,'p',selected.text);
   if(selected.realm!==undefined){
     const [low,high]=selected.residentRange;
     addText(box,'p',peopleLabel(selected.residents)+' estimated residents · '+selected.residentTier,'meta');
     addText(box,'p','Range '+peopleLabel(low)+'–'+peopleLabel(high)+' · '+selected.connections+' mapped transport '+(selected.connections===1?'link':'links'),'small');
     const realm=atlas.realms[selected.realm];
     if(view==='innersea'){
       const place=innerSea.places[selected.name];
       if(place){
         addText(box,'p',place.landmark===selected.name?'Inner Sea coast':place.landmark,'meta');
         addText(box,'p',place.text);
       }
       const back=addText(box,'button','See the Inner Sea','action');back.type='button';
       back.onclick=()=>{innerSeaMetro='';selected=null;updateModes();fitInnerSea();};
     }
     if(selected.portType)addText(box,'p',selected.portType==='ice'?'Mapped ice-shelf landing':'Mapped shoreline berth','meta');
     const twins=atlas.census.kethTwinCities;
     if(twins.members.includes(selected.name)){
       const other=twins.members.find(name=>name!==selected.name);
       addText(box,'p','Twin-city region · '+peopleLabel(twins.residents)+' combined residents','meta');
       const twin=addText(box,'button','Locate '+other,'action');twin.type='button';
       twin.onclick=()=>locate(atlas.sites.find(place=>place.name===other),true);
     }
     if(layer==='corridors'){
       for(const route of visibleCorridors().filter(route=>route.roles[selected.name])){
         addText(box,'p',route.name,'meta');
         addText(box,'p',route.roles[selected.name]);
       }
       if(corridorChoice){
         const back=addText(box,'button','Back to corridor','action');back.type='button';
         back.onclick=()=>{selected=null;refreshGazetteer();updateInspector();fitCorridor();};
       }
     }
     if(layer==='culture'){cultureCard(box,selected);return;}
     if(layer==='resources'&&view==='planet'){economyCard(box,selected);return;}
     const chips=document.createElement('div');chips.className='chiprow';
     for(const entry of [selected.z+' m',selected.t+' °C',selected.rain+' mm/yr',...starChips(selected),...(selected.shade?['terrain shadow']:selected.lightwardCliffs?['near lightward cliff terrain']:selected.refuge?['near shaded slopes']:[])])addText(chips,'span',entry);
     box.append(chips);
     if(selected.form)addText(box,'p',selected.form,'meta');
     if(layer==='population'||layer==='majority'){
       addText(box,'p',(layer==='majority'?majorityNames[majorityOf(selected.species)]:densityNames[selected.density])+' · estimated composition','meta');
       populationChips(box,selected.species);
     }
     if(layer==='history'&&selected.corridors.length){
       const routeNames=atlas.journeys.filter(j=>selected.corridors.includes(j.id)).map(j=>j.name);
       addText(box,'p',routeNames.join(' · '),'meta');
     }
     const target={Veirnith:['city','Open city survey'],Varesh:['lake','Open lake survey'],Dareth:['dareth','Open Dareth survey']}[selected.name];
     if(target){
       const action=addText(box,'button',target[1],'action');action.type='button';
       action.onclick=()=>setView(target[0]);
     }else{
       addText(box,'p',realm[0]+' · '+realm[1],'meta');
       if(selected.kind==='seat')addText(box,'p',realm[3]);
     }
     if(layer==='political'&&selected.kind==='seat')stateCard(box,selected.realm);
   }
   return;
 }
 if(view==='lake'){
   addText(box,'div','Lightward stronghold','eyebrow');
   addText(box,'h2','Lake Varesh');
   addText(box,'p','Silt’s largest lake lies deep lightward beneath a continental escarpment. Families leaving the crowded belt established farms and ferry towns around its sheltered shores.');
   const facts=document.createElement('div');facts.className='chiprow';
   for(const fact of [basin.area.toLocaleString()+' km²',Math.round(basin.shadowShare*100)+'% modeled shade',basin.stellarAltitude+'° lightward']){
     addText(facts,'span',fact);
   }
   box.append(facts);
   addText(box,'p','Water budget · km³ per year','meta');
   const b=basin.water,pair=(v)=>v.toFixed(2);
   addText(box,'p','Rain '+pair(b.rain)+' · Upland runoff '+pair(b.runoff)+' · Evaporation '+pair(b.evaporation)+' · Outlet '+pair(b.outflow),'small');
   addText(box,'p','Shade is a geometric estimate of direct-light shelter. Upland runoff fills the lake. Its outlet carries salts into the dry interior.','small');
   return;
 }
 if(layer==='corridors'&&corridorChoice){renderCorridor(box,visibleCorridors()[0]);return;}
 if(layer==='history'&&journeyChoice){
   const trip=atlas.journeys.find(j=>j.id===journeyChoice);
   addText(box,'div','Reconstructed corridor','eyebrow');
   addText(box,'h2',trip.name);
   addText(box,'p',trip.text);
   addText(box,'p',trip.legs.length+' mapped legs · ~'+(Math.round(trip.length/100)*100).toLocaleString()+' km','meta');
   if(trip.missing.length)addText(box,'p','An interrupted segment is shown as a gap in the reconstruction.','small');
   const sequence=document.createElement('details');
   addText(sequence,'summary','Stops along the route','small');
   const steps=document.createElement('select');
   steps.className='gaz';steps.setAttribute('aria-label','Journey stop');
   steps.append(new Option('Go to a stop…',''));
   for(const name of trip.stops)steps.append(new Option(name,name));
   steps.onchange=()=>{const s=atlas.sites.find(item=>item.name===steps.value);if(s)locate(s,true);};
   sequence.append(steps);box.append(sequence);
   return;
 }
 const detail=(circuitView()?modePanel.circuits:modePanel[layer])||(view==='city'?['Local survey','Veirnith','The terraced capital occupies old floodplain works, three earlier city footprints and an estuarine harbor.']:['Physical survey','Silt','The Fahri homeworld orbits a cool K-type star. Its oceans and atmosphere redistribute heat around a permanent lightward–darkward gradient.']);
 addText(box,'div',detail[0],'eyebrow');addText(box,'h2',detail[1]);addText(box,'p',detail[2]);
 if(view==='planet'&&layer==='culture')cultureOverview(box);
 if(view==='planet'&&layer==='political'&&flags.political.has('disputes')){
   addText(box,'p',culture.disputes.length+' disputed borders · select a ✕ marker or a hatched area','small');
 }
 if(layer==='population'||layer==='majority'){
   addText(box,'p','Global split by form','meta');
   populationChips(box,Object.keys(speciesNames).map(key=>atlas.demography[key]));
   if(layer==='population'){
     addText(box,'p','Working world total '+peopleLabel(atlas.census.world)+' · '+peopleLabel(atlas.census.mapped)+' in mapped settlements','small');
   }
   if(speciesChoice)addText(box,'p','Showing '+speciesNames[speciesChoice]+' by relative concentration. Select a town for its estimated mix.','small');
 }
 if(circuitView()){
   const road=circuitRoad(circuitRoadKind),st=circuitState(circuitYear,road),side=st.north>=0?'north':'south',kmText=n=>(Math.round(n/100)*100).toLocaleString('en-GB')+' km';
   const where=p=>!p.moving?'settled at '+p.from+', occupation '+(p.stop+1)+' of 8':'on the road from '+p.from+' to '+p.to;
   const chips=document.createElement('div');chips.className='chiprow';
   for(const entry of ['year '+Math.round(circuitYear)+' of 590','belt '+(st.delta>=0?'+':'−')+Math.abs(st.delta).toFixed(2)+'° at the north arc','planting favoured: '+side,'circuit '+kmText(road.total)+(road.kind==='sea'?' by sea':' by land')])addText(chips,'span',entry);
   box.append(chips);
   addText(box,'p','Population A is '+where(st.A)+'. Population B, half a circuit away, is '+where(st.B)+'.','small');
 }
 if(layer==='relief'){
   const chips=document.createElement('div');chips.className='chiprow';
   for(const entry of [(atlas.liquid*100).toFixed(1)+'% open sea', (atlas.seaIce*100).toFixed(1)+'% frozen basin','0.91 g','0.94 atm'])addText(chips,'span',entry);
   box.append(chips);
 }
}
function readingOf(site){
 if(!site.etymology)return 'Not a Road Tongue name: older than the road, or from a local language.';
 return site.etymology.map(([word,parts])=>word+' = '+parts.map(([m,g])=>m+' “'+g+'”').join(' + ')).join(' · ');
}
function languageLine(i){
 const lang=culture.languages[i],fam=familyOf[lang.family];
 return lang.name+' · '+(fam.kind==='isolate'?'isolate':fam.name+' family');
}
function cultureCard(box,site){
 const sphere=culture.spheres[site.sphere];
 addText(box,'p','Cultural sphere','meta');
 const s=addText(box,'p',sphere.name);s.style.color=sphere.color;
 addText(box,'p','Speech','meta');
 addText(box,'p',languageLine(site.language)+(site.language2>=0?'; also '+languageLine(site.language2):''));
 addText(box,'p',culture.languages[site.language].text,'small');
 addText(box,'p','Traditions','meta');
 addText(box,'p',culture.faiths[site.faith].name+(site.faith2>=0?' leads; '+culture.faiths[site.faith2].name+' also practiced':' leads'));
 addText(box,'p','Name','meta');
 addText(box,'p',readingOf(site),'small name-reading');
 const realm=atlas.realms[site.realm];
 addText(box,'p',realm[0]+' · '+realm[1],'small');
}
function cultureRecordCard(box,rec){
 if(rec.kind==='sacred'){
   const faith=culture.faiths[faithIndex[rec.faith]];
   addText(box,'div','Sacred site · '+faith.name,'eyebrow');
   addText(box,'h2',rec.name);
   addText(box,'p',coords(rec.lon,rec.lat),'meta');
   addText(box,'p',rec.text);
   addText(box,'p',faith.text,'small');
   return;
 }
 addText(box,'div','Disputed border · '+rec.status,'eyebrow');
 addText(box,'h2',rec.name);
 addText(box,'p',rec.realms.map(i=>atlas.realms[i][0]).join(' and '),'meta');
 addText(box,'p',rec.text);
 const list=addText(box,'div','','chiprow');
 for(const name of rec.anchors){
   const place=atlas.sites.find(s=>s.name===name);
   const chip=addText(list,'button',name,'census-place');chip.type='button';
   chip.onclick=()=>locate(place,true);
 }
}
function stateCard(box,realmIndex){
 const state=culture.states[realmIndex];
 addText(box,'p','Institutions','meta');
 addText(box,'p',state.institutions,'small');
 const pct=v=>Math.round(v*100)+'%';
 addText(box,'p','First languages · '+state.languages.map(([id,v])=>culture.languages.find(l=>l.id===id).name+' '+pct(v)).join(', '),'small');
 addText(box,'p','Leading tradition, by residents · '+state.faiths.map(([id,v])=>culture.faiths[faithIndex[id]].name+' '+pct(v)).join(', '),'small');
 const own=culture.disputes.filter(d=>d.realms.includes(realmIndex));
 if(own.length)addText(box,'p','Disputes · '+own.map(d=>d.name).join(', '),'small');
}
function cultureOverview(box){
 const groups=[...cultureGroups()].sort((a,b)=>sumPopulation(b.world)-sumPopulation(a.world));
 const what={spheres:'cultural spheres',languages:'mapped languages in '+culture.families.filter(f=>f.kind==='family').length+' families and '+culture.families.filter(f=>f.kind==='isolate').length+' isolates',faiths:'traditions'}[cultureMode];
 addText(box,'p',groups.length+' '+what+' · world model','meta');
 const list=document.createElement('ol');list.className='corridor-stops';
 for(const g of groups.slice(0,8)){
   const item=document.createElement('li');
   addText(item,'span',g.name+' · '+peopleLabel(sumPopulation(g.world))+(cultureMode==='faiths'?' where it leads':cultureMode==='languages'?' first-language speakers':''));
   item.firstChild.style.color=g.color;list.append(item);
 }
 box.append(list);
 if(cultureMode==='languages')addText(box,'p','Trade and liturgical languages: '+culture.contact.map(c=>c.name).join(', ')+'. Most belt place-names are Road Tongue; select a town for its reading.','small');
 if(cultureMode==='faiths')addText(box,'p','Rings mark sacred sites. Leading means the tradition with most followers locally; households and towns often keep two.','small');
}
let censusKind='civilizations';
function cultureCensus(scope){
 const rows=byId('census-rows'),footer=byId('census-total');
 const whole=scope==='world',totals=[0,0,0];
 rows.replaceChildren();footer.replaceChildren();
 document.querySelectorAll('[data-census-scope]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.censusScope===scope)));
 document.querySelectorAll('[data-census-kind]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.censusKind===censusKind)));
 const slot={languages:'language',spheres:'sphere',faiths:'faith'}[censusKind];
 const noun={languages:'Language',spheres:'Cultural sphere',faiths:'Tradition'}[censusKind];
 byId('census-group-head').textContent=noun;
 byId('census-method').textContent=(whole?'Modeled distribution of Silt’s 300 million residents. ':'The '+atlas.sites.length+' named settlements. ')+
   {languages:'Each person is counted once, under their first language.',spheres:'Each person is counted under the sphere of the place they live.',faiths:'Each person is counted under the tradition that leads where they live, not as an adherent.'}[censusKind];
 const groups=culture[censusKind].map((g,i)=>({...g,i})).sort((a,b)=>sumPopulation(b[scope])-sumPopulation(a[scope]));
 for(const g of groups)g[scope].forEach((c,k)=>{totals[k]+=c;});
 for(const g of groups){
   const row=rows.insertRow();
   const name=addText(row,'th','');name.scope='row';
   const swatch=addText(name,'i','','census-swatch');swatch.style.backgroundColor=g.color;
   const label=addText(name,'button',g.name,'census-realm');label.type='button';label.setAttribute('aria-expanded','false');
   const places=atlas.sites.filter(s=>s[slot]===g.i).sort((a,b)=>b.residents-a.residents);
   const sub=censusKind==='languages'?(familyOf[g.family].kind==='isolate'?'Isolate':familyOf[g.family].name+' family'):places.length+' named settlements';
   addText(name,'small',sub+' · in '+g.realms.length+(g.realms.length===1?' state':' states'));
   const details=rows.insertRow();details.className='census-details';details.hidden=true;details.setAttribute('role','row');
   details.id='culture-detail-'+g.i;label.setAttribute('aria-controls',details.id);
   label.onclick=()=>{details.hidden=!details.hidden;label.setAttribute('aria-expanded',String(!details.hidden));};
   const info=details.insertCell();info.colSpan=5;
   addText(info,'p',g.text);
   addText(info,'p','States · '+g.realms.map(r=>atlas.realms[r][0]).join(', '),'small');
   const list=addText(info,'div','','census-places');
   for(const place of places){
     const link=addText(list,'button',place.name+' · '+place.residents.toLocaleString('en'),'census-place');link.type='button';
     link.onclick=()=>{byId('civilization-census').close();locate(place,true);};
   }
   addCensusNumbers(row,g[scope],sumPopulation(totals),scope);
 }
 const totalRow=footer.insertRow();
 const label=addText(totalRow,'th',whole?'Silt total':'Register total');label.scope='row';
 addCensusNumbers(totalRow,totals,sumPopulation(totals),scope);
}
function locate(rec,center){
 selected=rec;
 if(view==='city'&&layer==='section')center=false;
 if(center&&view==='innersea'){
   focusInnerSeaSite(rec);
 }else if(center){
   const src=view!=='planet'?[rec.x,rec.y]:project(rec.lon,rec.lat);
   camera.zoom=view==='city'?3.2:2.4;
   camera.dx=(frame().w/2-src[0])*fitScale()*camera.zoom;
   camera.dy=(frame().h/2-src[1])*fitScale()*camera.zoom;
   clampPan();
 }
 if(layer==='population')byId('ranked-places').value=rec.residents?rec.name:'';
 pointer=null;refreshGazetteer();updateInspector();updateReadout();schedule();
}
byId('gazetteer').addEventListener('change',evt=>{
 if(evt.target.value==='')return;
 const record=gazetteerPlaces()[Number(evt.target.value)];
 if(view==='planet'&&record.kind==='ruin'&&layer!=='history')setLayer('history');
 if(record.kind==='station'||record.kind==='junction'){
   measureSelect(record);
   const target=view==='innersea'?'inner-sea-measure':'measure';
   if(layer!==target)setLayer(target);else updateModes();
 }
 if(view==='planet'&&resourceNames[record.kind]){if(!economySiteVisible(record))economyMode='works';if(!flags.resources.has('sites'))flags.resources.add('sites');if(layer!=='resources')setLayer('resources');else updateModes();}
 if(view==='planet'&&record.kind==='sacred'){cultureMode='faiths';if(!flags.culture.has('sacred'))flags.culture.add('sacred');if(layer!=='culture')setLayer('culture');else updateModes();}
 if(view==='planet'&&record.kind==='dispute'){if(!flags.political.has('disputes'))flags.political.add('disputes');if(layer!=='political')setLayer('political');}
 if(view==='city'&&(record.kind==='water'||record.kind==='air')&&layer!=='systems')setLayer('systems');
 if(view==='city'&&(record.kind==='known'||record.kind==='uncertain')&&layer!=='buried')setLayer('buried');
 if(view==='city'&&['landmark','bridge','tramstop'].includes(record.kind)&&layer!=='core')setLayer('core');
 locate(record,true);
});
function updateReadout(){
 const out=byId('readout');
 if(pointer){
   const f=frame(),x=(pointer[0]-f.x)/f.scale,y=(pointer[1]-f.y)/f.scale;
   if(view==='planet'||view==='innersea'){
     const p=view==='innersea'?innerSeaUnproject(...pointer,f):inverse(x,y);
     if(p){
       const values=sample(...p);
       let note=(values.z>=0?'+':'')+values.z.toLocaleString()+' m';
       if(layer==='climate')note=values.bio===10?'Lake Varesh':values.t+' °C'+(values.bio>1?' · '+values.rain+' mm/yr':'')+(['',' · terrain shadow',' · cliff survey terrain'][values.shade]||'');
       if(layer==='ecology')note=bioNames[values.bio];
       if(layer==='population')note=values.bio<2||values.bio===10?'No land settlement':densityNames[values.density];
       if(layer==='majority')note=majorityNames[values.majority];
       if(layer==='resources'&&values.market>=0){const s=atlas.sites[values.market],m=econ.markets[values.market],g=m.needed.grain>0?Math.round(m.produced.grain/m.needed.grain*100):0;note='market of '+s.name+' · grain '+g+'% of need';}
       if(layer==='political'&&values.realm>=0)note=atlas.realms[values.realm][0]+(values.dispute>=0&&flags.political.has('disputes')?' · disputed: '+culture.disputes[values.dispute].name:'');
       if(layer==='culture'){
         const [one,two]=cultureMode==='spheres'?[values.sphere,-1]:cultureMode==='languages'?[values.lang,values.lang2]:[values.faith,values.faith2];
         const groups=cultureGroups();
         note=one<0?'No settled population':groups[one].name+(two>=0?' · also '+groups[two].name:'');
       }
       out.textContent=coords(...p)+' · '+note;return;
     }
   } else if(x>=0&&x<=1600&&y>=0&&y<=1000){
     out.textContent=view==='city'&&layer==='section'?sectionReadout(x,y):view==='dareth'?darethReadout(x,y):view==='lake'?(layer==='profile'?'Cliff section':Math.round((x-800)/lakeAlong)+' km along basin · '+Math.round((500-y)/lakeAcross)+' km cross-scarp'):
       (x*CITY_UNIT_KM).toFixed(1)+' km E · '+((1000-y)*CITY_UNIT_KM).toFixed(1)+' km N';
     return;
   }
 }
 out.textContent=camera.zoom>1.03?camera.zoom.toFixed(1)+'× · drag to pan':viewSpecs[view].extent+' · drag to pan';
}
function hoverAt(point){
 pointer=point;updateReadout();
 const tip=byId('tip');
 const match=nearest(point,11);
 if(!match||drag){tip.style.display='none';return;}
 tip.textContent=match.label||(match.rec.residents!==undefined&&atlas.realms[match.rec.realm]?match.rec.name+' · '+atlas.realms[match.rec.realm][0]:match.rec.name);tip.style.display='block';
 tip.style.left=Math.max(4,Math.min(width-tip.offsetWidth-6,point[0]+11))+'px';
 tip.style.top=Math.max(4,point[1]-27)+'px';
}
function nearest(p,limit){
 return hit.map(item=>[item,Math.hypot(item.x-p[0],item.y-p[1])]).filter(([,d])=>d<limit).sort((a,b)=>a[1]-b[1])[0]?.[0];
}
canvas.addEventListener('pointerdown',evt=>{
 const p=stageLoc(evt);canvas.setPointerCapture(evt.pointerId);touches.set(evt.pointerId,p);
 if(touches.size===2){
   const [a,b]=touches.values();pinch={span:Math.hypot(a[0]-b[0],a[1]-b[1]),center:[(a[0]+b[0])/2,(a[1]+b[1])/2]};
   drag=null;return;
 }
 drag={id:evt.pointerId,p,last:p,move:false};canvas.classList.add('dragging');byId('tip').style.display='none';
});
canvas.addEventListener('pointermove',evt=>{
 const p=stageLoc(evt);
 if(touches.has(evt.pointerId))touches.set(evt.pointerId,p);
 if(pinch&&touches.size===2){
   const [a,b]=touches.values(),span=Math.hypot(a[0]-b[0],a[1]-b[1]),center=[(a[0]+b[0])/2,(a[1]+b[1])/2];
   if(pinch.span>0)zoomAt(span/pinch.span,...pinch.center);
   camera.dx+=center[0]-pinch.center[0];camera.dy+=center[1]-pinch.center[1];
   pinch={span,center};clampPan();schedule();return;
 }
 if(drag&&drag.id===evt.pointerId){
   if(Math.hypot(p[0]-drag.p[0],p[1]-drag.p[1])>4)drag.move=true;
   if(drag.move){
      camera.dx+=p[0]-drag.last[0];camera.dy+=p[1]-drag.last[1];clampPan();schedule();
   }
   drag.last=p;return;
 }
 hoverAt(p);
});
function endPointer(evt){
 touches.delete(evt.pointerId);
 if(pinch){pinch=null;drag=null;}
 if(drag&&drag.id===evt.pointerId){
   if(!drag.move&&evt.type==='pointerup'){
     const target=nearest(stageLoc(evt),15);
     if(target)locate(target.rec,false);
   }
   drag=null;
 }
 canvas.classList.remove('dragging');
 updateReadout();
}
canvas.addEventListener('pointerup',endPointer);canvas.addEventListener('pointercancel',endPointer);
canvas.addEventListener('pointerleave',()=>{pointer=null;byId('tip').style.display='none';updateReadout();});
canvas.addEventListener('wheel',evt=>{
 evt.preventDefault();zoomAt(Math.exp(-evt.deltaY*.0016),...stageLoc(evt));updateReadout();byId('tip').style.display='none';
},{passive:false});
canvas.addEventListener('dblclick',evt=>{zoomAt(1.45,...stageLoc(evt));updateReadout();});
function resetMap(){camera={zoom:1,dx:0,dy:0};pointer=null;schedule();updateReadout();}
canvas.addEventListener('keydown',evt=>{
 const steps={ArrowLeft:[42,0],ArrowRight:[-42,0],ArrowDown:[0,-42],ArrowUp:[0,42]};
 if(steps[evt.key]){
   evt.preventDefault();camera.dx+=steps[evt.key][0];camera.dy+=steps[evt.key][1];clampPan();schedule();
 }else if(evt.key==='+'||evt.key==='='){evt.preventDefault();zoomAt(1.3);}
 else if(evt.key==='-'){evt.preventDefault();zoomAt(1/1.3);}
 else if(evt.key==='Home'){evt.preventDefault();view==='innersea'?fitInnerSea():resetMap();}
 updateReadout();
});
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>setView(b.dataset.view));
byId('zoom-in').onclick=()=>{zoomAt(1.35);updateReadout();};
byId('zoom-out').onclick=()=>{zoomAt(1/1.35);updateReadout();};
byId('reset').onclick=()=>view==='innersea'?fitInnerSea():resetMap();
byId('method').onclick=()=>{const notes=byId('notes');notes.open=!notes.open;if(notes.open)notes.scrollIntoView({block:'nearest'});};
byId('download').onclick=()=>{
 const out=document.createElement('canvas');
 const outputScale=3;
 const render=document.createElement('canvas');
 render.width=Math.round(width*outputScale);render.height=Math.round(height*outputScale);
 draw(render.getContext('2d'),outputScale);
 const margin=26, top=74, bottom=66;
 out.width=Math.round(width+margin*2)*outputScale;out.height=Math.round(height+top+bottom)*outputScale;
 const c=out.getContext('2d');
 c.scale(outputScale,outputScale);c.fillStyle='#13232b';c.fillRect(0,0,out.width/outputScale,out.height/outputScale);
 const name=viewSpecs[view].name;
 c.fillStyle='#eadfca';c.font='33px Georgia,serif';c.fillText(name,margin,44);
 const titleX=margin+c.measureText(name).width+24;
 c.fillStyle='#a6b9ae';c.font='12px Consolas,monospace';c.fillText(byId('plate-name').textContent.toUpperCase(),titleX,43,out.width/outputScale-titleX-margin);
 c.drawImage(render,margin,top,width,height);
 c.strokeStyle='#486066';c.beginPath();c.moveTo(margin,top+height+6);c.lineTo(margin+width,top+height+6);c.stroke();
 c.font='11px Segoe UI,sans-serif';c.textBaseline='middle';
 let x=margin,y=top+height+24;
 for(const [kind,color,name] of currentLegend()){
   const next=c.measureText(name).width+33;
   if(x+next>width+margin){x=margin;y+=17;}
   c.fillStyle=color;c.fillRect(x,y-3,10,6);c.fillStyle='#d0d6c5';c.fillText(name,x+15,y);x+=next;
 }
 out.toBlob(blob=>{
   if(!blob)return;
   const url=URL.createObjectURL(blob), link=document.createElement('a');
   const prefix=view==='city'||view==='lake'?name+'-':'';
   link.href=url;link.download='Silt-'+prefix+layer+'.png';
   link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
 });
};
__REGIONAL_SURVEYS__

const innerSeaOverlays=[['places','Settlements'],['rivers','Rivers'],['network','Travel routes'],['urban','Built-up areas'],['shores','Geometric terminator']];
const innerSeaMeasureOverlays=[['places','Settlements'],['rivers','Rivers'],['mlines','Network lines'],['reserve','Shelf reserve and seeps'],['rings','Uncertainty rings']];
const innerSeaJourneyOverlays=[['places','Other settlements'],['rivers','Rivers'],['network','Other travel routes'],...innerSeaOverlays.slice(3)];
const viewSpecs={
 planet:{name:'Silt',extent:'Whole planet',layers:worldLayers,draw:drawWorld,overlays:()=>worldFlags.filter(([key])=>(layerOverlays[layer]||[]).includes(key)),projection:()=>'Fahri belt chart · 360° circuit'},
 innersea:{name:'Inner Sea',extent:'Whole basin',layers:innerSeaLayers,draw:drawInnerSeaSurvey,
   overlays:()=>layer==='inner-sea-journeys'?innerSeaJourneyOverlays:layer==='inner-sea-measure'?innerSeaMeasureOverlays:innerSeaOverlays.slice(0,innerSeaPeriod<2?innerSeaPeriod+2:innerSeaOverlays.length),
   projection:()=>'Regional chart · Inner Sea'},
 city:{name:'Veirnith',extent:'City extent',layers:cityLayers,draw:drawCity,overlays:()=>cityOverlays(),projection:()=>layer==='section'?'Staggered section · heights exaggerated':layer==='core'?'Old city inset · 36 × 22.5 km':'Metropolitan survey · 96 × 60 km'},
 lake:{name:'Varesh',extent:'Basin extent',layers:lakeLayers,draw:drawLake,overlays:()=>layer==='profile'?lakeFlags.slice(0,1):lakeFlags,
   projection:()=>layer==='profile'?'Cross-section · height exaggerated':'Regional chart · across-scarp scale enlarged 16×'},
 dareth:{name:'Dareth',extent:'Survey extent',layers:darethLayers,draw:drawDareth,overlays:()=>darethOverlays[layer],projection:()=>darethProjection[layer]},
};
const viewState={};
for(const [key] of innerSeaLayers)flags[key]=new Set(key==='inner-sea-journeys'?['rivers','urban']:key==='inner-sea-measure'?['places','rivers','mlines','reserve','rings']:['places','rivers','network','urban']);
for(const [key] of darethLayers)flags[key]=new Set(darethOverlays[key].map(([id])=>id));
updateModes();
resize();


