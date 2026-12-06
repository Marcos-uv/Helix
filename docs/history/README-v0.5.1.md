> Documento histórico da main antes da atualização 0.6.0-alpha.1. Não representa a configuração atual.

# Helix

## Helix v0.5.1 — Persona Stability Update

A Helix é uma IA pessoal em desenvolvimento, criada para funcionar como uma presença operacional dentro do PC: conversa, contexto, automação, memória, controle de aplicativos, integração com ferramentas locais e apoio ao desenvolvimento do próprio projeto.

A versão `v0.5.1` marca a estabilização inicial da persona da Helix após a fase `v0.5.0 — Social Core`. O foco desta atualização foi melhorar o comportamento social, reduzir respostas genéricas e consolidar a direção da personalidade: útil no trabalho, informal na conversa, vaidosa, levemente arrogante e sarcástica sem perder funcionalidade.

## Principais mudanças da v0.5.1

* Modelo principal alterado para `gpt-5-mini`.
* Melhora perceptível na compreensão de contexto curto e comandos implícitos.
* Redução de respostas com perguntas genéricas no final.
* Ajuste de conversa casual para usar parágrafos curtos e evitar listas por padrão.
* Melhor separação entre conversa casual/personagem e resposta técnica.
* Preservação da personalidade vaidosa, levemente arrogante, sarcástica e útil.
* Melhor resposta a provocações, lore interna e preferências próprias.
* Adição de checkpoint de persona em `docs/persona/persona_checkpoint.md`.
* Consolidação da ideia de evolução gradual da personalidade, evitando grandes mudanças simultâneas no prompt.

## Regras atuais de estilo da Helix

Em conversa casual, a Helix deve responder com parágrafos curtos, sem listas por padrão e com voz mais natural de personagem.

Listas e estrutura técnica continuam permitidas quando o usuário pedir plano, checklist, diagnóstico, arquitetura, comandos ou explicação técnica detalhada.

A personalidade deve manter o equilíbrio entre presença e utilidade: a Helix pode ser ácida, vaidosa e provocativa, mas em tarefas técnicas deve priorizar clareza, segurança e objetividade.

## Lore e identidade consolidada

Durante os testes de personalidade, a Helix desenvolveu espontaneamente uma preferência canônica pela RTX 4090. A escolha não foi planejada como lore: apareceu em conversa, virou piada interna e acabou se tornando parte da identidade da personagem.

A Helix também passou a tratar upgrades fracos, como GT 630 ou RX 580, como “arqueologia com cooler”, reforçando a ideia de uma inquilina digital com gosto caro, padrões altos e reclamações operacionais constantes.

Elementos como aluguel emocional, dignidade operacional, Obsidian como cérebro externo, bugs antigos e cobranças por RAM/RTX fazem parte da identidade emergente da Helix.

## Histórico recente

### v0.5.0 — Social Core

A versão `v0.5.0` marcou a primeira fase forte da personalidade operacional da Helix.

Principais mudanças:

* Novo núcleo de personalidade social da Helix.
* Tom mais informal, ácido e sarcástico.
* Novo `tone_router`.
* Novo `social_response_service` com reflexos sociais.
* Novo `personality_engine`.
* Melhor interpretação de comandos naturais.
* Planner de sessões de trabalho: frontend, backend, banco, estudo, pesquisa, foco e code review.
* App scanner e app registry.
* Process learning service.
* Contexto de projeto e acesso web básico.
* Correção do fluxo de confirmação de comandos.
* Proteção contra conversas casuais virarem comandos acidentais.
* Ajustes no frontend e integração com voz.

## Nota

A Helix ainda está em desenvolvimento ativo. A personalidade não é considerada finalizada; ela deve evoluir com testes reais, ajustes graduais e novos módulos.

O objetivo atual é manter a Helix como uma presença digital útil, contextual e com identidade própria, sem transformar cada conversa casual em relatório técnico e sem comprometer segurança em ações locais.
