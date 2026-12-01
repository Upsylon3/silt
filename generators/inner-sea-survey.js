/* Regional chart of the Inner Sea and its metropolitan districts. */

const innerSeaInk = {
  civic:'#f1bd84', housing:'#deb891', works:'#c98b68', water:'#8ed3cd',
  river:'#83cbd2', railway:'#e4c291', boat:'#a6dfdf', survey:'#c2b09b',
};
const innerSeaDistricts=innerSea.metros.flatMap(metro=>metro.built.map(ward=>({
  name:ward.name,kind:'district',use:ward.kind,regionDistrict:true,
  lon:ward.center[0],lat:ward.center[1],metro:metro.id,anchor:ward.anchor,text:ward.text,
})));

function innerSeaLimits() {
  const [west,east,dark,light] = innerSea.bounds;
  return {
    left:project(...fromStellar(west,0))[0],
    right:project(...fromStellar(east,0))[0],
    top:surveyY(light),
    bottom:surveyY(dark),
  };
}

function innerSeaFrame() {
  const {left,right,top,bottom} = innerSeaLimits();
  // Match horizontal and vertical scale locally at 5° darkward.
  const yRatio = WORLD_W/360/(surveyY(-5.5)-surveyY(-4.5));
  const padding = width<540?24:56;
  const scale = Math.max(.05,Math.min((width-padding)/(right-left),(height-padding)/((bottom-top)*yRatio)));
  const sx=scale*camera.zoom,sy=sx*yRatio;
  return {x:width/2-(left+right)*sx/2+camera.dx,y:height/2-(top+bottom)*sy/2+camera.dy,
    sx,sy,scale:sx,w:WORLD_W,h:WORLD_H};
}

function innerSeaPoint(lon,lat,f) {
  const [x,y] = project(lon,lat);
  return [f.x+x*f.sx,f.y+y*f.sy];
}

function innerSeaUnproject(x,y,f) {
  return inverse((x-f.x)/f.sx,(y-f.y)/f.sy);
}

function getInnerSeaMetro() {
  return innerSea.metros.find(metro=>metro.id===innerSeaMetro);
}

function fitInnerSeaMetro() {
  camera={zoom:1,dx:0,dy:0};
  const metro=getInnerSeaMetro();
  if(metro){
    const f=innerSeaFrame();
    const positions=metro.extent.map(p=>innerSeaPoint(...p,f));
    const xs=positions.map(p=>p[0]),ys=positions.map(p=>p[1]);
    const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
    const zoom=Math.min(15, Math.max(1.6, Math.min(width*.75/(right-left),height*.68/(bottom-top))));
    camera={zoom,dx:(width/2-(left+right)/2)*zoom,dy:(height/2-(top+bottom)/2)*zoom};
  }
  pointer=null;schedule();
}

function focusInnerSeaSite(rec) {
  const f=innerSeaFrame();
  const [x,y]=innerSeaPoint(rec.lon,rec.lat,f);
  camera.dx+=width/2-x;
  camera.dy+=height/2-y;
}

function innerSeaRegionalSites() {
  return innerSeaPeriod>=2?innerSea.settlements.map(name=>sitesByName.get(name)):
    Object.entries(innerSea.places).filter(([,record])=>record.phase<=innerSeaPeriod)
      .map(([name])=>sitesByName.get(name));
}

function innerSeaDistrictRecords() {
  return layer==='inner-sea-metros'&&innerSeaMetro?
    innerSeaDistricts.filter(record=>record.metro===innerSeaMetro):[];
}

function innerSeaLegend() {
  if(layer==='inner-sea-journeys')return innerSeaJourneyLegend();
  if(innerSeaPeriod===0)return [['p','#b5e8e2','Early gathering place']];
  if(innerSeaPeriod===1)return [['p','#b5e8e2','Historic place'],
    ['d',innerSeaInk.railway,'Pilgrimage approach'],['d',innerSeaInk.boat,'Water crossing']];
  const rows=[['p','#f1d8a5','Named settlement'],['l',innerSeaInk.railway,'Rail'],
    ['d',innerSeaInk.boat,'Ferry'],['s','#c7ece6','Berth']];
  if(flags[layer].has('urban')){
    rows.push(['s',innerSeaInk.housing,'Built-up district']);
    if(layer==='inner-sea-metros')rows.push(['d',innerSeaInk.survey,'Survey window']);
  }
  return rows;
}

function renderInnerSeaMetro(box,metro) {
  addText(box,'div','Metropolitan survey','eyebrow');
  addText(box,'h2',metro.name);
  addText(box,'p',peopleLabel(metro.residents)+' in the named places shown','meta');
  addText(box,'p',metro.description);
  const list=document.createElement('ul');list.className='corridor-stops';box.append(list);
  for(const name of metro.anchors){
    const site=sitesByName.get(name),item=document.createElement('li');list.append(item);
    const button=addText(item,'button',name);button.type='button';
    button.onclick=()=>locate(site,true);
    addText(item,'small',peopleLabel(site.residents)+' residents');
  }
  const districts=addText(box,'details','');
  addText(districts,'summary',metro.built.length+' districts and worksites');
  const districtList=addText(districts,'ul','','corridor-stops');
  for(const record of innerSeaDistrictRecords()){
    const item=addText(districtList,'li',''),button=addText(item,'button',record.name);
    button.type='button';
    button.onclick=()=>locate(record,true);
  }
  if(metro.id==='veirnith'){
    const button=addText(box,'button','Open Veirnith city survey','action');
    button.type='button';button.onclick=()=>setView('city');
  }
}

function renderInnerSeaDistrict(box,record) {
  const metro=innerSea.metros.find(item=>item.id===record.metro);
  const type={civic:'Civic and market district',housing:'Residential district',works:'Freight and utility works',water:'Water infrastructure'};
  addText(box,'div',type[record.use],'eyebrow');
  addText(box,'h2',record.name);
  addText(box,'p',record.anchor+' · '+metro.name,'meta');
  addText(box,'p',record.text);
  const back=addText(box,'button','See the metropolitan survey','action');
  back.type='button';
  back.onclick=()=>{selected=null;refreshGazetteer();updateInspector();fitInnerSeaMetro();};
}

function innerSeaTrace(points,f,color,thickness,dash=[]) {
  const coords=points.map(p=>innerSeaPoint(...p,f));
  if(coords.length<2)return;
  ctx.beginPath();ctx.moveTo(...coords[0]);
  for(const p of coords.slice(1))ctx.lineTo(...p);
  ctx.strokeStyle=color;ctx.lineWidth=thickness;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([]);
}

function drawInnerSeaBerth(dock,f){
  const [x,y]=innerSeaPoint(...dock,f);
  ctx.fillStyle='#c7ece6';ctx.fillRect(x-2.3,y-2.3,4.6,4.6);
  ctx.strokeStyle='#23383a';ctx.lineWidth=1;ctx.strokeRect(x-2.3,y-2.3,4.6,4.6);
}

function drawInnerSeaNetwork(f,modern) {
  const routes=modern?innerSea.routes:innerSea.pilgrimage;
  const berth=new Set();
  for(const route of routes){
    const sea=route.mode==='sea';
    const color=sea?innerSeaInk.boat:innerSeaInk.railway;
    const dash=sea?[7,5]:modern?[]:[3,5];
    innerSeaTrace(route.points,f,'#26363b',3.7,dash);
    innerSeaTrace(route.points,f,color,modern?1.32:1.55,dash);
    for(const approach of route.approaches||[]) innerSeaTrace(approach,f,'#c5c4a5',.85,[2,3]);
    for(const dock of route.docks||[]){
      const key=dock.join(',');
      if(berth.has(key))continue;
      berth.add(key);
      drawInnerSeaBerth(dock,f);
    }
  }
}

function drawInnerSeaMetros(f) {
  const active=getInnerSeaMetro();
  const metros=active?[active]:innerSea.metros;
  for(const metro of metros){
    if(layer==='inner-sea-metros'){
      innerSeaTrace([...metro.extent,metro.extent[0]],f,innerSeaInk.survey+'cf',1.5,[7,4]);
    }
    for(const ward of metro.built){
      const color=innerSeaInk[ward.kind];
      polygon(ctx,ward.shape.map(p=>innerSeaPoint(...p,f)),color+'bc','#342a25',.65);
    }
  }
}

function innerSeaChartLabels(f) {
  const [x,y]=innerSeaPoint(23.22,31.14,f);
  geoLabel('INNER SEA',x,y,{size:width<540?10:12,color:'#acccd0',halo:3.5});
  if(camera.zoom>2||width<620)return;
  for(const [text,bearing,altitude] of [['NARETH UPLANDS',44,11],['WESTERN FEEDER VALLEYS',22,6],
    ['KETH MARCHES',41,-8],['OUTER SEA',46,-4]]){
    const point=innerSeaPoint(...fromStellar(bearing,altitude),f);
    geoLabel(text,...point,{size:10,color:'#d8cfb7',halo:4});
  }
}

function innerSeaScale(f) {
  const km=camera.zoom>=5?50:camera.zoom>=2?100:250;
  const distance=km*WORLD_W*f.sx/(2*Math.PI*6200*Math.cos(5*radians));
  const x=24,y=height-25;
  gridline(x,y,x+distance,y,'#d9e1d3');
  gridline(x,y-4,x,y+4,'#d9e1d3');
  gridline(x+distance,y-4,x+distance,y+4,'#d9e1d3');
  geoLabel(km+' km at 5° darkward',x+distance+8,y,{size:10,align:'left',color:'#e7e4d3',halo:4});
  const right=width-103;
  geoLabel('LIGHTWARD ↑',right,22,{size:10,color:'#e1d7b6',halo:4});
}

function labelInnerSeaPlace(site,f,historic) {
  const [x,y]=innerSeaPoint(site.lon,site.lat,f);
  const title=historic?innerSea.places[site.name].landmark:site.name;
  const primary=site===selected||site.kind==='seat';
  const size=primary?13:11;
  const colors={color:primary?'#ffe1ad':'#e9e6d8',size,halo:3.7};
  for(const [dx,dy,align] of [[8,-8,'left'],[-8,-8,'right'],[8,10,'left'],[-8,10,'right'],[0,-17,'center'],[0,16,'center']]){
    const count=labelBoxes.length;
    geoLabel(title,x+dx,y+dy,{...colors,align});
    if(labelBoxes.length>count)return;
  }
}

function drawInnerSeaSurvey(f) {
  const overlays=flags[layer];
  const modern=innerSeaPeriod>=2;
  const trip=layer==='inner-sea-journeys'?activeInnerSeaJourney():null;
  const art=images.relief;
  ctx.fillStyle='#1b333d';ctx.fillRect(0,0,width,height);
  if(art.complete&&art.naturalWidth)ctx.drawImage(art,f.x,f.y,WORLD_W*f.sx,WORLD_H*f.sy);
  ctx.fillStyle='#22394539';ctx.fillRect(0,0,width,height);
  if(overlays.has('shores')){
    const zero=innerSeaPoint(...fromStellar(33,0),f)[1];
    gridline(0,zero,width,zero,'#c9e7d99b',[5,6]);
  }
  if(overlays.has('rivers')){
    for(const river of atlas.river)innerSeaTrace(river,f,innerSeaInk.river+'7c',.75);
    for(const river of atlas.majorRiver)innerSeaTrace(river,f,innerSeaInk.river+'b0',1.25);
  }
  const measuring=layer==='inner-sea-measure';
  if(measuring)drawMeasureUnderlay(f);
  else if(overlays.has('network')&&innerSeaPeriod>0)drawInnerSeaNetwork(f,modern);
  if(modern&&overlays.has('urban')&&!measuring)drawInnerSeaMetros(f);
  if(trip){
    drawInnerSeaJourney(f);
    labelBoxes.push([width-64,7,width-5,124]);
  }
  const journeySites=trip?innerSeaJourneySites(trip):[];
  const places=overlays.has('places')?innerSeaRegionalSites().sort((a,b)=>b.residents-a.residents):[];
  const displayed=[...new Set([selected,...journeySites,...places].filter(site=>site&&!site.regionDistrict&&!['station','junction','cluster'].includes(site.kind)))];
  if(displayed.length){
    for(const site of [...displayed].reverse()){
      const [x,y]=innerSeaPoint(site.lon,site.lat,f);
      marker(site,x,y,site===selected,modern?site.kind:'known');
      if(!modern&&hit.at(-1)?.rec===site)hit.at(-1).label=innerSea.places[site.name].landmark;
    }
    for(const site of displayed)labelInnerSeaPlace(site,f,!modern);
  }
  if(modern&&overlays.has('urban')&&layer==='inner-sea-metros'&&camera.zoom>=3){
    for(const record of innerSeaDistrictRecords()){
      const [x,y]=innerSeaPoint(record.lon,record.lat,f);
      if(x<0||x>width||y<0||y>height)continue;
      const active=selected===record;
      ctx.fillStyle=active?'#ffd5a4':innerSeaInk[record.use];
      ctx.strokeStyle='#292d2d';ctx.lineWidth=1.1;
      ctx.beginPath();ctx.arc(x,y,active?4:2.5,0,Math.PI*2);ctx.fill();ctx.stroke();
      hit.push({x,y,rec:record,label:record.name});
      for(const [dx,dy,align] of [[5,10,'left'],[-5,10,'right'],[5,-9,'left'],[-5,-9,'right']]){
        const count=labelBoxes.length;
        geoLabel(record.name,x+dx,y+dy,{align,size:10,color:'#f4cfa7',halo:3.5});
        if(labelBoxes.length>count)break;
      }
    }
  }
  if(measuring)drawMeasureMarkers(f);
  innerSeaChartLabels(f);
  innerSeaScale(f);
}
