from pathlib import Path
p=Path('work/atlas.js')
s=p.read_text(encoding='utf-8-sig')
def replace(a,b):
 global s
 if a not in s: raise ValueError(a)
 s=s.replace(a,b)
def section(a,b,content):
 global s
 i=s.index(a)
 s=s[:i]+content+s[s.index(b,i+len(a)):]
replace('const radians = Math.PI / 180;', '''const radians = Math.PI / 180;
const survey=atlas.projection;
const WORLD_W=survey.width, WORLD_H=survey.height;
const stretch=Math.asinh(survey.stretch);
const wrap=n=>((n+180)%360+360)%360-180;
const CITY_UNIT_KM=.06;''')
replace("['wind','Prevailing wind']","['wind','Prevailing wind'],['shadow','Cliff-shadow candidates']")
replace("climate:['grid','belt','currents','wind']","climate:['grid','belt','currents','wind','shadow']")
replace("['s','#2f5969','Ocean basins'],['s','#adc2c8','Persistent ice']","['s','#235064','Open sea'],['s','#be9269','Dry seabeds'],['s','#adc2c8','Ice']")
replace("['l','#b3e3a6','Modeled belt']]","['l','#b3e3a6','Modeled belt'],['s','#80e1da','Cliff shade']]")
replace("['s','#b6cad2','Ice & polar barren']]","['s','#b6cad2','Ice & polar barren'],['s','#cda170','Exposed basin']]")
replace("['l','#8ed2d6','Other plate edges'],['s','#758e85','Plate provinces']","['l','#8ed2d6','Divergent edges'],['l','#e4d1a4','Transform / oblique'],['s','#758e85','Plate provinces']")
replace("'Wet twilight','Open twilight']", "'Wet twilight','Open twilight','Exposed salt basin']")
replace("images.belt=imageFrom(atlas.belt);","images.belt=imageFrom(atlas.belt);\nimages.shadow=imageFrom(atlas.shadow);")
replace("(width-44)/2400,(height-36)/1200","(width-66)/WORLD_W,(height-70)/WORLD_H")
replace("[2400,1200]","[WORLD_W,WORLD_H]")
section('function project(','function toScreen','''function stellarCoordinates(lon,lat){
 const p=lat*radians,l=(lon-survey.star)*radians,cp=Math.cos(p);
 return [Math.atan2(Math.sin(p),cp*Math.sin(l))/radians,
         Math.asin(Math.max(-1,Math.min(1,cp*Math.cos(l))))/radians];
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
''')
replace('const i=(y*360+x)*5;','const i=(y*360+x)*6;')
replace('realm:packed[i+4]-1','realm:packed[i+4]-1,shade:!!packed[i+5]')
section('function coords(','function zoomAt','''function coords(lon,lat){
 const [b,a]=stellarCoordinates(lon,lat);
 return ((b+360)%360).toFixed(1)+'° belt · '+Math.abs(a).toFixed(1)+'° '+(a>=0?'lightward':'darkward');
}
''')
section('function line(','function arrow(','''function line(points,f,color,weight=1,dash=[]){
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
''')
section('function geodeticGrid','function marker','''function gridline(x1,y1,x2,y2,color,dash=[]){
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
''')
section(' ctx.beginPath();ctx.ellipse(f.x+1200',' const show=flags[layer];',''' ctx.beginPath();ctx.rect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);ctx.clip();
 ctx.fillStyle=palette.sea;ctx.fillRect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(art.complete&&art.naturalWidth)ctx.drawImage(art,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 if(['history','measure','culture','resources'].includes(layer)){
   ctx.fillStyle='#14252b51';ctx.fillRect(f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);
 }
''')
replace('ctx.drawImage(images.belt,f.x,f.y,2400*f.scale,1200*f.scale)','ctx.drawImage(images.belt,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale)')
replace(" if(show.has('grid'))geodeticGrid(f);"," if(show.has('shadow')&&images.shadow.complete&&images.shadow.naturalWidth)ctx.drawImage(images.shadow,f.x,f.y,WORLD_W*f.scale,WORLD_H*f.scale);\n if(show.has('grid'))geodeticGrid(f);")
replace("for(const lo of [20,-160])line(Array.from({length:91},(_,i)=>[lo,-90+i*2]),f,'#f2efdbcd',1.1,[4,5]);","gridline(f.x,f.y+WORLD_H*f.scale/2,f.x+WORLD_W*f.scale,f.y+WORLD_H*f.scale/2,'#f2efdbdd',[5,5]);")
replace("if(mag>.21)arrow(x,y,u*15,-v*15,'#e5ecdb99',.90);","if(mag>.21){\n       const [i,j]=worldPoint(wrap(lo+u*2),Math.max(-89,Math.min(89,la+v*2)),f);\n       const len=Math.hypot(i-x,j-y);\n       if(len>.01&&len<WORLD_W*f.scale/4)arrow(x,y,(i-x)*15*mag/len,(j-y)*15*mag/len,'#e5ecdb99',.90);\n     }")
section(' ctx.beginPath();ctx.ellipse(f.x+1200',' let plotted=[];',''' worldFrame(f);
 if(camera.zoom<1.55&&width>=650&&['relief','climate','ecology'].includes(layer)){
   const printed=layer==='relief'?
      [['BURNT BASINS',-36,37],['EXPOSED SEA FLOOR',209,38],['DARKWARD ICE',113,-42]]:
      [['GEOMETRIC TERMINATOR',117,2],['EXPOSED BASINS',202,45],['ICE COVER',53,-45]];
   for(const [text,b,a] of printed){
     const pt=worldPoint(...fromStellar(b,a),f);
     geoLabel(text,...pt,{font:'500 10px "Cascadia Mono",monospace',size:10,color:'#f0e4cc',halo:4});
   }
 }
''')
replace(' drawNorthMark(f);\n}\nfunction rounded','}\nfunction rounded')
replace("'Mollweide equal-area · 6,200 km radius':'Local survey · 32 × 20 km'","'Fahri belt chart · 360° circuit':'Metropolitan survey · 96 × 60 km'")
replace("(atlas.area*100).toFixed(1)+'% water'","(atlas.liquid*100).toFixed(1)+'% open sea', (atlas.seaIce*100).toFixed(1)+'% frozen basin'")
replace("if(layer==='climate')note=values.t+' °C'+(values.bio>1?' · '+values.rain+' mm/yr':'');","if(layer==='climate')note=values.t+' °C'+(values.bio>1?' · '+values.rain+' mm/yr':'')+(values.shade?' · cliff shade':'');")
replace("(x/50).toFixed(1)+' km E · '+((1000-y)/50).toFixed(1)","(x*CITY_UNIT_KM).toFixed(1)+' km E · '+((1000-y)*CITY_UNIT_KM).toFixed(1)")
replace("const length=80*f.scale; // 50 survey units represent 1 km.","const scaleKm=camera.zoom>3?2:5;\n const length=scaleKm/CITY_UNIT_KM*f.scale;")
replace("ctx.fillText('1.6 km',23,height-25);","ctx.fillText(scaleKm+' km',23,height-25);")
replace("for(const entry of [selected.z+' m',selected.t+' °C',selected.rain+' mm/yr'])","for(const entry of [selected.z+' m',selected.t+' °C',selected.rain+' mm/yr',...(selected.shade?['cliff-shadow candidate']:selected.refuge?['near shaded slopes']:[])])")
replace("The star fixes the illumination gradient. Elevation, maritime influence and exposure shift the modeled belt across the terrain. The dashed line is the geometric terminator.","Open seas follow the twilight zone. Darkward basins freeze and lightward basins are exposed. Turquoise marks terrain that can hide the fixed star above the geometric horizon.")
replace("Convergence and crustal relief guide the placement of uplands, trench candidates and islands. Boundaries are a proposed geological interpretation.","The same moving-plate model shapes the terrain and boundaries. Collisions uplift continental belts, mixed margins produce arc uplift and trenches, and extension lowers continental rifts or raises ocean ridges.")
p.write_text(s,encoding='utf-8')
