<p align="center">
  <img src="frontend/assets/logo-helix.png" width="112" alt="Logo da Helix" />
</p>

# Helix

**0.6.0-alpha.1 · Desktop e Controle Central**

Helix é uma IA pessoal em desenvolvimento para Windows, com aplicativo desktop, interface web, conversa por texto e voz, modelos da OpenAI ou locais pelo Ollama e integração com o chat da Twitch.

O backend centraliza a escolha do modelo e as configurações. O perfil privado e o público têm limites diferentes de acesso ao contexto e às ações no computador.

Esta versão é uma **prévia de desenvolvimento**: as funções estão implementadas, mas a instalação em outras máquinas e o uso integrado ainda precisam de validação. Não há instalador distribuído nesta versão.

[Instalação e execução](docs/getting-started.md) · [Configuração de exemplo](.env.example) · [Persona e regras atuais](docs/persona/current_behavior.md) · [Histórico de mudanças](CHANGELOG.md) · [Documentação](docs/README.md)

## O que existe hoje

| Área | Recursos |
| --- | --- |
| Desktop Windows | Cliente WPF em .NET 10, conversas, pesquisa, tela de abertura, ícone e controles nativos de janela. |
| Interface web | Command Center, chat, espaços privado/público, monitoramento do PC e interação por voz. |
| Inteligência | OpenAI e Ollama, escolha central de provedor/modelo, teste de conexão e preparação do modelo local. |
| Configurações | Painel no desktop com abas Inteligência, Modos, Voz, Integrações, Sessão e Logs. |
| Voz | Edge TTS, reprodução por trechos, preparação paralela, mute somente de áudio, volume e interrupção. Fallbacks locais dependem dos mecanismos instalados. |
| Twitch | Listener de chat, validação de credenciais, conversa pública e reprodução de voz no PC para captura pelo OBS. |
| Dados e conhecimento | PostgreSQL para dados estruturados e histórico; integração com Obsidian e biblioteca com revisão antes da publicação. |
| Acompanhamento | Tempos do chat/TTS/reprodução, tokens informados pelo provedor, memória, fila de áudio e logs da sessão com filtro e exportação. |

O desktop é o cliente de conversa e controle. A experiência de voz e o Command Center também usam a interface web; as interfaces não têm todas as mesmas funções.

## Modelos de IA

A Helix usa um modelo de conversa selecionado no backend. A configuração atual do projeto tem estas referências:

| Execução | Provedor | Modelo padrão configurado | Onde processa a conversa |
| --- | --- | --- | --- |
| Local | Ollama | `qwen3.5:9b` | No computador que executa o Ollama. |
| API | OpenAI | `gpt-5-mini` | Na API da OpenAI, usando sua chave e a cobrança da sua conta. |

Os nomes acima são padrões configuráveis, não uma indicação em tempo real do modelo ativo na sua instalação. A aba **Inteligência** do desktop permite escolher o provedor e o modelo; desktop, web e Twitch seguem essa escolha central. O modelo não é treinado pelo projeto Helix: a aplicação fornece a persona, o contexto e as ferramentas ao modelo escolhido.

### Modelo local pelo Ollama

O modelo local de referência é **`qwen3.5:9b`**, executado pelo servidor Ollama em `127.0.0.1:11434`. Os pesos são baixados separadamente; não estão incluídos neste repositório.

```powershell
ollama pull qwen3.5:9b
```

Para a escolha inicial no `.env`:

```dotenv
USE_GPT=false
OLLAMA_MODEL=qwen3.5:9b
OLLAMA_KEEP_ALIVE=1h
```

Se já houver uma escolha salva pelo painel, ela prevalece sobre o `.env`. Nesse caso, selecione **Ollama** no painel e salve. Trocar o modelo no painel não baixa seus pesos automaticamente; instale antes o modelo desejado.

O controlador de inicialização prepara o Ollama somente quando ele é o provedor selecionado. Ele verifica o servidor, inicia-o se necessário e carrega o modelo antes de liberar o backend. A primeira carga pode levar mais tempo; `keep_alive` solicita que o modelo permaneça carregado para reduzir novas cargas. Na execução direta do Uvicorn, essa preparação fica por sua conta.

RAM, VRAM e velocidade dependem do modelo instalado, da quantização, do contexto e do hardware. Não há um requisito mínimo de memória validado para todas as máquinas nesta prévia. A aba **Sessão** mostra os modelos carregados e as informações de memória reportadas pelo Ollama.

### Modelo de conversa e voz são escolhas diferentes

Usar Ollama mantém a inferência da conversa no servidor local configurado, mas não torna toda a Helix offline. A voz principal usa **Edge TTS**, que precisa de internet; Twitch e outras integrações também podem acessar serviços externos. A voz não é gerada pelo `qwen3.5:9b` nem pelo `gpt-5-mini` neste fluxo.

O guia de [OpenAI ou Ollama](docs/getting-started.md#openai-ou-ollama) detalha a configuração dos dois provedores. Ao mudar os modelos padrão do projeto, atualize esta seção e o `.env.example` junto das configurações do backend.

## Persona e comportamento

A direção atual é uma conversa **curta, natural e reativa**, com humor contextual, ironia e sarcasmo quando combinam. A persona ativa orienta respostas casuais de uma a três frases, sem listas, tutoriais, opções ou perguntas genéricas de encerramento. Também pede curiosidade específica, desenvolvimento do assunto quando fizer sentido, reconhecimento de incerteza e ausência de emojis/emoticons.

O backend usa atualmente a persona de interação simples. Os prompts antigos e os mecanismos mais amplos de tom/repertório continuam no código, mas não representam integralmente o caminho ativo. A descrição antiga centrada em vaidade, lore de hardware e respostas ensaiadas ficou como histórico de experimentos.

As regras públicas incluem bloqueios de ações locais, tentativas de mudar modo pelo chat, pedidos de dados privados e padrões de prompt injection, além de filtragem da resposta. A identidade da conversa não concede acesso ao PC.

Veja [o comportamento atual e suas fontes no código](docs/persona/current_behavior.md).

## Como as partes se conectam

```mermaid
flowchart LR
    Desktop[Desktop Windows] --> Backend[Backend FastAPI · 8001]
    Web[Interface web] --> Backend
    Twitch[Chat Twitch] --> Listener[Listener local]
    Listener --> Backend
    Backend --> Modelo[OpenAI ou Ollama]
    Backend --> Banco[PostgreSQL]
    Backend --> Obsidian[Obsidian / Biblioteca]
    Backend --> Listener
    Listener --> Voz[Voz no PC]
    Voz --> OBS[Captura pelo OBS]
```

A Helix recebe mensagens da Twitch e responde por voz. **O listener não publica respostas textuais no chat.** O OBS é configurado separadamente para capturar o áudio do computador.

## Começar a usar

Requisitos principais: Windows, Python 3.11, PostgreSQL configurado e, para o desktop, SDK .NET 10. A OpenAI exige uma chave de API própria; o Ollama exige instalação e um modelo local disponível. Edge TTS usa internet mesmo com o modelo de conversa local.

Na raiz do repositório, em PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Preencha o `.env` e prepare o banco conforme o [guia de instalação](docs/getting-started.md). Em um ambiente configurado:

```powershell
# Terminal 1: banco → modelo selecionado → backend.
.\.venv\Scripts\python.exe scripts/backend_lifecycle.py

# Terminal 2: aplicativo desktop.
dotnet run --project Helix.desktop/Helix.desktop.csproj
```

Interface web: [127.0.0.1:8001/app/](http://127.0.0.1:8001/app/). Documentação da API: [127.0.0.1:8001/docs](http://127.0.0.1:8001/docs).

O controlador automático do banco está adaptado ao serviço Windows **`postgresql-helix-18`**, na porta **5433**. Outro ambiente pode manter o banco ligado manualmente e executar o backend diretamente. O guia explica as duas formas; o clone não instala nem configura o PostgreSQL sozinho.

## Configurações e modos

- A primeira escolha de modelo vem do `.env`. Depois de salvar no painel, `data/settings.json` passa a prevalecer.
- A escolha do backend vale para desktop, web e Twitch. Uma chave inválida da OpenAI não ativa automaticamente o Ollama.
- O modo privado/público é separado da conexão com a Twitch. A origem Twitch continua pública mesmo com as conversas locais no perfil privado.
- **Pausar respostas**, **mutar áudio** e **interromper a fala atual/fila pendente** são controles diferentes.
- Os logs em memória pertencem à execução atual e têm limite de 1.500 entradas.

Detalhes: [painel de configurações](docs/architecture/settings_panel.md) e [biblioteca da Helix](docs/architecture/helix_library.md).

## Desenvolvimento e testes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
node --test tests/test_voice_pipeline.cjs
dotnet build Helix.desktop/Helix.desktop.csproj
dotnet run --project tests/windows_smoke/WindowsSmoke.csproj --no-launch-profile
```

Node.js é usado nos testes do áudio web; não há etapa npm para servir o frontend atual. Há exemplos de depuração do VS Code em [`docs/examples/vscode/`](docs/examples/vscode/).

## Limites desta prévia

- Backend e desktop foram preparados para uso no próprio computador; a porta esperada pelos clientes é 8001. A API não deve ser publicada diretamente na internet como serviço pronto para múltiplos usuários.
- O contexto da persona simples prioriza a conversa corrente. A existência de módulos de memória e Obsidian não significa que todo esse conteúdo seja injetado em cada resposta.
- O primeiro carregamento de um modelo local pode ser demorado. Latência e memória variam com modelo, contexto e hardware.
- Alguns módulos antigos ainda têm caminhos ou links específicos do ambiente de desenvolvimento. O `.env.example` e o guia indicam os ajustes principais.
- O perfil público e os filtros são uma implementação em desenvolvimento, sujeita a testes.

## Estrutura do repositório

```text
Helix.desktop/   Aplicativo Windows em WPF
backend/         API, modelos, conversa, ferramentas e integrações
frontend/        Command Center e chat web
scripts/         Inicialização, Twitch e ferramentas de desenvolvimento
tests/           Testes Python, áudio web e verificações WPF
docs/            Guias, arquitetura e histórico de experimentos
```

As versões anteriores estão registradas no [CHANGELOG](CHANGELOG.md). `.env`, conversas, logs, preferências locais, ambientes virtuais e binários gerados não fazem parte do código publicado.
