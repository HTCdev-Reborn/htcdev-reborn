const HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Content-Type': 'application/json; charset=utf-8',
  'X-Content-Type-Options': 'nosniff'
};
const LIMIT = 100000;

const reply = (status, body, extra) => new Response(body, { status, headers: { ...HEADERS, ...extra } });

async function allowed(request, env) {
  if (!env.REPORT_TOKEN) return false;
  const digest = (s) => crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  const [a, b] = await Promise.all([digest(request.headers.get('Authorization') || ''), digest('Bearer ' + env.REPORT_TOKEN)]);
  return crypto.subtle.timingSafeEqual(a, b);
}

export default {
  async fetch(request, env) {
    if (new URL(request.url).pathname !== '/') return reply(404, '{"error":"not found"}');
    if (request.method === 'GET' || request.method === 'HEAD') {
      const saved = await env.STATUS.get('status', { cacheTtl: 60 });
      return saved ? reply(200, saved, { 'Cache-Control': 'public, max-age=30' }) : reply(503, '{"error":"no report yet"}');
    }
    if (request.method !== 'PUT') return reply(405, '{"error":"method not allowed"}', { Allow: 'GET, HEAD, PUT' });
    if (!await allowed(request, env)) return reply(401, '{"error":"unauthorized"}');
    if (Number(request.headers.get('Content-Length') || 0) > LIMIT) return reply(413, '{"error":"too large"}');
    const body = await request.text();
    if (body.length > LIMIT) return reply(413, '{"error":"too large"}');
    try {
      if (typeof JSON.parse(body).time !== 'number') throw new Error();
    } catch (e) {
      return reply(400, '{"error":"bad report"}');
    }
    await env.STATUS.put('status', body);
    return reply(200, '{"ok":true}');
  }
};
