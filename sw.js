/* Lets the app open with poor or no signal. Always tries the network first, so an update is never held back;
   the last good copy is used when the network fails or takes more than four seconds. */
const CACHE="paddock-pi-1",CORE=["./","results.js","world.js","world-tracks.js","news.json","manifest.webmanifest","icon-192.png"];
self.addEventListener("install",e=>{self.skipWaiting();e.waitUntil(caches.open(CACHE).then(c=>Promise.allSettled(CORE.map(u=>c.add(u)))))});
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith("paddock-pi-")&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",e=>{const r=e.request,u=new URL(r.url),font=/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
if(r.method!=="GET"||!font&&u.origin!==location.origin)return;
const key=font?r:u.origin+u.pathname;
const net=fetch(r).then(async res=>{if(res.ok||res.type==="opaque"){const copy=res.clone();const c=await caches.open(CACHE);await c.put(key,copy)}return res});
e.waitUntil(net.catch(()=>{}));
e.respondWith((async()=>{const old=await caches.match(key);if(font&&old)return old;if(!old)return net;
const late=new Promise(ok=>setTimeout(()=>ok(old),4000));return Promise.race([net.then(res=>res.ok?res:old).catch(()=>old),late])})())});
