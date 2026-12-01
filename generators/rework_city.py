from pathlib import Path
p=Path('work/atlas.js')
s=p.read_text(encoding='utf-8')
s=s.replace(""" {name:'Eastern cut',x:1040,y:837,r:129,color:'#aaaa84',text:'Newer blocks sit above the low embankment. The rail loop and diverted channel skirt the southern service works.'},""",""" {name:'Eastern cut',x:1040,y:837,r:155,color:'#aaaa84',text:'Newer blocks sit above the low embankment. The rail loop and diverted channel skirt the southern service works.'},
 {name:'North terraces',x:820,y:197,r:151,color:'#b4a889',text:'Thousands of compact dwellings follow two old contour roads. The upper terraces look out across the watershed.'},
 {name:'Western approach',x:220,y:429,r:149,color:'#a39d80',text:'Working suburbs developed along the upper river bridges and the old freight route from Havreth.'},
 {name:'South lines',x:553,y:846,r:142,color:'#aa9a81',text:'Rail yards fed a chain of industrial suburbs south of the historic city. Narrow residential blocks occupy the old sidings.'},
 {name:'Sound steps',x:1232,y:484,r:137,color:'#b4a690',text:'Housing, dry docks and passenger piers share the slope above the inner sound.'},
 {name:'Cliff wards',x:401,y:292,r:137,color:'#a9a583',text:'The starward ridge gives these leeward streets long-lasting shelter from direct light. Measured shade depends on the height and local orientation of each street.'},
 {name:'Middle bank',x:609,y:572,r:111,color:'#b5a287',text:'A dense working district at the junction of the first bridge and the later south-bank rail works.'},""")
s=s.replace("const riverHalf=x=>11+15*(x/1600)**1.7;","const riverHalf=x=>3+11*(x/1600)**1.7;")
s=s.replace("riverHalf(x)+3","riverHalf(x)+1.2")
s=s.replace("Math.hypot((x-206)/1.78,y-189)<38 || Math.hypot((x-360)/1.2,y-659)<28","Math.hypot((x-206)/1.78,y-189)<32 || Math.hypot((x-360)/1.2,y-659)<24")
s=s.replace("const out=document.createElement('canvas');out.width=1600;out.height=1000;\n const c=out.getContext('2d');","const out=document.createElement('canvas');out.width=4800;out.height=3000;\n const c=out.getContext('2d');c.scale(3,3);")
a=s.index(' if(streetsOn){',s.index('function cityRaster'))
b=s.index(' c.save();\n c.lineWidth=1;',a)
s=s[:a]+''' const roofColors=['#48574d','#536253','#626c56','#6c6e59','#9b896d','#ac9979','#bda68a','#c9b58f'];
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
       const rowCount=industrial?2:Math.floor(3+rnd()*3);
       const columnCount=industrial?Math.floor(2+rnd()*2):Math.floor(4+rnd()*4);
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
           if(bw>1.1){c.fillStyle='#e0d7a84f';c.fillRect(px,py,Math.min(.24,bw/3),bh);}
         }
       }
       c.restore();
     }
   }
 }
'''+s[b:]
a=s.index(" flatLine(c,riverPoints,'#d3ccac',39);")
b=s.index(" for(const [x,y] of [[754",a)
s=s[:a]+''' const riverChannel=Array.from({length:104},(_,i)=>{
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
'''+s[b:]
s=s.replace("flatLine(c,road,'#445249d6',9);","flatLine(c,road,'#484f42dd',4.1);").replace("flatLine(c,road,'#d5c9a3',4.7);","flatLine(c,road,'#e2d3a8',1.9);")
s=s.replace("flatLine(c,[[x-dx,y-17],[x+dx,y+17]],'#4e5550',11);","flatLine(c,[[x-dx,y-11],[x+dx,y+11]],'#4e5550',4.35);").replace("flatLine(c,[[x-dx,y-17],[x+dx,y+17]],'#dcd2ae',5.5);","flatLine(c,[[x-dx,y-11],[x+dx,y+11]],'#dcd2ae',2.3);")
s=s.replace("[754,429,42,25],[531,483,31,22],[900,747,27,15],[1125,691,49,23],[982,302,18,18]","[754,429,7,3.6],[531,483,5.2,3.5],[900,747,1.9,1.1],[1125,691,12,5],[982,302,2.8,2.8]")
s=s.replace("c.strokeStyle='#46574d';c.lineWidth=2;c.fillRect(x-w/2","c.strokeStyle='#46574d';c.lineWidth=.5;c.fillRect(x-w/2")
s=s.replace("ctx.drawImage(cityRaster(options.has('streets')),f.x,f.y,1600*f.scale,1000*f.scale);","ctx.drawImage(cityRaster(options.has('streets')),f.x,f.y,1600*f.scale,1000*f.scale);")
s=s.replace("camera.zoom=view==='city'?2.15:2.4;","camera.zoom=view==='city'?3.2:2.4;")
p.write_text(s,encoding='utf-8')
