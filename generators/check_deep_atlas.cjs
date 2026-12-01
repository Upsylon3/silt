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
    await screenshot('deep-world');
    await exportMap('deep-world');
    await evaluate("document.querySelector('[data-view=lake]').click()");
    await settle();
    assert(await evaluate("document.body.innerText.includes('24,000 km²')"));
    assert(await evaluate("document.body.innerText.includes('95% modeled shade')"));
    await screenshot('deep-basin');
    await exportMap('deep-basin');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Cliff profile').click()");
    await settle();
    assert(await evaluate("document.querySelector('#gazetteer-control').hidden"));
    await screenshot('deep-profile');
    await exportMap('deep-profile');
    await evaluate("document.querySelector('[data-view=planet]').click(); [...document.querySelectorAll('button')].find(b=>b.textContent==='History').click(); document.querySelector('#journey').value='varesh'; document.querySelector('#journey').dispatchEvent(new Event('change'))");
    await settle();
    assert(await evaluate("document.body.innerText.includes('Varesh inland road')"));
    assert(await evaluate("document.body.innerText.includes('3 MAPPED LEGS')"));
    await evaluate("document.querySelector('#journey').value=''; document.querySelector('#journey').dispatchEvent(new Event('change')); const period=document.querySelector('[aria-label=\"Historical period\"]'); period.value='2'; period.dispatchEvent(new Event('change'))");
    await settle();
    await exportMap('deep-history');
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Population').click(); document.querySelector('#species').value='darkward'; document.querySelector('#species').dispatchEvent(new Event('change'))");
    await settle();
    assert(await evaluate("document.querySelector('#species').value==='darkward'"));
    await exportMap('deep-keth');
    assert.deepEqual(exceptions,[]);
    console.log('Planet, basin survey, cliff profile, historic inland road and PNG exports passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });



