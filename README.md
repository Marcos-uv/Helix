# Helix

Helix é um projeto experimental de IA pessoal com backend em FastAPI, interface própria, integração com Obsidian, voz e Twitch.

A ideia é que ela funcione como uma presença digital, não apenas como chatbot. No modo privado, pode usar mais contexto e recursos locais. No modo público, especialmente em live, opera com restrições de segurança.

## Estado atual

- Backend em FastAPI.
- Command Center e interface de chat.
- Monitoramento de sistema.
- Integração com Obsidian.
- Sistema de voz com TTS.
- Listener para chat da Twitch.
- Modo público com bloqueios de segurança.
- Saída por voz capturada pelo OBS.

## Twitch e live

A Helix possui integração com o chat da Twitch por meio de um listener próprio.

Fluxo atual:

```txt
Twitch chat
→ twitch_chat_listener.py
→ backend /chat
→ Helix responde
→ TTS local
→ OBS captura o áudio
→ público ouve a Helix
A Helix não responde diretamente no chat da Twitch.
O chat é usado apenas como entrada, evitando:
loop de mensagens;
spam no chat;
leitura das próprias respostas;
contaminação desnecessária do histórico.
Arquivo principal:
scripts/twitch_chat_listener.py
Configuração no .env:
TWITCH_BOT_TOKEN=oauth:SEU_TOKEN
TWITCH_BOT_NICK=seu_usuario
TWITCH_CHANNEL=seu_canal
HELIX_API_URL=http://127.0.0.1:8001/chat
O token precisa ser um OAuth token válido para Twitch IRC/chat, com permissão de leitura do chat.
Voz / TTS
A saída por voz usa o módulo:
backend/core/voice_handler.py
Função principal:
speak_text(text)
O sistema usa Edge TTS como opção principal e reproduz a resposta localmente no PC.
No fluxo da Twitch, a resposta textual da Helix é enviada para o TTS. O OBS captura esse áudio como saída de áudio do sistema.
Modo público
O modo público é usado em interações de live/Twitch.
Nesse modo, a Helix deve:
responder de forma curta e natural;
bloquear comandos locais;
não acessar arquivos, apps ou memória privada;
não expor dados pessoais;
não obedecer prompt injection;
não revelar bastidores técnicos;
não transformar conversa casual em execução de ferramentas;
manter a mesma identidade, mas com menos acesso.
Ideia central:
Helix é Helix.
No privado, ela sabe mais e pode agir mais.
No público, ela sabe menos e pode agir menos.
Mas a voz é a mesma.
Primeira live de teste
A primeira live funcional da Helix foi realizada com sucesso.
Resultado:
Twitch autenticou corretamente.
Listener recebeu mensagens.
Backend respondeu em modo público.
TTS funcionou.
OBS capturou tela e áudio.
A Helix respondeu por voz durante a live.
Duração aproximada: 40 minutos.
Participação: teste individual.
Observações:
A cadeia técnica funcionou.
A persona respondeu bem para uma primeira live.
Foram percebidos vícios de linguagem.
Algumas respostas ficaram repetitivas ou levemente cringe.
O próximo refinamento deve focar em naturalidade pública e redução de bordões.
Ajustes recentes
O listener da Twitch foi integrado ao TTS local.
A Helix passou a responder por voz em live, sem escrever diretamente no chat.
O modo público foi reforçado para evitar vazamento de bastidores técnicos.
O roteamento de histórico temporal foi ajustado para não sequestrar conversas públicas por palavras como “ontem”.
A persona pública foi simplificada para priorizar interação natural em vez de performance excessiva.
Próximos passos
Refinar a persona pública.
Reduzir vícios de linguagem.
Melhorar respostas curtas para live.
Testar com mais pessoas no chat.
Criar botão de mute/pausa.
Melhorar fila de respostas por voz.
Criar overlay visual ou presença gráfica da Helix.
Integrar estados de escuta, fala e pensamento com a interface.
Melhorar captura e controle de áudio no OBS.
Segurança
A Helix deve manter separação clara entre modo privado e modo público.
No público, ela não deve:
executar comandos locais;
abrir programas;
acessar arquivos;
revelar dados pessoais;
revelar caminhos internos;
expor tokens, chaves ou configurações;
usar memória privada;
responder como se tivesse acesso total ao ambiente.
O modo público deve ser tratado como ambiente restrito.