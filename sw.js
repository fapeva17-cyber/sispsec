/* SIS*P*SEC — funcionamiento sin internet.
   Al publicar una versión nueva, cambie VERSION para que los equipos la descarguen. */
const VERSION = 'sps-1.25.1';
/* Páginas cifradas del Manual visual: caché aparte para no volver a descargarlas en cada versión. */
const MANUAL = 'spsmv-1';
const APP = ['./', './manifest.webmanifest', './manifest-supervision.webmanifest', './manifest-oferentes.webmanifest', './icons/icon-ofe-192.png', './icons/icon-ofe-512.png', './icons/icon-ofe-180.png', './lib/jspdf.umd.min.js',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-180.png',
  './guia/g01-licencia.jpg', './guia/g02-dialogo.jpg', './guia/g03-plazo-datos.jpg', './guia/g04-plazo-resultado.jpg', './guia/g05-hitos-contrato.jpg', './guia/g06-hitos-modif.jpg', './guia/g07-hitos-resultado.jpg', './guia/g08-sup-alertas.jpg', './guia/g09-sup-poliza.jpg', './guia/g10-sup-lista.jpg', './guia/g11-entre.jpg', './guia/g12-calendario.jpg', './guia/g13-respaldo.jpg', './guia/g14-sup-ficha.jpg', './guia/g15-bitacora.jpg', './guia/g16-requerimiento.jpg', './guia/g17-inicio.jpg', './guia/g18-valor.jpg'];

self.addEventListener('install', e => {
  /* En Cloudflare Pages /index.html redirige a /: se guarda la respuesta de ./ también como ./index.html (sin redirección). */
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(APP).then(() => c.match('./')).then(r => r && c.put('./index.html', r))).then(() => self.skipWaiting()));
});

// Solo borra versiones viejas de esta app (no las de otras apps del mismo sitio).
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('sps-') && k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  const url = new URL(req.url);
  /* Pliego compartido desde otra app: se guarda y se abre “¿Cumplo el pliego?” */
  if (req.method === 'POST' && url.origin === location.origin && url.searchParams.get('compartir') === 'pliego') {
    e.respondWith((async () => {
      try {
        const f = (await req.formData()).get('f');
        if (f) await (await caches.open('spsc-compartido')).put('./compartido-pliego', new Response(f, { headers: { 'content-type': f.type || 'application/pdf', 'x-nombre': encodeURIComponent(f.name || 'pliego.pdf') } }));
      } catch (err) {}
      return Response.redirect(new URL(/\/oferentes\/$/.test(self.registration.scope) ? './#cumplo' : './?app=ofe#cumplo', location.href).href, 303);
    })());
    return;
  }
  if (req.method !== 'GET') return;
  if (url.hostname === 'fonts.googleapis.com' || url.hostname === 'fonts.gstatic.com') {
    e.respondWith(caches.open(VERSION).then(c => c.match(req).then(hit => {
      const net = fetch(req).then(r => { c.put(req, r.clone()); return r; }).catch(() => hit);
      return hit || net;
    })));
    return;
  }
  if (url.origin !== location.origin) return;
  if (/\/manual\/mv\/\d{3}\.bin$/.test(url.pathname)) {
    e.respondWith(caches.open(MANUAL).then(c => c.match(req).then(hit => hit ||
      fetch(req).then(r => { if (r.ok) c.put(req, r.clone()); return r; }))));
    return;
  }
  // La página principal se pide primero a internet, para que las versiones nuevas lleguen de inmediato.
  if (req.mode === 'navigate' || /\/(index\.html)?$/.test(url.pathname)) {
    e.respondWith(caches.open(VERSION).then(c => fetch(req, { cache: 'no-cache' }).then(r => {
      if (r.ok) c.put('./index.html', r.clone());
      return r;
    }).catch(() => c.match('./index.html'))));
    return;
  }
  e.respondWith(caches.open(VERSION).then(c => c.match(req, { ignoreSearch: true }).then(hit => hit ||
    fetch(req).then(r => {
      if (r.ok) c.put(req, r.clone());
      return r;
    }).catch(() => req.mode === 'navigate' ? c.match('./index.html') : Response.error()))));
});
