const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const out = 'D:/Silt-Atlas-work-20261119';
const url = process.env.SILT_ATLAS_QA_URL || 'http://127.0.0.1:8873/Silt-Atlas.html';

async function run() {
  const [tab] = await (await fetch('http://127.0.0.1:8874/json/list')).json();
  const socket = new WebSocket(tab.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, {once:true});
    socket.addEventListener('error', reject, {once:true});
  });
  let sequence = 0;
  const waiting = new Map();
  const exceptions = [];
  socket.addEventListener('message', ({data}) => {
    const event = JSON.parse(data);
    if (event.method === 'Runtime.exceptionThrown') exceptions.push(event.params.exceptionDetails.text);
    if (event.id) {
      const {resolve, reject} = waiting.get(event.id);
      waiting.delete(event.id);
      if (event.error) reject(event.error);
      else resolve(event.result);
    }
  });
  function post(method, params = {}) {
    const id = ++sequence;
    return new Promise((resolve, reject) => {
      waiting.set(id, {resolve,reject});
      socket.send(JSON.stringify({id,method,params}));
    });
  }
  async function evaluate(expression) {
    const result = await post('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  }
  async function settle() {
    await evaluate('new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve(true))))');
  }
  async function screenshot(name) {
    const {data} = await post('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(out + '/' + name + '-preview.png',Buffer.from(data,'base64'));
  }
  async function exportMap(name) {
    const data = await evaluate(`(() => {
      let mapImage;
      const original = HTMLCanvasElement.prototype.toBlob;
      HTMLCanvasElement.prototype.toBlob = function(callback) {
        mapImage = this.toDataURL();
        callback(null);
      };
      try { document.querySelector('#download').click(); }
      finally { HTMLCanvasElement.prototype.toBlob = original; }
      return mapImage;
    })()`);
    assert(data?.startsWith('data:image/png;base64,'));
    await fs.writeFile(out + '/' + name + '-export.png',Buffer.from(data.split(',')[1],'base64'));
  }

  try {
    await post('Runtime.enable');
    await post('Page.enable');
    await post('Emulation.setDeviceMetricsOverride',{width:1540,height:920,deviceScaleFactor:1,mobile:false});
    await post('Page.navigate',{url});
    await new Promise(resolve=>setTimeout(resolve,1300));
    await settle();
    assert.equal(await evaluate("document.title"),'Silt — Planetary Atlas');
    await evaluate("document.querySelector('[data-view=innersea]').click()");
    assert.match(await evaluate("byId('info').textContent"),/8.72M residents in 28 named settlements/i);
    await evaluate("[...document.querySelectorAll('#modes button')].find(b=>b.textContent==='Journeys').click()");
    await settle();
    assert.equal(await evaluate("byId('inner-sea-journey').options.length"),3);
    assert.match(await evaluate("byId('info').textContent"),/37 hours.*1,560 km/);
    assert.match(await evaluate("byId('legend').textContent"),/Passenger ferry/);
    assert.deepEqual(await evaluate("hit.map(p=>p.rec.name).sort()"),['Avar Quays','Veirnith Outer Quays']);
    await screenshot('journeys-avar-open');
    for(const [index,hours,stop,closedNames] of [
      [0,73,'Keth Avar',['Avar Quays','Veirnith Outer Quays']],
      [1,32,'Tavren',['Lethren Gate','Maren Cloisters']],
      [2,38,'Salen Reach',['Tavren','Salen Reach']],
    ]){
      await evaluate(`byId('inner-sea-journey').value='${index}'; byId('inner-sea-journey').dispatchEvent(new Event('change'))`);
      assert.equal(await evaluate("byId('inner-sea-service').value"),'standard');
      await evaluate("byId('inner-sea-service').value='disrupted'; byId('inner-sea-service').dispatchEvent(new Event('change'))");
      await settle();
      assert.match(await evaluate("byId('info').textContent"),new RegExp(hours+' hours'));
      assert.match(await evaluate("byId('legend').textContent"),/Suspended leg/);
      const hits=await evaluate("hit.map(p=>p.rec.name)");
      for(const name of closedNames)assert(hits.includes(name),name);
      if(index===0)await screenshot('journeys-avar-closed');
      await evaluate(`[...document.querySelectorAll('.journey-timeline button')].find(b=>b.textContent.includes(${JSON.stringify(stop)})).click()`);
      assert.equal(await evaluate("selected.name"),stop);
      assert.match(await evaluate("document.activeElement.textContent"),new RegExp(stop));
      const note=await evaluate("document.querySelector('.journey-stop-note').textContent");
      assert(note?.length>20);
      if(index===2)await evaluate("[...byId('info').querySelectorAll('button')].find(b=>b.textContent==='Locate Salen landing wards').click()");
      else await evaluate("[...byId('info').querySelectorAll('button')].find(b=>b.textContent==='Show whole journey').click()");
    }
    await settle();
    assert.equal(await evaluate("layer"),'inner-sea-metros');
    assert.equal(await evaluate("selected.name"),'Salen landing wards');
    assert.match(await evaluate("byId('info').textContent"),/harbor dues reserve beds/i);
    await evaluate("[...document.querySelectorAll('#modes button')].find(b=>b.textContent==='Journeys').click()");
    assert.equal(await evaluate("byId('inner-sea-service').value"),'disrupted');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await settle();
    assert(await evaluate("document.body.scrollWidth<=390"));
    assert(await evaluate("!byId('inner-sea-journey-control').hidden"));
    await screenshot('journeys-salen-mobile');
    await evaluate("document.querySelector('[data-view=planet]').click(); [...document.querySelectorAll('#modes button')].find(b=>b.textContent==='Population').click(); byId('open-census').click(); document.querySelector('[data-census-scope=mapped]').click()");
    assert.match(await evaluate("byId('census-total').textContent"),/23,192,000/);
    assert.deepEqual(exceptions,[]);
    console.log('Verified six Inner Sea scenarios, clickable stops, suspended routes, metro link, mobile layout and settlement census.');
  } finally {
    socket.close();
  }
}
run().catch(error=>{console.error(error);process.exitCode=1;});
