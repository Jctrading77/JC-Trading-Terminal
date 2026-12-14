const requestWindows = new Map();
const WINDOW_MS = 10 * 60 * 1000;
const MAX_REQUESTS_PER_WINDOW = 8;

// Modelo fixo elegível para os créditos gratuitos do AI Gateway.
// Não aceitar modelos enviados pelo browser nem modelos arbitrários por env var.
const AI_GATEWAY_URL = 'https://ai-gateway.vercel.sh/v1/chat/completions';
const AI_GATEWAY_MODEL = 'openai/gpt-oss-120b';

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

  // Em deployments Vercel, o token OIDC é injetado no pedido recebido.
  // A chave opcional permite desenvolvimento local, sem expor credenciais ao browser.
  const oidcToken = req.headers['x-vercel-oidc-token'];
  const apiKey = process.env.AI_GATEWAY_API_KEY || (Array.isArray(oidcToken) ? oidcToken[0] : oidcToken);
  if (!apiKey) {
    return res.status(503).json({
      error: 'Autenticação do AI Gateway ainda não está disponível.',
      detail: 'Confirma que os tokens OIDC estão ativos no projeto Vercel.'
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
    'Explica os fatores a favor e contra, riscos, cenários e condições que invalidariam a leitura. Não prometas retornos nem apresentes uma conclusão como certeza.',
    'Não executes ordens, não peças chaves privadas, seed phrases, passwords ou credenciais de carteiras.',
    'Isto é informação educativa e não aconselhamento financeiro personalizado.'
  ].join(' ');

  const userContent = context
    ? 'PERGUNTA:\n' + question + '\n\nCONTEXTO / DADOS FORNECIDOS:\n' + context
    : question;

  try {
    const upstream = await fetch(AI_GATEWAY_URL, {
      method: 'POST',
      headers: {
        'Authorization': 'Bearer ' + apiKey,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
      },
      body: JSON.stringify({
        model: AI_GATEWAY_MODEL,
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
      const detail = payload.error && (payload.error.message || payload.error) || payload.message || ('AI Gateway HTTP ' + upstream.status);
      return res.status(upstream.status === 429 ? 429 : upstream.status >= 400 && upstream.status < 500 ? 502 : 503).json({
        error: 'O motor de IA não conseguiu responder.',
        detail: String(detail).slice(0, 500)
      });
    }

    const answer = payload.choices && payload.choices[0] && payload.choices[0].message && payload.choices[0].message.content;
    if (typeof answer !== 'string' || !answer.trim()) {
      return res.status(502).json({ error: 'O motor devolveu uma resposta vazia ou num formato inesperado.' });
    }

    return res.status(200).json({
      answer: answer.trim(),
      model: payload.model || AI_GATEWAY_MODEL,
      routedVia: upstream.headers.get('x-routed-via') || null,
      usage: payload.usage || null,
      updatedAt: new Date().toISOString()
    });
  } catch (error) {
    const timeout = error && (error.name === 'TimeoutError' || error.name === 'AbortError');
    return res.status(timeout ? 504 : 502).json({
      error: timeout ? 'O motor de IA excedeu o tempo limite.' : 'Não foi possível contactar o Vercel AI Gateway.',
      detail: String(error && error.message || error).slice(0, 300)
    });
  }
};
