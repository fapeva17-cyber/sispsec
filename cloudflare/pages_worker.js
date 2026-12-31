// SIS*P*SEC en sispsec.pages.dev: sirve la app publicada en GitHub Pages bajo esta dirección.
const ORIGEN = 'https://fapeva17-cyber.github.io/sispsec';
export default {
  async fetch(req) {
    if (req.method !== 'GET' && req.method !== 'HEAD') return new Response('Método no permitido', { status: 405 });
    const u = new URL(req.url);
    const r = await fetch(ORIGEN + u.pathname + u.search, { method: req.method, headers: { 'Accept': req.headers.get('Accept') || '*/*' }, cf: { cacheTtl: 60, cacheEverything: true } });
    const h = new Headers(r.headers);
    ['x-github-request-id', 'x-served-by', 'x-cache', 'x-cache-hits', 'x-timer', 'x-fastly-request-id', 'via', 'set-cookie'].forEach(k => h.delete(k));
    if (/\.(html)$|\/$/.test(u.pathname) || u.pathname === '/sw.js') h.set('Cache-Control', 'no-cache');
    h.set('X-Content-Type-Options', 'nosniff');
    /* Nadie puede incrustar la app en una página ajena; no se filtra la dirección completa a otros sitios. */
    h.set('Content-Security-Policy', "frame-ancestors 'none'; base-uri 'self'; object-src 'none'");
    h.set('X-Frame-Options', 'DENY');
    h.set('Referrer-Policy', 'strict-origin-when-cross-origin');
    h.set('Permissions-Policy', 'camera=(), microphone=(), geolocation=(), payment=()');
    return new Response(r.body, { status: r.status, headers: h });
  }
};
