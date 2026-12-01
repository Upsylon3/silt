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
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Corridors').click()");
    await settle();
    assert.equal(await evaluate("document.querySelector('#corridor').options.length"),5);
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Four major corridors');
    await screenshot('transport-overview');
    await exportMap('transport-overview');
    const choices = {'inner-sound':'Inner Sound Line','thesiri-grain':'Thesiri Grain Road','outer-belt':'Outer Belt Trunk','lightward-rim':'Veyr Rim Route'};
    for(const [id,name] of Object.entries(choices)){
      await evaluate(`document.querySelector('#corridor').value='${id}'; document.querySelector('#corridor').dispatchEvent(new Event('change'))`);
      await settle();
      assert.equal(await evaluate("document.querySelector('#info h2').textContent"),name);
      assert(await evaluate("document.querySelectorAll('.corridor-stops button').length >= 4"));
      assert(await evaluate("camera.zoom > 1"));
      await screenshot('transport-' + id);
    }
    await evaluate("document.querySelector('#info details summary').click()");
    await evaluate("[...document.querySelectorAll('.corridor-stops button')].find(b=>b.textContent==='Twin Cisterns').click()");
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Twin Cisterns');
    await evaluate("[...document.querySelectorAll('#info button')].find(b=>b.textContent==='Back to corridor').click()");
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Veyr Rim Route');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await settle();
    assert(await evaluate("document.body.scrollWidth <= 390"));
    await screenshot('transport-mobile');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Population').click(); document.querySelector('#open-census').click()");
    await evaluate("document.querySelector('[data-census-scope=mapped]').click()");
    assert(await evaluate("document.querySelector('#census-total').textContent.includes('19,258,000')"));
    assert.deepEqual(exceptions,[]);
    console.log('All corridor views, map framing, stop drilldown, mobile layout and updated census passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });




