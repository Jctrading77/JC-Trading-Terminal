# JC AI Analyst — GroqCloud (plano gratuito)

A integração usa a API OpenAI-compatible da Groq. O iPhone chama apenas `/api/ai-analysis`; a chave Groq fica guardada exclusivamente como variável de ambiente no servidor Vercel.

## Plano e limites

- Endpoint: `https://api.groq.com/openai/v1/chat/completions`.
- Modelo fixo: `openai/gpt-oss-120b`.
- A Groq disponibiliza um Free Plan sem exigir método de pagamento para começar. O plano tem limites por organização e por modelo; consulta sempre a página Limits da tua conta.
- A documentação atual da Groq apresenta, para GPT OSS 120B no Free Plan, limites base de 10 pedidos/minuto, 100 pedidos/dia, 8.000 tokens/minuto e 200.000 tokens/dia. Os limites exatos da organização podem variar.
- Não atualizar para Developer, não adicionar método de pagamento e não ativar faturação. Ao atingir os limites gratuitos, os pedidos param com erro 429 até haver quota disponível.

Fontes oficiais: https://console.groq.com/docs/billing-faqs e https://console.groq.com/docs/rate-limits

## Criar a chave Groq

1. Abre https://console.groq.com/ e cria/entra na tua conta.
2. Na área API Keys, cria uma chave nova para o JC Trading Terminal.
3. Copia a chave uma única vez e não a envies por mensagem nem a coloques no GitHub.

## Guardar a chave na Vercel

1. Abre o projeto Vercel `jc-trading-terminal-3-preview`.
2. Vai a Settings → Environment Variables.
3. Cria `GROQ_API_KEY` com a chave copiada.
4. Seleciona apenas Preview e, se possível, limita à branch `feat/freellmapi-ai-copilot`.
5. Guarda e faz redeploy do Preview.

Não é necessário criar uma chave Vercel AI Gateway nem associar cartão à Groq. Não adicionar esta variável a Production antes da validação.

## Segurança

- A chave é lida apenas pela função server-side; nunca é enviada ao browser.
- A função aceita apenas POST, limita pergunta/contexto a 6.000 caracteres cada, aplica limite temporário de pedidos por IP e timeout de 45 segundos.
- O modelo está fixo no servidor para impedir que o cliente selecione modelos pagos.
- Não enviar seed phrases, chaves privadas, passwords, dados pessoais ou credenciais.
- A análise não executa ordens nem altera dados de mercado.
- A limitação por IP em memória é best-effort e não substitui rate limiting distribuído.

## Segunda fase: FreeLLMAPI no Mac

A instalação local será opcional. O Mac poderá executar FreeLLMAPI, enquanto a cloud Groq continua a servir o iPhone mesmo com o Mac desligado. Para acesso remoto ao Mac, usar uma ligação privada autenticada e nunca expor a porta do serviço diretamente à Internet.
