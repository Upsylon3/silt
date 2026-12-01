/* The Measure: Silt's hidden environmental network, after Silt.md, "The Measure and
   the Keepers", and generators/measure.py. The same stations are drawn on the
   planet, on the Inner Sea chart and under Veirnith. A reading chooses whose record
   is shown (the municipal register, the Keepers, Oren, the Gardens projection or the
   author's key); a period chooses how each station stood. */

const measureData=atlas.measure;
const MEASURE_KM_PER_DEGREE=Math.PI*6200/180;
const measureStations=measureData.stations.map(s=>({...s,kind:'station'}));
const measureJunction={...measureData.junction,kind:'junction',no:0};
const measureByName=new Map(measureStations.map(s=>[s.name,s]));
const measureClasses=Object.fromEntries(measureData.classes.map(c=>[c.id,c]));
const measureSources=Object.fromEntries(measureData.sources.map(c=>[c.id,c]));
const measureLines=Object.fromEntries(measureData.lines.map(c=>[c.id,c]));
const measureReadingOrder=measureData.readings.map(r=>r.id);
const measureLineInk={pressure:'#e9c27b',wire:'#d8d2b6',survey:'#c9b3e6',gallery:'#e2a3f0',acoustic:'#8fd2ff'};
const measureSourceShape={register:'circle',keeper:'diamond',oren:'square',projection:'ring'};
let measureReading='key',measurePeriod='opening',measureColour='status',measureFront=1,measurePlaying=false;
let measureClusterOpen=false;

function measureLayerActive(){
 return (view==='planet'&&layer==='measure')||(view==='innersea'&&layer==='inner-sea-measure')||(view==='city'&&layer==='measure');
}
function measureReadingIndex(id=measureReading){return measureReadingOrder.indexOf(id)}
function measureReadingSpec(){return measureData.readings[measureReadingIndex()]}
function measureVisible(s){
 if(s.kind==='junction')return measureReadingIndex()>=measureReadingIndex('projection');
 return measureReadingSpec().sources.includes(s.source);
}
function measureKey(){return measureReading==='key'}
function measureStatus(s){
 if(measurePeriod==='front')return measureFront>=(s.handoff??0)?'recovery':'city';
 const i=['charter','override','opening'].indexOf(measurePeriod);
 return s.kind==='junction'?(i===0?'active':i===1?'held':'held'):s.status[i];
}
function measureBuilt(s){return s.kind==='junction'||measureStatus(s)!=='none'}
function measureColor(s){
 if(s.kind==='junction')return measurePeriod==='front'&&measureFront>=measureJunction.handoff?measureData.statuses.recovery.color:'#ffe2a8';
 return measureColour==='cls'?measureClasses[s.cls].color:measureData.statuses[measureStatus(s)].color;
}
// Where a station is drawn: its recorded position, or its true one in the key.
// Two sea relays are moved by buoy crews once the front reaches them.
function measurePosition(s){
 if(measurePeriod==='front'&&s.moveTo&&measureFront>=s.handoff)return s.moveTo;
 if(measureKey()||!s.radius)return [s.lon,s.lat];
 return [s.rlon,s.rlat];
}
function measureOffset(lon,lat,east,north){
 return [lon+east/(MEASURE_KM_PER_DEGREE*Math.cos(lat*radians)),lat+north/MEASURE_KM_PER_DEGREE];
}
function measureCityPoint(lon,lat){
 // the inverse of measure.py's city placement: Veirnith sits at the middle of the survey
 const v=sitesByName.get('Veirnith');
 return [800+(wrap(lon-v.lon)*MEASURE_KM_PER_DEGREE*Math.cos(v.lat*radians))/CITY_UNIT_KM,
         500-((lat-v.lat)*MEASURE_KM_PER_DEGREE)/CITY_UNIT_KM];
}
function measureLineShown(id){return measureReadingIndex()>=measureReadingIndex(measureLines[id].shown)}

function measureKit(f){
 if(view==='innersea')return {
   pt:(lo,la)=>innerSeaPoint(lo,la,f),
   poly:(points,color,weight,dash=[])=>innerSeaTrace(points,f,color,weight,dash),
   pxPerKm:f.sx*WORLD_W/360/MEASURE_KM_PER_DEGREE, labelZoom:1.5, clusterGap:26};
 return {
   pt:(lo,la)=>worldPoint(lo,la,f),
   poly:(points,color,weight,dash=[])=>line(points,f,color,weight,dash),
   pxPerKm:f.scale*WORLD_W/360/MEASURE_KM_PER_DEGREE, labelZoom:2.1, clusterGap:26};
}

// Lines, the reserve and the seeps: drawn under the place markers.
function drawMeasureUnderlay(f){
 const kit=measureKit(f),show=flags[layer];
 if(measureKey()&&show.has('reserve')){
   for(const ring of measureData.reserve.outline){
     const pts=ring.map(p=>kit.pt(...p));
     ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
     ctx.fillStyle='#62c0ee52';ctx.fill();
     ctx.save();ctx.clip();ctx.strokeStyle='#bfe8fb40';ctx.lineWidth=1;
     const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
     ctx.beginPath();for(let k=x0-(y1-y0);k<x1;k+=7){ctx.moveTo(k,y1);ctx.lineTo(k+(y1-y0),y0);}ctx.stroke();ctx.restore();
     ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
     ctx.setLineDash([5,3]);ctx.lineWidth=1.3;ctx.strokeStyle='#c4ecfbdd';ctx.stroke();ctx.setLineDash([]);
   }
   const seep=measureSeepState();
   kit.poly(measureData.seepage.points,'#13222acc',5.4);
   kit.poly(measureData.seepage.points,seep.color,2.8,seep.dash);
 }
 if(show.has('circuit')&&measureLineShown('circuit')&&view==='planet'){
   const road=circuitRoad('land');
   kit.poly(road.points,'#c9b3e670',1.3,[2,5]);
 }
 if(show.has('mlines')){
   for(const p of measureData.paths){
     if(!measureLineShown(p.line))continue;
     const child=measureByName.get(p.to),parent=p.start==='junction'?measureJunction:measureByName.get(p.start);
     if(!measureVisible(child)||!measureVisible(parent)||!measureBuilt(child))continue;
     const spec=measureLines[p.line],held=measureStatus(child)==='held';
     const recovered=measurePeriod==='front'&&measureFront>=child.handoff;
     const ink=recovered?measureData.statuses.recovery.color:held?measureData.statuses.held.color:measureLineInk[spec.kind];
     const dash=spec.kind==='acoustic'?[6,4]:spec.kind==='wire'?[1,3]:held?[5,4]:[];
     // in a reading that does not know true positions, lines join the recorded points
     const pts=measureKey()?p.points:[measurePosition(parent),measurePosition(child)];
     kit.poly(pts,'#152328c0',spec.kind==='pressure'?3.6:2.6,dash);
     kit.poly(pts,ink,spec.kind==='pressure'?1.7:1.2,dash);
   }
 }
 // The projection draws every station linked to one point deep under the sea floor.
 if(measureReading==='projection'&&show.has('mlines')){
   const [jx,jy]=kit.pt(...measurePosition(measureJunction));
   ctx.save();ctx.setLineDash([2,4]);ctx.lineWidth=.8;ctx.strokeStyle='#f6dfae55';
   for(const s of measureStations){
     const [x,y]=kit.pt(...measurePosition(s));
     if(Math.abs(x-jx)>width*1.5)continue;
     ctx.beginPath();ctx.moveTo(jx,jy);ctx.lineTo(x,y);ctx.stroke();
   }
   ctx.restore();
 }
}
function measureSeepState(){
 if(measurePeriod==='charter')return {color:'#7fe3c4',dash:[],label:'Seeps running'};
 if(measurePeriod==='override')return {color:'#e9b470',dash:[6,3],label:'Seeps weakening'};
 if(measurePeriod==='opening')return {color:'#e0795f',dash:[2,3],label:'Seeps failed · brine at the outlets'};
 const coast=measureStations.filter(s=>s.line==='coast');
 const share=coast.filter(s=>measureFront>=s.handoff).length/coast.length;
 return share>=1?{color:'#7fe3c4',dash:[7,3],label:'Pressure returning'}:{color:'#e0795f',dash:[2,3],label:'Seeps failed · brine at the outlets'};
}

// Markers, rings and labels: drawn over the place markers.
function measureMarker(rec,x,y,active){
 if(x<-20||x>width+20||y<-20||y>height+20)return;
 const color=active?'#ffda99':measureColor(rec),shape=rec.kind==='junction'?'junction':measureSourceShape[rec.source];
 const r=active?5.6:4.2;
 ctx.save();ctx.translate(x,y);ctx.lineWidth=1.2;ctx.strokeStyle='#14211f';ctx.fillStyle=color;
 if(active){ctx.strokeStyle='#f5d09699';ctx.beginPath();ctx.arc(0,0,12,0,2*Math.PI);ctx.stroke();ctx.strokeStyle='#14211f';}
 ctx.beginPath();
 if(shape==='junction'){
   // the charter's divided circle
   for(const [rad,w,c] of [[9,3.4,'#14211f'],[9,1.6,color],[4.6,3.2,'#14211f'],[4.6,1.5,color]]){
     ctx.beginPath();ctx.arc(0,0,rad,0,2*Math.PI);ctx.lineWidth=w;ctx.strokeStyle=c;ctx.stroke();
   }
   ctx.beginPath();ctx.moveTo(-9,0);ctx.lineTo(9,0);ctx.lineWidth=3;ctx.strokeStyle='#14211f';ctx.stroke();
   ctx.lineWidth=1.4;ctx.strokeStyle=color;ctx.stroke();
 }else if(shape==='diamond'){
   const d=r*1.3;ctx.moveTo(0,-d);ctx.lineTo(d,0);ctx.lineTo(0,d);ctx.lineTo(-d,0);ctx.closePath();ctx.fill();ctx.stroke();
 }else if(shape==='square'){
   ctx.rect(-r,-r,2*r,2*r);ctx.fill();ctx.stroke();
 }else if(shape==='ring'){
   ctx.arc(0,0,r+.6,0,2*Math.PI);ctx.lineWidth=3.6;ctx.stroke();ctx.lineWidth=1.9;ctx.strokeStyle=color;ctx.stroke();
   ctx.beginPath();ctx.arc(0,0,1.4,0,2*Math.PI);ctx.fill();
 }else{
   ctx.arc(0,0,r,0,2*Math.PI);ctx.fill();ctx.stroke();
 }
 if(measurePeriod==='front'&&rec.kind==='station'&&rec===measureFrontStation()){
   ctx.beginPath();ctx.arc(0,0,r+6,0,2*Math.PI);ctx.lineWidth=1.6;ctx.strokeStyle='#ffe9a8';ctx.setLineDash([3,2]);ctx.stroke();
 }
 ctx.restore();
 hit.push({x,y,rec,label:rec.kind==='junction'?rec.name:'No. '+rec.no+' · '+rec.name});
}
function measureFrontStation(){
 let best=null;
 for(const s of measureStations)if(s.handoff<=measureFront&&(!best||s.handoff>best.handoff))best=s;
 return best;
}
function drawMeasureMarkers(f){
 const kit=measureKit(f),show=flags[layer];
 const visible=measureStations.filter(s=>measureVisible(s)&&measureBuilt(s));
 // Veirnith's own stations collapse into one marker until the city opens up on screen.
 const city=visible.filter(s=>s.city);
 const west=measureByName.get('Upper reservoir gauge'),east=measureByName.get('North works pressure station');
 const a=kit.pt(west.lon,west.lat),b=kit.pt(east.lon,east.lat);
 const clustered=Math.hypot(a[0]-b[0],a[1]-b[1])<kit.clusterGap*2.2&&city.length>1;
 const drawn=clustered?visible.filter(s=>!s.city):visible;
 if(show.has('rings')){
   for(const s of drawn){
     if(!s.radius)continue;
     const [lo,la]=[s.rlon,s.rlat],[x,y]=kit.pt(lo,la),rad=s.radius*kit.pxPerKm/Math.max(.3,Math.cos(s.altitude*radians));
     if(rad<3||x<-rad||x>width+rad||y<-rad||y>height+rad)continue;
     ctx.beginPath();ctx.arc(x,y,rad,0,2*Math.PI);
     ctx.fillStyle=measureKey()?'#00000000':'#f2d9a414';ctx.fill();
     ctx.setLineDash([3,3]);ctx.lineWidth=1;ctx.strokeStyle=measureKey()?'#f2d9a455':'#f2d9a4aa';ctx.stroke();ctx.setLineDash([]);
     if(measureKey()&&!(measurePeriod==='front'&&s.moveTo&&measureFront>=s.handoff)){
       const [tx,ty]=kit.pt(s.lon,s.lat);
       if(Math.hypot(tx-x,ty-y)>6){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,ty);ctx.strokeStyle='#f2d9a477';ctx.lineWidth=.8;ctx.stroke();}
     }
   }
   if(measureVisible(measureJunction)&&!measureKey()){
     const [x,y]=kit.pt(measureJunction.rlon,measureJunction.rlat),rad=measureJunction.radius*kit.pxPerKm;
     ctx.beginPath();ctx.arc(x,y,rad,0,2*Math.PI);ctx.fillStyle='#ffe2a812';ctx.fill();
     ctx.setLineDash([4,3]);ctx.strokeStyle='#ffe2a8aa';ctx.lineWidth=1;ctx.stroke();ctx.setLineDash([]);
   }
 }
 // relays the buoy crews move: a ghost at the old mooring and an arrow
 if(measurePeriod==='front'){
   for(const s of drawn){
     if(!s.moveTo||measureFront<s.handoff)continue;
     const [x0,y0]=kit.pt(...(measureKey()||!s.radius?[s.lon,s.lat]:[s.rlon,s.rlat])),[x1,y1]=kit.pt(...s.moveTo);
     ctx.beginPath();ctx.arc(x0,y0,3.4,0,2*Math.PI);ctx.setLineDash([2,2]);ctx.strokeStyle='#8fd2ffaa';ctx.lineWidth=1;ctx.stroke();ctx.setLineDash([]);
     const len=Math.hypot(x1-x0,y1-y0);
     if(len>10)arrow(x1-(x1-x0)*7/len,y1-(y1-y0)*7/len,(x1-x0)*(len-10)/len,(y1-y0)*(len-10)/len,'#8fd2ff',1.2);
   }
 }
 const order=[...drawn].sort((p,q)=>(p===selected)-(q===selected));
 const positions=order.map(s=>({s,p:kit.pt(...measurePosition(s))}));
 if(measureVisible(measureJunction))positions.push({s:measureJunction,p:kit.pt(...measurePosition(measureJunction))});
 if(clustered){
   const house=measureByName.get('House of Measures'),[x,y]=kit.pt(house.lon,house.lat);
   const rec={kind:'cluster',name:'Veirnith city network',count:city.length,lon:house.lon,lat:house.lat};
   ctx.save();ctx.translate(x,y);
   ctx.beginPath();ctx.arc(0,0,8.5,0,2*Math.PI);ctx.fillStyle=selected?.kind==='cluster'?'#ffda99':'#f3dcae';ctx.strokeStyle='#14211f';ctx.lineWidth=1.4;ctx.fill();ctx.stroke();
   ctx.fillStyle='#1b2a2d';ctx.font='600 10px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(String(city.length),0,.5);
   ctx.restore();
   hit.push({x,y,rec,label:'Veirnith · '+city.length+' stations'});
 }
 for(const {s,p} of positions)measureMarker(s,...p,s===selected||(selected?.kind==='station'&&selected.name===s.name));
 const zoomed=camera.zoom>=kit.labelZoom;
 for(const {s,p:[x,y]} of positions){
   const prominent=s===selected||selected?.name===s.name||s.kind==='junction';
   if(!prominent&&!zoomed)continue;
   const style={size:prominent?12:10,color:prominent?'#ffe0a9':'#e8e2cc',halo:3.4,force:s===selected,
     font:(prominent?'600 12px':'500 10px')+' "Segoe UI",sans-serif'};
   for(const [dx,dy,align] of [[9,-8,'left'],[-9,-8,'right'],[9,9,'left'],[-9,9,'right']])
     if(geoLabel(s.kind==='junction'?'Shelf junction':s.name,x+dx,y+dy,{...style,align}))break;
 }
}

// The Veirnith survey: the city's own stations at survey scale.
function drawMeasureCity(f){
 const show=flags[layer],visible=measureStations.filter(s=>s.city&&measureVisible(s)&&measureBuilt(s));
 const at=s=>{
   if(measurePeriod==='front'&&s.moveTo&&measureFront>=s.handoff)return measureCityPoint(...s.moveTo);
   return measureKey()||!s.radius?s.city:measureCityPoint(s.rlon,s.rlat);
 };
 {
   for(const s of visible){
     if(!measureLineShown(s.line))continue;
     const parent=measureByName.get(s.via);
     if(parent&&parent.city&&measureVisible(parent)){
       const recovered=measurePeriod==='front'&&measureFront>=s.handoff,held=measureStatus(s)==='held';
       const ink=recovered?measureData.statuses.recovery.color:held?measureData.statuses.held.color:measureLineInk[measureLines[s.line].kind];
       cityLine([at(parent),at(s)],f,'#152328c0',3.4);cityLine([at(parent),at(s)],f,ink,1.6,held?[5,4]:[]);
     }
   }
   // the shelf branch leaves the survey for the junction
   const works=measureByName.get('North works pressure station');
   if(measureLineShown('shelf')&&measureVisible(works)&&measureBuilt(works)){
     const [x,y]=at(works),end=[1600,y-120];
     const recovered=measurePeriod==='front'&&measureFront>=works.handoff;
     const ink=recovered?measureData.statuses.recovery.color:measureLineInk.pressure;
     cityLine([[x,y],end],f,'#152328c0',4.4);cityLine([[x,y],end],f,ink,2.2);
     const a=toScreen(...end,f),b=toScreen(end[0]-40,end[1]+12,f);
     arrow(a[0]-6,a[1],(a[0]-b[0])*.6,(a[1]-b[1])*.6,ink,2);
     const p=toScreen(1470,y-70,f);
     if(width>=475)geoLabel('to the shelf junction · '+measureData.branches.shelfKm+' km of shelf branch',p[0],p[1],{align:'right',size:11,color:'#f2d39c',halo:3.6});
   }
 }
 for(const s of [...visible].sort((p,q)=>(p===selected)-(q===selected))){
   const [x,y]=toScreen(...at(s),f);
   if(show.has('rings')&&s.radius&&!measureKey()){
     const rad=s.radius/CITY_UNIT_KM*f.scale;
     ctx.beginPath();ctx.arc(x,y,rad,0,2*Math.PI);ctx.fillStyle='#f2d9a414';ctx.fill();
     ctx.setLineDash([3,3]);ctx.strokeStyle='#f2d9a4aa';ctx.lineWidth=1;ctx.stroke();ctx.setLineDash([]);
   }
   measureMarker(s,x,y,selected?.name===s.name);
   if(width>=475||selected?.name===s.name)geoLabel(s.name,x+9,y-8,{align:'left',size:selected?.name===s.name?13:11,force:selected?.name===s.name,halo:3.7,color:selected?.name===s.name?'#ffe0a9':'#ece6d2'});
 }
}

// Records for the gazetteer and the register.
function measureGazetteer(){
 if(view==='city')return measureStations.filter(s=>s.city).map(s=>({...s,x:s.city[0],y:s.city[1]}));
 if(view==='innersea'){
   const [west,east,dark,light]=innerSea.bounds;
   return [measureJunction,...measureStations.filter(s=>s.bearing>=west&&s.bearing<=east&&s.altitude>=dark&&s.altitude<=light)];
 }
 return [measureJunction,...measureStations];
}
function measureSelect(rec){
 // a station outside the current reading switches the reading to the author's key
 if(rec.kind==='station'&&!measureVisible(rec)){measureReading='key';}
 if(rec.kind==='junction'&&!measureVisible(rec))measureReading='key';
}

// The side panel.
function measureLegend(){
 const rows=[];
 const visible=measureStations.filter(s=>measureVisible(s)&&measureBuilt(s));
 if(measureColour==='cls'){
   for(const c of measureData.classes)if(visible.some(s=>s.cls===c.id))rows.push(['s',c.color,c.name]);
 }else{
   const seen=new Set(visible.map(measureStatus));
   for(const [id,st] of Object.entries(measureData.statuses))if(seen.has(id))rows.push(['s',st.color,st.label]);
 }
 const shapes={register:['p','#e8e2cc','Municipal register'],keeper:['m','#e8e2cc','Keeper logs'],oren:['s','#e8e2cc','Oren’s survey'],projection:['r','#e8e2cc','Projection only']};
 for(const id of measureReadingSpec().sources)rows.push(shapes[id]);
 if(measureVisible(measureJunction))rows.push(['r','#ffe2a8','Shelf junction']);
 const show=flags[layer];
 if(show.has('mlines')&&measureReadingIndex()>=measureReadingIndex('keeper'))rows.push(['l',measureLineInk.pressure,'Pressure line'],['o',measureLineInk.wire,'Wire']);
 if(show.has('mlines')&&measureKey())rows.push(['d',measureLineInk.acoustic,'Sea relay']);
 if(measureKey()&&show.has('reserve')&&view!=='city'){rows.push(['h','#8fd4f2','Shelf reserve · confined aquifer']);const seep=measureSeepState();rows.push(['l',seep.color,seep.label]);}
 if(show.has('rings')&&!measureKey())rows.push(['r','#f2d9a4','Uncertainty of the record']);
 return rows;
}
function measureRealm(s){const r=atlas.realms[s.realm];return r?r[0]:''}
function measureChips(box,items){
 const chips=document.createElement('div');chips.className='chiprow';
 for(const item of items)if(item)addText(chips,'span',item);
 box.append(chips);
}
function measureStatusLine(box,s){
 const st=measureData.statuses[measureStatus(s)],row=addText(box,'p','','meta measure-status');
 const dot=document.createElement('i');dot.style.background=st.color;row.append(dot,document.createTextNode(st.label+' · '+measureData.periods.find(p=>p.id===measurePeriod).name.toLowerCase()));
}
function measureCard(box,rec){
 if(rec.kind==='cluster'){
   addText(box,'div','Measure · Veirnith','eyebrow');
   addText(box,'h2','The city’s stations');
   const city=measureStations.filter(s=>s.city&&measureVisible(s)&&measureBuilt(s));
   addText(box,'p',city.length+' stations stand inside the 96 × 60 km city survey. Zoom in to separate them, or open the survey.');
   const list=addText(box,'ul','','corridor-stops');
   for(const s of city){
     const item=addText(list,'li',''),button=addText(item,'button','No. '+s.no+' · '+s.name);button.type='button';
     button.onclick=()=>{setView('city');setLayer('measure');locate({...s,x:s.city[0],y:s.city[1]},true);};addText(item,'small',measureSources[s.source].name+' · '+measureData.statuses[measureStatus(s)].label);
   }
   const open=addText(box,'button','Open the Veirnith survey','action');open.type='button';
   open.onclick=()=>{setView('city');setLayer('measure');};
   return;
 }
 const s=rec.kind==='station'?measureByName.get(rec.name):measureJunction;
 if(s.kind==='junction'){
   addText(box,'div','Measure · control junction','eyebrow');
   addText(box,'h2',s.name);
   addText(box,'p',measureKey()?'Under '+s.water.toLocaleString('en')+' m of water · galleries about '+s.depth.toLocaleString('en')+' m down':'Read from the projection · good to about ±'+s.radius+' km','meta');
   addText(box,'p',s.text);
   if(measureKey()){
     addText(box,'p',s.key,'measure-key');
     measureChips(box,['shelf branch '+measureData.branches.shelfKm+' km','coast branch '+measureData.branches.coastKm.toLocaleString('en')+' km','reserve about '+measureData.reserve.km2.toLocaleString('en')+' km²']);
   }
   measureRegisterButton(box);
   return;
 }
 addText(box,'div','Measure station no. '+s.no+' · '+measureClasses[s.cls].name,'eyebrow');
 addText(box,'h2',s.name);
 const [lo,la]=measurePosition(s);
 addText(box,'p',coords(lo,la)+' · '+s.place+(measureRealm(s)&&measureRealm(s)!==s.where?', '+measureRealm(s):''),'meta');
 measureStatusLine(box,s);
 addText(box,'p',s.text);
 if(measureKey()&&s.key)addText(box,'p',s.key,'measure-key');
 const source=measureSources[s.source];
 addText(box,'p',source.name+(s.radius&&!measureKey()?' · position good to about ±'+s.radius+' km':''),'meta');
 addText(box,'p',source.text,'small');
 measureChips(box,[measureLines[s.line].name,measureData.founded[s.founded],s.t+' °C',...starChips(s).slice(0,1),
   s.junctionKm!=null&&measureKey()?s.junctionKm.toLocaleString('en')+' km from the junction':null,
   measurePeriod==='front'||measureKey()?'recovery step '+s.handoffRank+' of 38':null]);
 if(s.city&&view!=='city'){
   const open=addText(box,'button','Show under Veirnith','action');open.type='button';
   open.onclick=()=>{setView('city');setLayer('measure');locate({...s,x:s.city[0],y:s.city[1]},true);};
 }
 measureRegisterButton(box);
}
function measureRegisterButton(box){
 const b=addText(box,'button','Station register','gaz census-link measure-register-link');b.type='button';b.onclick=openMeasureRegister;
}
function measureOverview(box){
 const reading=measureReadingSpec(),period=measureData.periods.find(p=>p.id===measurePeriod);
 addText(box,'div','Hidden layer · '+reading.name,'eyebrow');
 addText(box,'h2','The Measure');
 addText(box,'p',reading.text);
 addText(box,'p',period.name+' · '+period.date,'meta');
 addText(box,'p',period.text);
 const visible=measureStations.filter(s=>measureVisible(s));
 const counts={};for(const s of visible)counts[measureStatus(s)]=(counts[measureStatus(s)]||0)+1;
 measureChips(box,[visible.length+' of 38 stations',...Object.entries(counts).map(([k,n])=>n+' '+measureData.statuses[k].label.toLowerCase())]);
 if(measureKey()){
   const sw=measureData.swing,down=measureData.downstream;
   addText(box,'p','At Veirnith’s bearing the 590-year swing moves the belt only about ±'+sw.degrees.toFixed(1)+'° ('+sw.km+' km). The deep change moves it '+sw.deepChange.join('–')+'° ('+sw.deepChangeKm.join('–')+' km). Comparing the belt references at the hinges and both arcs is how the Measure told the two apart.','small');
   addText(box,'p','The coast branch served '+down.settlements.length+' settlements on the cold coast, '+peopleLabel(down.residents)+' residents today, along '+measureData.seepage.km.toLocaleString('en')+' km of seeps.','small');
   measureReserveChart(box);
 }
 measureRegisterButton(box);
}
// Schematic after the planetary projection: local indicators recover while the
// external reserve falls to zero about 650 years before the present.
function measureReserveChart(box){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 260 118');svg.setAttribute('class','measure-chart');svg.setAttribute('role','img');
 svg.setAttribute('aria-label','Schematic: local indicators recover after the adaptation program while the shelf reserve falls, reaching zero about 650 years ago.');
 const X=y=>14+(2100-y)/2100*232,Y=v=>18+(1-v)*70;
 const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(text)n.textContent=text;svg.append(n);return n};
 add('line',{x1:14,x2:246,y1:Y(0),y2:Y(0),stroke:'#5d7276','stroke-width':.8});
 add('line',{x1:X(650),x2:X(650),y1:12,y2:94,stroke:'#f0a86b','stroke-dasharray':'3 3','stroke-width':1});
 add('text',{x:X(650)+3,y:14,fill:'#f0a86b','font-size':8},'reserve at zero · override');
 const reserve=[[2100,.92],[1850,.9],[1500,.62],[1000,.3],[650,0],[300,-.12],[0,-.22]];
 const local=[[2100,.78],[1900,.52],[1700,.72],[1300,.86],[650,.88],[200,.86],[60,.74],[0,.5]];
 const path=pts=>pts.map(([y,v],i)=>(i?'L':'M')+X(y).toFixed(1)+' '+Y(v).toFixed(1)).join(' ');
 add('path',{d:path(reserve),fill:'none',stroke:'#5aa9d6','stroke-width':2});
 add('path',{d:path(local),fill:'none',stroke:'#a6e3c4','stroke-width':2});
 add('text',{x:16,y:Y(.92)-4,fill:'#8fc9ec','font-size':8},'shelf reserve');
 add('text',{x:X(1300),y:Y(.86)-5,fill:'#a6e3c4','font-size':8},'local indicators');
 for(const [y,t] of [[2100,'2,100'],[650,'650'],[0,'now']])add('text',{x:X(y),y:108,fill:'#9fb0ad','font-size':8,'text-anchor':y===2100?'start':y===0?'end':'middle'},t);
 add('text',{x:130,y:117,fill:'#71858a','font-size':7,'text-anchor':'middle'},'years before the story · schematic; only the marked dates are canon');
 box.append(svg);
}

// Controls in the side panel.
function updateMeasureControls(){
 const panel=byId('measure-control');
 panel.hidden=!measureLayerActive();
 if(panel.hidden){measurePlaying=false;return;}
 const reading=byId('measure-reading'),period=byId('measure-period');
 reading.replaceChildren(...measureData.readings.map(r=>new Option(r.name,r.id)));reading.value=measureReading;
 period.replaceChildren(...measureData.periods.map(p=>new Option(p.name+' · '+p.date,p.id)));period.value=measurePeriod;
 reading.onchange=()=>{measureReading=reading.value;if(selected&&selected.kind!=='cluster'&&!measureVisible(selected))selected=null;updateModes();schedule();reading.focus();};
 period.onchange=()=>{measurePeriod=period.value;measureFront=measurePeriod==='front'?Math.min(measureFront,1):1;updateModes();schedule();period.focus();};
 for(const b of document.querySelectorAll('[data-measure-colour]')){
   b.setAttribute('aria-pressed',String(b.dataset.measureColour===measureColour));
   b.onclick=()=>{measureColour=b.dataset.measureColour;updateModes();schedule();};
 }
 const front=byId('measure-front');front.hidden=measurePeriod!=='front';
 const range=byId('measure-front-range'),play=byId('measure-play');
 range.value=String(Math.round(measureFront*100));
 range.oninput=()=>{measureFront=Number(range.value)/100;measurePlaying=false;play.textContent='Play the sequence';updateLegend();updateInspector();schedule();};
 play.textContent=measurePlaying?'Pause':'Play the sequence';
 play.onclick=()=>{measurePlaying=!measurePlaying;if(measurePlaying&&measureFront>=1)measureFront=0;play.textContent=measurePlaying?'Pause':'Play the sequence';if(measurePlaying)stepMeasure();};
 byId('open-measure').onclick=openMeasureRegister;
}
function stepMeasure(){
 if(!measurePlaying||!measureLayerActive()||measurePeriod!=='front'){measurePlaying=false;return}
 measureFront=Math.min(1,measureFront+.004);
 const range=byId('measure-front-range');if(range)range.value=String(Math.round(measureFront*100));
 if(measureFront>=1){measurePlaying=false;byId('measure-play').textContent='Play the sequence';}
 updateLegend();updateInspector();schedule();
 if(measurePlaying)setTimeout(()=>requestAnimationFrame(stepMeasure),45);
}

// The station register: all 38, in the reading's order.
function openMeasureRegister(){
 const dialog=byId('measure-register'),rows=byId('measure-rows');
 byId('measure-register-note').textContent=measureReadingSpec().name+' · '+measureData.periods.find(p=>p.id===measurePeriod).name+'. Stations outside the reading are greyed; select one to see it in the author’s key.';
 rows.replaceChildren();
 const sorted=[...measureStations].sort((a,b)=>a.no-b.no);
 for(const s of sorted){
   const row=rows.insertRow();if(!measureVisible(s))row.className='measure-hidden';
   const name=row.insertCell(),btn=addText(name,'button',s.name,'census-place');btn.type='button';
   btn.onclick=()=>{dialog.close();measureSelect(s);if(view==='city'&&!s.city)setView('planet');if(view==='planet'&&layer!=='measure')setLayer('measure');if(view==='innersea'&&layer!=='inner-sea-measure')setLayer('inner-sea-measure');updateModes();locate(view==='city'?{...s,x:s.city[0],y:s.city[1]}:s,true);};
   const no=document.createElement('small');no.textContent='No. '+s.no;name.prepend(no);
   addText(row.insertCell(),'span',measureClasses[s.cls].name);
   addText(row.insertCell(),'span',measureSources[s.source].short);
   addText(row.insertCell(),'span',s.where+(measureRealm(s)&&measureRealm(s)!==s.where?' · '+measureRealm(s):''));
   const st=measureData.statuses[measureStatus(s)],cell=row.insertCell(),dot=document.createElement('i');
   dot.className='census-swatch';dot.style.background=st.color;cell.append(dot,document.createTextNode(st.label));
   addText(row.insertCell(),'span',String(s.handoffRank));
 }
 if(!dialog.open)dialog.showModal();
}
