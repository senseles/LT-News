// Stores Web Push subscriptions for the Naujienos site in Workers KV.
// Its cron triggers also start the daily and afternoon workflows, because GitHub's own schedule often drops runs.
// The site posts to /subscribe and /unsubscribe. The GitHub workflow reads /list with PUSH_TOKEN
// and sends the notifications itself with pywebpush (see notify.py).

const ORIGIN = 'https://senseles.github.io';
const SITE = `${ORIGIN}/LT-News/`;
const PUSH_HOSTS = [
  'fcm.googleapis.com',
  'updates.push.services.mozilla.com',
  'web.push.apple.com',
  '.notify.windows.com',
];

const cors = {
  'Access-Control-Allow-Origin': ORIGIN,
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
};

const reply = (status, body = null) =>
  new Response(body === null || typeof body === 'string' ? body : JSON.stringify(body), { status, headers: cors });

async function keyFor(endpoint) {
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(endpoint));
  return 'sub:' + [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, '0')).join('');
}

function validEndpoint(e) {
  try {
    const u = new URL(e);
    return u.protocol === 'https:' && PUSH_HOSTS.some(h => (h.startsWith('.') ? u.hostname.endsWith(h) : u.hostname === h));
  } catch {
    return false;
  }
}

async function readJson(req) {
  const text = await req.text();
  if (text.length > 4096) throw new Error('too large');
  return JSON.parse(text);
}

function authorized(req, env) {
  return env.PUSH_TOKEN && req.headers.get('Authorization') === `Bearer ${env.PUSH_TOKEN}`;
}

// The Saturday cron starts the weekly review, morning crons the daily issue,
// crons from 10:00 UTC on the afternoon update.
function workflowFor(cron) {
  const f = String(cron || '').split(' ');
  if (f[4] && f[4] !== '*') return { workflow: 'daily.yml', inputs: { auto: 'true', weekly: 'true' } };
  if (Number(f[1]) >= 10) return { workflow: 'update.yml', inputs: { auto: 'true' } };
  return { workflow: 'daily.yml', inputs: { auto: 'true' } };
}

// The cron with several hours only repairs: it starts the daily run when the site does not show today's issue yet.
const isCheck = cron => String(cron || '').split(' ')[1]?.includes(',') ?? false;

// Any doubt counts as "not out": an extra automatic run skips by itself when the issue exists.
async function issueIsOut(now) {
  const today = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Europe/Vilnius' }).format(now);
  try {
    const r = await fetch(`${SITE}?check=${now}`, { headers: { 'User-Agent': 'naujienos-push' } });
    return r.ok && (await r.text()).includes(`data-latest="${today}`);
  } catch {
    return false;
  }
}

async function runCron(env, cron, now) {
  if (isCheck(cron) && (await issueIsOut(now))) return;
  await startWorkflow(env, workflowFor(cron));
}

async function startWorkflow(env, { workflow, inputs }) {
  const r = await fetch(`https://api.github.com/repos/senseles/LT-News/actions/workflows/${workflow}/dispatches`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: 'application/vnd.github+json',
      'User-Agent': 'naujienos-push',
    },
    body: JSON.stringify({ ref: 'main', inputs }),
  });
  if (r.status !== 204) throw new Error(`workflow dispatch failed: ${r.status} ${await r.text()}`);
}

export default {
  async scheduled(event, env, ctx) {
    ctx.waitUntil(runCron(env, event.cron, event.scheduledTime));
  },

  async fetch(req, env) {
    const { pathname } = new URL(req.url);
    if (req.method === 'OPTIONS') return reply(204);

    if (req.method === 'POST' && pathname === '/subscribe') {
      let sub;
      try { sub = await readJson(req); } catch { return reply(400, 'bad json'); }
      if (!validEndpoint(sub.endpoint) || !sub.keys?.p256dh || !sub.keys?.auth) return reply(400, 'bad subscription');
      const clean = { endpoint: sub.endpoint, keys: { p256dh: sub.keys.p256dh, auth: sub.keys.auth } };
      await env.SUBS.put(await keyFor(sub.endpoint), JSON.stringify(clean));
      return reply(201);
    }

    if (req.method === 'POST' && pathname === '/unsubscribe') {
      let body;
      try { body = await readJson(req); } catch { return reply(400, 'bad json'); }
      if (typeof body.endpoint !== 'string') return reply(400, 'endpoint missing');
      await env.SUBS.delete(await keyFor(body.endpoint));
      return reply(204);
    }

    if (req.method === 'GET' && pathname === '/list') {
      if (!authorized(req, env)) return reply(401);
      const subs = [];
      let cursor;
      do {
        const page = await env.SUBS.list({ prefix: 'sub:', cursor });
        for (const k of page.keys) {
          const v = await env.SUBS.get(k.name);
          if (v) subs.push(JSON.parse(v));
        }
        cursor = page.list_complete ? undefined : page.cursor;
      } while (cursor);
      return reply(200, subs);
    }

    return reply(404);
  },
};
