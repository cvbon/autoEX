// Minimal Supabase mock (Auth + PostgREST subset) for local flow tests. Not for production.
const http = require('http');
const fs = require('fs');
const crypto = require('crypto');
const PORT = Number(process.env.PORT || 3312);
const HTML = process.env.HTML;

const users = {};      // email -> {id, email, pw, meta}
const tokens = {};     // access token -> user id
const profiles = {};   // id -> {nickname, is_dev}
const saves = {};      // id -> {data, updated_at}
const log = [];
const logs = { crashes: [], reports: [] };
const ALLOWED = { crashes: ['client_id','session_id','game_version','code','message','repeat_count','context'], reports: ['nickname','client_id','game_version','ticket','category','kind','memo','state','context','snapshot'] };
let failLogs = false;

const b64u = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
function makeSession(u) {
  const exp = Math.floor(Date.now() / 1000) + 3600;
  const at = b64u({ alg: 'HS256', typ: 'JWT' }) + '.' + b64u({ sub: u.id, exp, role: 'authenticated', aud: 'authenticated', email: u.email }) + '.sig';
  tokens[at] = u.id;
  return { access_token: at, token_type: 'bearer', expires_in: 3600, expires_at: exp, refresh_token: crypto.randomBytes(8).toString('hex'),
    user: { id: u.id, aud: 'authenticated', role: 'authenticated', email: u.email, user_metadata: u.meta, app_metadata: {}, identities: [{ id: u.id, provider: 'email' }], created_at: new Date().toISOString() } };
}
const cors = { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Access-Control-Allow-Methods': 'GET,POST,PATCH,DELETE,OPTIONS' };
function send(res, code, obj, extra = {}) {
  res.writeHead(code, { 'Content-Type': 'application/json', ...cors, ...extra });
  res.end(obj === undefined ? '' : JSON.stringify(obj));
}
function body(req) { return new Promise(r => { let b = ''; req.on('data', c => b += c); req.on('end', () => { try { r(b ? JSON.parse(b) : {}); } catch (e) { r({}); } }); }); }
function uid(req) { const a = (req.headers.authorization || '').replace(/^Bearer /, ''); return tokens[a] || null; }

http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  const p = u.pathname;
  if (req.method === 'OPTIONS') return send(res, 204);
  if (p === '/' || p === '/index.html') { res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end(fs.readFileSync(HTML)); }
  if (p === '/__state') return send(res, 200, { users: Object.keys(users).length, profiles, saves: Object.fromEntries(Object.entries(saves).map(([k, v]) => [k, { meta: v.data && v.data.meta && { crystals: v.data.meta.crystals, bestFloor: v.data.meta.bestFloor }, hasRun: !!(v.data && v.data.run), bytes: JSON.stringify(v.data).length }])), log });
  if (p === '/__logs') return send(res, 200, logs);
  if (p === '/__faillogs') { failLogs = u.searchParams.get('v') === '1'; return send(res, 200, { failLogs }); }
  if (p === '/__setdev') { const id = u.searchParams.get('id'); profiles[id].is_dev = true; return send(res, 200, { ok: true }); }
  if (p === '/__setcrystals') { const id = u.searchParams.get('id'); saves[id].data.meta.crystals = Number(u.searchParams.get('v')); saves[id].data.ts = Date.now() + 100000; return send(res, 200, { ok: true }); }

  if (p === '/auth/v1/signup' && req.method === 'POST') {
    const b = await body(req); log.push('signup ' + b.email);
    if (!b.password || b.password.length < 6) return send(res, 422, { code: 422, error_code: 'weak_password', msg: 'Password should be at least 6 characters.' });
    if (users[b.email]) return send(res, 422, { code: 422, error_code: 'user_already_exists', msg: 'User already registered' });
    const nick = (b.data && b.data.nickname || '').trim();
    if (Object.values(profiles).some(x => x.nickname.toLowerCase() === nick.toLowerCase())) return send(res, 500, { code: 500, error_code: 'unexpected_failure', msg: 'Database error saving new user' });
    const user = { id: crypto.randomUUID(), email: b.email, pw: b.password, meta: b.data || {} };
    users[b.email] = user; profiles[user.id] = { nickname: nick, is_dev: false };
    return send(res, 200, makeSession(user));
  }
  if (p === '/auth/v1/token' && req.method === 'POST') {
    const b = await body(req); const gt = u.searchParams.get('grant_type'); log.push('token ' + gt);
    if (gt === 'password') {
      const user = users[b.email];
      if (!user || user.pw !== b.password) return send(res, 400, { code: 400, error_code: 'invalid_credentials', msg: 'Invalid login credentials' });
      return send(res, 200, makeSession(user));
    }
    return send(res, 400, { code: 400, error_code: 'refresh_token_not_found', msg: 'Invalid Refresh Token' });
  }
  if (p === '/auth/v1/user') { const id = uid(req); const user = Object.values(users).find(x => x.id === id); if (!user) return send(res, 401, { msg: 'bad jwt' }); return send(res, 200, makeSession(user).user); }
  if (p === '/auth/v1/logout') { const a = (req.headers.authorization || '').replace(/^Bearer /, ''); delete tokens[a]; log.push('logout'); return send(res, 204); }

  if (p.startsWith('/rest/v1/')) {
    if (!req.headers.apikey) return send(res, 401, { message: 'No API key found in request' });
    const id = uid(req);
    const table = p.slice(9);
    const one = (req.headers.accept || '').includes('vnd.pgrst.object');
    if (req.method === 'GET') {
      log.push('GET ' + table);
      let rows = [];
      if (id && table === 'profiles' && profiles[id]) rows = [{ nickname: profiles[id].nickname, is_dev: profiles[id].is_dev }];
      if (id && table === 'saves' && saves[id]) rows = [{ data: saves[id].data, updated_at: saves[id].updated_at }];
      if (one) return rows.length ? send(res, 200, rows[0]) : send(res, 406, { code: 'PGRST116', message: 'JSON object requested, multiple (or no) rows returned', details: 'The result contains 0 rows' });
      return send(res, 200, rows);
    }
    if (req.method === 'POST' && (table === 'crashes' || table === 'reports')) {
      const b = await body(req); const rows = Array.isArray(b) ? b : [b];
      if (failLogs) return send(res, 503, { message: 'temporarily down' });
      for (const r of rows) { const bad = Object.keys(r).filter(k => !ALLOWED[table].includes(k)); if (bad.length) return send(res, 401, { code: '42501', message: 'permission denied for column ' + bad[0] }); }
      rows.forEach(r => logs[table].push({ ...r, user_id: id, created_at: new Date().toISOString() }));
      log.push('INSERT ' + table + ' x' + rows.length);
      return send(res, 201);
    }
    if (req.method === 'POST' && table === 'saves') {
      const b = await body(req); const row = Array.isArray(b) ? b[0] : b;
      log.push('UPSERT saves ' + (req.headers['sec-fetch-mode'] || '') + ' keepalive?');
      if (!id || row.user_id !== id) return send(res, 403, { code: '42501', message: 'new row violates row-level security policy' });
      saves[id] = { data: row.data, updated_at: new Date().toISOString() };
      return send(res, 201);
    }
    return send(res, 404, { message: 'nope' });
  }
  send(res, 404, { message: 'not found ' + p });
}).listen(PORT, () => console.log('mock on', PORT));
