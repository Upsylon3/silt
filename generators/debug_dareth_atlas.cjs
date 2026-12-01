const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const out = 'D:/Silt-Atlas-work-20261119';
const url = 'file:///D:/Silt-Atlas-work-20261119/dareth-check.html';

async function run() {
  const [tab] = await (await fetch('http://127.0.0.1:8895/json/list')).json();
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
    if (event.method === 'Runtime.exceptionThrown') exceptions.push(event.params.exceptionDetails.exception?.description || event.params.exceptionDetails.text);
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
    await evaluate("document.querySelector('[data-view=dareth]').click()");
    await settle();
    assert.equal(await evaluate("layer"),'dareth-survey');
    assert.equal(await evaluate("document.querySelector('#gazetteer').options.length"),5);
    assert(await evaluate("hit.length===4"));
    await screenshot('dareth-regional');
    await exportMap('dareth-regional');
    await evaluate("document.querySelector('#info button').click()");
    await settle();
    assert.equal(await evaluate("layer"),'dareth-heat');
    assert.equal(await evaluate("document.querySelector('#gazetteer').options.length"),11);
    assert(await evaluate("document.querySelector('#info').innerText.includes('240 MW THERMAL DELIVERY')"));
    await screenshot('dareth-city');
    await exportMap('dareth-city');
    await evaluate("const gaz=document.querySelector('#gazetteer');gaz.value=[...gaz.options].find(o=>o.textContent==='Reinjection pads').value;gaz.dispatchEvent(new Event('change'))");
    await settle();
    assert.equal(await evaluate("document.querySelector('#info h2').textContent"),'Reinjection pads');
    await evaluate("[...document.querySelectorAll('.layer')].find(b=>b.textContent==='Geothermal section').click()");
    await settle();
    assert.equal(await evaluate("layer"),'dareth-section');
    assert(await evaluate("document.querySelector('#gazetteer-control').hidden"));
    await screenshot('dareth-geothermal');
    await exportMap('dareth-geothermal');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await settle();
    assert(await evaluate("document.body.scrollWidth<=390"));
    await screenshot('dareth-mobile');
    await evaluate("document.querySelector('[data-view=planet]').click();document.querySelector('[data-view=dareth]').click()");
    await settle();
    assert.equal(await evaluate("layer"),'dareth-section');
    assert.deepEqual(exceptions,[]);
    console.log('Dareth survey, city heat, geothermal section, navigation and export passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });






