const fs = require('node:fs');

const SOURCES = [
  { name: 'NIST', url: 'https://www.nist.gov/news-events/news/rss.xml', category: 'Standards & research' },
  { name: 'IACR Cryptology ePrint', url: 'https://eprint.iacr.org/rss/rss.xml', category: 'Cryptographic research' },
  { name: 'Bitcoin Optech', url: 'https://bitcoinops.org/feed.xml', category: 'Bitcoin' },
  { name: 'Ethereum Blog', url: 'https://blog.ethereum.org/feed.xml', category: 'Ethereum' },
  { name: 'Solana', url: 'https://solana.com/news/rss.xml', category: 'Solana' }
];
const TERMS = /quantum|post.?quantum|pqc|shor|grover|error.correct|logical qubit|lattice-based|quantum-resistant|quantum-safe|ml-dsa|ml-kem|slh-dsa|dilithium|falcon|sphincs|quantum security/i;
const decode = s => s.replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&#x([\da-f]+);/gi, (_,h)=>String.fromCodePoint(parseInt(h,16))).replace(/&#(\d+);/g, (_,n)=>String.fromCodePoint(+n)).replace(/\s+/g,' ').trim();
function tags(xml, tag) { return [...xml.matchAll(new RegExp('<'+tag+'(?:\\s[^>]*)?>([\\s\\S]*?)<\\/'+tag+'>','gi'))].map(m=>m[1]); }
function itemFields(block) {
  const title = decode((tags(block,'title')[0] || '').trim());
  const link = decode((tags(block,'link')[0] || '').trim()) || ((block.match(/<link[^>]+href=["']([^"']+)/i)||[])[1] || '');
  const date = decode((tags(block,'pubDate')[0] || tags(block,'published')[0] || tags(block,'updated')[0] || '').trim());
  const description = decode((tags(block,'description')[0] || tags(block,'summary')[0] || tags(block,'content:encoded')[0] || '').trim()).slice(0,600);
  return { title, link, date, description };
}
async function main() {
  const all = [];
  const status = [];
  for (const source of SOURCES) {
    try {
      let response;
      for (let attempt = 0; attempt < 3; attempt++) {
        response = await fetch(source.url, { headers: { 'user-agent': 'Mozilla/5.0 (compatible; JC-Quantum-Intelligence/1.0)', 'accept': 'application/rss+xml, application/atom+xml, application/xml, text/xml' }, signal: AbortSignal.timeout(20000) });
        if (response.ok || (response.status !== 429 && response.status < 500)) break;
        if (attempt < 2) await new Promise(resolve => setTimeout(resolve, 2000 * (attempt + 1)));
      }
      if (!response.ok) throw new Error('HTTP ' + response.status);
      const xml = await response.text();
      const blocks = [...xml.matchAll(/<(item|entry)\b[^>]*>[\s\S]*?<\/\1>/gi)].map(m=>m[0]);
      let count = 0;
      for (const block of blocks) {
        const item = itemFields(block);
        if (!item.title || !item.link || !TERMS.test(item.title + ' ' + item.description)) continue;
        all.push({ ...item, source: source.name, category: source.category });
        count++;
      }
      status.push({ source: source.name, ok: true, matched: count });
    } catch (error) {
      status.push({ source: source.name, ok: false, error: String(error.message || error) });
    }
  }
  const unique = [...new Map(all.map(x=>[x.link,x])).values()]
    .sort((a,b)=>(Date.parse(b.date)||0)-(Date.parse(a.date)||0)).slice(0,60);
  const output = { generatedAt: new Date().toISOString(), updateFrequency: 'daily', sources: status, items: unique };
  fs.mkdirSync('data', { recursive: true });
  fs.writeFileSync('data/quantum-intelligence-feed.json', JSON.stringify(output, null, 2) + '\n');
  console.log('Saved', unique.length, 'items; source status:', JSON.stringify(status));
}
main().catch(error => { console.error(error); process.exit(1); });
