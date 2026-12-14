const requestWindows = new Map();
const WINDOW_MS = 10 * 60 * 1000;
const MAX_REQUESTS_PER_WINDOW = 8;

// Modelo permitido no plano gratuito da Groq; o cliente não pode escolher modelos.
const GROQ_URL = 'https://api.groq.com/openai/v1/chat/completions';
const GROQ_MODEL = 'openai/gpt-oss-120b';

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Vary', 'Origin');

  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST');
    return res.status(405).json({ error: 'Method not allowed' });
  }

  const forwarded = req.headers['x-forwarded-for'];
  const clientIp = String(Array.isArray(forwarded) ? forwarded[0] : forwarded || req.socket && req.socket.remoteAddress || 'unknown').split(',')[0].trim();
  const now = Date.now();
  const current = requestWindows.get(clientIp);
  if (!current || now - current.startedAt >= WINDOW_MS) {
    requestWindows.set(clientIp, { startedAt: now, count: 1 });
  } else {
    current.count += 1;
    if (current.count > MAX_REQUESTS_PER_WINDOW) {
      res.setHeader('Retry-After', String(Math.ceil((WINDOW_MS - (now - current.startedAt)) / 1000)));
      return res.status(429).json({ error: 'Limite temporário de pedidos atingido. Tenta novamente mais tarde.' });
    }
  }
  if (requestWindows.size > 5000) {
    for (const [ip, bucket] of requestWindows) {
      if (now - bucket.startedAt >= WINDOW_MS) requestWindows.delete(ip);
    }
  }

  const apiKey = process.env.GROQ_API_KEY;
  if (!apiKey) {
    return res.status(503).json({
      error: 'A ligação à Groq ainda não está configurada.',
      detail: 'Adiciona GROQ_API_KEY nas variáveis de ambiente do projeto Vercel (Preview).'
    });
  }

  const body = req.body && typeof req.body === 'object' ? req.body : {};
  const question = typeof body.question === 'string' ? body.question.trim() : '';
  const context = typeof body.context === 'string' ? body.context.trim() : '';
  const mode = typeof body.mode === 'string' ? body.mode : 'market';

  if (!question) return res.status(400).json({ error: 'Escreve uma pergunta para a IA.' });
  if (question.length > 6000 || context.length > 6000) {
    return res.status(413).json({ error: 'A pergunta e o contexto não podem exceder 6.000 caracteres cada.' });
  }

  const modeLabels = {
    market: 'análise de mercados financeiros e estrutura de mercado',
    crypto: 'análise de criptoativos e ecossistemas blockchain',
    onchain: 'interpretação de métricas on-chain e DeFi',
    risk: 'gestão de risco, cenários e invalidação de hipóteses'
  };
  const system = [
    'És o JC Market Intelligence, assistente analítico integrado no JC Trading Terminal 3.0.',
    'Responde em português europeu, salvo se o utilizador escrever explicitamente em inglês.',
    'Área solicitada: ' + (modeLabels[mode] || modeLabels.market) + '.',
    'Distingue sempre factos fornecidos, inferências e hipóteses. Não inventes preços, indicadores, notícias, volumes ou dados em falta.',
    'Se não receberes dados de mercado atuais, declara que a análise é qualitativa e pede dados atualizados quando forem essenciais.',
    'Explica fatores a favor e contra, riscos, cenários e condições que invalidariam a leitura. Não prometas retornos nem apresentes uma conclusão como certeza.',
    'Não executes ordens, não peças chaves privadas, seed phrases, passwords ou credenciais de carteiras.',
    'Isto é informação educativa e não aconselhamento financeiro personalizado.'
  ].join(' ');

  const userContent = context
    ? 'PERGUNTA:\n' + question + '\n\nCONTEXTO / DADOS FORNECIDOS:\n' + context
    : question;

  try {
    const upstream = await fetch(GROQ_URL, {
      method: 'POST',
      headers: {
        'Authorization': 'Bearer ' + apiKey,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({
        model: GROQ_MODEL,
        temperature: 0.25,
        max_tokens: 900,
        stream: false,
        messages: [
          { role: 'system', content: system },
          { role: 'user', content: userContent }
        ]
      }),
      signal: AbortSignal.timeout(45000)
    });

    const payload = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      const detail = payload.error && (payload.error.message || payload.error) || payload.message || ('Groq API HTTP ' + upstream.status);
      const status = upstream.status === 429 ? 429 : upstream.status === 401 || upstream.status === 403 ? 502 : 503;
      return res.status(status).json({
        error: upstream.status === 429 ? 'Foi atingido o limite gratuito temporário da Groq.' : 'O motor de IA não conseguiu responder.',
        detail: String(detail).slice(0, 500)
      });
    }

    const answer = payload.choices && payload.choices[0] && payload.choices[0].message && payload.choices[0].message.content;
    if (typeof answer !== 'string' || !answer.trim()) {
      return res.status(502).json({ error: 'O motor devolveu uma resposta vazia ou num formato inesperado.' });
    }

    return res.status(200).json({
      answer: answer.trim(),
      model: payload.model || GROQ_MODEL,
      routedVia: 'GroqCloud',
      usage: payload.usage || null,
      updatedAt: new Date().toISOString()
    });
  } catch (error) {
    const timeout = error && (error.name === 'TimeoutError' || error.name === 'AbortError');
    return res.status(timeout ? 504 : 502).json({
      error: timeout ? 'O motor de IA excedeu o tempo limite.' : 'Não foi possível contactar a Groq.',
      detail: String(error && error.message || error).slice(0, 300)
    });
  }
};
