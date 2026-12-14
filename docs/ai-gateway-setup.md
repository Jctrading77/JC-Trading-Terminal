# JC AI Analyst — Vercel AI Gateway

A integração usa o endpoint OpenAI-compatible do Vercel AI Gateway. O iPhone chama apenas `/api/ai-analysis`; a autenticação é feita no servidor e a credencial nunca é enviada ao browser.

## Funcionamento e custos

- Endpoint: `https://ai-gateway.vercel.sh/v1/chat/completions`.
- Modelo inicial fixo: `openai/gpt-oss-120b`, incluído no conjunto elegível para os créditos gratuitos do AI Gateway.
- O endpoint não aceita um modelo indicado pelo browser nem permite escolher modelos pagos.
- Em deployments Vercel, a função utiliza o token OIDC recebido no header `x-vercel-oidc-token`.
- Não configurar recargas automáticas nem comprar créditos. Quando os créditos gratuitos disponíveis se esgotarem, os pedidos devem falhar em vez de mudar para um modelo pago.
- Os créditos gratuitos e os modelos elegíveis são definidos pela Vercel e podem mudar. Verifica o saldo e a lista de modelos elegíveis no painel AI Gateway antes de ativar a funcionalidade.

A Vercel documenta um nível gratuito com créditos mensais para um subconjunto de modelos, sujeito a limites por modelo. O GPT OSS 120B está incluído nesse nível, embora o modelo tenha preço por token fora dos créditos gratuitos. A integração não promete utilização ilimitada nem custo zero para além dos créditos gratuitos disponíveis.

## Configuração

1. Confirmar que o projeto Vercel tem geração de tokens OIDC ativa.
2. Não é necessário colocar uma chave no código nem no browser.
3. Para desenvolvimento local, pode ser definida a variável secreta `AI_GATEWAY_API_KEY`; nunca a coloques no GitHub ou em ficheiros públicos.
4. Manter as recargas automáticas desativadas e não adicionar saldo pago.
5. Fazer deployment Preview e testar uma pergunta curta.

## Segurança e limites

- A chave opcional de desenvolvimento e o token OIDC são usados apenas no servidor.
- A função aceita apenas POST, limita pergunta/contexto a 6.000 caracteres cada, aplica limite temporário de pedidos por IP e timeout de 45 segundos.
- O modelo está fixo no servidor para impedir que o cliente selecione acidentalmente um modelo pago.
- Não enviar seed phrases, chaves privadas, passwords, dados pessoais ou credenciais.
- A análise não executa ordens nem altera dados de mercado.
- A limitação por IP em memória é best-effort e não substitui rate limiting distribuído.

## Segunda fase: FreeLLMAPI no Mac

A instalação local será opcional. O Mac poderá executar FreeLLMAPI com Docker ou a aplicação macOS, enquanto a cloud continuará a servir o iPhone mesmo com o Mac desligado. Para acesso remoto ao Mac, usar uma ligação privada autenticada (por exemplo, uma VPN mesh), nunca expor a porta do serviço diretamente à Internet.
