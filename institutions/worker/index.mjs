const allowedOrigin = 'https://teacherpalette.com';
const limits = { name: 120, organization: 200, email: 254, role: 160, seats: 80, inquiry: 40, message: 5000 };

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin');
    const headers = {
      'Access-Control-Allow-Origin': allowedOrigin,
      'Access-Control-Allow-Methods': 'POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
      'Vary': 'Origin',
      'Cache-Control': 'no-store',
    };
    const respond = (status, body) => Response.json(body, { status, headers });

    if (origin !== allowedOrigin) return respond(403, { error: 'Forbidden' });
    const url = new URL(request.url);
    if (url.pathname !== '/inquiry') return respond(404, { error: 'Not found' });
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers });
    if (request.method !== 'POST') return respond(405, { error: 'Method not allowed' });
    const ip = request.headers.get('CF-Connecting-IP');
    if (!ip) return respond(403, { error: 'Forbidden' });
    try {
      const result = await env.RATE_LIMITER.limit({ key: ip });
      if (!result.success) return respond(429, { error: 'Too many requests' });
    } catch {
      return respond(503, { error: 'Service unavailable' });
    }
    if (!request.headers.get('Content-Type')?.toLowerCase().startsWith('application/json')) {
      return respond(415, { error: 'Unsupported content type' });
    }
    if (Number(request.headers.get('Content-Length')) > 16000) return respond(413, { error: 'Too large' });

    let data;
    try {
      const raw = await request.text();
      if (new TextEncoder().encode(raw).length > 16000) return respond(413, { error: 'Too large' });
      data = JSON.parse(raw);
    } catch {
      return respond(400, { error: 'Invalid request' });
    }
    if (!data || typeof data !== 'object' || Array.isArray(data)) return respond(400, { error: 'Invalid request' });
    for (const [key, limit] of Object.entries(limits)) {
      if (data[key] != null && (typeof data[key] !== 'string' || data[key].length > limit)) {
        return respond(400, { error: 'Invalid fields' });
      }
    }
    const values = Object.fromEntries(Object.keys(limits).map(key => [key, (data[key] || '').trim()]));
    if (!values.name || !values.organization || !values.message || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) {
      return respond(400, { error: 'Invalid fields' });
    }
    if (/[\r\n]/.test(values.email)) return respond(400, { error: 'Invalid fields' });
    if (data.website) return respond(200, { success: true });

    const text = [
      `Name: ${values.name}`,
      `Organization: ${values.organization}`,
      `Email: ${values.email}`,
      `Role: ${values.role}`,
      `Estimated licenses: ${values.seats}`,
      `Inquiry type: ${values.inquiry}`,
      '',
      'Message:',
      values.message,
    ].join('\n');

    try {
      await env.EMAIL.send({
        from: env.SENDER_EMAIL,
        to: env.RECIPIENT_EMAIL,
        replyTo: values.email,
        subject: 'TeacherPalette institutional inquiry',
        text,
      });
      return respond(200, { success: true });
    } catch {
      return respond(502, { error: 'Unable to send' });
    }
  },
};
