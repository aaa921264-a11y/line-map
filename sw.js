// 正式版離線快取(v10.75)
// 網頁:先用網路,沒網路用上次存的。電桿 d/、街道 roads/、照片 p/ t/:先用存的,背景再更新。
// 索引、文字備註、巡視紀錄:先用網路,沒網路用存的。電子地圖/空照圖:最多存 400 張,超過就刪最舊的。
// 測試版 beta/ 有自己的 sw.js,這裡不處理。GitHub 上傳(api.github.com)和 version.json 一律走網路。
const V = 'lm-v1', TILES = 'lm-tiles-v1', TILE_MAX = 400;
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
    e.respondWith(fetch(req).then(r => {
      if(r.ok){ const c = r.clone(); e.waitUntil(caches.open(V).then(k => k.put(req, c))); }
      return r;
    }).catch(() => caches.open(V).then(k => k.match(req).then(r => r || k.match(req, { ignoreSearch: true }))).then(r => r || Response.error())));
    return;
  }

  if(u.hostname === 'wmts.nlsc.gov.tw'){
    e.respondWith(caches.open(TILES).then(async k => {
      const hit = await k.match(req);
      if(hit) return hit;
      const r = await fetch(req);
      if(r.ok || r.type === 'opaque'){
        e.waitUntil(k.put(req, r.clone()).then(() => { if(++tilePuts % 20 === 0) return trimTiles(); }).catch(() => trimTiles()));
      }
      return r;
    }));
    return;
  }

  if(!same) return;
  const ph = /\/pole-photo\/([ptinr])\//i.exec(u.pathname);
  const isData = u.pathname.startsWith(BASE + 'd/') || u.pathname.startsWith(BASE + 'roads/');
  if(!isData && !ph) return;
  const key = u.origin + u.pathname;   // 不管 ?t= 之類的參數
  const fresh = /index\.json$/.test(u.pathname) || (ph && /[inr]/.test(ph[1]));   // 會變動的:有網路就用最新的
  e.respondWith(caches.open(V).then(async k => {
    const hit = await k.match(key);
    const net = fetch(req).then(r => { if(r.ok){ const c = r.clone(); e.waitUntil(k.put(key, c)); } return r; });
    if(hit && !fresh){ e.waitUntil(net.catch(() => {})); return hit; }
    return net.catch(() => hit || Response.error());
  }));
});
