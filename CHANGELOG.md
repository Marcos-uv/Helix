# Histórico de mudanças

## 0.6.0-alpha.1 — 2026-12-06

### Desktop e controle central

- Cliente Windows WPF/.NET 10 com conversas, busca, abertura e ícone da Helix.
- Comportamento nativo de janela, minimização, redimensionamento e controle de instância.
- Painel integrado à janela com Inteligência, Modos, Voz, Integrações, Sessão e Logs.
- Preferências centralizadas no backend e persistidas sem credenciais em `data/settings.json`.
- Escolha entre OpenAI e Ollama respeitada pelos clientes e pelo listener da Twitch.

### Voz, integrações e inicialização

- Reprodução de voz por trechos, preparação paralela e proteção do início de palavras curtas.
- Pausa de respostas separada do mute de áudio; volume, seleção/teste de voz e interrupção da fala/fila.
- Listener Twitch com validação de credenciais, controles de conexão e reprodução local para o OBS.
- Perfis privado/público e restrições de contexto e ações na origem Twitch.
- Pausa da integração com Obsidian.
- Inicialização coordenada do banco, preparação do Ollama quando selecionado e backend.
- Controlador Windows encerra somente o serviço de banco iniciado por ele, depois da saída do backend.

### Persona e observabilidade

- Persona ativa de interação simples: respostas casuais curtas, humor contextual, curiosidade específica e reconhecimento de incerteza.
- Orientação para não usar emojis/emoticons e não encerrar toda conversa com pergunta genérica.
- Data/hora local no contexto e prioridade ao histórico da conversa corrente.
- Caminho simples sem as antigas camadas automáticas de tom/repertório e sem injeção automática de memória longa/Obsidian na resposta do modelo.
- Tempos de chat/TTS/reprodução, contadores de tokens informados pelos provedores, memória e fila de áudio.
- Logs da execução atual com busca, filtro e exportação com credenciais ocultadas.

### Organização do projeto

- README, guia de instalação, índice de documentação, exemplos de configuração e descrição da persona alinhados ao código atual.
- Versão centralizada em `VERSION`, consumida pela API e pelos metadados do desktop.
- Remoção dos antigos iniciadores `.bat` com caminho/porta fixos e esperas arbitrárias.
- Exemplos de depuração portáveis, sem incluir as configurações locais do desenvolvedor.

Esta prévia reúne mudanças acumuladas desde a fase 0.5.1. Ainda não representa um instalador pronto ou validação de todos os ambientes. A conexão real com Twitch, os dispositivos de áudio e os modelos precisam de configuração e testes no ambiente de uso.

## Fase 0.5.1 — registro anterior

O README publicado descrevia uma atualização de estabilidade da persona, com GPT-5-mini, estilo casual mais curto e mudanças no núcleo social. O arquivo `VERSION` permaneceu em `0.5.0`, e não há tag `v0.5.1` no histórico consultado. A numeração foi alinhada nesta prévia, sem criar retroativamente uma publicação 0.5.1.

O [README daquela fase](docs/history/README-v0.5.1.md) foi preservado como histórico. Ele não descreve a persona ativa atual.

## 0.5.0 e anteriores

O repositório mantém as tags históricas `v0.5.0` e `v0.4.1`. Consulte os respectivos commits para os detalhes dessas fases; este histórico não inventa datas ou listas de mudanças não confirmadas.
