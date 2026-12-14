module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 's-maxage=180, stale-while-revalidate=300');
  res.setHeader('Access-Control-Allow-Origin', '*');
  try {
    const symbols = [
      { key: 'sp500', symbol: '^GSPC', name: 'S&P 500' },
      { key: 'nasdaq', symbol: '^IXIC', name: 'Nasdaq Composite' },
      { key: 'russell', symbol: '^RUT', name: 'Russell 2000' },
      { key: 'vix', symbol: '^VIX', name: 'VIX' }
    ];
    const results = await Promise.all(symbols.map(async item => {
      const url = 'https://query1.finance.yahoo.com/v8/finance/chart/' +
        encodeURIComponent(item.symbol) + '?range=5d&interval=1d';
      const upstream = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0 JC-Trading-Terminal/3.0' } });
      if (!upstream.ok) throw new Error(item.name + ' HTTP ' + upstream.status);
      const json = await upstream.json();
      const result = json.chart && json.chart.result && json.chart.result[0];
      if (!result) throw new Error(item.name + ': dados indisponíveis');
      const quote = result.indicators && result.indicators.quote && result.indicators.quote[0];
      const closes = (quote && quote.close || []).filter(v => Number.isFinite(v));
      if (closes.length < 2) throw new Error(item.name + ': histórico insuficiente');
      const latest = closes[closes.length - 1];
      const previous = closes[closes.length - 2];
      const first = closes[0];
      return {
        key: item.key, name: item.name, symbol: item.symbol,
        price: latest, change: latest - previous,
        changePct: (latest / previous - 1) * 100,
        fiveDayPct: (latest / first - 1) * 100,
        currency: result.meta.currency || 'USD',
        marketState: result.meta.marketState || 'UNKNOWN'
      };
    }));
    const byKey = Object.fromEntries(results.map(x => [x.key, x]));
    const indices = [byKey.sp500, byKey.nasdaq, byKey.russell];
    const averageChange = indices.reduce((sum, x) => sum + x.changePct, 0) / indices.length;
    const advancing = indices.filter(x => x.changePct > 0).length;
    const vixChange = byKey.vix.changePct;
    const score = Math.max(0, Math.min(100,
      50 + averageChange * 8 + (advancing - 1.5) * 8 - vixChange * 2
    ));
    const label = score >= 65 ? 'Risk-On' : score <= 35 ? 'Risk-Off' : 'Misto / Neutro';
    res.status(200).json({
      source: 'Yahoo Finance chart data',
      updatedAt: new Date().toISOString(),
      sentiment: { score: Math.round(score), label, advancing, total: 3, averageChange, vixChange },
      indices,
      vix: byKey.vix,
      methodology: 'Indicador heurístico: variação diária dos três índices, amplitude entre eles e variação inversa do VIX. Não representa a amplitude real de todas as ações.'
    });
  } catch (error) {
    res.status(502).json({ error: 'US market sentiment unavailable', detail: error.message });
  }
};
