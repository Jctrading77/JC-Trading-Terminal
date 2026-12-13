module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Access-Control-Allow-Origin', '*');
  if (req.method === 'GET') {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const now = Date.now();
      const checks = await Promise.all([
        fetch('https://api.hyperliquid.xyz/info', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'User-Agent': 'JC-Trading-Terminal/3.0' },
          body: JSON.stringify({ type: 'metaAndAssetCtxs' }),
          signal: controller.signal
        }).then(async r => {
          const body = await r.text();
          if (!r.ok) throw new Error('metaAndAssetCtxs HTTP ' + r.status + ': ' + body.slice(0, 250));
          const parsed = JSON.parse(body);
          return { ok: true, assets: Array.isArray(parsed[0]?.universe) ? parsed[0].universe.length : null };
        }),
        fetch('https://api.hyperliquid.xyz/info', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'User-Agent': 'JC-Trading-Terminal/3.0' },
          body: JSON.stringify({ type: 'candleSnapshot', req: { coin: 'BTC', interval: '4h', startTime: now - 30 * 86400000, endTime: now } }),
          signal: controller.signal
        }).then(async r => {
          const body = await r.text();
          if (!r.ok) throw new Error('candleSnapshot HTTP ' + r.status + ': ' + body.slice(0, 250));
          const parsed = JSON.parse(body);
          return { ok: true, candles: Array.isArray(parsed) ? parsed.length : null, sample: Array.isArray(parsed) && parsed.length ? parsed[parsed.length - 1] : null };
        })
      ]);
      return res.status(200).json({ ok: true, source: 'Hyperliquid', checks, testedAt: new Date().toISOString() });
    } catch (error) {
      return res.status(error?.name === 'AbortError' ? 504 : 502).json({
        ok: false, source: 'Hyperliquid', error: error?.message || String(error), testedAt: new Date().toISOString()
      });
    } finally {
      clearTimeout(timeout);
    }
  }
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'GET, POST');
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
