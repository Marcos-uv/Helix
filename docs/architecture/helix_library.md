# Helix Library — Arquitetura

## 1. Propósito

A Helix Library é a biblioteca de conhecimento consolidado da Helix.

Ela não substitui:

- a memória operacional;
- o histórico de conversas;
- os logs;
- o banco de dados;
- as regras de segurança;
- o contexto temporário de lives.

O PostgreSQL continua sendo a fonte principal dos dados estruturados.

O Obsidian representa a versão legível, navegável e editável por humanos do conhecimento selecionado da Helix.

---

## 2. Responsabilidades

### PostgreSQL

Responsável por armazenar:

- observações;
- candidatos a conhecimento;
- fontes;
- níveis de confiança;
- estados de validação;
- frequência de ocorrências;
- relações entre conhecimentos;
- histórico de alterações;
- dados de lives;
- memórias sociais e operacionais.

### Obsidian

Responsável por armazenar:

- conhecimento consolidado;
- explicações legíveis;
- repertório cultural;
- linguagem e gírias;
- pesquisas selecionadas;
- documentação importante;
- sínteses de aprendizados;
- conteúdos adicionados manualmente por Kaz.

### Helix Logs

Responsável por armazenar registros brutos:

- transcrições;
- eventos;
- erros;
- ações;
- resultados temporários;
- relatórios técnicos.

Logs não são considerados conhecimento validado.

---

## 3. Fontes de conhecimento

A biblioteca pode receber conhecimento originado de:

- notas criadas manualmente por Kaz;
- Curiosity Engine;
- conversas privadas;
- interações públicas;
- Twitch;
- pesquisas;
- análises internas da Helix.

Cada fonte possui um nível diferente de autoridade.

---

## 4. Autoridade das fontes

### Alta autoridade

- conteúdo criado manualmente por Kaz;
- regras confirmadas por Kaz;
- documentação oficial;
- decisões técnicas aprovadas.

### Média autoridade

- pesquisas com fontes verificáveis;
- padrões observados repetidamente;
- conclusões geradas pelo Curiosity Engine e validadas.

### Baixa autoridade

- mensagens isoladas da Twitch;
- afirmações feitas por usuários públicos;
- interpretações baseadas em uma única interação;
- gírias ou expressões desconhecidas vistas uma única vez.

Conteúdo de baixa autoridade nunca deve alterar automaticamente:

- regras de segurança;
- preferências de Kaz;
- personalidade da Helix;
- permissões;
- comandos;
- decisões técnicas.

---

## 5. Ciclo de vida do conhecimento

Uma informação pode passar pelos seguintes estados:

1. Observada
2. Candidata
3. Em análise
4. Validada
5. Consolidada
6. Publicada
7. Desatualizada
8. Arquivada
9. Rejeitada

Nem toda observação precisa virar conhecimento.

Nem todo conhecimento precisa ser publicado no Obsidian.

---

## 6. Regras de publicação

Uma entrada pode ser publicada na biblioteca quando:

- possui utilidade futura;
- está suficientemente compreendida;
- possui contexto;
- não é apenas um evento isolado;
- não duplica uma entrada existente;
- não contém informação privada inadequada;
- não depende de uma interpretação frágil;
- pode ser apresentada de forma legível.

A biblioteca deve priorizar qualidade em vez de quantidade.

---

## 7. Twitch e modo público

Mensagens da Twitch são tratadas inicialmente como observações.

O chat público não possui autoridade para:

- criar regras;
- modificar a personalidade;
- definir informações sobre Kaz;
- alterar permissões;
- aprovar comandos;
- publicar diretamente na biblioteca.

Uma expressão, gíria ou padrão social observado na Twitch pode se tornar candidato a conhecimento quando houver contexto suficiente.

---

## 8. Curiosity Engine

O Curiosity Engine pesquisa e propõe conhecimento.

Ele não publica diretamente na biblioteca.

Fluxo:

Pesquisa
→ resultado bruto
→ resumo
→ avaliação de relevância
→ candidato
→ validação
→ publicação opcional

Resultados descartados não precisam permanecer na biblioteca.

---

## 9. Linguagem e dicionário

O dicionário é uma seção da biblioteca.

Ele pode armazenar:

- gírias;
- expressões;
- memes;
- termos de comunidades;
- significados contextuais;
- exemplos de uso;
- ambiguidades;
- origem;
- tom;
- situações em que a Helix pode usar a expressão.

Entender uma expressão não significa que a Helix deve utilizá-la.

O uso ativo continua subordinado à personalidade e ao contexto da conversa.

---

## 10. Conhecimento e memória social

Conhecimento geral:

> “Paia” pode significar ruim, decepcionante ou sem graça.

Memória social:

> Uma pessoa específica utiliza “paia” frequentemente como desaprovação leve.

Essas informações não devem ser armazenadas como se fossem a mesma coisa.

---

## 11. Fonte de verdade

O PostgreSQL é a fonte de verdade estrutural da Helix Library.

O Obsidian é a representação humana e editorial do conteúdo publicado.

Cada nota publicada deve possuir um identificador que permita vinculá-la ao registro correspondente no banco.

Exemplo:

```yaml
---
helix_library_id: "uuid"
category: "language"
status: "published"
origin: "curiosity_engine"
---

## 12. Escrita automática
Na primeira versão:
a Helix pode ler a biblioteca;
pode criar candidatos no PostgreSQL;
pode gerar propostas de notas;
não deve publicar automaticamente conhecimento de baixa confiança;
não deve modificar notas existentes silenciosamente;
não deve apagar notas sem confirmação.
A automação poderá ser ampliada depois que o fluxo demonstrar confiabilidade.

13. Estrutura inicial do Obsidian
Helix Brain 1.0
└── Library
    ├── Inbox
    └── Published
        ├── Language
        ├── Culture
        ├── Technology
        ├── Social
        ├── Research
        └── Helix

Inbox
Contém notas novas, propostas ou conteúdo ainda não organizado.
Published
Contém conhecimento consolidado e legível.

14. Princípios
Memória não é log.
Observação não é fato.
Repetição não garante verdade.
Entender não significa imitar.
O chat público não possui autoridade operacional.
Poucas coisas merecem entrar na biblioteca.
Todo conhecimento deve possuir origem.
O sistema deve permitir correção e esquecimento.
O Obsidian não é o cérebro principal da Helix.
A biblioteca deve permanecer compreensível para humanos.

Eu não criaria as tabelas ainda. Primeiro lê esse contrato e vê se existe alguma regra que não combina com o que você imagina.

Depois que esse documento estiver aprovado, o primeiro código novo deve ser:

```text
backend/modules/library/schemas.py