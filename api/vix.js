module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 's-maxage=300, stale-while-revalidate=600');
  res.setHeader('Access-Control-Allow-Origin', '*');
  try {
    const upstream = await fetch('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv', {
      headers: { 'User-Agent': 'JC-Trading-Terminal/3.0' }
    });
    if (!upstream.ok) throw new Error('Cboe HTTP ' + upstream.status);
    const csv = await upstream.text();
    const rows = csv.replace(/^\uFEFF/, '').trim().split(/\r?\n/);
    if (rows.length < 3) throw new Error('Cboe returned an empty history');
    const headers = rows[0].split(',').map(x => x.trim().toUpperCase());
    const dateIndex = headers.findIndex(x => x === 'DATE');
    const closeIndex = headers.findIndex(x => x === 'CLOSE');
    if (dateIndex < 0 || closeIndex < 0) throw new Error('Unexpected Cboe CSV format: ' + rows[0]);
    const data = [];
    for (const row of rows.slice(1)) {
      const cols = row.split(',');
      const rawDate = (cols[dateIndex] || '').trim();
      const value = Number((cols[closeIndex] || '').trim());
      if (!rawDate || !Number.isFinite(value)) continue;
      let iso;
      if (/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(rawDate)) {
        const [month, day, year] = rawDate.split('/');
        iso = year + '-' + month.padStart(2, '0') + '-' + day.padStart(2, '0');
      } else if (/^\d{4}-\d{2}-\d{2}$/.test(rawDate)) {
        iso = rawDate;
      } else {
        continue;
      }
      data.push({ time: iso, value });
    }
    if (data.length < 2) throw new Error('No valid VIX observations in Cboe response');
    res.status(200).json({ source: 'Cboe Global Markets', symbol: 'VIX', frequency: 'daily', data });
  } catch (error) {
    res.status(502).json({ error: 'VIX data unavailable', detail: error.message });
  }
};
