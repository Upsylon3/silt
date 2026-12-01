'use strict';
const atlas = JSON.parse(document.getElementById('planet-data').textContent);
const byId = id => document.getElementById(id);
const canvas = byId('map');
const stage = byId('stage');
let ctx = canvas.getContext('2d');
const radians = Math.PI / 180;
const palette = { ink:'#e9e4d3', rule:'#a4c4c6', sea:'#193641', amber:'#f0c789' };
const imageFrom = url => { const image = new Image(); image.onload = schedule; image.src = url; return image; };
const worldLayers = [
 ['relief','Relief','Physical survey'], ['climate','Climate','Insolation and circulation'],
 ['ecology','Ecology','Ecological provinces'], ['tectonics','Tectonics','Crustal plates and uplift'],
 ['political','Civilization','Territories and networks'], ['culture','Culture','Cultural and linguistic spheres'],
 ['resources','Economy','Resources and exchange'], ['history','History','Migration and abandoned settlements'],
 ['measure','Measure','Station inventory and uncertainties']
];
const cityLayers = [['survey','City survey','Veirnith metropolitan survey'],['systems','Water & air','Water, heat and ventilation'],['buried','Buried city','Lower terraces and older works']];
const worldFlags = [
 ['grid','Graticule'],['rivers','Rivers'],['belt','Twilight Belt'],['places','Settlements'],
 ['network','Rail and shipping'],['currents','Ocean currents'],['wind','Prevailing wind']
];
const layerDefaults = {
 relief:['grid','rivers','places'], climate:['grid','belt','currents','wind'], ecology:['grid','belt','rivers'],
 tectonics:['grid'], political:['grid','places','rivers','network'], culture:['grid','places'],
 resources:['grid','rivers','network'], history:['grid','places','rivers'], measure:['grid','places','rivers']
};
const cityFlags = [['districts','District names'],['streets','Local streets'],['transit','Tram and rail']];
const cityDefaults = {survey:['districts','streets','transit'],systems:['districts','streets'],buried:['districts','streets']};
const legends = {
 relief:[['s','#b6bf9b','Lowlands'],['s','#a0876a','Uplands'],['s','#d0c6b4','High ranges'],['s','#2f5969','Ocean basins'],['s','#adc2c8','Persistent ice'],['l','#a0d2de','Major rivers']],
 climate:[['s','#c46454','Warmward · 45 °C'],['s','#d7ca91','Temperate · 15 °C'],['s','#9fbfce','Coldward · −10 °C'],['s','#697fae','Deep cold · −35 °C'],['d','#dce9df','Terminator'],['l','#b3e3a6','Modeled belt']],
 ecology:[['s','#628a69','Wet twilight'],['s','#aab77d','Open twilight'],['s','#8aa898','Cold steppe'],['s','#b99470','Dry interior'],['s','#c48563','Hot margins'],['s','#9e9785','Highlands'],['s','#b6cad2','Ice & polar barren']],
 tectonics:[['l','#f5a46e','Convergent edges'],['l','#8ed2d6','Other plate edges'],['s','#758e85','Plate provinces']],
 political:[['p','#f3dbaf','Regional seat'],['p','#cdd6c2','Town'],['l','#dfb77e','Land corridor'],['d','#83ced1','Sea route'],['s','#a196ac','Proposed jurisdiction']],
 culture:[['s','#d0a574','Veirnic cluster'],['s','#c7877a','South-belt cluster'],['s','#a0b3cf','Cold-belt cluster'],['s','#ac9bc7','Outer-belt cluster'],['s','#8ebaa8','Maritime cluster']],
 resources:[['p','#c3d290','Agriculture'],['p','#e6ad79','Minerals'],['p','#e8d2a8','Industry'],['p','#9ad2de','Fisheries'],['p','#d5a0ab','Energy'],['l','#dfb77e','Rail'],['d','#83ced1','Sea route']],
 history:[['d','#f3c87f','Migration corridor'],['p','#e7a273','Archaeological site'],['p','#c9dabd','Modern reference']],
 measure:[['p','#a7e1e2','Recorded / proposed station'],['d','#e1aa72','Uncertain site or contact'],['p','#e8cc9e','Settlement reference']],
 survey:[['s','#aeb490','Civic & residential'],['s','#a59278','Industrial fabric'],['s','#748c8d','Water'],['l','#dfc58e','Tram / rail'],['l','#d3d1b0','Primary road']],
 systems:[['l','#8ed8e6','Water mains'],['d','#ebad73','Ventilation trunk'],['p','#8ed8e6','Reservoir / intake'],['p','#ebad73','Air tower']],
 buried:[['l','#eac989','Terrace walls'],['d','#eab078','Older service tunnels'],['p','#cce6d5','Measure site'],['s','#978362','Earlier city footprint']]
};
const bioNames=['Open ocean','Sea ice','Polar barren','Highlands','Dry interior','Hot margins','Cold steppe','Wet twilight','Open twilight'];
const images={};
const packed=Uint8Array.from(atob(atlas.sample),v=>v.charCodeAt(0));
const records = [...atlas.sites,...atlas.markers,...atlas.resources];
const resourceNames={food:'Agriculture',mineral:'Minerals',industry:'Industry',fish:'Fisheries',energy:'Energy'};
const resourceColors={food:'#c3d290',mineral:'#e6ad79',industry:'#e8d2a8',fish:'#9ad2de',energy:'#d5a0ab'};
const cultureProfiles=[
 ['Lower Veirni','Veirnic','#d0a574','Guild speech and archive usage draw people from several regions. Public memory of the Elemental Path, Middle Doctrine and Polar Creed can overlap within households.'],
 ['Ashal valley speech','South-belt','#c7877a','Water-share assemblies make obligations visible during communal maintenance. In upland settlements the ritual calendar follows release inspections.'],
 ['Thesiri river dialects','South-belt','#c7877a','River metrology and granary records carry a shared technical vocabulary. Downstream markets use several contact varieties.'],
 ['Nareth terrace speech','Veirnic','#d0a574','Marked paths between springs and seasonal stores remain local memory routes. Neighboring villages share pilgrimage stations despite differences in speech.'],
 ['Eshvari port register','Maritime','#8ebaa8','Pilot families share a coastal register for winds, depth and safe turns. The inland wards maintain separate settlement histories.'],
 ['Keth ridge varieties','Cold-belt','#a0b3cf','Heat obligations structure winter hospitality and service agreements. Interiors and layered dress vary with local fuel access.'],
 ['Orresh island speech','Outer-belt','#ac9bc7','Many speakers use inherited bearings tied to the migration gradient. Straits support a dialect continuum across different councils.'],
 ['Ruvethi rail varieties','Outer-belt','#ac9bc7','Rail compounds share commercial speech. Former foot routes still preserve a different archive of place-names.'],
 ['Ildren pilot register','Maritime','#8ebaa8','Channel rights are performed through soundings and an oral pilot tradition. Outer ports often speak several varieties.'],
 ['Sovar shelf varieties','Outer-belt','#ac9bc7','Workshop associations and fishing households preserve different technical lineages and family vocabularies.'],
 ['Dareth enclave speech','Cold-belt','#a0b3cf','Heat-service contracts shape family obligations. Supplies bring speakers and habits from several unrelated communities.'],
 ['Vesh pass varieties','Maritime','#8ebaa8','Pass and port households share transit law. A spoken trade register changes along the route through the uplands.']
];
const flags = {};
for (const [key] of [...worldLayers,...cityLayers]) flags[key]=new Set(layerDefaults[key] || cityDefaults[key]);
let view='planet', layer='relief', lastWorld='relief', lastCity='survey';
let selected=atlas.sites[0], worldSelection=selected, citySelection=null, epoch=1;
let width=0,height=0,pixel=1,nextFrame=0,pointer=null,drag=null,pinch=null;
const touches=new Map();
let camera={ zoom:1, dx:0,dy:0 };
let hit=[];
let labelBoxes=[];
function schedule(){ if(!nextFrame) nextFrame=requestAnimationFrame(()=>{nextFrame=0; draw();}); }
for(const [key,url] of Object.entries(atlas.images)) images[key]=imageFrom(url);
images.belt=imageFrom(atlas.belt);
function fitScale(){
 if(view==='city') return Math.min((width-38)/1600,(height-34)/1000);
 return Math.min((width-44)/2400,(height-36)/1200);
}
function frame(){
 let [w,h]=view==='city'?[1600,1000]:[2400,1200];
 const scale=fitScale()*camera.zoom;
 return {scale, x:(width-w*scale)/2+camera.dx, y:(height-h*scale)/2+camera.dy,w,h};
}
function project(lon,lat) {
 const phi=lat*radians;
 let theta=phi;
 if (Math.abs(lat)>=89.99999) theta=Math.sign(lat)*Math.PI/2;
 else for(let i=0;i<9;i++){
   const delta=(2*theta+Math.sin(2*theta)-Math.PI*Math.sin(phi))/(2+2*Math.cos(2*theta));
   theta-=delta;
   if(Math.abs(delta)<1e-10) break;
 }
 return [1200+1200*(lon/180)*Math.cos(theta),600-600*Math.sin(theta)];
}
function inverse(x,y){
 const X=(x-1200)/1200,Y=(600-y)/600;
 if(X*X+Y*Y>1) return null;
 const th=Math.asin(Y), phi=Math.asin(Math.max(-1,Math.min(1,(2*th+Math.sin(2*th))/Math.PI)));
 return [180*X/Math.max(.00001,Math.cos(th)),phi/radians];
}
function toScreen(a,b,f){return [f.x+a*f.scale,f.y+b*f.scale];}
function worldPoint(lo,la,f){return toScreen(...project(lo,la),f);}
function stageLoc(evt) {const r=canvas.getBoundingClientRect();return [evt.clientX-r.left,evt.clientY-r.top];}
function sample(lon,lat){
 const x=Math.max(0,Math.min(359,Math.floor(lon+180)));
 const y=Math.max(0,Math.min(179,Math.floor(90-lat)));
 const i=(y*360+x)*5;
 return {z:(packed[i]-128)*45,t:packed[i+1]-100,rain:packed[i+2]*12,bio:packed[i+3],realm:packed[i+4]-1};
}
function coords(x,y){
 return Math.abs(y).toFixed(1)+'°'+(y<0?' S':' N')+'  '+Math.abs(x).toFixed(1)+'°'+(x<0?' W':' E');
}
function zoomAt(factor,x=width/2,y=height/2){
 const previous=camera.zoom;
 camera.zoom=Math.min(view==='city'?9:12,Math.max(.83,previous*factor));
 const ratio=camera.zoom/previous;
 camera.dx=(camera.dx+width/2-x)*ratio+x-width/2;
 camera.dy=(camera.dy+height/2-y)*ratio+y-height/2;
 clampPan();
 schedule();
}
function clampPan(){
 const basis=fitScale()*camera.zoom;
 const [w,h]=view==='city'?[1600,1000]:[2400,1200];
 const limitX=Math.max(width*.26,(width+basis*w)/2-60);
 const limitY=Math.max(height*.26,(height+basis*h)/2-50);
 camera.dx=Math.min(limitX,Math.max(-limitX,camera.dx));
 camera.dy=Math.min(limitY,Math.max(-limitY,camera.dy));
}
function resize(){
 const bounds=stage.getBoundingClientRect();
 width=bounds.width; height=bounds.height; pixel=Math.min(2,window.devicePixelRatio||1);
 canvas.width=Math.round(width*pixel); canvas.height=Math.round(height*pixel);
 schedule();
}
new ResizeObserver(resize).observe(stage);

function line(points,f, color,weight=1,dash=[]){
 if(points.length<2) return;
 ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=weight;
 let last=null;
 for(const p of points){
   const s=worldPoint(...p,f);
   if(last===null || Math.abs(last-p[0])>180) ctx.moveTo(...s); else ctx.lineTo(...s);
   last=p[0];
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
 const left=ctx.textAlign==='left'?x-2:x-w/2;
 const box=[left,y-size*.62,left+w,y+size*.62];
 if(!style.force && labelBoxes.some(other=>box[0]<other[2]&&box[2]>other[0]&&box[1]<other[3]&&box[3]>other[1])) return;
 if(left<-4||left+w>width+4) return;
 labelBoxes.push(box);
 ctx.lineWidth=style.halo||3;ctx.lineJoin='round';ctx.strokeStyle=style.outline||'#17272cd9';ctx.strokeText(text,x,y);
 ctx.fillStyle=style.color||palette.ink;ctx.fillText(text,x,y);
}
function geodeticGrid(f){
 for(let lo=-150;lo<=150;lo+=30){
   const path=Array.from({length:91},(_,i)=>[lo,-90+2*i]);line(path,f,'#cae1d030',lo===0?1:.64);
 }
 for(let la=-60;la<=60;la+=30){
   const path=Array.from({length:181},(_,i)=>[-180+2*i,la]);line(path,f,'#cae1d033',la===0?1:.64);
 }
}
function marker(rec,x,y,active,kind){
 if(x<0||x>width||y<0||y>height)return;
 const seat=kind==='seat';
 const radius=active?6:seat?3.8:kind==='town'?2.2:4;
 const color=active?'#ffda99':resourceColors[kind]|| (kind==='ruin'?'#f6ad77':kind==='known'?'#b5e8e2':kind==='uncertain'?'#efb47f':seat?'#f1d8a5':'#e3e6d1');
 ctx.save();ctx.translate(x,y);
 if(active){ctx.strokeStyle='#f5d09691';ctx.lineWidth=1;ctx.beginPath();ctx.arc(0,0,11,0,Math.PI*2);ctx.stroke();}
 ctx.strokeStyle='#1c2c2d';ctx.fillStyle=color;ctx.lineWidth=1.15;ctx.beginPath();
 if(kind==='known'||kind==='uncertain') {
   ctx.moveTo(0,-radius*1.3);ctx.lineTo(radius*1.3,0);ctx.lineTo(0,radius*1.3);ctx.lineTo(-radius*1.3,0);ctx.closePath();
   if(kind==='uncertain'){ctx.strokeStyle=color;ctx.setLineDash([2,1]);ctx.stroke();}
   else {ctx.fill();ctx.stroke();}
 } else if(kind==='ruin'){
   ctx.moveTo(0,-radius*1.3);ctx.lineTo(radius,radius);ctx.lineTo(-radius,radius);ctx.closePath();ctx.fill();ctx.stroke();
 } else if(resourceNames[kind]){
   ctx.rect(-radius,-radius,radius*2,radius*2);ctx.fill();ctx.stroke();
 } else {ctx.arc(0,0,radius,0,2*Math.PI);ctx.fill();ctx.stroke();}
 ctx.restore();
 hit.push({x,y,rec});
}
function drawNorthMark(f) {
 const distance=width<540?34:49;
 const x=distance+16,y=37;
 ctx.lineWidth=1;ctx.strokeStyle='#91acaf';ctx.fillStyle='#91acaf';
 ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x-5,y+17);ctx.lineTo(x,y+13);ctx.lineTo(x+5,y+17);ctx.closePath();ctx.stroke();
 ctx.font='10px "Cascadia Mono",monospace';ctx.textAlign='center';ctx.textBaseline='bottom';ctx.fillText('N',x,y-2);
 if(view==='planet'){
  let lonStep=20; const px=f.scale*1200*lonStep/180;
  const km=Math.round(6200*radians*lonStep/100)*100;
  if(width>650 && px>26 && px<240){
   ctx.beginPath();ctx.moveTo(22,height-20);ctx.lineTo(22+px,height-20);
   ctx.moveTo(22,height-23);ctx.lineTo(22,height-17);ctx.moveTo(22+px,height-23);ctx.lineTo(22+px,height-17);ctx.stroke();
   ctx.textAlign='left';ctx.fillText(km.toLocaleString()+' km at equator',22,height-25);
  }
 }
}
function drawWorld(f){
 const base={history:'relief',measure:'relief',culture:'relief',resources:'relief'}[layer]||layer;
 const art=images[base];
 ctx.save();
 ctx.beginPath();ctx.ellipse(f.x+1200*f.scale,f.y+600*f.scale,1200*f.scale,600*f.scale,0,0,Math.PI*2);ctx.clip();
 ctx.fillStyle=palette.sea;ctx.fillRect(f.x,f.y,2400*f.scale,1200*f.scale);
 if(art.complete&&art.naturalWidth)ctx.drawImage(art,f.x,f.y,2400*f.scale,1200*f.scale);
 if(['history','measure','culture','resources'].includes(layer)){ctx.fillStyle='#14252b51';ctx.fillRect(f.x,f.y,2400*f.scale,1200*f.scale);}
 const show=flags[layer];
 if(layer==='culture'){
   for(const rec of atlas.sites.filter(s=>s.kind==='seat')){
     const [x,y]=worldPoint(rec.lon,rec.lat,f),radius=85*f.scale;
     const color=cultureProfiles[rec.realm][2];
     const tint=ctx.createRadialGradient(x,y,0,x,y,radius);
     tint.addColorStop(0,color+'d0');tint.addColorStop(.35,color+'80');tint.addColorStop(1,color+'00');
     ctx.fillStyle=tint;ctx.fillRect(x-radius,y-radius,radius*2,radius*2);
   }
 }
 if(show.has('belt')&&images.belt.complete&&images.belt.naturalWidth) ctx.drawImage(images.belt,f.x,f.y,2400*f.scale,1200*f.scale);
 if(show.has('grid'))geodeticGrid(f);
 if(layer==='climate'||show.has('belt')){
   for(const lo of [20,-160])line(Array.from({length:91},(_,i)=>[lo,-90+i*2]),f,'#f2efdbcd',1.1,[4,5]);
 }
 if(show.has('rivers')){
   if(camera.zoom>1.4||layer==='ecology')for(const r of atlas.river) line(r,f,'#79bcc7b8',.75);
   for(const r of atlas.majorRiver)line(r,f,'#bddfe1b8',camera.zoom>2?1.5:.78);
 }
 if(show.has('network')){
   for(const route of atlas.shipping) line(route.points,f,'#93d8d9c0',1.05,[3,5]);
   for(const route of atlas.rail) line(route.points,f,'#2c3835cb',2.7);
   for(const route of atlas.rail) line(route.points,f,'#efc486e9',1.28);
 }
 if(show.has('currents')){
   for(const route of atlas.currents){
     const color=route.kind==='warm'?'#f9b879':'#9ee7f3';
     line(rounded(route.points),f,color+'ce',1.55,[5,3]);
     for(let i=7;i<route.points.length;i+=Math.max(10,Math.floor(route.points.length/6))){
       const [x,y]=worldPoint(...route.points[i],f),[a,b]=worldPoint(...route.points[i-2],f);
       if(Math.abs(a-x)<width/3) arrow(x,y,(x-a)*.82,(y-b)*.82,color,1.13);
     }
   }
 }
 if(show.has('wind')){
   for(const [lo,la,u,v] of atlas.wind){
     const [x,y]=worldPoint(lo,la,f), mag=Math.hypot(u,v);
     if(mag>.21)arrow(x,y,u*15,-v*15,'#e5ecdb99',.90);
   }
 }
 if(layer==='history'){
   const fraction=epoch===0?.62:1;
   for(const route of atlas.migrations.slice(0,Math.ceil(atlas.migrations.length*fraction)))line(route.points,f,'#f1ca84d8',1.4,[5,4]);
   if(epoch===2) for(const r of atlas.rail)line(r.points,f,'#a1cdccac',.85);
 }
 ctx.restore();
 ctx.beginPath();ctx.ellipse(f.x+1200*f.scale,f.y+600*f.scale,1200*f.scale,600*f.scale,0,0,Math.PI*2);
 ctx.strokeStyle='#819a9d91';ctx.lineWidth=1;ctx.stroke();
 if(layer==='relief'||layer==='climate'||layer==='ecology'){
   if(camera.zoom<1.75&&width>=570){
     const regions=[
       ['LIGHTWARD',-76,-15],['DARKWARD',105,-12],
       ['ORRESH BASIN',-95,-34],['E S H V A R   D E E P',63,-53],
       ['A S H A L   M A S S I F',-31,36],
       ['OUTER RIDGE',-127,-37],['KETH SHELF',93,43]
     ];
     if(layer==='relief')for(const [text,lo,la] of regions){
        const p=worldPoint(lo,la,f);geoLabel(text,...p,{font:'500 10px "Cascadia Mono",monospace',size:10,color:'#c6deda',halo:4});
     }
     if(layer==='climate'){
       for(const [text,lo,la] of [['SUBSTELLAR POINT',-70,0],['ANTISTELLAR POINT',110,0],['TERMINATOR',20,-57]]){
        const [x,y]=worldPoint(lo,la,f);
        ctx.fillStyle='#efe0bd';ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.fill();
        geoLabel(text,x,y+13,{font:'10px "Cascadia Mono",monospace',size:10});
       }
     }
   }
 }
 let plotted=[];
 if(show.has('places')){
   plotted=atlas.sites.filter(r=>r.kind==='seat'||camera.zoom>1.6||r===selected);
   if(layer==='history'&&epoch===0)plotted=plotted.filter(r=>r===atlas.sites[0]);
 }
 if(layer==='history'&&epoch>0)plotted=plotted.concat(atlas.markers.filter(r=>r.kind==='ruin'));
 if(layer==='measure')plotted=plotted.concat(atlas.markers.filter(r=>r.kind!=='ruin'));
 if(layer==='resources')plotted=plotted.concat(atlas.resources);
 if(selected&&selected.lon!==undefined&&!plotted.includes(selected))plotted.push(selected);
 plotted.sort((a,b)=>a===selected?-1:b===selected?1:a.kind==='seat'?-1:b.kind==='seat'?1:0);
 const positions=plotted.map(r=>({r,p:worldPoint(r.lon,r.lat,f)}));
 for(const {r,p} of positions.slice().reverse())marker(r,...p,r===selected,r.kind);
 for(const {r,p:[x,y]} of positions){
   const prominent=r===selected||r.name==='Veirnith';
   if(width<500&&!prominent&&camera.zoom<1.8)continue;
   if(!prominent&&r.kind==='town'&&camera.zoom<2.4)continue;
   if(!prominent&&['known','uncertain','ruin'].includes(r.kind)&&camera.zoom<1.5)continue;
   const title=layer==='culture'&&r.kind==='seat'&&!prominent?cultureProfiles[r.realm][0]:r.name;
   geoLabel(title,x+9,y+(prominent?-9:-7),{align:'left',size:prominent?14:11,color:prominent?'#ffe0a9':'#f0ecdc',force:prominent,halo:3.7,
    font:prominent?'italic 600 15px Georgia,serif':'500 11px "Segoe UI",sans-serif'});
 }
 drawNorthMark(f);
}
function rounded(points){
 const average=(a,b,f)=>[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];
 const out=[points[0]];
 for(let i=1;i<points.length;i++){
   const a=points[i-1],b=points[i];
   if(Math.abs(a[0]-b[0])>180)out.push(a,b);
   else out.push(average(a,b,.24),average(a,b,.76));
 }
 out.push(points.at(-1));return out;
}
const wards=[
 {name:'Havreth intake',x:280,y:242,r:163,color:'#a5a682',text:'Upper reservoirs buffer flow before the river enters the early settlement. The release gates still mark the edge of the built city.'},
 {name:'Upper city',x:589,y:270,r:207,color:'#b2ac85',text:'Higher residential terraces catch moving air. Street angles preserve the alignment of older ventilation rights.'},
 {name:'Hall of Origin',x:756,y:432,r:145,color:'#c6ba92',text:'The museum and National History Archive hold the founding exhibit and early maps. The square joins routes from two earlier settlements.'},
 {name:'East banks',x:1014,y:406,r:196,color:'#a9ae8d',text:'Mixed housing and workshops share deep courtyards and adjustable ventilation. Several bridges give the neighborhood alternate transit routes.'},
 {name:'Southern quarter',x:717,y:692,r:207,color:'#a99e7d',text:'Lower streets occupy a reshaped floodplain. Pumps, overflow gates and stepped tram approaches allow ordinary operation during high water.'},
 {name:'Reservoir wards',x:386,y:554,r:148,color:'#adb595',text:'Water stores and settlement corridors descend from the higher pools. Some streets still follow the faces of earth retaining walls.'},
 {name:'Buried Gardens',x:884,y:718,r:109,color:'#8d9e79',text:'Ancient terraces emerge as the southern flood drains. The newly exposed pressure-sealed building sits beside a split irrigation channel.'},
 {name:'Lower quays',x:1141,y:678,r:149,color:'#998f7c',text:'Tidal basins, warehouses and rail spurs sit at the mouth of the river. Old foundations continue into the modern docks.'},
 {name:'House of Measures',x:530,y:483,r:96,color:'#b0aa8c',text:'The building stands above an older instrument chamber and tunnel system. The Instrument of Continuous Measure was expected beneath it.'},
 {name:'North works',x:1130,y:283,r:116,color:'#a59580',text:'Repair yards and a trunk pressure station occupy land behind the quay. Large blocks reflect open-air industrial work.'},
 {name:'Eastern cut',x:1040,y:837,r:129,color:'#aaaa84',text:'Newer blocks sit above the low embankment. The rail loop and diverted channel skirt the southern service works.'},
];
const citySites=[
 ...wards.map(w=>({...w,kind:'town'})),
 {name:'Upper reservoir',x:206,y:189,kind:'water',text:'The upper store and its supply works govern releases toward the city.'},
 {name:'Flood gates',x:850,y:600,kind:'water',text:'One of the southern gate complexes. Earlier directives warn against closing both gates together.'},
 {name:'Lower reservoir',x:360,y:659,kind:'water',text:'Balances drawdown across the reservoir wards and the southern exchange.'},
 {name:'Harbor regulator',x:1230,y:645,kind:'water',text:'Separates tidal inflow from much of the city’s drainage network.'},
 {name:'North air tower',x:982,y:300,kind:'air',text:'One of the tall ventilation and atmospheric monitoring structures.'},
 {name:'Terrace air tower',x:595,y:323,kind:'air',text:'Trunk ventilation crosses a narrow saddle here before serving the older wards.'},
 {name:'Hidden building',x:901,y:749,kind:'known',text:'The low pressure-sealed building contains the planetary projection and an apparently living sample.'},
 {name:'Tea-house passage',x:744,y:668,kind:'uncertain',text:'A divided-circle mark by an old water pipe leads into a maintained passage below the southern quarter.'},
 {name:'Older gate chamber',x:780,y:612,kind:'uncertain',text:'The manuscript links the southern gates with an earlier settlement boundary. This survey proposes one location.'}
];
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
const transit=[
 [[326,263],[496,296],[592,354],[690,369],[748,470],[765,565],[773,675],[746,827],[879,909],[1116,907],[1264,862]],
 [[343,546],[485,542],[625,529],[765,565],[888,611],[997,653],[1121,707],[1249,708]],
 [[585,283],[740,303],[880,323],[1053,312],[1090,344],[1054,430],[1110,506],[1129,597]]
];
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
const riverHalf=x=>11+15*(x/1600)**1.7;
function isWater(x,y){
 return x>coastX(y)||Math.abs(y-riverY(x))<riverHalf(x)+3 ||
     (x>875&&Math.abs(y-atLine(outlet,x))<7) ||
     Math.hypot((x-206)/1.78,y-189)<38 || Math.hypot((x-360)/1.2,y-659)<28;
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
 const out=document.createElement('canvas');out.width=1600;out.height=1000;
 const c=out.getContext('2d');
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
 if(streetsOn){
   for(const w of wards){
     const angle=Math.atan2(riverY(w.x+30)-riverY(w.x-30),60)+(rnd()-.55)*1.13;
     const cs=Math.cos(angle),sn=Math.sin(angle);
     const tr=(x,y)=>[w.x+x*cs-y*sn,w.y+x*sn+y*cs];
     const spacing=w.name==='North works'||w.name==='Lower quays'?33:21;
     for(let a=-w.r;a<w.r;a+=spacing){
       for(let b=-w.r;b<w.r;b+=spacing){
         const [x,y]=tr(a,b);
         const oval=(a*a+b*b)/(w.r*w.r);
         if(oval>.98||isWater(x,y)||rnd()<(.055+oval*.18)||Math.hypot((x-901)*.8,y-746)<77)continue;
         const nearest=wards.reduce((best,test)=>Math.hypot(x-test.x,y-test.y)/test.r<Math.hypot(x-best.x,y-best.y)/best.r?test:best,w);
         if(nearest!==w)continue;
         const hw=spacing*(.28+rnd()*.13),hh=spacing*(.25+rnd()*.16);
         const corners=[tr(a-hw,b-hh),tr(a+hw,b-hh),tr(a+hw,b+hh),tr(a-hw,b+hh)];
         if(corners.some(([x,y])=>isWater(x,y)))continue;
         polygon(c,corners,'#666d5492','#e2d1a679',1);
         const axisA=tr(a-hw-2,b-hh-2),axisB=tr(a+hw+2,b-hh-2);
         if(!isWater(...axisA)&&!isWater(...axisB))flatLine(c,[axisA,axisB],'#e5d9b193',1.25);
         if(spacing===21&&rnd()>.36){
           const inner=[tr(a-hw+2,b-hh+2),tr(a+hw-2,b-hh+2),tr(a+hw-2,b+1),tr(a-hw+2,b+1)];
           polygon(c,inner,rnd()>.56?'#596751da':'#d0bb8bc9');
           if(rnd()>.30)polygon(c,[tr(a-hw+2,b+3),tr(a-1,b+3),tr(a-1,b+hh-1),tr(a-hw+2,b+hh-1)],'#4e6253b6');
         }
       }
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
 flatLine(c,riverPoints,'#d3ccac',39);
 flatLine(c,riverPoints,'#64888c',33);
 flatLine(c,riverPoints,'#b2cbbe7a',1.4,[5,6]);
 flatLine(c,outlet,'#c3c5a8',14);
 flatLine(c,outlet,'#678b8e',10);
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
   flatLine(c,road,'#445249d6',9);
   flatLine(c,road,'#d5c9a3',4.7);
 }
 for(const [x,y,dx] of [[525,433,6],[753,538,10],[877,551,5],[1118,584,3],[346,354,6]]){
   flatLine(c,[[x-dx,y-17],[x+dx,y+17]],'#4e5550',11);
   flatLine(c,[[x-dx,y-17],[x+dx,y+17]],'#dcd2ae',5.5);
 }
 for(const [x,y,w,h] of [[1062,246,41,17],[1118,262,46,13],[1185,315,34,18],[1183,686,36,8],[1217,737,34,12]]){
   c.fillStyle='#596257';c.strokeStyle='#c7b998';c.lineWidth=1;
   c.fillRect(x,y,w,h);c.strokeRect(x,y,w,h);
   for(let i=3;i<w;i+=7){c.beginPath();c.moveTo(x+i,y+2);c.lineTo(x+i,y+h-2);c.stroke();}
 }
 for(const [x,y,w,h] of [[754,429,42,25],[531,483,31,22],[900,747,27,15],[1125,691,49,23],[982,302,18,18]]){
   c.fillStyle='#d4c49c';c.strokeStyle='#46574d';c.lineWidth=2;c.fillRect(x-w/2,y-h/2,w,h);c.strokeRect(x-w/2,y-h/2,w,h);
 }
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
 const options=flags[layer];
 ctx.save();ctx.beginPath();ctx.rect(f.x,f.y,1600*f.scale,1000*f.scale);ctx.clip();
 ctx.drawImage(cityRaster(options.has('streets')),f.x,f.y,1600*f.scale,1000*f.scale);
 if(layer==='systems'||layer==='buried'){
   ctx.fillStyle='#17282c63';ctx.fillRect(f.x,f.y,1600*f.scale,1000*f.scale);
 }
 if(options.has('transit')){
   for(const path of transit){cityLine(path,f,'#303e36a0',4);cityLine(path,f,'#ead09a',1.65);}
   for(const [x,y] of [[496,296],[690,369],[765,565],[888,611],[1121,707],[746,827],[1053,312],[1054,430]]){
     ctx.fillStyle='#f7e7b6';ctx.strokeStyle='#46584d';ctx.lineWidth=1;ctx.beginPath();ctx.arc(...toScreen(x,y,f),3,0,Math.PI*2);ctx.fill();ctx.stroke();
   }
 }
 if(layer==='systems'){
   for(const path of waterLines){cityLine(path,f,'#2b545c',4);cityLine(path,f,'#a3e6ed',1.8);}
   for(const path of airLines)cityLine(path,f,'#f6bd83',1.8,[5,4]);
 }
 if(layer==='buried'){
   ctx.fillStyle='#6c553a83';ctx.strokeStyle='#e6bf7d99';ctx.lineWidth=1;ctx.setLineDash([4,4]);
   for(const [x,y,w,h] of [[550,463,114,63],[757,505,157,56],[858,715,143,103]])cityRegion(x,y,w,h,f);
   ctx.setLineDash([]);
   for(let y=686;y<789;y+=10) cityLine([[813+(y-686)*.40,y+3],[868,y-7],[920,y-10],[972-(y-686)*.25,y]],f,'#e8c894c7',1.3);
   for(const path of service)cityLine(path,f,'#ffd094',1.6,[4,4]);
 }
 ctx.strokeStyle='#c7cfb38e';ctx.lineWidth=1;ctx.strokeRect(f.x+.5,f.y+.5,1600*f.scale-1,1000*f.scale-1);
 const list=citySites.filter(r=>layer==='systems'?r.kind==='water'||r.kind==='air':layer==='buried'?r.kind==='known'||r.kind==='uncertain'||r.name==='Buried Gardens':options.has('districts')&&r.kind==='town');
 if(selected&&selected.x!==undefined&&!list.includes(selected))list.push(selected);
 list.sort((a,b)=>a===selected?-1:b===selected?1:0);
 for(const rec of list){
   const p=toScreen(rec.x,rec.y,f);
   marker(rec,...p,selected===rec,rec.kind==='water'||rec.kind==='air'?'known':rec.kind);
   if(width>=475||rec===selected)geoLabel(rec.name,p[0]+8,p[1]-8,{align:'left',size:rec===selected?14:11,force:rec===selected,halo:3.7,color:rec.kind==='water'?'#adf0f1':rec.kind==='air'?'#f7c28d':palette.ink});
 }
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
 drawNorthMark(f);
 const length=80*f.scale; // 50 survey units represent 1 km.
 ctx.fillStyle='#c5d5c4';ctx.strokeStyle='#c5d5c4';ctx.lineWidth=1;ctx.beginPath();
 if(width>420&&length>16&&length<175){
   ctx.moveTo(23,height-21);ctx.lineTo(23+length,height-21);ctx.stroke();
   ctx.textAlign='left';ctx.font='10px "Cascadia Mono",monospace';ctx.fillText('1.6 km',23,height-25);
 }
}
function draw(target=ctx,density=pixel){
 if(width<10||height<10)return;
 const previous=ctx;
 ctx=target;
 try{
   ctx.setTransform(density,0,0,density,0,0);ctx.clearRect(0,0,width,height);
   ctx.imageSmoothingQuality='high';ctx.lineCap='round';ctx.lineJoin='round';
   hit=[];labelBoxes=[];
   (view==='city'?drawCity:drawWorld)(frame());
 }finally{ctx=previous;}
}
const histories=['Mobile settlements','Migration and early cities','Industrial inheritance'];
const modePanel = {
 climate:['The heat gradient','Permanent light','The star fixes the illumination gradient. Elevation, maritime influence and exposure shift the modeled belt across the terrain. The dashed line is the geometric terminator.'],
 ecology:['Habitability survey','Ecological provinces','Temperature, moisture and height distinguish broad provinces. Complex ecosystems can persist away from the modeled belt where local conditions permit.'],
 tectonics:['Tectonic model','Crustal provinces','Convergence and crustal relief guide the placement of uplands, trench candidates and islands. Boundaries are a proposed geological interpretation.'],
 political:['Civilization survey','Twelve regional seats','Jurisdictions follow travel friction from regional seats. Rail follows the land grid. Sea routes follow traversable water. Proposed regimes describe how these places work.'],
 culture:['Cultural survey','Speech and belonging','Colored centers mark overlapping language clusters. Select a place for proposed local customs and trade registers. Language regions can cross political borders.'],
 resources:['Economic survey','Resources and exchange','Agriculture follows viable, watered ground. Quarries follow uplift, ports work the shelf, and thermal enclaves depend on steady heat. Select a site for its local role.'],
 history:['Historical survey','Settlement traces','The early routes follow sheltered terrain and viable climates. Later settlements overlap these corridors. Preserved approaches and abandoned works show how some communities moved and others stayed.'],
 measure:['Partially known','The Measure','This inventory shows a few recorded and proposed sites. The manuscript’s planetary projection shows 38 stations where Cahleth and Sera knew of 12. The exact offshore contact is open.'],
 systems:['Engineering survey','Water and air','Intakes, stores and flood gates work with air trunks and towers to keep the floodplain habitable. Select a facility to inspect its role.'],
 buried:['Archaeological survey','Older Veirnith','Three provisional settlement footprints underlie the modern city. Lower terraces, older service passages and the House of Measures preserve links to a different way of managing settlement.']
};
function updateModes(){
 const modes=view==='planet'?worldLayers:cityLayers;
 byId('modes').replaceChildren(...modes.map(([key,name])=>{
   const button=document.createElement('button');button.type='button';button.className='layer';
   button.textContent=name;button.setAttribute('aria-pressed',key===layer);button.onclick=()=>setLayer(key);
   return button;
 }));
 byId('plate-name').textContent=modes.find(m=>m[0]===layer)[2];
 byId('projection').textContent=view==='planet'?'Mollweide equal-area · 6,200 km radius':'Local survey · 32 × 20 km';
 document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===view));
 byId('legend').replaceChildren(...legends[layer].map(([kind,color,name])=>{
   const row=document.createElement('span'),swatch=document.createElement('i');
   if(kind==='l'||kind==='d'){
     swatch.className=kind==='l'?'line':'dash';swatch.style.setProperty('--key',color);
   }else{swatch.style.backgroundColor=color;if(kind==='p')swatch.className='dot';}
   swatch.setAttribute('aria-hidden','true');row.append(swatch,document.createTextNode(name));return row;
 }));
 const choices=view==='city'?cityFlags:worldFlags;
 byId('overlays').replaceChildren(...choices.map(([key,name])=>{
   const label=document.createElement('label'),box=document.createElement('input');
   box.type='checkbox';box.checked=flags[layer].has(key);
   box.onchange=()=>{if(box.checked) flags[layer].add(key); else flags[layer].delete(key);schedule();};
   label.append(box,document.createTextNode(name));return label;
 }));
 if(layer==='history'){
   const divider=document.createElement('label'),menu=document.createElement('select');
   menu.className='gaz';menu.setAttribute('aria-label','Historical period');
   histories.forEach((name,i)=>menu.add(new Option(name,i)));
   menu.value=String(epoch);menu.onchange=()=>{epoch=Number(menu.value);schedule();};
   divider.append(menu);byId('overlays').append(divider);
 }
 refreshGazetteer();
 updateInspector();
 updateReadout();
}
function refreshGazetteer(){
 const gaz=byId('gazetteer'),groups=[];
 const list=view==='city'?citySites:records;
 gaz.replaceChildren(new Option('Locate a place…',''));
 const groupNames=view==='city'?
   [['town','Districts and landmarks'],['water','Water facilities'],['air','Ventilation'],['known','Buried sites'],['uncertain','Buried evidence']]:
   [['seat','Regional seats'],['town','Other settlements'],['ruin','Archaeology'],['known','Recorded and proposed stations'],['uncertain','Uncertain evidence'],['food','Agriculture'],['mineral','Quarries'],['industry','Works'],['fish','Fisheries'],['energy','Energy']];
 for(const [kind,name] of groupNames){
   const group=document.createElement('optgroup');group.label=name;
   list.forEach((rec,id)=>{if(rec.kind===kind)group.append(new Option(rec.name,id));});
   groups.push(group);
 }
 gaz.append(...groups);
 gaz.value=selected&&list.includes(selected)?String(list.indexOf(selected)):'';
}
function setLayer(key){
 if(layer===key)return;
 layer=key;
 if(view==='planet')lastWorld=key;else lastCity=key;
 selected=null;
 updateModes();schedule();
}
function setView(next){
 if(view===next)return;
 if(view==='planet')worldSelection=selected;else citySelection=selected;
 view=next;camera={zoom:1,dx:0,dy:0};pointer=null;
 layer=next==='planet'?lastWorld:lastCity;
 selected=next==='planet'?worldSelection:citySelection??citySites[2];
 updateModes();schedule();
}
function addText(to,tag,value,style){
 const item=document.createElement(tag);
 if(style)item.className=style;
 item.textContent=value;to.append(item);return item;
}
function updateInspector(){
 const box=byId('info');box.replaceChildren();
 if(selected){
   let classification;
   if(view==='planet'&&selected.realm!==undefined) classification=selected.kind==='seat'?'Regional seat':'Settlement';
   else classification=resourceNames[selected.kind]||{town:'District survey',water:'Water facility',air:'Ventilation',known:'Recorded or proposed site',uncertain:'Uncertain site',ruin:'Archaeological survey'}[selected.kind];
   addText(box,'div',classification,'eyebrow');
   addText(box,'h2',selected.name);
   if(view==='planet')addText(box,'p',coords(selected.lon,selected.lat),'meta');
   addText(box,'p',selected.text);
   if(selected.realm!==undefined){
     const realm=atlas.realms[selected.realm];
     if(layer==='culture'){
       const [dialect,cluster,,story]=cultureProfiles[selected.realm];
       addText(box,'p',dialect+' · '+cluster+' cluster','meta');
       addText(box,'p',story);
       return;
     }
     const chips=document.createElement('div');chips.className='chiprow';
     for(const entry of [selected.z+' m',selected.t+' °C',selected.rain+' mm/yr'])addText(chips,'span',entry);
     box.append(chips);
     if(selected.name==='Veirnith'){
       const action=addText(box,'button','Open city survey','action');action.type='button';action.onclick=()=>setView('city');
     }else{
       addText(box,'p',realm[0]+' · '+realm[1],'meta');
       if(selected.kind==='seat')addText(box,'p',realm[3]);
     }
   }
   return;
 }
 const detail=modePanel[layer]||(view==='city'?['Local survey','Veirnith','The terraced capital occupies old floodplain works, three earlier city footprints and an estuarine harbor.']:['Physical survey','Silt','The Fahri homeworld orbits a cool K-type star. Its oceans and atmosphere redistribute heat around a permanent lightward–darkward gradient.']);
 addText(box,'div',detail[0],'eyebrow');addText(box,'h2',detail[1]);addText(box,'p',detail[2]);
 if(layer==='relief'){
   const chips=document.createElement('div');chips.className='chiprow';
   for(const entry of [(atlas.area*100).toFixed(1)+'% water','0.91 g','0.94 atm'])addText(chips,'span',entry);
   box.append(chips);
 }
}
function locate(rec,center){
 selected=rec;
 if(center){
   const src=view==='city'?[rec.x,rec.y]:project(rec.lon,rec.lat);
   camera.zoom=view==='city'?2.15:2.4;
   camera.dx=(frame().w/2-src[0])*fitScale()*camera.zoom;
   camera.dy=(frame().h/2-src[1])*fitScale()*camera.zoom;
   clampPan();
 }
 pointer=null;refreshGazetteer();updateInspector();updateReadout();schedule();
}
byId('gazetteer').addEventListener('change',evt=>{
 if(evt.target.value==='')return;
 const record=(view==='city'?citySites:records)[Number(evt.target.value)];
 if(view==='planet'&&record.kind==='ruin'&&layer!=='history')setLayer('history');
 if(view==='planet'&&(record.kind==='known'||record.kind==='uncertain')&&layer!=='measure')setLayer('measure');
 if(view==='planet'&&resourceNames[record.kind]&&layer!=='resources')setLayer('resources');
 if(view==='city'&&(record.kind==='water'||record.kind==='air')&&layer!=='systems')setLayer('systems');
 if(view==='city'&&(record.kind==='known'||record.kind==='uncertain')&&layer!=='buried')setLayer('buried');
 locate(record,true);
});
function updateReadout(){
 const out=byId('readout');
 if(pointer){
   const f=frame(),x=(pointer[0]-f.x)/f.scale,y=(pointer[1]-f.y)/f.scale;
   if(view==='planet'){
     const p=inverse(x,y);
     if(p){
       const values=sample(...p);
       let note=(values.z>=0?'+':'')+values.z.toLocaleString()+' m';
       if(layer==='climate')note=values.t+' °C'+(values.bio>1?' · '+values.rain+' mm/yr':'');
       if(layer==='ecology')note=bioNames[values.bio];
       if(layer==='political'&&values.realm>=0)note=atlas.realms[values.realm][0];
       out.textContent=coords(...p)+' · '+note;return;
     }
   } else if(x>=0&&x<=1600&&y>=0&&y<=1000){out.textContent=(x/50).toFixed(1)+' km E · '+((1000-y)/50).toFixed(1)+' km N';return;}
 }
 out.textContent=camera.zoom>1.03?camera.zoom.toFixed(1)+'× · drag to pan':view==='planet'?'Whole planet · drag to pan':'City extent · drag to pan';
}
function hoverAt(point){
 pointer=point;updateReadout();
 const tip=byId('tip');
 const match=nearest(point,11);
 if(!match||drag){tip.style.display='none';return;}
 tip.textContent=match.rec.name;tip.style.display='block';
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
 else if(evt.key==='Home'){evt.preventDefault();resetMap();}
 updateReadout();
});
document.querySelectorAll('[data-view]').forEach(b=>b.onclick=()=>setView(b.dataset.view));
byId('zoom-in').onclick=()=>{zoomAt(1.35);updateReadout();};
byId('zoom-out').onclick=()=>{zoomAt(1/1.35);updateReadout();};
byId('reset').onclick=resetMap;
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
 c.fillStyle='#eadfca';c.font='33px Georgia,serif';c.fillText(view==='city'?'Veirnith':'Silt',margin,44);
 c.fillStyle='#a6b9ae';c.font='12px Consolas,monospace';c.fillText(byId('plate-name').textContent.toUpperCase(),view==='city'?157:94,43);
 c.drawImage(render,margin,top,width,height);
 c.strokeStyle='#486066';c.beginPath();c.moveTo(margin,top+height+6);c.lineTo(margin+width,top+height+6);c.stroke();
 c.font='11px Segoe UI,sans-serif';c.textBaseline='middle';
 let x=margin,y=top+height+24;
 for(const [kind,color,name] of legends[layer]){
   const next=c.measureText(name).width+33;
   if(x+next>width+margin){x=margin;y+=17;}
   c.fillStyle=color;c.fillRect(x,y-3,10,6);c.fillStyle='#d0d6c5';c.fillText(name,x+15,y);x+=next;
 }
 out.toBlob(blob=>{
   if(!blob)return;
   const url=URL.createObjectURL(blob), link=document.createElement('a');
   link.href=url;link.download='Silt-'+(view==='city'?'Veirnith-':'')+layer+'.png';
   link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
 });
};
updateModes();
resize();


