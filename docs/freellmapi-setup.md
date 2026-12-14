# FreeLLMAPI — configuração do JC Trading Terminal 3.0

A integração é feita através de uma função serverless em `api/ai-analysis.js`. O browser chama apenas `/api/ai-analysis`; a chave unificada do FreeLLMAPI permanece no servidor e nunca é enviada para o iPhone ou para o browser.

## 1. Preparar o FreeLLMAPI

1. Instala e aloja o FreeLLMAPI num servidor acessível pela Vercel. O endereço `localhost` não funciona a partir da Vercel.
2. Na área Keys do FreeLLMAPI, adiciona pelo menos um fornecedor/modelo e cria uma unified API key.
3. Testa o endpoint no Playground do FreeLLMAPI.
4. Confirma que o endpoint OpenAI-compatible está disponível em `/v1/chat/completions`. O modelo `auto` permite ao router selecionar um modelo elegível.

Documentação oficial: https://github.com/Pendia/FreeLLMAPI e https://freellmapi.co/

## 2. Variáveis de ambiente na Vercel

Adicionar ao projeto Vercel, pelo menos no ambiente Preview:

- `FREELLMAPI_BASE_URL`: origem HTTPS do teu servidor FreeLLMAPI, sem o caminho `/v1` (ex.: `https://ai-gateway.example.com`).
- `FREELLMAPI_API_KEY`: unified API key criada no FreeLLMAPI.
- `FREELLMAPI_MODEL`: opcional; por omissão é `auto`.

Não colocar a chave em `index.html`, `quantum.html`, ficheiros JavaScript públicos ou no GitHub. Depois de guardar as variáveis, fazer novo deployment Preview.

## 3. Testar

Abrir Quantum Intelligence no Preview e usar o bloco **JC AI Analyst**. Começar com uma pergunta simples e sem dados privados. Confirmar no painel de resposta o modelo/rota devolvidos, quando disponibilizados pelo gateway.

## Segurança e limites

- A chave é lida apenas no servidor.
- A função aceita apenas POST, limita pergunta/contexto a 6.000 caracteres cada e usa timeout de 45 segundos.
- Não enviar seed phrases, chaves privadas, passwords, dados pessoais ou credenciais.
- O FreeLLMAPI é uma dependência externa autoalojada; disponibilidade, quotas e políticas dos fornecedores continuam a aplicar-se.
- Esta integração não envia ordens nem altera dados de mercado existentes.
