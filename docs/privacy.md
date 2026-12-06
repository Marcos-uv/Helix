# Privacidade e preparação para publicação

As configurações pessoais pertencem ao `.env`, que não é publicado. O exemplo `.env.example` contém somente valores genéricos.

- `DATABASE_URL` é obrigatório; o código não fornece uma conexão com senha embutida.
- `HELIX_USER_NAME` define a identidade local usada para manter conversas e memórias do mesmo usuário. O padrão de um clone novo é `usuario`.
- Os filtros públicos consideram o nome configurado localmente, sem gravar esse nome no código.
- Hardware pessoal não deve ser registrado como fato em prompts ou relatórios versionados. Contextos de hardware devem vir de medições autorizadas.
- Conversas, banco, logs, configurações pessoais do editor e cópias de segurança locais ficam fora do código versionado.

## Histórico Git

Apagar um arquivo em um commit novo não o retira dos commits antigos. Uma limpeza exige revisar branches, tags, mensagens e metadados, além dos arquivos atuais. Reescrever o histórico altera os identificadores dos commits.

Quem já tiver um clone antigo deve preferir um clone novo após a limpeza, preservando antes seus arquivos locais e alterações ainda não publicadas. Não faça merge de um histórico antigo de volta ao repositório limpo.

No GitHub, referências de Pull Requests, links antigos e visualizações em cache podem continuar apontando para commits anteriores mesmo depois da reescrita das branches e tags. A remoção dessas referências pode exigir intervenção do suporte do GitHub. Alterar uma tag também não prova que todos os arquivos de código-fonte gerados anteriormente foram eliminados dos caches.

Antes de tornar o repositório público, confirme a limpeza dessas referências e escolha uma licença para o código. O repositório deve continuar privado enquanto esses pontos estiverem pendentes.

## Credenciais

Uma credencial encontrada em commits deve ser substituída no serviço correspondente; limpar o Git não a revoga. A nova credencial fica somente na configuração local, sem ser exibida em exemplos, testes, logs ou mensagens de commit.

Após mudar a senha do banco, reinicie os processos da Helix que mantêm conexões ou credenciais em memória. A atualização do `.env` não atualiza automaticamente um processo já em execução.
