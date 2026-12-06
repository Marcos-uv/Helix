# Painel de configurações

O botão de configurações do desktop abre o painel dentro da janela principal.
As escolhas são centralizadas no backend e valem para desktop, web e Twitch.

## Abas

- **Inteligência:** provedor, modelo, catálogo disponível e preparação/teste da conexão.
- **Modos:** perfil privado/público e pausa de novas respostas.
- **Voz:** mute somente do áudio, volume, voz, teste da configuração salva e interrupção das falas atuais e pendentes.
- **Integrações:** estado do banco, Obsidian e Twitch; conexão/desconexão explícita da Twitch e chave para pausar a integração com o Obsidian.
- **Sessão:** identificação e início da execução, duração, solicitações, falhas, média das últimas 200 respostas, fila de áudio, memória e tokens informados pelos provedores.
- **Logs:** registros da execução atual, filtros por nível e texto e exportação com credenciais ocultadas.

Salvar aplica as preferências. Os botões de testar, interromper, conectar e desconectar executam a ação imediatamente. O modo público e a conexão da Twitch são independentes. A Twitch mantém seu perfil público mesmo quando as conversas locais estão no perfil privado.

Restaurar padrões retorna aos modelos/provedor definidos no `.env` e aos valores padrão dos demais controles. Não altera o `.env` nem as credenciais. Mudanças no modelo ativo são validadas antes de gravar.

## Persistência e execução

`data/settings.json` contém somente preferências sem credenciais. Na ausência desse arquivo, o backend usa o `.env`. Depois de salvar pelo painel, a escolha salva prevalece. Esses arquivos de execução estão em `data/`, ignorado pelo Git.

O controle de interrupção de áudio é compartilhado com o processo separado da Twitch. Na web, o estado de áudio é consultado durante a fala a cada 750 ms. No PC, o reprodutor verifica a interrupção durante a reprodução. As vozes de fallback dependem dos mecanismos instalados e podem diferir da voz Edge escolhida.

O painel pode iniciar o listener da Twitch sem abrir terminal adicional. O listener informa a conexão confirmada pelo IRC, e seu conteúdo de terminal aparece nos logs da sessão do backend quando iniciado pelo painel. No encerramento do backend, somente o listener iniciado por ele é encerrado. Um listener aberto manualmente continua independente; reinicie-o após atualizar o código para habilitar os novos controles compartilhados.

Pausar Obsidian bloqueia consultas, comandos, registros automáticos e publicação no vault. Não desliga o aplicativo Obsidian nem o banco. O ciclo de vida do PostgreSQL continua sob o controle da inicialização do backend.

Os registros em memória têm limite de 1.500 entradas e são reiniciados junto do backend. A lista mostra até 400 entradas filtradas; a exportação inclui até 1.500. Contadores de tokens abrangem as chamadas de chat deste backend, sem estimativa monetária. O uso de memória do modelo vem do Ollama; a memória do backend e a RAM do PC são medidas separadamente.

As rotas `/admin/settings` aceitam somente chamadas locais e verificam a origem do navegador. O painel não inclui diagnóstico de rede.
