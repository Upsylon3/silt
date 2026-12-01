/* Passenger itineraries reuse the modern survey's rail and ferry geometry. */

const innerSeaJourneyRoutes=new Map(innerSea.routes.map(route=>[route.mode+'|'+route.name,route]));
const innerSeaJourneyInk={rail:'#ffce82',sea:'#9ae7e9',closed:'#f59e90'};
const arrivalDistricts={
  'Avar Quays':'West berth district',
  'Veirnith Outer Quays':'Outer Quays yards',
  'Keth Avar':'Covered market',
  'Nereth':'Heat exchange yards',
  'Avedh Ford':'Avedh spring court',
  'Tavren':'East ferry wards',
  'Salen Reach':'Salen landing wards',
};
const voyageDistance=new Intl.NumberFormat('en',{maximumFractionDigits:0});
let innerSeaJourneyIndex=0;
let innerSeaJourneyService='standard';

function activeInnerSeaJourney(){
  return innerSea.journeys[innerSeaJourneyIndex][innerSeaJourneyService];
}

function journeyRoute(leg){
  return innerSeaJourneyRoutes.get(leg.mode+'|'+leg.route);
}

function innerSeaJourneySites(branch){
  const closedNames=branch.closed?branch.closed.route.split(' · '):[];
  return [...branch.stops.map(stop=>stop.name),...closedNames].map(name=>sitesByName.get(name));
}

function updateInnerSeaJourneyControls(){
  const control=byId('inner-sea-journey-control');
  control.hidden=layer!=='inner-sea-journeys';
  if(control.hidden)return;
  const journey=byId('inner-sea-journey'),service=byId('inner-sea-service');
  const trip=innerSea.journeys[innerSeaJourneyIndex];
  journey.replaceChildren(...innerSea.journeys.map((item,index)=>new Option(item.title,index)));
  journey.value=innerSeaJourneyIndex;
  service.replaceChildren(new Option(trip.standard.label,'standard'),new Option(trip.disrupted.label,'disrupted'));
  service.value=innerSeaJourneyService;
  function refresh(){
    selected=null;
    fitInnerSeaJourney();
    updateModes();
  }
  journey.onchange=()=>{
    innerSeaJourneyIndex=Number(journey.value);
    innerSeaJourneyService='standard';
    refresh();
  };
  service.onchange=()=>{
    innerSeaJourneyService=service.value;
    refresh();
  };
}

function fitInnerSeaJourney(){
  camera={zoom:1,dx:0,dy:0};
  pointer=null;
  const branch=activeInnerSeaJourney();
  const frame=innerSeaFrame();
  const routes=[...branch.legs,...(branch.closed?[branch.closed]:[])];
  const points=routes.flatMap(leg=>journeyRoute(leg).points.map(point=>innerSeaPoint(...point,frame)));
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
  const zoom=Math.max(1,Math.min(10,width*.78/Math.max(1,right-left),height*.72/Math.max(1,bottom-top)));
  camera={zoom,dx:(width-left-right)*zoom/2,dy:(height-top-bottom)*zoom/2};
  schedule();
  updateReadout();
}

function innerSeaJourneyLegend(){
  const branch=activeInnerSeaJourney();
  const rows=[['p','#f1d8a5','Journey stop']];
  if(branch.legs.some(leg=>leg.mode==='rail'))rows.push(['l',innerSeaJourneyInk.rail,'Passenger rail']);
  if(branch.legs.some(leg=>leg.mode==='sea'))rows.push(['d',innerSeaJourneyInk.sea,'Passenger ferry'],['s','#c7ece6','Berth']);
  if(branch.closed)rows.push(['d',innerSeaJourneyInk.closed,'Suspended leg']);
  return rows;
}

function drawInnerSeaJourney(f){
  const branch=activeInnerSeaJourney();
  if(branch.closed){
    const route=journeyRoute(branch.closed);
    innerSeaTrace(route.points,f,'#232831',5.2);
    innerSeaTrace(route.points,f,innerSeaJourneyInk.closed,2.6,[3,6]);
  }
  for(const leg of branch.legs){
    const route=journeyRoute(leg);
    const sea=leg.mode==='sea';
    innerSeaTrace(route.points,f,'#202931',6);
    innerSeaTrace(route.points,f,innerSeaJourneyInk[leg.mode],sea?3:2.6,sea?[8,4]:[]);
    for(const approach of route.approaches||[])innerSeaTrace(approach,f,'#e0d8aa',1.3,[2,3]);
    for(const dock of route.docks||[])drawInnerSeaBerth(dock,f);
  }
}

function renderInnerSeaJourney(box){
  const trip=innerSea.journeys[innerSeaJourneyIndex],branch=activeInnerSeaJourney();
  const focus=branch.stops.find(stop=>stop.name===selected?.name)??branch.stops[0];
  addText(box,'h2',trip.title);
  addText(box,'p','About '+Math.round(branch.hours)+' hours · '+voyageDistance.format(Math.round(branch.km/10)*10)+' km','meta');
  addText(box,'p',trip.purpose);
  addText(box,'p',branch.summary);
  const timeline=addText(box,'ol','','corridor-stops journey-timeline');
  timeline.setAttribute('aria-label','Journey stops');
  branch.stops.forEach((stop,index)=>{
    const item=addText(timeline,'li',''),button=addText(item,'button','');
    button.type='button';
    button.setAttribute('aria-pressed',String(stop===focus));
    const number=addText(button,'span',String(index+1).padStart(2,'0'),'stop-number');
    number.setAttribute('aria-hidden','true');
    addText(button,'span',stop.name);
    button.onclick=()=>{
      locate(sitesByName.get(stop.name),true);
      box.querySelectorAll('.journey-timeline button')[index]?.focus({preventScroll:true});
    };
    if(stop===focus)addText(item,'p',stop.note,'journey-stop-note');
    const leg=branch.legs[index];
    if(leg)addText(item,'small',(leg.mode==='sea'?'Ferry':'Rail')+' · '+voyageDistance.format(Math.round(leg.km))+' km to next stop','journey-leg');
  });
  const district=innerSeaDistricts.find(site=>site.name===arrivalDistricts[focus.name]);
  if(district){
    const link=addText(box,'button','Locate '+district.name,'action');
    link.type='button';
    link.onclick=()=>{
      innerSeaMetro=district.metro;
      setLayer('inner-sea-metros');
      locate(district,true);
    };
  }
  if(selected&&!branch.stops.some(stop=>stop.name===selected.name)){
    addText(box,'p',selected.name,'meta');
    addText(box,'p',selected.text);
  }
  if(selected){
    const overview=addText(box,'button','Show whole journey','action');
    overview.type='button';
    overview.onclick=()=>{selected=null;fitInnerSeaJourney();refreshGazetteer();updateInspector();};
  }
  addText(box,'p','Working estimate with planned transfers. Departure waits and closure time vary.','journey-note');
}
