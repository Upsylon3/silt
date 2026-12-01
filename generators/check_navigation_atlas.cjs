const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const out = 'D:/Silt-Atlas-work-20261119';
const url = 'http://127.0.0.1:8873/Silt-Atlas.html';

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
    await new Promise(resolve=>setTimeout(resolve,1600));
    await settle();
    assert.equal(await evaluate("document.title"),'Silt — Planetary Atlas');
    await exportMap('survey-planisphere');
    const choose = async id => {
      await evaluate(`document.querySelector('#corridor').value='${id}'; document.querySelector('#corridor').dispatchEvent(new Event('change'))`);
      await settle();
    };
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Corridors').click()");
    await settle();
    assert.equal(await evaluate("document.querySelector('#corridor').options.length"),7);
    await screenshot('gateway-overview');
    await choose('outer-belt');
    assert(await evaluate("document.querySelector('#info').textContent.includes('Tharel Harbor')"));
    assert(await evaluate("document.querySelector('#info').textContent.includes('via Sovar') || document.querySelector('#info').textContent.includes('through Sovar')"));
    await screenshot('ruveth-ferry');
    await choose('inner-sound');
    await evaluate("document.querySelector('#info details summary').click(); [...document.querySelectorAll('.corridor-stops button')].find(b=>b.textContent==='Avar Quays').click()");
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Avar Quays');
    assert(await evaluate("document.querySelector('#info').innerText.includes('1.8M COMBINED RESIDENTS')"));
    await evaluate("[...document.querySelectorAll('#info button')].find(b=>b.textContent==='Locate Keth Avar').click()");
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Keth Avar');
    await choose('keth-gateway');
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Keth Ocean Gateway');
    await screenshot('keth-ocean-gateway');
    const avar = await evaluate("sitesByName.get('Avar Quays')");
    assert.equal(avar.portType,'sea');
    assert(await evaluate("sample(...sitesByName.get('Avar Quays').dock.map((value, i) => value + (value-[sitesByName.get('Avar Quays').lon,sitesByName.get('Avar Quays').lat][i])*.5)).bio===0"));
    assert(await evaluate("hit.some(p=>p.label==='Avar Quays · berth')"));
    await evaluate("const berth=sitesByName.get('Avar Quays'); const focus=project(berth.lon,berth.lat); camera.zoom=8; camera.dx=(WORLD_W/2-focus[0])*fitScale()*8; camera.dy=(WORLD_H/2-focus[1])*fitScale()*8; schedule()");
    await settle();
    await screenshot('survey-avar');
    assert(await evaluate("document.querySelector('#legend').textContent.includes('Port approach')"));
    await choose('serev-crossing');
    assert(await evaluate("document.querySelector('#info').textContent.includes('seam')"));
    await screenshot('serev-eshvar-crossing');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await settle();
    assert(await evaluate("document.body.scrollWidth <= 390"));
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Population').click(); document.querySelector('#open-census').click(); document.querySelector('[data-census-scope=mapped]').click()");
    assert(await evaluate("document.querySelector('#census-total').textContent.includes('21,542,500')"));
    assert(await evaluate("document.querySelector('#census-method').textContent.includes('100 named settlements')"));
    await post('Emulation.setDeviceMetricsOverride',{width:1540,height:920,deviceScaleFactor:1,mobile:false});
    await evaluate("document.querySelector('#civilization-census').close(); [...document.querySelectorAll('button')].find(b=>b.textContent==='Climate').click()");
    await settle();
    assert(await evaluate("atlas.currents.length > 0"));
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='History').click(); const period=document.querySelector('[aria-label=\"Historical period\"]'); period.value='2'; period.dispatchEvent(new Event('change'))");
    await settle();
    await exportMap('survey-migration');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Population').click(); document.querySelector('#species').value='darkward'; document.querySelector('#species').dispatchEvent(new Event('change'))");
    await settle();
    await exportMap('survey-keth');
    assert.deepEqual(exceptions,[]);
    console.log('Port corridors, twin-city drilldown, seam crossing and census passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });







