# Instalação e execução

Este guia acompanha a prévia `0.6.0-alpha.1`. O ambiente principal é Windows com PowerShell. Os comandos partem da raiz do clone; substitua caminhos, nomes de banco e credenciais pelos do seu ambiente.

## Requisitos

- Git e Python 3.11 de 64 bits. As dependências Python foram validadas com 3.11.9.
- PostgreSQL instalado, usuário com acesso ao banco e um banco criado para a Helix.
- SDK .NET 10 para compilar/executar o cliente WPF.
- Chave da API OpenAI ou Ollama com o modelo escolhido instalado.
- Internet para OpenAI, Edge TTS e Twitch. Usar Ollama não torna automaticamente a cadeia de voz offline.
- Node.js para executar os testes do áudio web, caso vá desenvolver o projeto.

O Coqui é opcional em execução e fica desabilitado por padrão, embora o pacote `TTS` ainda esteja incluído no `requirements.txt`. A instalação completa pode baixar dependências grandes. A captura de microfone também depende do dispositivo e das bibliotecas de áudio do Windows.

## Preparar o projeto

```powershell
git clone https://github.com/Marcos-uv/Helix.git
Set-Location Helix
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Se o `.env` já existe, preserve-o em vez de sobrescrevê-lo. Preencha `DATABASE_URL`, o provedor inicial e, quando necessário, as credenciais de OpenAI/Twitch. O `.env` não é versionado.

`HELIX_USER_NAME` define o usuário local das conversas e memórias. Para manter dados de uma instalação anterior, use o mesmo identificador já usado nela; mudar essa opção não renomeia automaticamente os registros existentes. O padrão genérico para novas instalações é `usuario`.

## PostgreSQL

Crie um banco e um usuário próprios pelo pgAdmin ou por outra ferramenta de administração. O backend cria as tabelas ausentes na inicialização; isso não substitui a instalação do PostgreSQL, a criação do banco nem um sistema completo de migrações.

Exemplo de endereço, sem credenciais reais:

```dotenv
DATABASE_URL=postgresql://helix:troque_esta_senha@127.0.0.1:5433/helix
```

Use a porta realmente configurada no seu PostgreSQL. A porta do banco e a do backend são distintas: **5433** é o ambiente local utilizado pelo controlador da Helix; **8001** é a API. Senhas com caracteres reservados precisam de codificação apropriada na URL de conexão.

Há duas formas de inicializar:

### Controlador usado no ambiente atual

```powershell
.\.venv\Scripts\python.exe scripts/backend_lifecycle.py
```

Ele verifica o banco, prepara o modelo selecionado e só então inicia o backend na porta 8001. Para o controle automático do banco, o serviço Windows precisa se chamar **`postgresql-helix-18`** e atender localmente na porta **5433**. O script não instala esse serviço e não altera automaticamente seu tipo de inicialização.

Se o banco estiver desligado e corresponder a esse ambiente, o Windows pode pedir autorização para iniciar o controlador do serviço. O backend permanece sem elevação. No encerramento, o controlador aguarda a saída do backend e encerra somente o serviço que ele próprio iniciou. Um banco que já estava ligado é preservado.

Não execute outro backend na porta 8001 ao mesmo tempo. `--smoke-test` inicia e encerra o backend como teste do ciclo; ele pode iniciar serviços/modelo e não é uma simples verificação de configuração.

### Outro serviço, outra porta ou banco gerenciado manualmente

Ligue o PostgreSQL por sua ferramenta habitual e confirme o `DATABASE_URL`. Você pode usar o controlador acima com o banco já disponível, ou iniciar diretamente:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

A execução direta não prepara o Ollama nem controla o ciclo de vida do serviço do banco. Para desenvolvimento com recarga, acrescente `--reload`, mantendo apenas uma instância do backend.

## OpenAI ou Ollama

Escolha inicial com OpenAI:

```dotenv
USE_GPT=true
OPENAI_API_KEY=preencha_sua_chave
OPENAI_MODEL=gpt-5-mini
```

Escolha inicial com Ollama:

```dotenv
USE_GPT=false
OLLAMA_MODEL=qwen3.5:9b
OLLAMA_KEEP_ALIVE=1h
```

Instale o Ollama e baixe o modelo antes de usá-lo, por exemplo:

```powershell
ollama pull qwen3.5:9b
```

Esse modelo é o padrão atual, não um requisito mínimo de hardware. Escolha outro modelo compatível se necessário e use seu nome exato no `.env` ou no painel.

O controlador verifica/inicia o servidor local e faz a primeira carga quando Ollama é o provedor escolhido. O servidor/modelo local não é encerrado automaticamente com o backend; o servidor pode ser compartilhado e a permanência do modelo segue o `keep_alive`.

Na execução direta do Uvicorn, mantenha o Ollama disponível por conta própria. O aplicativo do Ollama pode já estar atendendo em `127.0.0.1:11434`; se não estiver, use `ollama serve` em outro terminal.

Depois de salvar uma configuração no desktop, **`data/settings.json` prevalece sobre o `.env`**. Troque o provedor pelo painel ou use Restaurar padrões para retomar os padrões do `.env`. Uma chave inválida não produz fallback automático para Ollama. Reinicie o backend após alterar credenciais no `.env`.

## Abrir as interfaces

Com o backend disponível, em outro terminal:

```powershell
dotnet run --project Helix.desktop/Helix.desktop.csproj
```

O desktop não inicializa sozinho o banco e o backend. Ele espera a API local em **8001**. Para a interface web, abra `http://127.0.0.1:8001/app/`; o chat web separado fica em `http://127.0.0.1:8001/app/chat.html`.

No VS Code, os modelos de configuração estão em [examples/vscode](examples/vscode/). Copie-os para `.vscode` apenas se ainda não tiver suas próprias configurações. Eles incluem o backend com ciclo de vida, o desktop e o listener. O nome local antigo “Backend Helix (teste banco)” também executa banco **e backend**, não somente o banco.

## Twitch e voz

Preencha `TWITCH_BOT_TOKEN`, `TWITCH_BOT_NICK` e `TWITCH_CHANNEL`. O nick precisa corresponder à conta autorizada; o token precisa permitir leitura IRC com `chat:read`. O listener valida conta, permissões e canal antes de ouvir mensagens.

Você pode conectar/desconectar pela aba Integrações do desktop ou executar manualmente:

```powershell
.\.venv\Scripts\python.exe scripts/twitch_chat_listener.py
```

Não abra o listener manualmente se ele já foi iniciado pelo painel. Para verificar as credenciais sem processar conversas, existe a opção `--check`; `--check-irc` também autentica e entra no canal para testar a conexão, sem enviar mensagens ao chat.

As mensagens chegam ao backend com origem pública. A resposta é reproduzida no PC; configure o OBS para capturar essa saída. O listener não escreve a resposta no chat. Ao encerrar o backend, o listener iniciado por ele é encerrado; um listener manual é independente.

O mute de áudio mantém o texto. A pausa de respostas impede novas respostas. Interromper fala cancela falas atuais e pendentes; novas respostas posteriores podem falar novamente. O teste de voz no painel usa a voz já salva e toca no computador.

## Obsidian e contexto

Os caminhos padrão ficam em `Documents/Helix Vault` no perfil do usuário. Ajuste `OBSIDIAN_ROOT_PATH`, `OBSIDIAN_BRAIN_PATH` e `OBSIDIAN_LOGS_PATH` no `.env` quando necessário. Se quiser usar os padrões, deixe essas variáveis ausentes, não vazias.

Configure `HELIX_PROJECT_ROOT` com a raiz do clone para ferramentas que consultam o próprio projeto; `.` funciona quando a execução parte da raiz, como nos comandos deste guia.

Pausar Obsidian no painel bloqueia consultas, comandos, registros automáticos e publicação no vault. Não desliga o aplicativo Obsidian. A persona simples ativa também limita o contexto automático; veja [persona e regras](persona/current_behavior.md).

## Validação e manutenção

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
node --test tests/test_voice_pipeline.cjs
dotnet build Helix.desktop/Helix.desktop.csproj
dotnet run --project tests/windows_smoke/WindowsSmoke.csproj --no-launch-profile
```

Os testes não substituem uma conversa real, a reprodução audível nem a validação das suas credenciais. Para atualizar o executável enquanto desenvolve, feche o desktop antes da compilação se o Windows estiver bloqueando sua substituição.

Os antigos `start_helix.bat` e `start_helix_ollama.bat` foram retirados: usavam caminho fixo, porta antiga e esperas fixas. Use os comandos acima ou as configurações de depuração atuais.
