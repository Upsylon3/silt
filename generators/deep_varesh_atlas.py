from pathlib import Path
p=Path('work/atlas.js')
s=p.read_text(encoding='utf-8-sig')
def e(a,b):
 global s
 if a not in s: raise ValueError(a)
 s=s.replace(a,b)
e("const lakeLayers = [['lake','Basin survey','Lake Varesh and its escarpment']];","const lakeLayers = [['lake','Basin survey','Lake Varesh and its escarpment'],['profile','Cliff profile','Varesh Escarpment cross-section']];")
e("const lakeSites=basin.positions.map(s=>({...s,x:800+s.x*2,y:500-s.y*2}));","const lakeAlong=.5, lakeAcross=8;\nconst lakeSites=basin.positions.map(s=>({...s,x:800+s.x*lakeAlong,y:500-s.y*lakeAcross}));")
e(" flags.lake"," flags.lake") if False else None
e("flags.lake=new Set(lakeFlags.map(flag=>flag[0]));","flags.lake=new Set(lakeFlags.map(flag=>flag[0]));\nflags.profile=new Set(['lakeShade']);")
e("lastWorld='relief', lastCity='survey';","lastWorld='relief', lastCity='survey',lastLake='lake';")
e(" lake:[['s','#3c758b','Freshwater']"," profile:[['s','#6e8aa3','Permanent direct-light shade'],['l','#f0d0a2','Stellar ray'],['s','#5ba4b6','Freshwater'],['s','#a68361','Rock']],\n lake:[['s','#3c758b','Freshwater']")
e("view==='planet'?'Fahri belt chart · 360° circuit'", "view==='planet'?'Fahri belt chart · 360° circuit'") if False else None
e("lake:'Regional survey · 800 × 500 km'}[view]","lake:layer==='profile'?'Cross-section · 49 km across':'Regional chart · across-scarp scale enlarged 16×'}[view]")
e("const choices=view==='city'?cityFlags:view==='lake'?lakeFlags:worldFlags;","const choices=view==='city'?cityFlags:view==='lake'?(layer==='profile'?lakeFlags.slice(0,1):lakeFlags):worldFlags;")
e(" if(view==='planet')lastWorld=key;else if(view==='city')lastCity=key;"," if(view==='planet')lastWorld=key;else if(view==='city')lastCity=key;else lastLake=key;")
e("layer=next==='planet'?lastWorld:next==='city'?lastCity:'lake';","layer=next==='planet'?lastWorld:next==='city'?lastCity:lastLake;")
e("A long freshwater basin at the foot of a stepped fault escarpment. The Ashal Reach grew around its ferry towns, shore road and outlet.","Silt’s largest lake lies deep lightward beneath a continental escarpment. Families leaving the crowded belt established farms and ferry towns around its sheltered shores.")
e("Math.round(basin.shadowShare*100)+'% modeled shade',basin.level+' m lake level'","Math.round(basin.shadowShare*100)+'% modeled shade',basin.stellarAltitude+'° lightward'")
e("Water flows in from the uplands and out through the lower sill.","Upland runoff fills the lake. Its outlet carries salts into the dry interior.")
e(" if(layer==='city')", " if(layer==='city')") if False else None
e("out.textContent=view==='lake'?Math.round((x-800)/2)+' km along basin · '+Math.round((500-y)/2)+' km lightward':","out.textContent=view==='lake'?(layer==='profile'?'Cliff section':Math.round((x-800)/lakeAlong)+' km along basin · '+Math.round((500-y)/lakeAcross)+' km cross-scarp'):")
e(" const local=([x,y])=>toScreen(800+x*2,500-y*2,f);"," if(layer==='profile'){drawCliffProfile(f);return;}\n const local=([x,y])=>toScreen(800+x*lakeAlong,500-y*lakeAcross,f);")
e("local([-400,250]),[bX,bY]=local([400,-250])","local([-1600,62.5]),[bX,bY]=local([1600,-62.5])")
e("x+(push/6)*Math.sin(i*.26+phase),y+push+Math.sin(i*.34+phase)*Math.min(Math.abs(push)*.4,15)","x+(push/3)*Math.sin(i*.26+phase),y+push+Math.sin(i*.34+phase)*Math.min(Math.abs(push)*.3,3.5)")
e("[[-9,'#806851a8'],[0,'#ae815d'],[26,'#a38864'],[53,'#968763'],[87,'#7f7e5b'],[122,'#717659']]","[[-2,'#806851a8'],[0,'#ae815d'],[6,'#a38864'],[14,'#968763'],[23,'#7f7e5b'],[36,'#717659']]")
e("[[-415,near+52],[-381,near+34],[-350,near+16],...lineAbove,\n       [351,far+11],[383,far+26],[415,far+34],[419,255],[-419,255]]","[[-1630,near+10],[-1550,near+5],...lineAbove,[1550,far+4],[1630,far+10],[1630,70],[-1630,70]]")
e("const y=i*8+9","const y=i*1.9+2")
e("if(Math.abs(range[i][0]+118)<9)","if(Math.abs(range[i][0]+560)<14||Math.abs(range[i][0]-865)<13)")
e("[[x,y],[x-1,y-5],[x+Math.sin(i)*3.8,y-10-(i%7)]]","[[x,y],[x-3,y-1.6],[x+Math.sin(i)*12,y-2.8-(i%7)*.13]]")
e("const x=-410+j*11.4;\n     return [x,-32-i*12+Math.sin(x/67+i*.13)*9+Math.cos(x/32+i*.24)*3];","const x=-1630+j*45.4;\n     return [x,-13-i*3.0+Math.sin(x/200+i*.13)*3+Math.cos(x/125+i*.24)*.8];")
e("[[-219,218],[-192,166],[-147,125],[-127,91],[-121,61],[-118,32],[-115,5]],\n   [[-18,241],[-17,191],[13,164],[31,114],[27,67],[20,23],[19,0]],\n   [[195,224],[155,175],[148,130],[163,92],[177,71],[181,14]],\n   [[109,-10],[110,-42],[126,-74],[158,-93],[170,-131],[206,-158],[225,-213],[261,-266]]","[[-730,64],[-685,51],[-602,36],[-569,24],[-561,14],[-560,1]],\n   [[1084,65],[1031,46],[971,35],[887,22],[865,12],[865,0]],\n   [[490,-1],[493,-11],[514,-21],[621,-33],[658,-44],[816,-57],[930,-67]]")
e("trace(range.filter(p=>p[0]<-124),'#e6bb8a',1.15);\n trace(range.filter(p=>p[0]>-110),'#e6bb8a',1.15);","for(const section of [range.filter(p=>p[0]<-573),range.filter(p=>p[0]>-547&&p[0]<853),range.filter(p=>p[0]>877)])trace(section,'#e6bb8a',1.15);")
e("const middle=basin.shoreline.slice(0,113);\n for(const factor of [3,6,9]){\n   trace(middle.map(([x,y])=>[x*.92,y*.59-factor]),'#aacbd25e',.62);\n }","const middle=basin.shoreline.slice(0,basin.shoreline.length/2);\n for(const factor of [.5,1.3,2.2])trace(middle.map(([x,y])=>[x*.87,y*.52-factor]),'#aacbd25e',.62);")
e("[[-411,-49],[-327,-40],[-258,-32],[-211,-24],[-147,-36],[-36,-44],[109,-17],[158,-43],[218,-23],[326,-40],[410,-34]]","[[-1600,-24],[-1240,-13],[-960,-8],[-666,-14],[-290,-12],[26,-14],[490,-9],[699,-12],[1060,-8],[1315,-12],[1600,-19]]")
e("[[-220,-13],[-146,-1],[-77,2],[2,-2],[105,-14],[214,-10]]","[[-968,-1],[-701,0],[-290,0],[46,0],[490,1],[813,-.5],[1050,0]]")
e("[['VARESH ESCARPMENT',33,57],['LAKE VARESH',-29,4],['UPLAND CATCHMENT',-113,143],['BELTWARD OUTLET',196,-104]]","[['CONTINENTAL ESCARPMENT',93,19],['LAKE VARESH',-169,2],['VARESH MASSIF',-120,41],['OUTLET TO DRY BASIN',1005,-40]]")
e("const scale=200*f.scale","const scale=250*f.scale")
e("geoLabel('100 km'","geoLabel('500 km'")
e("function draw(target=ctx,density=pixel){","""function drawCliffProfile(f){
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
 const title={size:12,halo:3.5};
 geoLabel('LIGHTWARD →',...P([18,10]),{...title,color:'#f7d5a7'});
 geoLabel('VARESH MASSIF',...P([15,7.4]),{...title,color:'#f7e4be'});
 geoLabel('LAKE VARESH',...P([-6,-1.12]),{...title,color:'#c8edf3'});
 geoLabel('≈33° STELLAR ALTITUDE',...P([-8,4.4]),{...title,color:'#f1d6aa'});
 geoLabel('SCHEMATIC · HEIGHT EXAGGERATED',...P([-12,9]),{...title,color:'#acbab5'});
 ctx.restore();
 ctx.strokeStyle='#9bb3ad';ctx.lineWidth=1;ctx.strokeRect(f.x,f.y,1600*f.scale,1000*f.scale);
}
function draw(target=ctx,density=pixel){""")
e("return atlas.journeys.filter(j=>j.id==='return'?epoch===2:j.id==='islands'?epoch>=1:true);","return atlas.journeys.filter(j=>j.id==='return'?epoch===2:(j.id==='islands'||j.id==='varesh')?epoch>=1:true);")
p.write_text(s,encoding='utf-8')
