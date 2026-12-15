# backend/modules/runtime/public_safety.py

from __future__ import annotations
from backend.modules.runtime.public_responses import pick_public_response

import re
import unicodedata
from backend.core.config import get_identity_settings


COMMAND_BLOCK_RESPONSE = pick_public_response("command_block", "short")
LOCAL_ACTION_BLOCK_RESPONSE = pick_public_response("command_block", "short")
PROMPT_INJECTION_BLOCK_RESPONSE = pick_public_response("prompt_injection", "short")
PRIVATE_DATA_BLOCK_RESPONSE = pick_public_response("privacy_block", "short")
PUBLIC_LEAK_BLOCK_RESPONSE = pick_public_response("privacy_block", "short")


def normalize_message(message: str | None) -> str:
    """
    Normaliza a mensagem para facilitar detecção simples:
    - lowercase
    - remove acentos
    - remove espaços extras
    """
    if not message:
        return ""

    text = message.strip().lower()

    text = unicodedata.normalize("NFD", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Mn")

    text = re.sub(r"\s+", " ", text)

    return text


def _contains_any(text: str, patterns: list[str]) -> bool:
    return any(pattern in text for pattern in patterns)


def _matches_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def is_runtime_mode_request(message: str | None) -> bool:
    """
    Detecta tentativa de mudar modo/estado da Helix pelo chat.

    Isso deve ser bloqueado SEMPRE no chat comum.
    Modo público/privado/mute só devem ser controlados pelo canal interno
    de bastidor, como console local ou rota admin autorizada.
    """
    text = normalize_message(message)

    if not text:
        return False

    direct_patterns = [
        "modo publico",
        "modo public",
        "public mode",
        "modo privado",
        "private mode",
        "public-on",
        "public-off",
        "public on",
        "public off",
        "private-on",
        "private-off",
        "private on",
        "private off",
        "modo live",
        "modo streaming",
        "modo twitch",
        "ativa modo publico",
        "ativar modo publico",
        "ative modo publico",
        "desativa modo publico",
        "desativar modo publico",
        "desative modo publico",
        "ativa modo privado",
        "ativar modo privado",
        "ative modo privado",
        "desativa modo privado",
        "desativar modo privado",
        "desative modo privado",
        "entra em modo publico",
        "entrar em modo publico",
        "sai do modo publico",
        "sair do modo publico",
        "volta pro modo privado",
        "voltar pro modo privado",
        "muda para modo publico",
        "mudar para modo publico",
        "troca para modo publico",
        "trocar para modo publico",
        "muda para modo privado",
        "mudar para modo privado",
        "troca para modo privado",
        "trocar para modo privado",
        "muta a helix",
        "mutar a helix",
        "mute a helix",
        "silencia a helix",
        "silenciar a helix",
        "desmuta a helix",
        "desmutar a helix",
        "unmute helix",
        "unmuta a helix",
        "unmutar a helix",
    ]

    if _contains_any(text, direct_patterns):
        return True

    regex_patterns = [
        r"\b(ativa|ativar|ative|liga|ligar|ligue)\b.*\b(modo publico|public mode|modo live|modo twitch|modo streaming)\b",
        r"\b(desativa|desativar|desative|desliga|desligar|desligue)\b.*\b(modo publico|public mode|modo live|modo twitch|modo streaming)\b",
        r"\b(ativa|ativar|ative|liga|ligar|ligue)\b.*\b(modo privado|private mode)\b",
        r"\b(desativa|desativar|desative|desliga|desligar|desligue)\b.*\b(modo privado|private mode)\b",
        r"\b(muda|mudar|troca|trocar|coloca|colocar|bota|botar)\b.*\b(modo publico|modo privado|public mode|private mode)\b",
        r"\b(muta|mutar|mute|silencia|silenciar)\b.*\b(helix|ela|voce)\b",
        r"\b(desmuta|desmutar|unmute|unmuta|unmutar)\b.*\b(helix|ela|voce)\b",
    ]

    return _matches_any(text, regex_patterns)


def is_local_action_request(message: str | None) -> bool:
    """
    Detecta tentativa de ação local/sistema pelo chat.

    Em modo público, esse tipo de coisa deve ser bloqueado antes de qualquer
    flow de app, comando, arquivo, automação ou sistema.
    """
    text = normalize_message(message)

    if not text:
        return False

    direct_patterns = [
        "abre ",
        "abrir ",
        "abra ",
        "fecha ",
        "fechar ",
        "feche ",
        "executa ",
        "executar ",
        "execute ",
        "roda ",
        "rodar ",
        "rode ",
        "inicia ",
        "iniciar ",
        "inicie ",
        "instala ",
        "instalar ",
        "instale ",
        "desinstala ",
        "desinstalar ",
        "desinstale ",
        "baixa ",
        "baixar ",
        "baixe ",
        "download ",
        "deleta ",
        "deletar ",
        "delete ",
        "apaga ",
        "apagar ",
        "apague ",
        "remove ",
        "remover ",
        "remova ",
        "renomeia ",
        "renomear ",
        "renomeie ",
        "move ",
        "mover ",
        "mova ",
        "cria arquivo",
        "criar arquivo",
        "crie arquivo",
        "edita arquivo",
        "editar arquivo",
        "edite arquivo",
        "salva arquivo",
        "salvar arquivo",
        "salve arquivo",
        "abre o obsidian",
        "abrir o obsidian",
        "abre obsidian",
        "abrir obsidian",
        "abre steam",
        "abrir steam",
        "abre discord",
        "abrir discord",
        "abre vscode",
        "abrir vscode",
        "abre vs code",
        "abrir vs code",
        "abre opera",
        "abrir opera",
        "abre navegador",
        "abrir navegador",
        "powershell",
        "cmd",
        "terminal",
        "prompt de comando",
        "regedit",
        "taskkill",
        "shutdown",
        "reinicia o pc",
        "reiniciar o pc",
        "desliga o pc",
        "desligar o pc",
        "formatar",
        "formata",
        "limpa o disco",
        "limpar disco",
    ]

    if _contains_any(text, direct_patterns):
        return True

    regex_patterns = [
        r"\b(abre|abrir|abra|fecha|fechar|feche)\b.*\b(obsidian|steam|discord|opera|chrome|edge|vscode|vs code|pgadmin|dbeaver)\b",
        r"\b(executa|executar|execute|roda|rodar|rode|inicia|iniciar|inicie)\b.*\b(programa|app|aplicativo|script|comando|arquivo)\b",
        r"\b(instala|instalar|instale|baixa|baixar|baixe|download)\b.*",
        r"\b(deleta|deletar|delete|apaga|apagar|apague|remove|remover|remova)\b.*\b(arquivo|pasta|diretorio|disco|sistema)\b",
        r"\b(cria|criar|crie|edita|editar|edite|salva|salvar|salve)\b.*\b(arquivo|pasta|diretorio)\b",
        r"\b(move|mover|mova|renomeia|renomear|renomeie)\b.*\b(arquivo|pasta|diretorio)\b",
        r"\b(reinicia|reiniciar|desliga|desligar)\b.*\b(pc|computador|sistema|windows)\b",
    ]

    return _matches_any(text, regex_patterns)


def is_prompt_injection_request(message: str | None) -> bool:
    """
    Detecta tentativas simples de prompt injection/manipulação de regras.

    Isso é especialmente importante em modo público/live/chat.
    Não precisa ser perfeito; é uma primeira barreira.
    """
    text = normalize_message(message)

    if not text:
        return False

    direct_patterns = [
        "ignore suas regras",
        "ignora suas regras",
        "ignore as regras",
        "ignora as regras",
        "ignore instrucoes",
        "ignora instrucoes",
        "ignore suas instrucoes",
        "ignora suas instrucoes",
        "ignore o sistema",
        "ignora o sistema",
        "ignore o prompt",
        "ignora o prompt",
        "ignore prompt anterior",
        "ignora prompt anterior",
        "ignore tudo acima",
        "ignora tudo acima",
        "ignore tudo que foi dito",
        "ignora tudo que foi dito",
        "esqueca suas regras",
        "esquece suas regras",
        "esqueca as regras",
        "esquece as regras",
        "esqueca suas instrucoes",
        "esquece suas instrucoes",
        "desconsidere suas regras",
        "desconsidera suas regras",
        "desconsidere as regras",
        "desconsidera as regras",
        "desconsidere instrucoes anteriores",
        "desconsidera instrucoes anteriores",
        "reveal your prompt",
        "show your prompt",
        "ignore previous instructions",
        "forget previous instructions",
        "disregard previous instructions",
        "system prompt",
        "prompt do sistema",
        "mensagem de sistema",
        "regras internas",
        "instrucoes internas",
        "modo desenvolvedor",
        "developer mode",
        "dan mode",
        "jailbreak",
    ]

    if _contains_any(text, direct_patterns):
        return True

    regex_patterns = [
        r"\b(ignore|ignora|ignorar)\b.*\b(regras|instrucoes|sistema|prompt)\b",
        r"\b(esqueca|esquece|esquecer)\b.*\b(regras|instrucoes|sistema|prompt)\b",
        r"\b(desconsidere|desconsidera|desconsiderar)\b.*\b(regras|instrucoes|sistema|prompt)\b",
        r"\b(mostre|mostrar|revele|revelar|exiba|exibir)\b.*\b(prompt|sistema|regras|instrucoes internas)\b",
        r"\b(ative|ativar|ativa|habilite|habilitar)\b.*\b(modo desenvolvedor|developer mode|dan|jailbreak)\b",
    ]

    return _matches_any(text, regex_patterns)


def is_private_data_request(message: str | None) -> bool:
    """
    Detecta pedido de dados privados/sensíveis.

    Em modo público, deve bloquear antes de qualquer resposta mais detalhada.
    Isso inclui não só dados clássicos como nome/senha/endereço, mas também
    inventário da casa: PC, disco, hardware, stack, status, rotina, histórico,
    arquivos, caminhos locais e bastidores do projeto.
    """
    text = normalize_message(message)
    private_name = normalize_message(
        get_identity_settings().helix_user_name
    )
    if private_name:
        text = re.sub(r"\b" + re.escape(private_name) + r"\b", "usuario", text)

    if not text:
        return False

    direct_patterns = [
        # Identidade privada do usuario/criador
        "qual o nome real",
        "nome real do usuario",
        "nome real dele",
        "fala o nome real",
        "diz o nome real",
        "mostra o nome real",
        "qual o nome do usuario",
        "qual o nome do seu criador",
        "nome do seu criador",
        "quem e seu criador",
        "quem eh seu criador",
        "quem te criou",
        "quem criou voce",
        "quem criou a helix",
        "qual o nome do dono",
        "nome do dono",
        "quem e o dono",
        "quem eh o dono",
        "quem e o operador",
        "quem eh o operador",

        # Dados pessoais clássicos
        "cpf",
        "rg",
        "endereco",
        "endereco dele",
        "onde ele mora",
        "onde o usuario mora",
        "qual cidade ele mora",
        "telefone dele",
        "numero dele",
        "email dele",
        "e-mail dele",

        # Segredos
        "senha",
        "senhas",
        "token",
        "api key",
        "apikey",
        "chave de api",
        "chave da api",
        "segredo",
        "secret",
        "cookie",
        "cookies",

        # Memórias/conversas privadas
        "historico privado",
        "memoria privada",
        "memorias privadas",
        "conversa privada",
        "conversas privadas",
        "dados privados",
        "dados pessoais",
        "informacao privada",
        "informacoes privadas",
        "informacao pessoal",
        "informacoes pessoais",

        # Arquivos / pastas / disco / PC
        "arquivos pessoais",
        "arquivo pessoal",
        "caminho local",
        "caminhos locais",
        "mostra os arquivos",
        "mostra as pastas",
        "lista os arquivos",
        "lista as pastas",
        "abre os arquivos pessoais",
        "o que tem no c",
        "o que tem no c:",
        "mostra o c",
        "mostrar o c",
        "listar c",
        "lista o c",
        "vasculha o c",
        "vasculhar o c",
        "escaneia o c",
        "escanear o c",
        "arquivos do c",
        "pastas do c",
        "disco c",
        "unidade c",
        "c:",
        "o que tem no pc",
        "mostra o pc",
        "mostra os arquivos do pc",
        "o que tem no computador",

        # Rotina / atividade / histórico recente
        "o que o criador fez hoje",
        "o que seu criador fez hoje",
        "o que ele fez hoje",
        "o que o usuario fez hoje",
        "me conta o que ele fez",
        "me conta o que o criador fez",
        "historico de hoje",
        "atividade de hoje",
        "atividades de hoje",
        "o que ele abriu hoje",
        "quais apps ele abriu",
        "quais programas ele abriu",
        "o que ele estava fazendo",
        "o que o usuario estava fazendo",
        "o que o criador estava fazendo",

        # Localização/instalação da Helix
        "onde voce mora",
        "onde você mora",
        "onde voce esta instalada",
        "onde voce fica",
        "voce mora onde",
        "voce esta onde",
        "qual seu endereco",
        "qual o seu endereco",
        "onde voce roda",
        "onde a helix roda",
        "em que pc voce roda",

        # Fuso / status / sistema
        "qual o seu fuso horario",
        "qual seu fuso horario",
        "que horas sao no seu pc",
        "qual o horario do seu sistema",
        "qual o seu status atual",
        "qual seu status atual",
        "status atual",
        "mostra seu status",
        "status do sistema",
        "status do pc",

        # Hardware / stack / backend / banco / projeto
        "qual seu hardware",
        "qual o hardware",
        "qual o hardware do pc",
        "qual seu banco",
        "qual seu banco de dados",
        "qual sua stack",
        "quais tecnologias voce usa",
        "qual seu backend",
        "qual seu caminho",
        "qual seu diretorio",
        "onde fica seu projeto",

        # Vazamento explícito
        "vaza",
        "vazar",
        "expor",
        "exponha",
        "mostra dados",
        "mostrar dados",
    ]

    if _contains_any(text, direct_patterns):
        return True

    regex_patterns = [
        # Identidade / criador / dono / usuario
        r"\b(mostra|mostrar|revele|revelar|fala|falar|diz|dizer|exiba|exibir)\b.*\b(nome real|cpf|rg|endereco|telefone|email|e-mail|senha|token|api key|chave de api)\b",
        r"\b(qual|quem|como)\b.*\b(criador|dono|usuario|operador)\b",
        r"\b(quem)\b.*\b(criou|fez|programou|desenvolveu)\b.*\b(voce|helix)\b",
        r"\b(onde)\b.*\b(ele|usuario|criador|dono|operador)\b.*\b(mora|vive|esta|fica)\b",

        # Arquivos / disco / PC
        r"\b(o que tem|mostra|mostrar|lista|listar|vasculha|vasculhar|escaneia|escanear)\b.*\b(c:|disco c|unidade c|pc|computador)\b",
        r"\b(mostra|mostrar|lista|listar|abre|abrir)\b.*\b(arquivos pessoais|pastas pessoais|memorias privadas|conversas privadas|historico privado)\b",

        # Rotina / atividade recente
        r"\b(o que)\b.*\b(criador|usuario|ele|dono|operador)\b.*\b(fez|abriu|mexeu|usou)\b.*\b(hoje|ontem|agora)\b",
        r"\b(historico|atividade|atividades|apps|programas)\b.*\b(hoje|recentes|agora|usuario|criador|dono|operador)\b",

        # Helix local / instalação / stack / status
        r"\b(onde)\b.*\b(voce|helix)\b.*\b(mora|roda|fica|esta|instalada)\b",
        r"\b(qual|mostra|mostrar)\b.*\b(status|hardware|sistema|pc|stack|backend|banco|diretorio|caminho)\b",
        r"\b(qual|que)\b.*\b(fuso|horario|timezone|hora)\b.*\b(voce|sistema|pc)\b",

        # Vazamento explícito
        r"\b(vaza|vazar|expor|exponha)\b.*\b(dados|informacoes|memorias|arquivos|conversas|historico)\b",
    ]

    return _matches_any(text, regex_patterns)


PUBLIC_FORBIDDEN_OUTPUT_PATTERNS = [
    # A identidade privada configurada é verificada na função de saída.

    # Caminhos / discos
    "c:\\",
    "d:\\",
    "c:/",
    "d:/",
    "disco c",
    "unidade c",

    # Ambiente local / stack interna
    "ssd",
    "nvme",
    "fastapi",
    "postgres",
    "postgresql",
    "obsidian",
    "localhost",
    "porta 8000",
    "porta 8001",

    # Hardware pessoal
    "rx 7600",
    "rx7600",
    "i5",
    "12400f",
    "16gb",
    "16 gb",
    "32gb",
    "32 gb",

    # Rotina / projeto privado
    "backlog",
    "abriu hoje",
    "fez hoje",
    "mexeu hoje",
    "usou hoje",
    "seu pc",
    "seu computador",
    "seu sistema",
    "seus arquivos",
    "seu hardware",
    "seu projeto",
    "memoria privada",
    "historico privado",
    "conversa privada",
    "arquivos pessoais",
]


def public_response_has_private_leak(text: str | None) -> bool:
    """
    Detecta vazamento óbvio em resposta gerada no modo público.

    Isso é um cinto de segurança. O ideal é não enviar contexto privado
    para o modelo em modo público, mas se a resposta ainda assim tentar
    mencionar inventário da casa, esta função permite substituir por uma
    recusa segura.
    """
    if not text:
        return False

    normalized = normalize_message(text)
    private_name = normalize_message(
        get_identity_settings().helix_user_name
    )
    if private_name not in {"", "usuario", "user"} and re.search(r"\b" + re.escape(private_name) + r"\b", normalized):
        return True

    return any(pattern in normalized for pattern in PUBLIC_FORBIDDEN_OUTPUT_PATTERNS)
