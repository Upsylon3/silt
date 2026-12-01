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
    const view = async name => {
      await evaluate(`document.querySelector('[data-view="${name}"]').click()`);
      await settle();
    };
    const mode = async name => {
      await evaluate(`[...document.querySelectorAll('#modes button')].find(b=>b.textContent==='${name}').click()`);
      await settle();
    };
    assert.deepEqual(await evaluate("[...document.querySelectorAll('[data-view]')].map(b=>b.textContent)"),['Planet','Inner Sea','Veirnith','Varesh','Dareth']);
    assert(!await evaluate("[...document.querySelectorAll('#modes button')].some(b=>b.textContent==='Inner Sea')"));
    await exportMap('regional-world');
    await mode('History');
    await evaluate("const historyPeriod=document.querySelector('[aria-label=\"Historical period\"]');historyPeriod.value='2';historyPeriod.dispatchEvent(new Event('change'))");
    await settle();
    await exportMap('regional-migration');
    await mode('Population');
    await evaluate("document.querySelector('#species').value='darkward';document.querySelector('#species').dispatchEvent(new Event('change'))");
    await settle();
    await exportMap('regional-keth');
    await mode('Relief');
    await view('innersea');
    const info = await evaluate("document.querySelector('#info').innerText");
    assert(info.includes('THE SHORE OF RETURN') || info.includes('The Shore of Return'));
    assert(await evaluate("innerSea.settlements.length>20 && innerSea.metros.length===5"));
    assert(await evaluate("document.querySelector('#gazetteer').options.length===innerSea.settlements.length+1"));
    await screenshot('regional-inner-sea');
    await exportMap('regional-inner-sea');
    await mode('Metropolitan areas');
    assert.equal(await evaluate("document.querySelector('#inner-sea-metro').options.length"),6);
    await evaluate("const metroMenu=document.querySelector('#inner-sea-metro'); metroMenu.value='avar'; metroMenu.dispatchEvent(new Event('change'))");
    await settle();
    assert(await evaluate("document.querySelector('#info h2').textContent.includes('Avar cities')"));
    assert(await evaluate("innerSeaDistrictRecords().length>=6"));
    await screenshot('regional-avar');
    await evaluate("locate(innerSeaDistrictRecords()[0],true)");
    await settle();
    assert(await evaluate("selected.regionDistrict && document.querySelector('#info h2').textContent===selected.name"));
    await mode('Pilgrimage');
    assert(await evaluate("innerSeaPeriod===1 && document.querySelector('#gazetteer').options.length===8"));
    await mode('Early hearth');
    assert(await evaluate("innerSeaPeriod===0 && document.querySelector('#gazetteer').options.length===4"));
    await screenshot('regional-early');
    await view('dareth');
    assert(await evaluate("document.querySelector('#info h2').textContent.includes('Dareth')"));
    await screenshot('regional-dareth');
    await exportMap('regional-dareth');
    await mode('City & heat');
    assert(await evaluate("document.querySelector('#gazetteer').options.length>8"));
    await screenshot('regional-dareth-city');
    await exportMap('regional-dareth-city');
    await mode('Geothermal section');
    assert(await evaluate("document.querySelector('#gazetteer-control').hidden"));
    await screenshot('regional-dareth-section');
    await exportMap('regional-dareth-section');
    await view('city');
    assert(await evaluate("document.querySelector('#plate-name').textContent.includes('Veirnith')"));
    await view('lake');
    await mode('Cliff profile');
    assert(await evaluate("document.querySelector('#plate-name').textContent.includes('Varesh')"));
    await view('dareth');
    assert.equal(await evaluate("layer"),'dareth-section');
    await post('Emulation.setDeviceMetricsOverride',{width:390,height:780,deviceScaleFactor:1,mobile:true});
    await settle();
    assert(await evaluate("document.body.scrollWidth<=390"));
    await view('innersea');
    assert.equal(await evaluate("layer"),'inner-sea-gatherings');
    await mode('Shore survey');
    assert(await evaluate("document.body.scrollWidth<=390"));
    await screenshot('regional-mobile');
    assert.deepEqual(exceptions,[]);
    console.log('Five atlas views, 5 metro options, district inspection, history, Dareth layers, state and mobile checks passed');
  } finally {
    socket.close();
  }
}
run().catch(error=>{ console.error(error); process.exitCode=1; });





