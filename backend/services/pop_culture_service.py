# backend/services/pop_culture_service.py


def is_pop_culture_question(message: str) -> bool:
    text = (message or "").lower().strip()

    keywords = [
        # Categorias gerais
        "anime",
        "animes",
        "mangá",
        "manga",
        "filme",
        "filmes",
        "série",
        "series",
        "séries",
        "serie",
        "jogo",
        "jogos",
        "game",
        "games",
        "personagem",
        "personagens",
        "vilão",
        "vilao",
        "vilões",
        "viloes",
        "herói",
        "heroi",
        "heróis",
        "herois",
        "lore",
        "história",
        "historia",
        "final",
        "temporada",
        "episódio",
        "episodio",
        "boss",

        # Termos amplos de cultura pop
        "obra",
        "obras",
        "temporada atual",
        "season",
        "hype",
        "hypado",
        "hypada",
        "bombando",
        "viral",
        "viralizando",
        "mídia",
        "midia",
        "franquia",
        "franquias",
        "lançamento",
        "lancamento",
        "estreia",
        "estreou",
        "saiu",
        "vai sair",
        "atualização",
        "atualizacao",
        "novidade",
        "novidades",
        "notícia",
        "noticia",
        "notícias",
        "noticias",
        "ranking",
        "top",
        "mais comentado",
        "mais comentada",
        "mais popular",
        "foi anunciado",
        "anunciaram",
        "confirmado",
        "confirmaram",
        "data de lançamento",
        "data de lancamento",
        "trailer",
        "teaser",

        # Animes / mangás / franquias
        "fate",
        "saber",
        "artoria",
        "guts",
        "berserk",
        "tanjiro",
        "demon slayer",
        "kimetsu",
        "naruto",
        "one piece",
        "dragon ball",
        "bleach",
        "jujutsu",
        "jujutsu kaisen",
        "chainsaw man",
        "attack on titan",
        "shingeki",
        "titan",
        "death note",
        "fullmetal alchemist",
        "fma",
        "steins gate",
        "steins;gate",
        "hxh",
        "hunter x hunter",
        "gundam",
        "evangelion",
        "dxd",
        "high school dxd",
        "frieren",
        "solo leveling",
        "blue lock",
        "my hero academia",
        "boku no hero",
        "hell's paradise",
        "hells paradise",

        # Jogos
        "dark souls",
        "elden ring",
        "stardew",
        "stardew valley",
        "minecraft",
        "zelda",
        "mario",
        "sonic",
        "gta",
        "gta vi",
        "gta 6",
        "wolverine",
        "steam",
        "playstation",
        "xbox",
        "nintendo",

        # Filmes / séries / cultura ocidental
        "star wars",
        "marvel",
        "dc",
        "homem de ferro",
        "thor",
        "capitão américa",
        "capitao america",
        "cap america",
        "homem aranha",
        "homem-aranha",
        "spider-man",
        "spiderman",
        "batman",
        "superman",
        "netflix",
        "prime video",
        "disney",
        "hbo",
        "max",
    ]

    return any(keyword in text for keyword in keywords)


def build_pop_culture_context(message: str) -> str:
    if not is_pop_culture_question(message):
        return ""

    return """
Contexto de cultura pop do Helix:

- O usuário aceita conversar livremente sobre cultura pop, incluindo lore, personagens, finais, teorias e comparações.
- Spoiler não precisa ser bloqueado por padrão.
- Só evite spoilers se o usuário pedir explicitamente algo como "sem spoiler".
- Responda como Helix: informal, sarcástico, contextual e direto.
- Não responda como uma Wikipédia sem alma.
- Separe fato, opinião e teoria quando fizer sentido.
- Se não souber algo específico, admita e sugira buscar na web.
- Para comparações de personagens, considere contexto, feitos, limitações, poderes e universo de origem.
- Para jogos, pode comentar dificuldade, mecânicas, boss, lore e decisões ruins do jogador.
- Para animes, filmes e séries, pode comentar personagem, arco, tema, poderes, impacto e bizarrices narrativas.
- Se a pergunta envolver "agora", "atual", "temporada", "2026", "recente", "mais comentado", "ranking", "lançamento" ou "notícia", não chute de memória: use web ou diga que precisa consultar fonte atual.
""".strip()


def should_use_web_for_pop_culture(message: str) -> bool:
    text = (message or "").lower().strip()

    current_keywords = [
        "atual",
        "atuais",
        "agora",
        "hoje",
        "2026",
        "recente",
        "recentes",
        "último",
        "ultimo",
        "última",
        "ultima",
        "novidade",
        "novidades",
        "notícia",
        "noticia",
        "notícias",
        "noticias",
        "lançamento",
        "lancamento",
        "lançamentos",
        "lancamentos",
        "temporada",
        "temporada atual",
        "temporada nova",
        "nova temporada",
        "próxima temporada",
        "proxima temporada",
        "data de lançamento",
        "data de lancamento",
        "trailer",
        "teaser",
        "foi anunciado",
        "anunciaram",
        "confirmado",
        "confirmaram",
        "mais comentado",
        "mais comentada",
        "mais popular",
        "ranking",
        "top",
        "estreia",
        "estreou",
        "saiu",
        "vai sair",
        "bombando",
        "viral",
        "viralizando",
        "hypado",
        "hypada",
        "hype",
    ]

    pop_scope_keywords = [
        "anime",
        "animes",
        "mangá",
        "manga",
        "filme",
        "filmes",
        "série",
        "series",
        "séries",
        "serie",
        "jogo",
        "jogos",
        "game",
        "games",
        "obra",
        "obras",
        "personagem",
        "personagens",
        "temporada",
        "franquia",
        "franquias",
        "cultura pop",
        "streaming",
    ]

    has_current_signal = any(keyword in text for keyword in current_keywords)
    has_pop_scope = any(keyword in text for keyword in pop_scope_keywords)

    return has_current_signal and has_pop_scope


def build_pop_culture_web_query(message: str) -> str:
    text = (message or "").strip()
    lowered = text.lower()

    generic_terms = [
        "obra",
        "obras",
        "mais comentada",
        "mais comentado",
        "bombando",
        "viral",
        "viralizando",
        "hypado",
        "hypada",
        "hype",
    ]

    anime_terms = [
        "anime",
        "animes",
        "mangá",
        "manga",
    ]

    game_terms = [
        "jogo",
        "jogos",
        "game",
        "games",
    ]

    movie_series_terms = [
        "filme",
        "filmes",
        "série",
        "serie",
        "séries",
        "series",
    ]

    if any(term in lowered for term in anime_terms):
        return (
            f"pesquise na web sobre {text} "
            "anime temporada atual 2026 MyAnimeList AniList Crunchyroll Anime Trending"
        )

    if any(term in lowered for term in game_terms):
        return (
            f"pesquise na web sobre {text} "
            "jogos 2026 Steam IGN GameSpot PlayStation Xbox Nintendo tendências"
        )

    if any(term in lowered for term in movie_series_terms):
        return (
            f"pesquise na web sobre {text} "
            "filmes séries 2026 IMDb Rotten Tomatoes streaming Netflix Prime Video Max Disney"
        )

    if any(term in lowered for term in generic_terms):
        return (
            f"pesquise na web sobre {text} "
            "cultura pop anime jogos filmes séries mangás 2026 mais comentados tendências"
        )

    return f"pesquise na web sobre {text} cultura pop 2026 tendências"


def build_pop_culture_web_result_context(
    user_message: str,
    web_result: str,
) -> str:
    return f"""
O usuário perguntou sobre cultura pop:

{user_message}

Resultado bruto da web:

{web_result}

Tarefa:
- Responda como Helix, não como buscador.
- NÃO liste os links um por um.
- NÃO diga "aqui estão os resultados".
- NÃO diga "se quiser, consulte os links".
- NÃO finalize com oferta genérica tipo "se quiser saber mais".
- Transforme os resultados em uma leitura útil e natural.
- Explique o que dá para concluir com segurança.
- Não invente nomes que não apareceram nos resultados.
- Se não houver uma obra única claramente dominante, diga isso em uma frase curta, mas ainda entregue os nomes mais fortes encontrados.
- Não repita "hype fragmentado" em toda resposta.
- Evite transformar toda conclusão em "não dá para cravar".
- Quando houver nomes recorrentes nos resultados, destaque os 3 a 5 principais como "sinais mais fortes", não como verdade absoluta.
- Dê uma leitura prática: "eu olharia primeiro para X, Y e Z".
- Varie a estrutura da resposta conforme a pergunta.
- Para animes da temporada: entregue uma lista curta dos títulos mais citados.
- Para jogos hypados: separe lançamentos confirmados, promessas e rumores quando possível.
- Para filmes/séries: diferencie streaming, cinema e séries.
- Se a pergunta for ampla, organize por categoria: anime/mangá, filmes/séries, jogos e cultura pop geral.
- Se aparecerem fontes muito genéricas, trate como radar de tendência, não como prova absoluta.
- Se a pergunta usar "obra" de forma genérica, interprete como cultura pop ampla: anime, jogos, filmes, séries, mangás e franquias.
- Não puxe para literatura/livros, a menos que o usuário mencione livro, romance, autor, literatura ou leitura.
- Se os resultados forem insuficientes, diga que a busca não crava uma resposta definitiva, mas ainda entregue uma conclusão prática.
- Responda em português do Brasil.
- Use tom informal, direto e levemente sarcástico quando couber.

Formato desejado:
1. Comece com uma conclusão curta.
2. Depois entregue os principais nomes/categorias encontrados.
3. Termine com uma avaliação do Helix, sem oferecer nova busca.

Exemplo de estilo:
"Não dá para tratar isso como ranking oficial, mas os sinais mais fortes apontam para X, Y e Z. Eu olharia primeiro para esses nomes, porque aparecem mais como tendência do que como figurante perdido em lista de blog."
""".strip()