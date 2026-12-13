module.exports = async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const upstream = await fetch('https://api.hyperliquid.xyz/info', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'User-Agent': 'JC-Trading-Terminal/3.0' },
      body: JSON.stringify(req.body || {}),
      signal: controller.signal
    });
    const text = await upstream.text();
    res.setHeader('Cache-Control', 'no-store');
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    if (!upstream.ok) return res.status(upstream.status).send(text || JSON.stringify({ error: 'Hyperliquid HTTP ' + upstream.status }));
    return res.status(200).send(text);
  } catch (error) {
    const timedOut = error && error.name === 'AbortError';
    return res.status(timedOut ? 504 : 502).json({
      error: timedOut ? 'Hyperliquid timeout after 12 seconds' : 'Hyperliquid upstream unavailable',
      detail: error && error.message ? error.message : String(error)
    });
  } finally {
    clearTimeout(timeout);
  }
};
