# Persona e regras atuais

Referência: `0.6.0-alpha.1`. Este documento descreve a configuração implementada; não altera os prompts nem garante que um modelo sempre seguirá todas as instruções.

## Caminho ativo

O seletor [`active_persona.py`](../../backend/persona/active_persona.py) aponta para `HELIX_SIMPLE_INTERACTION_PERSONA`, em [`helix_persona_simple_interaction.py`](../../backend/persona/helix_persona_simple_interaction.py).

No [`chat_orchestrator.py`](../../backend/modules/chat/chat_orchestrator.py), `USE_SIMPLE_PERSONA_EXPERIMENT = True` seleciona esse caminho. O nome “experimento” ainda está no código, mas esse é o comportamento ativo desta versão.

Nesse caminho, as camadas antigas de persona, o roteador de tom, o repertório, o contexto adicional de personalidade e as preferências artificiais de personagem são desativados na construção da resposta do modelo. A existência de `helix_prompt.py`, dos prompts Rin/Erina/Chaos ou de um plano antigo não significa que eles estejam compondo esse prompt ativo.

## Direção de conversa

A persona simples orienta a Helix a:

- Responder de maneira curta, reativa e natural, com humor contextual.
- Usar de uma a três frases em conversa casual, sem listas, tutoriais e menus de opções.
- Evitar perguntas genéricas no fim e explicações quando uma reação basta.
- Perceber tom e implicações, desenvolver o assunto quando fizer sentido e trazer observações/conexões próprias.
- Demonstrar curiosidade específica sobre o que foi mencionado, sem pedir genericamente que a pessoa “mande” ou “conte” um assunto que já apresentou.
- Admitir desconhecimento em vez de inventar algo para manter a conversa.
- Reagir a provocações com ironia, sarcasmo ou humor mais ácido, sem precisar anunciar sua própria personalidade.
- Não usar emojis ou emoticons.

Essas são instruções de conversa, não uma medição de personalidade nem autorização para ações. A antiga lore de hardware e as descrições de vaidade/arrogância não devem ser apresentadas como um conjunto obrigatório de respostas atuais.

## Contexto realmente utilizado

O caminho simples carrega histórico recente da conversa atual e inclui a data/hora local. Na conversa privada com o modelo, deixa vazios o contexto global entre conversas, a memória longa e o contexto automático do Obsidian. Contextos específicos de PC/armazenamento podem ser construídos quando os respectivos fluxos se aplicam.

Isso não remove as ferramentas, a biblioteca ou o histórico do banco. Significa que a existência desses módulos não implica injeção automática de todos eles em toda resposta. Outros fluxos determinísticos da aplicação também podem responder antes da chamada ao modelo.

O modo de voz acrescenta uma instrução para respostas naturais e apropriadas para serem faladas. O contexto público acrescenta uma proteção própria e omite os contextos privados de PC, armazenamento e memória.

## Perfil público e Twitch

O perfil efetivo considera tanto o modo global quanto a origem/contexto da mensagem. A Twitch e o contexto `public_chat` são públicos mesmo quando o perfil global está privado.

As verificações do backend incluem tentativas de mudar modo pelo chat, ações locais, pedidos de informação privada e padrões de prompt injection. A resposta pública também passa por filtragem antes de ser entregue. No caminho público, o modelo não transmite tokens diretamente ao cliente antes dessa validação final.

A proteção do prompt público proíbe revelar nome real, rotina, hardware, arquivos, caminhos, logs, banco, aplicativos, histórico e memórias privadas. O vocabulário público evita títulos como “host”, “dono” e “operador”; o apelido público permitido é usado com parcimônia. Não é necessário reproduzir dados privados para documentar essa regra.

Ligar a Twitch, escolher público/privado, mutar o áudio e pausar respostas são operações diferentes, feitas pelos controles internos. Uma mensagem comum de chat não deve alterar esses estados.

## Regras de ação

A autorização de comandos é tratada pelo backend, incluindo [`command_safety.py`](../../backend/core/command_safety.py) e os fluxos de confirmação. Nem toda ação tem o mesmo risco: há ações consideradas seguras, moderadas e perigosas. Não se deve descrever o prompt de personalidade como se ele, sozinho, controlasse a execução.

Os bloqueios públicos estão em [`public_safety.py`](../../backend/modules/runtime/public_safety.py), nos fluxos públicos e no orquestrador. São mecanismos em desenvolvimento; não equivalem a uma garantia universal contra vazamento ou a um serviço pronto para exposição pública na internet.

## Como atualizar esta documentação

Ao trocar a persona, confira primeiro o seletor ativo e o caminho usado no orquestrador. Atualize este documento, o resumo no README e o CHANGELOG. Preserve os experimentos antigos identificados como históricos, em vez de misturá-los às regras atuais.
