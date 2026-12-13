'use strict';
// A repository subdirectory gets its own shell and its own media cache.
const prefix='astra63-shell-'+new URL(self.registration.scope).pathname+'@';
const cacheName=prefix+'b5f28f3f72370c07f0ec8db37b8a1d1cceb6b677b4ff63e84851b82c93f06a9e';
const page=new URL('./index.html',self.registration.scope).href;
const root=new URL('./',self.registration.scope).href;
self.addEventListener('install',event=>event.waitUntil((async()=>{
  const cache=await caches.open(cacheName);
  const entry=await fetch(page,{cache:'reload',credentials:'same-origin'});
  if(!entry.ok)throw Error('入口页暂时不可用');
  const bytes=await entry.clone().arrayBuffer();
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  const actual=Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('');
  if(actual!=='b5f28f3f72370c07f0ec8db37b8a1d1cceb6b677b4ff63e84851b82c93f06a9e')throw Error('等待新版本素材同步');
  await cache.put(page,entry);
  await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const key of await caches.keys())if(key.startsWith(prefix)&&key!==cacheName)await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
  if(event.request.mode!=='navigate'||event.request.method!=='GET')return;
  const url=new URL(event.request.url);url.search='';url.hash='';
  if(url.href!==root&&url.href!==page)return;
  event.respondWith((async()=>{
    const cache=await caches.open(cacheName);
    const found=await cache.match(page);
    if(found)return found;
    return fetch(event.request);
  })());
});
