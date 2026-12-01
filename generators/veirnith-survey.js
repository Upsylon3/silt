/* Veirnith: the old city and the vertical section, after Silt.md, "Veirnith", and
   generators/veirnith.py. Survey units are 60 m; x runs east (darkward, toward the
   Sound) and y south. The star stands due west and climbs 4–7° at most. */

const veirnith=atlas.veirnith;
const veirnithEras=Object.fromEntries(veirnith.eras.map(e=>[e.id,e]));
const veirnithWards=new Map(veirnith.wards.map(w=>[w.name,w]));
const landmarkInk={civic:'#f2c98c',learning:'#c7b6ec',market:'#e8b07a',worship:'#d9dcb0',transit:'#e3c995',utility:'#9fd6e4',story:'#ffdf8f'};
const landmarkNames={civic:'Civic and administration',learning:'Learning and archives',market:'Market',worship:'Worship',transit:'Transit',utility:'Water and air',story:'Story place'};
const cityLandmarks=veirnith.landmarks.map(l=>({...l,category:l.kind,kind:'landmark'}));
const cityBridges=veirnith.bridges.map(b=>({...b,kind:'bridge'}));
const cityStops=veirnith.stops.map(s=>({...s,kind:'tramstop'}));
const section=veirnith.section;
const sectionStations=new Map(section.stations.map(s=>[s.key,s]));

function cityOverlays(){
 if(layer==='measure')return cityFlags.slice(0,2).concat([['rings','Uncertainty rings']]);
 if(layer==='core')return cityFlags.concat([['eras','Founding eras'],['routes','Upper routes'],['story','Story places']]);
 if(layer==='section')return [['light','Direct light'],['strata','Earlier cities'],['systems','Water, air and tunnels'],['story','Story places']];
 return cityFlags;
}
function fitCityCore(){
 const c=veirnith.core,zoom=Math.min(1600/(c.x1-c.x0),1000/(c.y1-c.y0))*.96;
 camera={zoom,dx:(800-(c.x0+c.x1)/2)*fitScale()*zoom,dy:(500-(c.y0+c.y1)/2)*fitScale()*zoom};
 clampPan();schedule();
}

// The old city: overlays drawn over the metropolitan survey.
function drawCityCore(f){
 const show=flags[layer];
 if(show.has('eras')){
   for(const w of veirnith.wards){
     const [x,y]=toScreen(w.x,w.y,f),r=w.r*.56*f.scale;
     ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=veirnithEras[w.era].color+'40';ctx.fill();
     ctx.setLineDash([5,4]);ctx.lineWidth=1.6;ctx.strokeStyle=veirnithEras[w.era].color+'cc';ctx.stroke();ctx.setLineDash([]);
   }
 }
 if(show.has('story')){
   const pts=veirnith.flood.points.map(p=>toScreen(...p,f));
   ctx.save();ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
   ctx.fillStyle='#6fb6d846';ctx.fill();ctx.clip();
   const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
   ctx.beginPath();for(let k=x0-(y1-y0);k<x1;k+=8){ctx.moveTo(k,y1);ctx.lineTo(k+(y1-y0),y0);}
   ctx.strokeStyle='#cdeefb55';ctx.lineWidth=1;ctx.stroke();ctx.restore();
   ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();
   ctx.setLineDash([6,4]);ctx.strokeStyle='#a9dcef';ctx.lineWidth=1.4;ctx.stroke();ctx.setLineDash([]);
   const c=toScreen(830,780,f);geoLabel('FLOOD · PLOT STEP 4',c[0],c[1],{size:10,font:'600 10px "Cascadia Mono",monospace',color:'#cdeefb',halo:3.4});
   // The sightline: the star stands due west, so the terrace looks down the valley to the left.
   const s=veirnith.sightline,a=toScreen(...s.start,f),b=toScreen(s.start[0]-s.length,s.start[1],f);
   flatLine(ctx,[a,b],'#2c2a1fd0',4);flatLine(ctx,[a,b],'#ffd98a',1.8,[9,5]);
   const tip=toScreen(Math.max(40,s.start[0]-s.length+30),s.start[1],f);
   geoLabel('sightline to the star · due west',tip[0],tip[1]-12,{align:'left',size:11,color:'#ffe2a3',halo:3.6});
 }
 if(show.has('routes')){
   for(const r of veirnith.upperRoutes){
     cityLine(r.points,f,'#1d2a2ccc',5.2);cityLine(r.points,f,'#f6ecd0',2.6);cityLine(r.points,f,'#7b6a4f',1,[3,3]);
   }
 }
 if(show.has('transit')){
   for(const t of veirnith.tram){
     const p=t.points[Math.floor(t.points.length/2)],[x,y]=toScreen(...p,f);
     geoLabel(t.name,x+8,y+12,{align:'left',size:10,font:'italic 600 10px Georgia,serif',color:'#f2d39c',halo:3.4});
   }
 }
 const recs=[...cityBridges,...(show.has('transit')?cityStops:[]),...cityLandmarks.filter(l=>l.category!=='story'||show.has('story'))];
 const zoomed=camera.zoom>=2.2;
 for(const rec of recs){
   const [x,y]=toScreen(rec.x,rec.y,f),active=selected===rec||(selected?.kind===rec.kind&&selected?.name===rec.name);
   cityMarker(rec,x,y,active);
 }
 for(const rec of recs){
   const [x,y]=toScreen(rec.x,rec.y,f),active=selected?.name===rec.name&&selected?.kind===rec.kind;
   if(!active&&rec.kind==='tramstop'&&camera.zoom<3.4)continue;
   if(!active&&!zoomed&&rec.kind!=='landmark')continue;
   const color=rec.kind==='landmark'?landmarkInk[rec.category]:rec.kind==='bridge'?'#e7dcc0':'#e3c995';
   for(const [dx,dy,align] of [[9,-8,'left'],[-9,-8,'right'],[9,10,'left'],[-9,10,'right']])
     if(geoLabel(rec.name,x+dx,y+dy,{align,size:active?13:11,force:active,halo:3.7,color:active?'#ffe0a9':color}))break;
 }
}
function cityMarker(rec,x,y,active){
 if(x<-10||x>width+10||y<-10||y>height+10)return;
 ctx.save();ctx.translate(x,y);ctx.lineWidth=1.2;ctx.strokeStyle='#1b2622';
 const color=active?'#ffda99':rec.kind==='landmark'?landmarkInk[rec.category]:rec.kind==='bridge'?'#e7dcc0':'#e3c995';
 ctx.fillStyle=color;
 if(active){ctx.beginPath();ctx.arc(0,0,11,0,2*Math.PI);ctx.strokeStyle='#f5d09699';ctx.stroke();ctx.strokeStyle='#1b2622';}
 ctx.beginPath();
 if(rec.kind==='bridge'){ctx.rect(-5,-2.2,10,4.4);ctx.fill();ctx.stroke();}
 else if(rec.kind==='tramstop'){ctx.arc(0,0,3,0,2*Math.PI);ctx.fill();ctx.stroke();}
 else if(rec.category==='story'){const r=5.4;ctx.moveTo(0,-r);ctx.lineTo(r*.38,-r*.38);ctx.lineTo(r,0);ctx.lineTo(r*.38,r*.38);ctx.lineTo(0,r);ctx.lineTo(-r*.38,r*.38);ctx.lineTo(-r,0);ctx.lineTo(-r*.38,-r*.38);ctx.closePath();ctx.fill();ctx.stroke();}
 else if(rec.category==='civic'){ctx.rect(-4.2,-4.2,8.4,8.4);ctx.fill();ctx.stroke();}
 else if(rec.category==='learning'){ctx.moveTo(0,-5);ctx.lineTo(5,4);ctx.lineTo(-5,4);ctx.closePath();ctx.fill();ctx.stroke();}
 else if(rec.category==='worship'){ctx.arc(0,0,4.6,0,2*Math.PI);ctx.lineWidth=3.2;ctx.stroke();ctx.lineWidth=1.6;ctx.strokeStyle=color;ctx.stroke();}
 else{ctx.arc(0,0,4.2,0,2*Math.PI);ctx.fill();ctx.stroke();}
 ctx.restore();
 hit.push({x,y,rec,label:rec.name});
}

// The vertical section: two panels on the survey sheet.
const sectionPanels={
 valley:{km:[-20,90],z:[-80,720],box:[80,70,1530,470]},
 detail:{km:[sectionStations.get('C').km-1.2,sectionStations.get('F').km+2],z:[-20,260],box:[80,610,1530,960]}
};
function sectionGround(k){
 const g=[...section.west.slice(0,-1),...section.ground];
 for(let i=0;i<g.length-1;i++)if(g[i][0]<=k&&k<=g[i+1][0])return g[i][1]+(g[i+1][1]-g[i][1])*(k-g[i][0])/(g[i+1][0]-g[i][0]);
 return k<g[0][0]?g[0][1]:g.at(-1)[1];
}
function sectionExaggeration(panel){
 const p=sectionPanels[panel],[x0,y0,x1,y1]=p.box;
 return ((y1-y0)/(p.z[1]-p.z[0]))/((x1-x0)/(p.km[1]-p.km[0])/1000);
}
function sectionPoint(panel,k,z,f){
 const p=sectionPanels[panel],[x0,y0,x1,y1]=p.box;
 return toScreen(x0+(k-p.km[0])/(p.km[1]-p.km[0])*(x1-x0),y1-(z-p.z[0])/(p.z[1]-p.z[0])*(y1-y0),f);
}
function sectionInverse(sx,sy){
 for(const [name,p] of Object.entries(sectionPanels)){
   const [x0,y0,x1,y1]=p.box;
   if(sx>=x0&&sx<=x1&&sy>=y0-20&&sy<=y1)return {panel:name,km:p.km[0]+(sx-x0)/(x1-x0)*(p.km[1]-p.km[0]),z:p.z[0]+(y1-sy)/(y1-y0)*(p.z[1]-p.z[0])};
 }
 return null;
}
function lightInk(days){
 const t=Math.max(0,Math.min(1,days/60)),a=[59,79,107],b=[243,210,122];
 return 'rgb('+a.map((v,i)=>Math.round(v+(b[i]-v)*t)).join(',')+')';
}
function drawVeirnithSection(f){
 const show=flags[layer];
 ctx.save();
 ctx.fillStyle='#152128';ctx.fillRect(f.x,f.y,1600*f.scale,1000*f.scale);
 for(const [panel,title] of [['valley','A–H · ACROSS THE VALLEY, LIGHTWARD TO DARKWARD'],['detail','C–F · UNDER THE OLD CITY']]){
   const p=sectionPanels[panel],[x0,y0,x1,y1]=p.box,pt=(k,z)=>sectionPoint(panel,k,z,f);
   const [ax,ay]=toScreen(x0,y0,f),[bx,by]=toScreen(x1,y1,f);
   ctx.save();ctx.beginPath();ctx.rect(ax,ay-4,bx-ax,by-ay+4);ctx.clip();
   // sky and cloud deck
   const sky=ctx.createLinearGradient(0,ay,0,by);sky.addColorStop(0,'#203640');sky.addColorStop(1,'#1a2b31');
   ctx.fillStyle=sky;ctx.fillRect(ax,ay,bx-ax,by-ay);
   if(panel==='valley'){
     const [,cy0]=pt(0,700),[,cy1]=pt(0,640);
     ctx.fillStyle='#c8d3cf1c';ctx.fillRect(ax,cy0,bx-ax,cy1-cy0);
   }
   // the Sound: sea level from the quays outward
   const sea=pt(section.stations.at(-2).km+3,0);
   ctx.fillStyle='#2f5a68';ctx.fillRect(sea[0],sea[1],bx-sea[0],by-sea[1]);
   // ground
   const ks=[];for(let k=p.km[0];k<=p.km[1]+1e-6;k+=(p.km[1]-p.km[0])/700)ks.push(k);
   ctx.beginPath();ctx.moveTo(...pt(p.km[0],p.z[0]-50));for(const k of ks)ctx.lineTo(...pt(k,sectionGround(k)));ctx.lineTo(...pt(p.km[1],p.z[0]-50));ctx.closePath();
   ctx.fillStyle='#5a513f';ctx.fill();
   // bedrock bands
   ctx.save();ctx.clip();
   for(let d=panel==='valley'?60:12;d<900;d+=panel==='valley'?60:12){
     ctx.beginPath();ks.forEach((k,i)=>{const q=pt(k,sectionGround(k)-d);i?ctx.lineTo(...q):ctx.moveTo(...q)});
     ctx.strokeStyle=d%(panel==='valley'?180:36)===0?'#3e382c':'#4b4435';ctx.lineWidth=1;ctx.stroke();
   }
   ctx.restore();
   // the upper store and the rivers
   if(panel==='valley'){
     const [r0,r1]=section.reservoirSpan;ctx.beginPath();ctx.moveTo(...pt(r0,section.reservoir));
     for(let k=r0;k<=r1;k+=.05)ctx.lineTo(...pt(k,Math.min(section.reservoir,sectionGround(k))));
     ctx.lineTo(...pt(r1,section.reservoir));ctx.closePath();ctx.fillStyle='#3d7487';ctx.fill();
     const d=pt(0,428),e=pt(0,370);ctx.fillStyle='#b8b09a';ctx.fillRect(d[0]-3,d[1],6,e[1]-d[1]);
   }
   for(const [k,z] of section.rivers){
     const a=pt(k-.35,z+4),b=pt(k+.35,z-2);ctx.fillStyle='#3d7487';ctx.fillRect(a[0],a[1],b[0]-a[0],b[1]-a[1]);
   }
   // buildings along the city
   const rnd=randomStream(panel==='valley'?7711:9127);
   const cityFrom=sectionStations.get('B').km-1,cityTo=sectionStations.get('G').km+1;
   for(let k=Math.max(cityFrom,p.km[0]);k<Math.min(cityTo,p.km[1]);k+=panel==='valley'?.42:.34){
     const z=sectionGround(k);if(z<3)continue;
     const nearCore=Math.abs(k-sectionStations.get('D').km)<7||Math.abs(k-sectionStations.get('E').km)<4;
     const h=(nearCore?16+rnd()*48:8+rnd()*22)*(rnd()<.1?1.8:1);
     const w=panel==='valley'?.28:.12+rnd()*.1;
     const a=pt(k,z+h),b=pt(k+w,z);
     ctx.fillStyle=nearCore?'#8e8a76c8':'#77745fc0';ctx.fillRect(a[0],a[1],Math.max(1,b[0]-a[0]),b[1]-a[1]);
     if(panel==='detail'&&h>40){ctx.fillStyle='#d9cf9e33';for(let yy=a[1]+4;yy<b[1]-2;yy+=7)ctx.fillRect(a[0]+1,yy,Math.max(1,b[0]-a[0]-2),1.4);}
   }
   // direct light: the ground's surface coloured by the days a year the star clears its horizon
   if(show.has('light')){
     const days=section.lightDays.strong;
     for(let i=0;i<days.length-1;i++){
       const k0=i*section.lightStep,k1=k0+section.lightStep;if(k1<p.km[0]||k0>p.km[1])continue;
       const a=pt(k0,sectionGround(k0)),b=pt(k1,sectionGround(k1));
       ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle=lightInk(days[i]);ctx.lineWidth=panel==='valley'?4:3;ctx.stroke();
     }
     if(panel==='valley'){
       // the ridge's shadow at the star's highest, steepened by the vertical exaggeration
       const r=section.ridge;
       for(const alt of section.starMax){
         const len=section.ridgeShadowKm[String(alt)],a=pt(r.km,r.z),b=pt(r.km+len,r.z-Math.tan(alt*radians)*len*1000);
         ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.strokeStyle='#ffe2a3aa';ctx.lineWidth=1.1;ctx.setLineDash([4,3]);ctx.stroke();ctx.setLineDash([]);
       }
       const s=pt(-17,640);ctx.beginPath();ctx.arc(s[0],s[1],7,0,2*Math.PI);ctx.fillStyle='#ffd98a';ctx.fill();
       geoLabel('star due west · 4–7° at most',s[0]+12,s[1],{align:'left',size:11,color:'#ffe2a3',halo:3.4});
     }
   }
   // wind, fog and rain
   if(panel==='valley'){
     for(const k of [84,72,60,48,36,24]){
       const z=Math.max(sectionGround(k),0)+120,a=pt(k,z);arrow(a[0]-14,a[1],-22,0,'#dfe9dcbb',1.2);
     }
     const w=pt(66,Math.max(sectionGround(66),0)+190);geoLabel('lightward wind off the Sound',w[0],w[1],{size:10,color:'#dfe9dc',halo:3.2});
     const fa=pt(78,70),fb=pt(90,0);ctx.fillStyle='#d6e2df30';ctx.fillRect(fa[0],fa[1],fb[0]-fa[0],fb[1]-fa[1]);
     const fog=pt(84,95);geoLabel('fog off the Sound',fog[0],fog[1],{size:10,color:'#d6e2df',halo:3});
     ctx.strokeStyle='#9cc6d877';ctx.lineWidth=1;
     for(let k=11.4;k<13.2;k+=.25){const a=pt(k,640),b=pt(k-.35,sectionGround(k)+10);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();}
     const rain=pt(12.2,660);geoLabel('rain on the darkward face',rain[0]+8,rain[1],{align:'left',size:10,color:'#b9dcea',halo:3});
     const cl=pt(42,672);geoLabel('persistent cloud deck',cl[0],cl[1],{size:10,color:'#d8e0dc',halo:3});
     if(show.has('systems')){
       // the water main from the upper store to the old city
       const pts=[];for(let k=0;k<=sectionStations.get('E').km;k+=.5)pts.push(pt(k,sectionGround(k)-12));
       ctx.beginPath();pts.forEach((q,i)=>i?ctx.lineTo(...q):ctx.moveTo(...q));ctx.strokeStyle='#8ed8e6';ctx.lineWidth=1.6;ctx.stroke();
       const m=pt(20,sectionGround(20)-40);geoLabel('water main from the upper store',m[0],m[1],{size:10,color:'#aee7ef',halo:3});
     }
   }
   // the old city's underground and upper levels
   if(panel==='detail'){
     const kinds={civic:['#cbbd93','#2b2a22'],buried:['#8a7a5f','#e9d6a5'],founding:['#a8875a','#f3d6a0'],utility:['#8fb7bd','#203033'],terrace:['#e8d49c','#2b2a22']};
     for(const s of section.structures){
       if((s.kind==='founding'||s.kind==='buried')&&!show.has('strata'))continue;
       const g=sectionGround((s.start+s.end)/2),a=pt(s.start,g+s.top),b=pt(s.end,g+s.base);
       ctx.fillStyle=kinds[s.kind][0]+(s.kind==='founding'?'b0':'');ctx.strokeStyle='#14201f';ctx.lineWidth=1;
       ctx.fillRect(a[0],a[1],b[0]-a[0],b[1]-a[1]);ctx.strokeRect(a[0],a[1],b[0]-a[0],b[1]-a[1]);
       if(s.kind==='founding'){ctx.save();ctx.beginPath();ctx.rect(a[0],a[1],b[0]-a[0],b[1]-a[1]);ctx.clip();ctx.strokeStyle='#5e4a2d88';for(let x=a[0]-40;x<b[0];x+=6){ctx.beginPath();ctx.moveTo(x,b[1]);ctx.lineTo(x+(b[1]-a[1]),a[1]);ctx.stroke();}ctx.restore();}
       const c=[(a[0]+b[0])/2,(a[1]+b[1])/2];
       hit.push({x:c[0],y:c[1],rec:{...s,kind:'section-part'},label:s.name});
       const above=s.top>0,ly=above?a[1]-8:b[1]+9;
       geoLabel(s.name,c[0],ly,{size:10,color:s.kind==='founding'?'#f3d6a0':s.kind==='buried'?'#e9d6a5':'#efe6c9',halo:3.2});
       if(selected?.kind==='section-part'&&selected.name===s.name){ctx.strokeStyle='#ffda99';ctx.lineWidth=2;ctx.strokeRect(a[0]-2,a[1]-2,b[0]-a[0]+4,b[1]-a[1]+4);}
     }
     if(show.has('systems')){
       const ink={upper:'#f6ecd0',street:'#e2d3a8',utility:'#8ed8e6',service:'#ffd094',pressure:'#f0a86b'};
       for(const l of section.lines){
         const pts=[];for(let k=l.start;k<=l.end+1e-6;k+=.2)pts.push(pt(k,sectionGround(k)+l.depth));
         ctx.beginPath();pts.forEach((q,i)=>i?ctx.lineTo(...q):ctx.moveTo(...q));
         ctx.strokeStyle='#121b1c';ctx.lineWidth=l.kind==='street'?3.6:3.4;ctx.stroke();
         ctx.strokeStyle=ink[l.kind];ctx.lineWidth=l.kind==='street'?1.6:1.5;ctx.setLineDash(l.kind==='upper'?[7,3]:l.kind==='service'?[4,3]:[]);ctx.stroke();ctx.setLineDash([]);
         const mid=pts[Math.floor(pts.length*.18)];
         hit.push({x:mid[0],y:mid[1],rec:{...l,kind:'section-line'},label:l.name});
       }
       // the crossing's ventilation shaft
       const d=sectionStations.get('D').km+.9,g=sectionGround(d),a=pt(d,g+70),b=pt(d+.14,g-8);
       ctx.fillStyle='#d9d3b4';ctx.fillRect(a[0],a[1],b[0]-a[0],b[1]-a[1]);
       arrow(a[0]+4,a[1]+40,0,-26,'#e7e1c6',1.2);
       hit.push({x:a[0],y:a[1]+20,rec:{name:'Crossing shaft',kind:'section-line',text:'A ventilation shaft drawing the lightward wind into the trunk under the old crossing.'},label:'Crossing shaft'});
     }
     if(show.has('story')){
       // the flood over the southern quarter (step 4), and the waking station (step 2)
       const e=sectionStations.get('E').km+.4,fk=sectionStations.get('F').km+1.4;
       ctx.beginPath();ctx.moveTo(...pt(e,sectionGround(e)));
       for(let k=e;k<=fk;k+=.1)ctx.lineTo(...pt(k,sectionGround(k)+4));
       for(let k=fk;k>=e;k-=.1)ctx.lineTo(...pt(k,sectionGround(k)));
       ctx.closePath();ctx.fillStyle='#6fb6d8a0';ctx.fill();
       const lbl=pt((e+fk)/2,sectionGround((e+fk)/2)+16);geoLabel('flood · plot step 4',lbl[0],lbl[1],{size:10,color:'#cdeefb',halo:3.2});
       const st=section.structures.find(s=>s.name==='Lower survey station');
       if(st&&show.has('strata')){const g=sectionGround((st.start+st.end)/2),c=pt((st.start+st.end)/2,g+st.base-6);geoLabel('waking · step 2',c[0],c[1]+6,{size:10,color:'#ffd36e',halo:3});}
     }
     const exaggeration=Math.round(sectionExaggeration('detail'));
     geoLabel('street level and depths to scale vertically ×'+exaggeration,...toScreen(1525,948,f),{align:'right',size:10,color:'#9fb0ad',halo:2});
   }
   ctx.restore();
   // frame, stations and rulers
   ctx.strokeStyle='#93acaf';ctx.lineWidth=1;ctx.strokeRect(ax,ay,bx-ax,by-ay);
   geoLabel(title,ax+4,ay-14,{align:'left',size:10,font:'600 10px "Cascadia Mono",monospace',color:'#c9d6cf',halo:2});
   for(const s of section.stations){
     if(s.km<p.km[0]||s.km>p.km[1])continue;
     const g=sectionGround(s.km),top=pt(s.km,p.z[1]),q=pt(s.km,g);
     ctx.beginPath();ctx.moveTo(q[0],top[1]+12);ctx.lineTo(...q);ctx.strokeStyle='#e6dcc155';ctx.setLineDash([2,3]);ctx.stroke();ctx.setLineDash([]);
     const active=selected?.kind==='section-station'&&selected.key===s.key;
     ctx.beginPath();ctx.arc(q[0],top[1]+8,8,0,2*Math.PI);ctx.fillStyle=active?'#ffda99':'#efe3c4';ctx.fill();
     ctx.fillStyle='#1c2a2a';ctx.font='600 10px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(s.key,q[0],top[1]+8.5);
     geoLabel(s.name,q[0],top[1]+24,{size:10,color:active?'#ffe0a9':'#e2dcc8',halo:3});
     hit.push({x:q[0],y:top[1]+8,rec:{...s,kind:'section-station'},label:s.key+' · '+s.name});
   }
   const ex=Math.round(sectionExaggeration(panel));
   const kmStep=panel==='valley'?10:5,rule=[];
   for(let k=Math.ceil(p.km[0]/kmStep)*kmStep;k<=p.km[1];k+=kmStep){const q=pt(k,p.z[0]);gridline(q[0],q[1],q[0],q[1]+4,'#a4b7b6');geoLabel(k+' km',q[0],q[1]+12,{size:9,font:'9px "Cascadia Mono",monospace',color:'#a4b7b6',halo:2});rule.push(k);}
   for(let z=Math.ceil(p.z[0]/100)*100;z<=p.z[1];z+=panel==='valley'?200:50){const q=pt(p.km[0],z);gridline(q[0]-4,q[1],q[0],q[1],'#a4b7b6');geoLabel(z+' m',q[0]-8,q[1],{align:'right',size:9,font:'9px "Cascadia Mono",monospace',color:'#a4b7b6',halo:2});}
   if(panel==='valley')geoLabel('heights ×'+ex,bx-6,ay+12,{align:'right',size:10,color:'#9fb0ad',halo:2});
 }
 // where the detail panel sits on the valley section
 const c0=sectionPoint('valley',sectionPanels.detail.km[0],sectionPanels.valley.z[0],f),c1=sectionPoint('valley',sectionPanels.detail.km[1],sectionPanels.valley.z[0],f);
 const d0=sectionPoint('detail',sectionPanels.detail.km[0],sectionPanels.detail.z[1],f),d1=sectionPoint('detail',sectionPanels.detail.km[1],sectionPanels.detail.z[1],f);
 ctx.strokeStyle='#c9d6cf55';ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(...c0);ctx.lineTo(d0[0],d0[1]-26);ctx.moveTo(...c1);ctx.lineTo(d1[0],d1[1]-26);ctx.stroke();ctx.setLineDash([]);
 ctx.restore();
}
function sectionReadout(x,y){
 const q=sectionInverse(x,y);
 if(!q)return 'Vertical section';
 const g=sectionGround(q.km),i=Math.max(0,Math.min(section.horizon.length-1,Math.round(q.km/section.lightStep)));
 let note=q.km.toFixed(1)+' km · ground '+Math.round(g)+' m';
 if(q.km>=0&&q.km<=section.km)note+=' · horizon '+section.horizon[i].toFixed(1)+'° · star in sight '+section.lightDays.strong[i]+' of 110 days';
 return note;
}

// Cards and lists.
function veirnithCard(box,rec){
 if(rec.kind==='town'&&veirnithWards.has(rec.name)){
   const w=veirnithWards.get(rec.name),era=veirnithEras[w.era];
   addText(box,'div',(w.core?'Core ward':'Outer ward')+' · '+era.name,'eyebrow');
   addText(box,'h2',w.name);
   addText(box,'p',peopleLabel(w.residents)+' residents · '+Math.round(w.residents/veirnith.residents.total*100)+'% of the metro','meta');
   addText(box,'p',w.text);
   addText(box,'p',era.date+'. '+era.text,'small');
   const places=cityLandmarks.filter(l=>l.ward===w.name);
   if(places.length){
     const list=addText(box,'ul','','corridor-stops');
     for(const l of places){const item=addText(list,'li',''),b=addText(item,'button',l.name);b.type='button';b.onclick=()=>{if(layer!=='core')setLayer('core');locate(l,true);};addText(item,'small',landmarkNames[l.category]);}
   }
   return true;
 }
 if(rec.kind==='landmark'){
   addText(box,'div',landmarkNames[rec.category]+(rec.step?' · plot step '+rec.step:''),'eyebrow');
   addText(box,'h2',rec.name);
   addText(box,'p',rec.ward+' · '+veirnithEras[veirnithWards.get(rec.ward).era].name.toLowerCase(),'meta');
   addText(box,'p',rec.text);
   return true;
 }
 if(rec.kind==='bridge'){
   addText(box,'div','Bridge'+(rec.step?' · plot step '+rec.step:''),'eyebrow');addText(box,'h2',rec.name);addText(box,'p',rec.text);return true;
 }
 if(rec.kind==='tramstop'){
   const lines=veirnith.tram.filter(t=>t.points.some(([x,y])=>Math.hypot(x-rec.x,y-rec.y)<12));
   addText(box,'div','Tram and rail stop','eyebrow');addText(box,'h2',rec.name);
   for(const t of lines){addText(box,'p',t.name,'meta');addText(box,'p',t.text);}
   return true;
 }
 if(rec.kind==='section-station'){
   const i=Math.min(section.horizon.length-1,Math.round(rec.km/section.lightStep));
   addText(box,'div','Section station '+rec.key,'eyebrow');addText(box,'h2',rec.name);
   addText(box,'p',rec.km.toFixed(1)+' km along the section · ground '+Math.round(sectionGround(rec.km))+' m','meta');
   const ward=veirnithWards.get(rec.name)||[...veirnithWards.values()].find(w=>Math.hypot(w.x-rec.x,w.y-rec.y)<w.r);
   if(ward)addText(box,'p',ward.text);
   measureChips(box,['horizon '+section.horizon[i].toFixed(1)+'°','star in sight '+Math.min(section.lightDays.strong[i],section.lightDays.weak[i])+'–'+Math.max(section.lightDays.strong[i],section.lightDays.weak[i])+' of 110 days']);
   addText(box,'p','Days are those on which the star clears the local horizon along the section, at the strongest and weakest phases of the swing. Cloud and mist hide it on many of them.','small');
   return true;
 }
 if(rec.kind==='section-part'||rec.kind==='section-line'){
   addText(box,'div',rec.kind==='section-part'?'In the section':'Level in the section','eyebrow');addText(box,'h2',rec.name);
   if(rec.depth!==undefined)addText(box,'p',(rec.depth>0?rec.depth+' m above':rec.depth<0?(-rec.depth)+' m below':'at')+' the street','meta');
   if(rec.top!==undefined)addText(box,'p','From '+(rec.base<0?(-rec.base)+' m below':rec.base+' m above')+' to '+(rec.top<0?(-rec.top)+' m below':rec.top+' m above')+' the street','meta');
   addText(box,'p',rec.text);return true;
 }
 return false;
}
function veirnithOverview(box){
 const r=veirnith.residents;
 if(layer==='core'){
   addText(box,'div','Old city · survey inset','eyebrow');addText(box,'h2','The old crossing');
   addText(box,'p','The historic city grew where routes from the upper intake and the lower terraces met at the river. Its institutions still cluster around the crossing square and the House of Measures, with the southern quarter on pumped ground below the gates.');
   measureChips(box,[r.coreWards+' core wards · '+peopleLabel(r.core),'metro '+peopleLabel(r.total)+' in '+veirnith.wards.length+' wards',cityLandmarks.length+' institutions and places',cityBridges.length+' bridges']);
   const list=document.createElement('div');list.className='era-key';
   for(const e of veirnith.eras){const row=addText(list,'p','','small'),dot=document.createElement('i');dot.style.background=e.color;row.append(dot,document.createTextNode(e.name+' · '+e.date));}
   box.append(list);
   addText(box,'p','Story places follow the working plot sequence: the museum terrace and its sightline, the southern fire, the flooded quarter and the Buried Gardens.','small');
   return;
 }
 addText(box,'div','Vertical section','eyebrow');addText(box,'h2','A city built around interruption');
 addText(box,'p','A staggered section from the upper store over the starward ridge, through the House of Measures and the old crossing, to the southern gates, the Buried Gardens and the Sound. The lower panel opens the ground under the old city: upper routes, streets and trams, sealed utility corridors, the Keepers’ passages and the settlements the modern city stands on.');
 const d=sectionStations.get('D'),b=sectionStations.get('B'),i=k=>Math.min(section.horizon.length-1,Math.round(k/section.lightStep));
 measureChips(box,[section.km+' km A–H','star peaks '+section.peaks.weak+'–'+section.peaks.strong+'°','old crossing: star in sight '+section.lightDays.strong[i(d.km)]+' of 110 days','Cliff wards: '+section.lightDays.strong[i(b.km)]+' days','ridge shadow '+section.ridgeShadowKm[String(section.starMax[1])]+'–'+section.ridgeShadowKm[String(section.starMax[0])]+' km']);
 addText(box,'p','The star stands due west and never climbs higher than 4–7°, so a ridge of a few hundred metres shades the streets at its foot for nearly the whole year. The coloured ground line counts the days the star clears each point’s horizon; persistent cloud still hides it on most of them.','small');
}
function veirnithLegend(){
 if(layer==='section'){
   const rows=[['s','#5a513f','Ground'],['s','#3d7487','Water']];
   if(flags.section.has('light'))rows.push(['l','#f3d27a','Star clears the horizon · 60 days a year'],['l','#3b4f6b','· none']);
   if(flags.section.has('strata'))rows.push(['h','#a8875a','Founding settlement layers'],['s','#8a7a5f','Older chambers']);
   if(flags.section.has('systems'))rows.push(['d','#f6ecd0','Upper routes'],['l','#8ed8e6','Utility corridor · mains'],['d','#ffd094','Keeper passages'],['l','#f0a86b','Older pressure channel']);
   if(flags.section.has('story'))rows.push(['s','#6fb6d8','Flood · plot step 4']);
   return rows;
 }
 const rows=[['s','#aeb490','Civic & residential'],['s','#a59278','Industrial fabric']];
 for(const [k,n] of Object.entries(landmarkNames))rows.push([k==='story'?'m':k==='worship'?'r':'p',landmarkInk[k],n]);
 rows.push(['s','#e7dcc0','Bridge']);
 if(flags.core.has('routes'))rows.push(['l','#f6ecd0','Upper route']);
 if(flags.core.has('transit'))rows.push(['l','#dfc58e','Tram / rail']);
 if(flags.core.has('eras'))for(const e of veirnith.eras)rows.push(['s',e.color,e.name]);
 if(flags.core.has('story'))rows.push(['h','#6fb6d8','Flood · plot step 4'],['d','#ffd98a','Sightline to the star']);
 return rows;
}
function veirnithGazetteer(){
 if(layer==='section')return [...section.stations.map(s=>({...s,kind:'section-station'})),...section.structures.map(s=>({...s,kind:'section-part'}))];
 if(layer==='core')return [...citySites,...cityLandmarks,...cityBridges,...cityStops];
 return null;
}
