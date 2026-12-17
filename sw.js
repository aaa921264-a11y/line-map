// 正式版離線快取(v10.75;v10.76 加上依指紋更新;v10.79 訊號差 3 秒就先用存的、底圖改用 cors 抓)
// 網頁:先用網路,沒網路用上次存的。電桿 d/、街道 roads/、照片 p/ t/:先用存的,背景再更新。
// 索引、文字備註、巡視紀錄:先用網路,沒網路用存的。電子地圖/空照圖:最多存 400 張,超過就刪最舊的。
// 測試版 beta/ 有自己的 sw.js,這裡不處理。GitHub 上傳(api.github.com)和 version.json 一律走網路。
const V = 'lm-v1', TILES = 'lm-tiles-v2', TILE_MAX = 400, WAIT = 3000;   // v10.79:底圖換新快取名稱,舊的(每張被算 12.7MB)自動刪掉
const BASE = new URL(self.registration.scope).pathname;   // 例如 /line-map/
let tilePuts = 0, OFF = false;

// 網頁收到 version.json 的 "sw":"off" 時會通知這裡:停止快取並清掉
self.addEventListener('message', e => {
  if(e.data === 'lm-off'){ OFF = true; e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => /^lm-(v|tiles)/.test(k)).map(k => caches.delete(k))))); }
});

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => /^lm-(v|tiles)/.test(k) && k !== V && k !== TILES).map(k => caches.delete(k))))
    .then(() => self.clients.claim())
));

// git blob 雜湊(和每月更新寫進索引的指紋同一種算法),取前 10 碼
async function gitHash(buf){
  const head = new TextEncoder().encode('blob ' + buf.byteLength + '\0'), all = new Uint8Array(head.length + buf.byteLength);
  all.set(head); all.set(new Uint8Array(buf), head.length);
  const d = new Uint8Array(await crypto.subtle.digest('SHA-1', all));
  let s = ''; for(const b of d) s += (b < 16 ? '0' : '') + b.toString(16);
  return s.slice(0, 10);
}
async function storeVerified(k, key, u, hv, res){
  const buf = await res.arrayBuffer();
  if(await gitHash(buf) !== hv) return;   // 內容和指紋對不上(例如 GitHub Pages 還沒換成新版):不存,下次再抓
  await k.put(key, new Response(buf, { headers: { 'Content-Type': 'application/json' } }));
  for(const q of await k.keys(u.origin + u.pathname, { ignoreSearch: true })) if(q.url !== key) await k.delete(q);
}
// v10.79:網路 3 秒沒回應就回 null(呼叫的人改用手機存的),網路那邊繼續跑、跑完照樣存起來
const within = p => Promise.race([p, new Promise(res => setTimeout(() => res(null), WAIT))]);
async function trimTiles(){
  const k = await caches.open(TILES), keys = await k.keys();
  for(let i = 0; i < keys.length - TILE_MAX; i++) await k.delete(keys[i]);
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if(OFF || req.method !== 'GET') return;
  const u = new URL(req.url), same = u.origin === location.origin;
  if(u.hostname === 'api.github.com') return;
  if(same && u.pathname.startsWith(BASE + 'beta/')) return;
  if(u.pathname.endsWith('/version.json')) return;

  if(req.mode === 'navigate'){
    if(!same || !u.pathname.startsWith(BASE)) return;
    // v10.79:先問網路;3 秒沒回應或沒網路就先用上次存的,新版在背景存好、下次打開就是新版
    const net = fetch(req).then(r => {
      if(r.ok){ const c = r.clone(); return caches.open(V).then(k => k.put(req, c)).catch(() => {}).then(() => r); }
      return r;
    });
    e.waitUntil(net.catch(() => {}));
    const old = () => caches.open(V).then(k => k.match(req).then(r => r || k.match(req, { ignoreSearch: true })));
    e.respondWith(within(net).then(r => r || old().then(o => o || net)).catch(() => old().then(o => o || Response.error())));
    return;
  }

  if(u.hostname === 'wmts.nlsc.gov.tw'){
    e.respondWith(caches.open(TILES).then(async k => {
      const hit = await k.match(req);
      if(hit) return hit;
      // v10.79:用 cors 抓(國土測繪中心有開放),存起來照實際大小算;cors 失敗才用原本的方式,而且不存
      let r = null;
      try{ r = await fetch(req.url, { mode: 'cors', credentials: 'omit' }); }catch(err){}
      if(!r || !r.ok) return fetch(req);
      e.waitUntil(k.put(req, r.clone()).then(() => { if(++tilePuts % 20 === 0) return trimTiles(); }).catch(() => trimTiles()));
      return r;
    }));
    return;
  }

  if(!same) return;
  const ph = /\/pole-photo\/([ptinr])\//i.exec(u.pathname);
  const isData = u.pathname.startsWith(BASE + 'd/') || u.pathname.startsWith(BASE + 'roads/') || u.pathname.startsWith(BASE + 'help/');   // v10.83:使用說明的圖片，看過一次就存在手機
  if(!isData && !ph) return;
  const hv = isData && u.searchParams.get('h');
  if(hv){   // v10.76:有指紋(?h=)的資料檔:指紋一樣就一直用存的;內容核對過指紋才存;存新的就刪掉同一個檔的舊版
    const key = u.origin + u.pathname + '?h=' + hv;
    e.respondWith(caches.open(V).then(async k => {
      const hit = await k.match(key);
      if(hit) return hit;
      try{
        const r = await fetch(req);
        if(r.ok) e.waitUntil(storeVerified(k, key, u, hv, r.clone()).catch(() => {}));
        return r;
      }catch(err){   // 沒網路:就算是上個月的版本也比沒有好
        return (await k.match(u.origin + u.pathname, { ignoreSearch: true })) || Response.error();
      }
    }));
    return;
  }
  const key = u.origin + u.pathname;   // 不管 ?t= 之類的參數
  const fresh = /index\.json$/.test(u.pathname) || u.pathname.startsWith(BASE + 'help/') || (ph && /[inr]/.test(ph[1]));   // 會變動的:有網路就用最新的（v10.88 說明圖片也是，改版重拍後才看得到新圖）
  e.respondWith(caches.open(V).then(async k => {
    const hit = await k.match(key);
    const net = fetch(req).then(r => { if(r.ok){ const c = r.clone(); e.waitUntil(k.put(key, c)); } return r; });
    if(hit && !fresh){ e.waitUntil(net.catch(() => {})); return hit; }
    if(hit){ e.waitUntil(net.catch(() => {})); return within(net).then(r => r || hit).catch(() => hit); }   // v10.79:會變動的也是 3 秒沒回就先用存的
    return net.catch(() => Response.error());
  }));
});
