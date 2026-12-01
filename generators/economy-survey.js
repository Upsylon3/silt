/* The economy: food, freight, energy and works, after Silt.md, "Economy and trade",
   and generators/economy.py. Quantities are per Earth year, as in the reference PDF. */

const econ=atlas.economy;
const economyModes=[['freight','Freight'],['food','Food and farming'],['energy','Energy'],['works','Resources and works']];
let economyMode='freight',economyCommodity='';
const commodityById=Object.fromEntries(econ.commodities.map(c=>[c.id,c]));
const sourceById=Object.fromEntries(econ.sources.map(s=>[s.id,s]));
const economyEdges=econ.edges.map((e,i)=>({...e,kind:'freight-edge',i}));
const economyMarkets=new Map(atlas.sites.map((s,i)=>[s.name,econ.markets[i]]));
const economyPorts=new Map(econ.ports.map(p=>[p.site,p.total]));
const modeNames={rail:'Rail',shipping:'Sea route',ice:'Ice line',road:'Pass road',local:'Local road or boat'};
const fmtMt=v=>(Math.abs(v)>=10?Math.round(Math.abs(v)):Math.abs(v)>=1?Math.abs(v).toFixed(1):Math.abs(v).toFixed(2))+' Mt';
const fmtGW=v=>(v>=10?Math.round(v):v.toFixed(1))+' GW';

function economyBase(){return economyMode==='food'?'economy-food':economyMode==='energy'?'economy-energy':'relief'}
function economySiteVisible(r){
 if(!flags.resources.has('sites'))return false;
 if(economyMode==='food')return r.kind==='food'||r.kind==='fish';
 if(economyMode==='energy')return r.kind==='energy'||r.kind==='fuel';
 if(economyMode==='freight')return false;
 return true;
}
function edgeValue(e){return economyCommodity?Math.abs(e.flows[economyCommodity]):e.total}
function edgeLead(e){
 if(economyCommodity)return economyCommodity;
 return Object.entries(e.flows).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))[0][0];
}

// Freight: every line drawn by what it carries; arrows follow the lead commodity.
function drawFreight(f){
 const show=flags.resources;
 if(show.has('districts')){
   for(const d of econ.districts)for(const ring of d.outline){
     const pts=ring.map(p=>worldPoint(...p,f));
     if(pts.some((p,i)=>i&&Math.abs(p[0]-pts[i-1][0])>WORLD_W*f.scale/2))continue;
     ctx.save();ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
     ctx.fillStyle='#c9e39a2e';ctx.fill();ctx.clip();
     const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
     ctx.beginPath();for(let k=x0-(y1-y0);k<x1;k+=6){ctx.moveTo(k,y1);ctx.lineTo(k+(y1-y0),y0);}
     ctx.strokeStyle='#e3f2b866';ctx.lineWidth=1;ctx.stroke();ctx.restore();
     ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
     ctx.setLineDash([4,3]);ctx.strokeStyle='#d8eeaa';ctx.lineWidth=1.1;ctx.stroke();ctx.setLineDash([]);
   }
 }
 if(!show.has('freight')||(economyMode!=='freight'&&economyMode!=='works'))return;
 const sorted=[...economyEdges].sort((a,b)=>edgeValue(a)-edgeValue(b));
 for(const e of sorted){
   const v=edgeValue(e);if(v<.05)continue;
   const w=Math.min(9,.7+1.25*Math.sqrt(v))*(camera.zoom>2?1.25:1);
   const lead=edgeLead(e),ink=commodityById[lead].color;
   const dash=e.mode==='shipping'?[7,4]:e.mode==='ice'?[3,3]:e.mode==='local'?[2,3]:[];
   line(e.points,f,'#13222acc',w+2.4,dash);
   line(e.points,f,ink+(selected===e||selected?.i===e.i?'ff':'d8'),w,dash);
   // an arrow at the middle, pointing the way the lead commodity moves
   const mid=Math.floor(e.points.length/2),a=e.points[Math.max(0,mid-1)],b=e.points[Math.min(e.points.length-1,mid+1)];
   const [ax,ay]=worldPoint(...a,f),[bx,by]=worldPoint(...b,f);
   if(Math.abs(bx-ax)>WORLD_W*f.scale/3)continue;
   const sign=Math.sign(e.flows[lead])||1,dx=(bx-ax)*sign,dy=(by-ay)*sign,len=Math.hypot(dx,dy);
   const mx=(ax+bx)/2,my=(ay+by)/2;
   if(len>.5&&v>=.4&&mx>0&&mx<width&&my>0&&my<height)arrow(mx+dx/len*5,my+dy/len*5,dx/len*(8+w),dy/len*(8+w),'#f6efd8',1.1);
   if(mx>0&&mx<width&&my>0&&my<height)hit.push({x:mx,y:my,rec:e,label:e.name+' · '+fmtMt(v)+(economyCommodity?' of '+commodityById[economyCommodity].name.toLowerCase():'')});
 }
}
function drawPorts(f){
 if(!flags.resources.has('ports')||economyMode!=='freight')return;
 for(const p of econ.ports){
   const s=sitesByName.get(p.site);if(!s)continue;
   const [x,y]=worldPoint(s.lon,s.lat,f),r=2.5+1.4*Math.sqrt(p.total);
   if(x<-r||x>width+r||y<-r||y>height+r)continue;
   ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle='#8fd3e622';ctx.fill();ctx.lineWidth=1.4;ctx.strokeStyle='#bfe9f2cc';ctx.stroke();
 }
}

// Cards
function economyCard(box,site){
 const m=economyMarkets.get(site.name);if(!m)return;
 addText(box,'p','Market area · '+peopleLabel(m.pop)+' people','meta');
 const table=document.createElement('table');table.className='economy-table';
 const head=table.insertRow();for(const t of ['','Made','Needed','Net'])addText(head,'th',t);
 for(const c of econ.commodities){
   const p=m.produced[c.id],n=m.needed[c.id];if(p<.005&&n<.005)continue;
   const row=table.insertRow(),net=p-n;
   const name=addText(row,'th','');const dot=document.createElement('i');dot.style.background=c.color;name.append(dot,document.createTextNode(c.name));
   addText(row,'td',fmtMt(p));addText(row,'td',fmtMt(n));
   addText(row,'td',(Math.abs(net)<.005?'even':(net>0?'+':'−')+fmtMt(net)),net>0?'surplus':net<0?'deficit':'');
 }
 box.append(table);
 addText(box,'p','Energy · '+fmtGW(m.demandGW)+' · '+(m.watts/1000).toFixed(1)+' kW a person','meta');
 economyMixBar(box,m.energy);
 const diet=m.diet;
 addText(box,'p','Diet · grain '+Math.round(diet.seed*100)+'%, dark beds '+Math.round(diet.dark*100)+'%, catch '+Math.round(diet.aquatic*100)+'%, oils and fresh growth '+Math.round(econ.parameters.freshShare*100)+'%','small');
 const port=economyPorts.get(site.name);
 if(port)addText(box,'p','Port · about '+fmtMt(port)+' a year over the sea routes','small');
 const bio=econ.biotech.find(b=>b.site===site.name);
 if(bio)addText(box,'p',bio.name+'. '+bio.text,'small');
}
function economyMixBar(box,energy){
 const bar=document.createElement('div');bar.className='mix-bar';
 const total=Object.values(energy).reduce((a,b)=>a+b,0)||1;
 for(const s of econ.sources){
   const v=energy[s.id];if(v<=0)continue;
   const seg=document.createElement('span');seg.style.flex=String(v);seg.style.background=s.color;seg.title=s.name+' · '+fmtGW(v)+' · '+Math.round(v/total*100)+'%';
   bar.append(seg);
 }
 box.append(bar);
 const key=document.createElement('div');key.className='mix-key';
 for(const s of econ.sources){const v=energy[s.id];if(v<=0)continue;const k=addText(key,'span','');const dot=document.createElement('i');dot.style.background=s.color;k.append(dot,document.createTextNode(s.name+' '+Math.round(v/total*100)+'%'));}
 box.append(key);
}
function economyRecordCard(box,rec){
 if(resourceNames[rec.kind]&&rec.source){
   const src=rec.kind==='energy'?sourceById[rec.source]?.name:null;
   addText(box,'div',resourceNames[rec.kind]+(src?' · '+src.toLowerCase():''),'eyebrow');
   addText(box,'h2',rec.name);
   addText(box,'p',coords(rec.lon,rec.lat)+(rec.site?' · market of '+rec.site:''),'meta');
   addText(box,'p',rec.text);
   if(rec.site){const s=sitesByName.get(rec.site),btn=addText(box,'button','See the market of '+rec.site,'action');btn.type='button';btn.onclick=()=>locate(s,true);}
   return true;
 }
 if(rec.kind==='freight-edge'){
   addText(box,'div',modeNames[rec.mode]+' · freight','eyebrow');addText(box,'h2',rec.name);
   addText(box,'p',rec.km.toLocaleString('en')+' km · '+fmtMt(rec.total)+' a year','meta');
   if(rec.text)addText(box,'p',rec.text);
   const list=addText(box,'ul','','corridor-stops');
   for(const c of econ.commodities){
     const v=rec.flows[c.id];if(Math.abs(v)<.01)continue;
     const item=addText(list,'li','');const from=v>0?rec.a:rec.b,to=v>0?rec.b:rec.a;
     addText(item,'span',c.name+' · '+fmtMt(v));addText(item,'small',from+' → '+to);
   }
   const corr=econ.corridors.filter(c=>c.legs.some(l=>l.name===rec.name||l.name===rec.b+' · '+rec.a));
   for(const c of corr)addText(box,'p','Part of the '+c.name,'small');
   return true;
 }
 return false;
}
function economyOverview(box){
 const w=econ.world;
 addText(box,'div','Economic survey · '+economyModes.find(m=>m[0]===economyMode)[1],'eyebrow');
 addText(box,'h2','Economy and trade');
 const text={
   freight:'Surpluses move to deficits by the cheapest route over rail, sea, ice lines and pass roads. Line width shows tonnes a year; colour shows what leads; arrows show which way it moves. Fuel, ore and manufactures are the heaviest flows, and organic feedstock moves darkward to the dark beds.',
   food:'Green marks ground that grows more grain than its people eat, red ground that eats more than it grows. The seed staple needs the low star, warmth and water; the dark beds need none of the light and live on organic matter shipped in.',
   energy:'Colour shows the source that leads each market. Starlight never sets on the lightward benches, the lightward wind is strongest across the belt and at the ice margins, and fuel from buried organic beds covers the rest.',
   works:'Fishing grounds, salt works, mines, fuel fields, power works, manufacturing towns and biotechnology centres, sized by what the model gives them.'}[economyMode];
 addText(box,'p',text);
 measureChips(box,[peopleLabel(w.population)+' people',Math.round(w.foodPJ)+' PJ of food',w.grainMt+' Mt grain',w.catchMt+' Mt catch',w.feedstockMt+' Mt feedstock',w.energyGW+' GW',Math.round(w.freightGtkm).toLocaleString('en')+' bn t-km']);
 if(economyMode==='energy'){addText(box,'p','World energy mix','meta');economyMixBar(box,w.mix);}
 if(economyMode==='freight'){
   const list=addText(box,'ul','','corridor-stops');
   for(const c of [...econ.corridors].sort((a,b)=>b.busiest.total-a.busiest.total)){
     const item=addText(list,'li','');addText(item,'span',c.name);addText(item,'small','busiest leg '+c.busiest.name+' · '+fmtMt(c.busiest.total));
   }
 }
 const b=addText(box,'button','Economic register','gaz census-link measure-register-link');b.type='button';b.onclick=openEconomyRegister;
}

// Side-panel controls
function updateEconomyControls(){
 const panel=byId('economy-control'),on=view==='planet'&&layer==='resources';
 panel.hidden=!on;if(!on)return;
 const mode=byId('economy-mode'),com=byId('economy-commodity');
 mode.replaceChildren(...economyModes.map(([k,n])=>new Option(n,k)));mode.value=economyMode;
 mode.onchange=()=>{economyMode=mode.value;if(selected&&selected.kind==='freight-edge'&&economyMode!=='freight')selected=null;updateModes();schedule();mode.focus();};
 com.replaceChildren(new Option('All freight',''),...econ.commodities.map(c=>new Option(c.name,c.id)));com.value=economyCommodity;
 byId('economy-commodity-row').hidden=economyMode!=='freight';
 com.onchange=()=>{economyCommodity=com.value;updateLegend();updateInspector();schedule();com.focus();};
 byId('open-economy').onclick=openEconomyRegister;
}
function economyLegend(){
 const rows=[];
 if(economyMode==='food')rows.push(['s','#78c470','Grows more grain than it eats'],['s','#ded6ac','About even'],['s','#d66e52','Eats more than it grows'],['h','#d8eeaa','Irrigation district']);
 if(economyMode==='energy')for(const s of econ.sources)rows.push(['s',s.color,s.name+' leads']);
 if(economyMode==='freight'){
   for(const c of econ.commodities)if(!economyCommodity||economyCommodity===c.id)rows.push(['l',c.color,c.name]);
   rows.push(['d','#d9d4be','Sea route'],['r','#bfe9f2','Port · throughput']);
 }
 if(economyMode==='works'||economyMode==='food'||economyMode==='energy'){
   const kinds=economyMode==='works'?Object.keys(resourceNames):economyMode==='food'?['food','fish']:['energy','fuel'];
   for(const k of kinds)rows.push(['p',resourceColors[k],resourceNames[k]]);
 }
 return withCrops(rows);
}

// The register: states, commodities, corridors and ports.
let economyTab='states';
function openEconomyRegister(){
 const dialog=byId('economy-register');
 for(const b of document.querySelectorAll('[data-economy-tab]')){
   b.setAttribute('aria-pressed',String(b.dataset.economyTab===economyTab));
   b.onclick=()=>{economyTab=b.dataset.economyTab;openEconomyRegister();};
 }
 const head=byId('economy-head'),rows=byId('economy-rows');head.replaceChildren();rows.replaceChildren();
 const th=(r,t)=>{const c=addText(r,'th',t);c.scope='col';return c};
 const hr=head.insertRow();
 const note=byId('economy-note');
 if(economyTab==='states'){
   note.textContent='Each state’s markets: what they make against what their people need, in million tonnes a year. A plus means the state ships the surplus; a minus, that it buys.';
   for(const t of ['State','People',...econ.commodities.map(c=>c.name),'Energy'])th(hr,t);
   for(const s of [...econ.states].sort((a,b)=>b.pop-a.pop)){
     const r=rows.insertRow();addText(r,'th',atlas.realms[s.realm][0]);addText(r,'td',peopleLabel(s.pop));
     for(const c of econ.commodities){const net=s.produced[c.id]-s.needed[c.id];const cell=addText(r,'td',(net>=0?'+':'−')+Math.abs(net).toFixed(net>-10&&net<10?1:0));cell.className=net>0.05?'surplus':net<-0.05?'deficit':'';cell.title=c.name+': makes '+s.produced[c.id].toFixed(2)+', needs '+s.needed[c.id].toFixed(2)+' Mt';}
     const lead=Object.entries(s.energy).sort((a,b)=>b[1]-a[1])[0];addText(r,'td',fmtGW(s.demandGW)+' · '+sourceById[lead[0]].name.toLowerCase());
   }
 }else if(economyTab==='commodities'){
   note.textContent='World totals for one Earth year, how much of each crosses a market boundary, and the leading producers.';
   for(const t of ['Commodity','World','Traded','Leading producers'])th(hr,t);
   const w=econ.world,tot={grain:w.grainMt,feedstock:w.feedstockMt,catch:w.catchMt,salt:w.saltMt,ore:w.oreMt,fuel:w.fuelMt,goods:w.goodsMt};
   for(const c of econ.commodities){
     const r=rows.insertRow();const name=addText(r,'th','');const dot=document.createElement('i');dot.className='census-swatch';dot.style.background=c.color;name.append(dot,document.createTextNode(c.name));
     addText(r,'td',tot[c.id]+' Mt');addText(r,'td',w.tradedMt[c.id]+' Mt');
     const top=atlas.sites.map((s,i)=>[s.name,econ.markets[i].produced[c.id]]).sort((a,b)=>b[1]-a[1]).slice(0,3);
     addText(r,'td',top.map(([n,v])=>n+' '+fmtMt(v)).join(', '));
   }
 }else if(economyTab==='corridors'){
   note.textContent='The six named corridors: tonnes a year on each leg, and the freight work of the whole corridor in billion tonne-kilometres.';
   for(const t of ['Corridor','Leg','Mode','km','Mt a year','Leads'])th(hr,t);
   for(const c of econ.corridors)for(const [k,l] of c.legs.entries()){
     const r=rows.insertRow();addText(r,'th',k?'':c.name+' · '+c.tkm+' bn t-km');addText(r,'td',l.name+(l.branch?' (branch)':''));addText(r,'td',modeNames[l.mode]||l.mode);
     addText(r,'td',l.km.toLocaleString('en'));addText(r,'td',l.total.toFixed(1));
     const lead=Object.entries(l.flows).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))[0];
     addText(r,'td',lead&&Math.abs(lead[1])>.01?commodityById[lead[0]].name+' '+(lead[1]>0?'→':'←'):'—');
   }
 }else{
   note.textContent='The busiest ports by tonnes a year over the sea routes, loaded and landed together.';
   for(const t of ['Port','State','Mt a year'])th(hr,t);
   for(const p of econ.ports){const s=sitesByName.get(p.site),r=rows.insertRow();const b=addText(addText(r,'th',''),'button',p.site,'census-place');b.type='button';b.onclick=()=>{dialog.close();if(layer!=='resources')setLayer('resources');locate(s,true);};addText(r,'td',atlas.realms[s.realm][0]);addText(r,'td',p.total.toFixed(1));}
 }
 if(!dialog.open)dialog.showModal();
}
