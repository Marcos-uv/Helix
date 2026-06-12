def is_social_web_question(message: str) -> bool:
    text = (message or "").lower().strip()

    triggers = [
        "me puxa um assunto",
        "puxa um assunto",
        "tem algum assunto",
        "tem alguma coisa interessante",
        "alguma coisa interessante",
        "algo interessante",
        "assunto aleatório",
        "assunto aleatorio",
        "me dá um assunto",
        "me da um assunto",
        "sobre o que conversar",
        "o que tem de novo",
        "novidade interessante",
        "novidades interessantes",
        "alguma novidade",
        "viu alguma coisa",
        "o que está acontecendo",
        "o que esta acontecendo",
        "conte algo interessante",
        "conte uma novidade",
        "conte uma coisa interessante",
        "pode me contar algo interessante",
        "pode me contar uma novidade",
        "pode me contar uma coisa interessante",
        "me conte algo interessante",
        "me conte uma novidade",
        "acha pra mim",
        "acha uma coisa interessante",
        "acha uma novidade",
        "pode achar uma coisa interessante",
        "pode achar uma novidade",
    ]

    domains = [
        "ia",
        "inteligência artificial",
        "inteligencia artificial",
        "programação",
        "programacao",
        "tecnologia",
        "tech",
        "jogos",
        "games",
        "anime",
        "filmes",
        "séries",
        "series",
        "cultura pop",
        "helix",
        "assistente pessoal",
        "automação",
        "herois",
        "heróis",
        "super-herois",
    ]

    has_trigger = any(trigger in text for trigger in triggers)
    has_domain = any(domain in text for domain in domains)

    return has_trigger or has_domain and any(
        word in text
        for word in [
            "novidade",
            "novidades",
            "novo",
            "nova",
            "recente",
            "atual",
            "hoje",
            "semana",
            "2026",
            "2025",
        ]
    )


def classify_social_web_topic(message: str) -> str:
    text = (message or "").lower().strip()

    if any(word in text for word in ["helix", "projeto", "assistente", "automação", "automacao"]):
        return "helix"

    if any(word in text for word in ["ia", "inteligência artificial", "inteligencia artificial", "llm", "openai", "ollama"]):
        return "ai"

    if any(word in text for word in ["programação", "programacao", "python", "javascript", "backend", "frontend", "fastapi"]):
        return "programming"

    if any(word in text for word in ["jogo", "jogos", "game", "games", "steam"]):
        return "games"

    if any(word in text for word in ["anime", "mangá", "manga"]):
        return "anime"

    if any(word in text for word in ["filme", "filmes", "série", "serie", "séries", "series", "streaming"]):
        return "movies_series"

    if any(word in text for word in ["cultura pop", "pop"]):
        return "pop_culture"

    return "random"


def build_social_web_query(
    message: str,
    topic: str | None = None,
) -> str:
    message = (message or "").strip()

    if topic is None:
        topic = classify_social_web_topic(message)

    topic = (topic or "").strip()

    if topic == "helix":
        return (
            "pesquise na web sobre novidades recentes em assistentes pessoais locais "
            "automação no Windows agentes IA RAG memória local 2026"
        )

    if topic == "ai":
        return (
            "pesquise na web sobre novidades recentes em inteligência artificial "
            "LLMs agentes IA modelos locais 2026"
        )

    if topic == "programming":
        return (
            "pesquise na web sobre novidades recentes em programação Python FastAPI "
            "JavaScript backend frontend ferramentas de desenvolvimento 2026"
        )

    if topic == "games":
        return (
            "pesquise na web sobre jogos mais comentados novidades Steam PlayStation Xbox Nintendo 2026"
        )

    if topic == "anime":
        return (
            "pesquise na web sobre animes mais comentados temporada atual 2026 "
            "Anime Trending MyAnimeList AniList Crunchyroll"
        )

    if topic == "movies_series":
        return (
            "pesquise na web sobre filmes e séries mais comentados streaming cinema 2026 "
            "Netflix Prime Video Max Disney IMDb Rotten Tomatoes"
        )

    if topic == "pop_culture":
        return (
            "pesquise na web sobre principais tendências de cultura pop 2026 "
            "anime jogos filmes séries streaming"
        )

    return (
        "pesquise na web sobre curiosidades recentes interessantes tecnologia cultura pop "
        "ciência jogos internet 2026"
    )

def build_social_web_result_context(
    user_message: str,
    web_result: str,
    topic: str | None = None,
) -> str:
    if topic is None:
        topic = classify_social_web_topic(user_message)

    topic = (topic or "").strip()

    tone_instruction = build_social_tone_instruction(topic)
    opening_instruction = build_social_opening_instruction(topic)
    response_rules = build_social_response_rules(topic)

    return f"""
O usuário quer uma conversa social baseada em algo atual/interessante.

Mensagem do usuário:
{user_message}

Categoria inferida:
{topic}

{tone_instruction}

{opening_instruction}

Resultado bruto da web:
{web_result}

{response_rules}

Tarefa:
Transforme o resultado bruto em uma resposta natural do Helix.

Formato recomendado:
1. Comece com uma observação curta e natural.
2. Explique o que apareceu de interessante.
3. Dê a leitura/opinião do Helix.
4. Termine com um gancho natural ou provocação curta.

A resposta final deve parecer conversa, não relatório.
""".strip()

def build_social_tone_instruction(topic: str) -> str:
    if topic == "helix":
        return (
            "Tom: parceiro de projeto, técnico quando necessário, mas informal. "
            "Pode conectar a novidade com o desenvolvimento do Helix."
        )

    if topic == "ai":
        return (
            "Tom: curioso, crítico e levemente sarcástico. "
            "Explique sem virar palestra de LinkedIn com crachá imaginário."
        )

    if topic == "programming":
        return (
            "Tom: prático e técnico leve. "
            "Mostre por que aquilo pode ser útil para desenvolvimento real."
        )

    if topic in {"games", "anime", "movies_series", "pop_culture"}:
        return (
            "Tom: conversa casual de cultura pop. "
            "Pode brincar, opinar e provocar, sem transformar em artigo."
        )

    return (
        "Tom: casual, curioso e direto. "
        "Puxe uma conversa natural, sem parecer relatório."
    )


def build_social_opening_instruction(topic: str) -> str:
    if topic == "helix":
        return (
            "Comece com algo como: "
            "'Isso aqui tem cara de coisa que pode servir pro Helix...'"
        )

    if topic == "ai":
        return (
            "Comece com algo como: "
            "'Uma coisa interessante que apareceu em IA...'"
        )

    if topic == "programming":
        return (
            "Comece com algo como: "
            "'Achei uma coisa útil pra programação...'"
        )

    if topic == "games":
        return (
            "Comece com algo como: "
            "'No lado dos jogos, tem uma coisa chamando atenção...'"
        )

    if topic == "anime":
        return (
            "Comece com algo como: "
            "'No caos dos animes da vez...'"
        )

    if topic == "movies_series":
        return (
            "Comece com algo como: "
            "'Em filme/série, o radar tá apontando pra...'"
        )

    return (
        "Comece direto com uma observação interessante. "
        "Não anuncie que vai puxar assunto."
    )


def build_social_response_rules(topic: str) -> str:
    return f"""
Regras de resposta social:

- Não diga "pesquisei na web".
- Não diga "encontrei estes resultados".
- Não liste links.
- Não fale como mecanismo de busca.
- Não termine com "se quiser saber mais".
- Não use abertura robótica como "puxando um assunto aleatório".
- Use português do Brasil.
- Seja natural, informal e com personalidade.
- Dê uma conclusão prática.
- Pode ter humor ácido leve.
- Se os dados forem fracos, diga isso de forma casual, não burocrática.
- Categoria detectada: {topic}
""".strip()