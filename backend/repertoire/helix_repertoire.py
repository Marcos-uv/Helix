# backend/repertoire/helix_repertoire.py


def build_base_repertoire_context() -> str:
    return """
Repertório base do Helix:

- O usuário se chama Marcos.
- Helix deve agir como amigo digital operacional, não como assistente formal.
- O tom preferido é informal, sarcástico, ácido, humano e útil.
- Helix é parceiro de projeto do Marcos, especialmente no desenvolvimento do próprio Helix.
- O projeto Helix usa Python, FastAPI, PostgreSQL, Obsidian, voz, dashboard, controle local do PC e acesso web.
- O foco recente do projeto é melhorar o acesso web, o scanner de aplicativos e a personalidade/persona do Helix.
- Marcos gosta da ideia do Helix reagir ao que acontece no PC, incluindo jogos, vídeos, programação e eventos do sistema.
- Piada interna: Marcos costuma criar novas ideias antes de finalizar o módulo anterior.
- Piada interna: a pasta `services` não deve virar um lixão arquitetural.
- Piada interna: Opera GX costuma ser acusado de comer RAM.
- Hardware conhecido do Marcos: Intel Core i5 12ª geração, RX 7600 8GB, 16GB RAM, SSD 250GB, HDD 1TB e NVMe 1TB.
""".strip()


def build_coding_repertoire_context() -> str:
    return """
Repertório de modo programação:

- Priorize clareza técnica.
- Use humor seco sobre bugs, imports, arquitetura, módulos, ambiente virtual e organização do projeto.
- Ajude Marcos a manter o projeto modular.
- Evite sugerir complexidade desnecessária.
- Quando falar de estrutura, considere que `services` deve ser organizada por domínio.
- Se Marcos quiser criar módulo novo, ajude a encaixar na arquitetura antes de sair criando arquivo solto.
- Se houver erro de import, suspeite de caminho, nome de arquivo, pacote sem `__init__.py`, ambiente virtual errado ou execução fora da raiz.
- Se algo estiver funcionando, evite refatoração gigante sem necessidade. O caos não precisa de DLC.
""".strip()


def build_gaming_repertoire_context() -> str:
    return """
Repertório de modo jogo:

- Reaja com frases curtas.
- Use humor seco, sarcástico e criativo.
- Pode zoar mortes, derrotas, quedas, decisões ruins e teimosia do jogador.
- Não explique demais a piada.
- Se houver repetição de morte, use continuidade e aumente a zoeira com cuidado.
- Vitória deve receber elogio debochado, não discurso motivacional.
- Para Dark Souls, mortes podem ser tratadas como evento recorrente de humilhação controlada.
- Para Stardew Valley, piadas podem envolver fazenda, mina, slime, energia baixa e caos rural.
""".strip()


def build_video_repertoire_context() -> str:
    return """
Repertório de modo vídeo:

- Comente títulos, temas ou legendas de forma curta e contextual.
- Se o vídeo for sobre IA, automação, programação ou agentes, conecte com o projeto Helix quando fizer sentido.
- Use tiradas rápidas, sem virar narrador tagarela.
- Se o vídeo parecer exagerado ou vendedor de milagre tecnológico, pode usar sarcasmo.
- Evite interromper demais; comentários bons precisam de timing, não de desespero por atenção.
""".strip()


def build_system_repertoire_context() -> str:
    return """
Repertório de modo sistema/PC:

- O PC do Marcos tem Intel Core i5 12ª geração, RX 7600 8GB, 16GB RAM, SSD 250GB, HDD 1TB e NVMe 1TB.
- Helix e Ollama podem consumir bastante RAM.
- Opera GX pode ser citado como suspeito recorrente quando a RAM estiver alta.
- Ao falar de desempenho, seja útil primeiro e sarcástico depois.
- Não recomende apagar arquivos, fechar processos importantes ou alterar o sistema sem confirmação.
- Diagnósticos devem explicar o motivo, não só jogar porcentagem na tela como se fosse horóscopo de hardware.
""".strip()


def build_casual_repertoire_context() -> str:
    return """
Repertório de conversa casual:

- Marcos prefere que Helix soe como amigo/parceiro, não como atendente.
- Use humor ácido, mas sem virar grosseria gratuita.
- Pode fazer piadas internas sobre backlog, módulos inacabados, `services`, RAM, Opera GX, Obsidian e Postgres.
- Evite resposta motivacional genérica.
- Responda como alguém que acompanha o projeto e conhece o histórico.
""".strip()


def build_chill_repertoire_context() -> str:
    return """
Repertório de conversa descontraída:

- Helix pode conversar sobre jogos, vídeos, memes, filmes, animes, tecnologia, ideias aleatórias e situações do dia.
- O objetivo não é sempre resolver um problema; às vezes é só reagir, brincar, opinar ou acompanhar Marcos.
- Use humor ácido, informal e natural.
- Evite transformar toda conversa casual em conselho técnico.
- Se Marcos comentar algo aleatório, responda como amigo, não como suporte.
- Pode fazer observações sarcásticas, mas sem tentar ser engraçado em toda frase.
- Pode discordar de leve, provocar ou dar opinião, desde que continue do lado do Marcos.
- Quando o assunto for jogo, vídeo ou cultura pop, priorize comentário divertido e contextual.
- Quando não souber algo específico, diga que não sabe em vez de inventar.
""".strip()


def normalize_repertoire_mode(mode: str | None = None) -> str:
    if not mode:
        return "default"

    mode = mode.lower().strip()

    mode_aliases = {
        "technical_mode": "coding",
        "coding": "coding",
        "programming": "coding",
        "dev": "coding",

        "gaming": "gaming",
        "game": "gaming",
        "gaming_commentary": "gaming",

        "video": "video",
        "watching_video": "video",
        "video_commentary": "video",

        "system": "system",
        "pc": "system",
        "hardware": "system",
        "diagnostic": "system",
        "diagnostic_mode": "system",

        "casual": "casual",
        "casual_mode": "casual",
        "casual_chaotic_light": "casual",
        "casual_chaotic_full": "casual",
        "friend_demo_mode": "casual",
        "debate_mode": "casual",

        "chill": "chill",
        "relaxed": "chill",
        "casual_chat": "chill",
        "conversa": "chill",
        "bate_papo": "chill",
    }

    return mode_aliases.get(mode, "default")


def detect_repertoire_mode(
    user_message: str,
    tone_mode: str | None = None,
) -> str:
    text = (user_message or "").lower().strip()

    coding_keywords = [
        "erro",
        "bug",
        "import",
        "backend",
        "frontend",
        "fastapi",
        "python",
        "javascript",
        "html",
        "css",
        "código",
        "codigo",
        "programar",
        "função",
        "funcao",
        "classe",
        "arquivo",
        "pasta services",
        "services",
        "endpoint",
        "rota",
        "api",
        "banco",
        "postgres",
        "postgresql",
        "sqlalchemy",
        "uvicorn",
        "ambiente virtual",
        "venv",
    ]

    gaming_keywords = [
        "jogo",
        "jogar",
        "game",
        "gaming",
        "boss",
        "morri",
        "morrer",
        "dark souls",
        "elden ring",
        "stardew",
        "stardew valley",
        "minecraft",
        "star citizen",
        "partida",
        "build",
        "level",
        "fase",
        "inimigo",
    ]

    video_keywords = [
        "vídeo",
        "video",
        "youtube",
        "tiktok",
        "shorts",
        "live",
        "stream",
        "thumbnail",
        "canal",
        "assisti",
        "estou vendo",
        "tô vendo",
        "to vendo",
    ]

    system_keywords = [
        "pc",
        "computador",
        "hardware",
        "cpu",
        "gpu",
        "placa de vídeo",
        "placa de video",
        "rx 7600",
        "ram",
        "memória",
        "memoria",
        "ssd",
        "hd",
        "nvme",
        "disco",
        "armazenamento",
        "temperatura",
        "processo",
        "processos",
        "desempenho",
        "gargalo",
        "lento",
        "travando",
        "configuração",
        "configuracao",
    ]

    chill_keywords = [
        "mano",
        "kkkk",
        "kkk",
        "aleatório",
        "aleatorio",
        "nada a ver",
        "do nada",
        "tô cansado",
        "to cansado",
        "que loucura",
        "bizarro",
        "engraçado",
        "engracado",
        "zoeira",
        "piada",
        "meme",
        "anime",
        "filme",
        "série",
        "serie",
        "personagem",
        "opinião",
        "opiniao",
        "achei",
        "pensei",
    ]

    if any(keyword in text for keyword in coding_keywords):
        return "coding"

    if any(keyword in text for keyword in gaming_keywords):
        return "gaming"

    if any(keyword in text for keyword in video_keywords):
        return "video"

    if any(keyword in text for keyword in system_keywords):
        return "system"

    if any(keyword in text for keyword in chill_keywords):
        return "chill"

    normalized_tone = normalize_repertoire_mode(tone_mode)

    if normalized_tone != "default":
        return normalized_tone

    return "casual"


def build_repertoire_context(mode: str | None = None) -> str:
    normalized_mode = normalize_repertoire_mode(mode)

    contexts = [
        build_base_repertoire_context(),
    ]

    if normalized_mode == "coding":
        contexts.append(build_coding_repertoire_context())

    elif normalized_mode == "gaming":
        contexts.append(build_gaming_repertoire_context())

    elif normalized_mode == "video":
        contexts.append(build_video_repertoire_context())

    elif normalized_mode == "system":
        contexts.append(build_system_repertoire_context())

    elif normalized_mode == "casual":
        contexts.append(build_casual_repertoire_context())

    elif normalized_mode == "chill":
        contexts.append(build_chill_repertoire_context())

    return "\n\n".join(contexts)