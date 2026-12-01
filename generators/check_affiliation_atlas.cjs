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
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Civilization').click(); document.querySelector('#open-census').click()");
    await settle();
    assert(await evaluate("document.querySelector('#civilization-census').open"));
    assert.equal(await evaluate("document.querySelectorAll('#census-rows tr:not(.census-details)').length"),15);
    assert(await evaluate("document.querySelector('#census-total').textContent.includes('300M')"));
    assert(await evaluate("!document.querySelector('#census-rows').textContent.includes('Outside mapped jurisdictions')"));
    await screenshot('census-affiliated');
    await evaluate("document.querySelector('[data-census-scope=mapped]').click()");
    assert.equal(await evaluate("document.querySelectorAll('#census-rows tr:not(.census-details)').length"),15);
    assert(await evaluate("document.querySelector('#census-total').textContent.includes('18,884,000')"));
    assert(await evaluate("document.querySelector('#census-rows .census-realm').textContent==='Veirnith'"));
    await evaluate("[...document.querySelectorAll('.census-realm')].find(b=>b.textContent==='Ashal Reach').click()");
    assert(await evaluate("!document.querySelector('#census-detail-1').hidden"));
    assert(await evaluate("document.querySelector('#census-detail-1').textContent.includes('705,500')"));
    await evaluate("[...document.querySelectorAll('#census-detail-1 button')].find(b=>b.textContent.startsWith('Varesh ·')).click()");
    await settle();
    assert(await evaluate("!document.querySelector('#civilization-census').open && document.querySelector('#info h2').textContent==='Varesh'"));
    await screenshot('political-affiliated');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await evaluate("[...document.querySelectorAll('button')].find(b=>b.textContent==='Population').click(); document.querySelector('#open-census').click()");
    await settle();
    assert(await evaluate("document.querySelector('#civilization-census').open"));
    assert(await evaluate("document.querySelector('.census-table-wrap').scrollWidth <= document.querySelector('.census-table-wrap').clientWidth"));
    assert(await evaluate("document.querySelector('#civilization-census').getBoundingClientRect().width < 390"));
    await screenshot('census-mobile');
    await evaluate("document.querySelector('#civilization-census form button').click()");
    assert(await evaluate("!document.querySelector('#civilization-census').open"));
    assert.deepEqual(exceptions,[]);
    console.log('Civilization and Population entry points, both census views, settlement drilldown and mobile layout passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });






