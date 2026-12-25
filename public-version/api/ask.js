// The only place that talks to OpenAI. The key is read from the OPENAI_API_KEY setting on Vercel and is never sent to a visitor.
// The page sends a question and review numbers. This file adds the rules and the review text itself, so it cannot be used as a general chatbot.
const { system, label, reviews } = require('../lib/data.json');

const PER_HOUR = 20;
const seen = new Map(); // visitor -> times. Kept in memory, so it is a light brake. The real limit is the prepaid OpenAI balance.

function tooMany(ip) {
  const now = Date.now(), recent = (seen.get(ip) || []).filter(t => now - t < 3600e3);
  if (recent.length >= PER_HOUR) return true;
  recent.push(now);
  if (seen.size > 5000) seen.clear();
  seen.set(ip, recent);
  return false;
}

function sameSite(req) {
  try { return new URL(req.headers.origin).host === req.headers.host; } catch { return false; }
}

function chatMessages({ q, ids, past }) {
  if (typeof q !== 'string' || !q.trim() || q.length > 600) return null;
  const picked = (Array.isArray(ids) ? ids : []).slice(0, 30).map(n => reviews[n]).filter(Boolean);
  const before = (Array.isArray(past) ? past : []).slice(-6)
    .filter(m => m && ['user', 'assistant'].includes(m.role) && typeof m.content === 'string')
    .map(m => ({ role: m.role, content: m.content.slice(0, 2000) }));
  return [{ role: 'developer', content: system }, ...before,
    { role: 'user', content: `REVIEWS\n${picked.join('\n') || 'None matched.'}\n\nQUESTION\n${q.trim()}` }];
}

function labelMessages({ posts }) {
  if (!Array.isArray(posts) || !posts.length || posts.length > 15 || posts.some(p => typeof p !== 'string' || p.length > 1500)) return null;
  return [{ role: 'developer', content: label },
    { role: 'user', content: 'Posts:\n' + posts.map((t, i) => `${i + 1}. ${JSON.stringify(t)}`).join('\n') }];
}

module.exports = async (req, res) => {
  const fail = (status, code) => res.status(status).json({ code });
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') return fail(405, 'bad_request');
  if (!sameSite(req)) return fail(403, 'bad_request');
  if (!process.env.OPENAI_API_KEY) return fail(503, 'no_key');
  const body = req.body && typeof req.body === 'object' ? req.body : {};
  const isLabel = body.kind === 'label';
  const messages = isLabel ? labelMessages(body) : chatMessages(body);
  if (!messages) return fail(400, 'bad_request');
  if (tooMany(String(req.headers['x-forwarded-for'] || '').split(',')[0].trim())) return fail(429, 'rate_limited');
  try {
    const r = await fetch((process.env.OPENAI_BASE_URL || 'https://api.openai.com/v1') + '/chat/completions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${process.env.OPENAI_API_KEY}` },
      body: JSON.stringify({ model: process.env.OPENAI_MODEL || 'gpt-6-luna', reasoning_effort: 'low', max_completion_tokens: isLabel ? 4000 : 1500, messages }),
      signal: AbortSignal.timeout(45000),
    });
    if (!r.ok) {
      console.error('OpenAI answered', r.status, (await r.text()).slice(0, 300));
      return fail(r.status === 429 ? 429 : 502, r.status === 429 ? 'rate_limited' : r.status === 401 ? 'no_key' : 'unreachable');
    }
    const choice = (await r.json()).choices?.[0], text = choice?.message?.content;
    if (!text) return fail(502, choice?.message?.refusal ? 'refused' : 'unreachable');
    if (!isLabel) return res.status(200).json({ text, truncated: choice.finish_reason === 'length' });
    const rows = JSON.parse(text.slice(text.indexOf('['), text.lastIndexOf(']') + 1));
    return res.status(200).json({ rows });
  } catch (e) {
    console.error('Could not get an answer:', e.message);
    return fail(502, 'unreachable');
  }
};
