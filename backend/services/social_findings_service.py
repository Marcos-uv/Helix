import logging
import re

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


logger = logging.getLogger(__name__)


def social_finding_already_exists(
    db: Session,
    category: str,
    generated_query: str,
) -> bool:
    """
    Verifica se já existe um achado social com a mesma categoria
    e a mesma query gerada.
    """
    try:
        row = db.execute(
            text(
                """
                SELECT id
                FROM social_web_findings
                WHERE category = :category
                  AND generated_query = :generated_query
                ORDER BY created_at DESC
                LIMIT 1
                """
            ),
            {
                "category": category,
                "generated_query": generated_query,
            },
        ).fetchone()

        return row is not None

    except SQLAlchemyError as exc:
        print(f"Erro ao verificar achado social duplicado: {exc}")
        db.rollback()
        return False


def save_social_web_finding(
    db: Session,
    user_message: str,
    category: str | None = None,
    generated_query: str | None = None,
    response: str | None = None,
    query: str | None = None,
    topic: str | None = None,
    web_result: str | None = None,
) -> bool:
    """
    Salva um achado social web no PostgreSQL.

    Compatível com chamadas antigas:
    - category
    - generated_query
    - response

    E chamadas novas:
    - topic
    - query
    - web_result
    - response

    Retorna:
    - True se salvou.
    - False se era duplicado ou se deu erro.
    """
    try:
        category = (category or topic or "general").strip()
        generated_query = (generated_query or query or "").strip()
        response = (response or web_result or "").strip()
        user_message = (user_message or "").strip()

        if not generated_query:
            logger.debug("Achado social não salvo: query vazia")
            return False

        if not response:
            logger.debug("Achado social não salvo: resposta vazia")
            return False

        if social_finding_already_exists(
            db=db,
            category=category,
            generated_query=generated_query,
        ):
            logger.debug("Achado social não salvo: duplicado detectado")
            return False

        db.execute(
            text(
                """
                INSERT INTO social_web_findings
                (user_message, category, generated_query, response)
                VALUES (:user_message, :category, :generated_query, :response)
                """
            ),
            {
                "user_message": user_message,
                "category": category,
                "generated_query": generated_query,
                "response": response,
            },
        )

        db.commit()
        return True

    except SQLAlchemyError as exc:
        print(f"Erro ao salvar achado social web: {exc}")
        db.rollback()
        return False

def list_recent_social_web_findings(
    db: Session,
    limit: int = 10,
) -> list[dict]:
    """
    Lista os achados sociais mais recentes.
    """
    try:
        rows = db.execute(
            text(
                """
                SELECT
                    id,
                    user_message,
                    category,
                    generated_query,
                    response,
                    should_reuse,
                    usefulness_score,
                    reuse_count,
                    last_reused_at,
                    created_at,
                    (
                        COALESCE(usefulness_score, 0)
                        - COALESCE(reuse_count, 0)
                    ) AS social_score
                FROM social_web_findings
                ORDER BY created_at DESC
                LIMIT :limit
                """
            ),
            {"limit": limit},
        ).fetchall()

        return [
            {
                "id": row.id,
                "user_message": row.user_message,
                "category": row.category,
                "generated_query": row.generated_query,
                "response": row.response,
                "should_reuse": row.should_reuse,
                "usefulness_score": row.usefulness_score,
                "reuse_count": row.reuse_count,
                "last_reused_at": row.last_reused_at,
                "created_at": row.created_at,
                "social_score": row.social_score,
            }
            for row in rows
        ]

    except SQLAlchemyError as exc:
        print(f"Erro ao listar achados sociais web: {exc}")
        db.rollback()
        return []


def is_list_social_findings_question(message: str) -> bool:
    """
    Detecta quando o usuário quer ver o repertório social salvo.
    """
    text = (message or "").lower().strip()

    keywords = [
        "mostra repertório social",
        "mostrar repertório social",
        "liste repertório social",
        "listar repertório social",

        "mostra repertorio social",
        "mostrar repertorio social",
        "liste repertorio social",
        "listar repertorio social",

        "me mostra o repertório social",
        "me mostra o repertorio social",
        "me mostre o repertório social",
        "me mostre o repertorio social",

        "mostre repertório social",
        "mostre repertorio social",

        "mostrar meu repertório social",
        "mostrar meu repertorio social",
        "mostra meu repertório social",
        "mostra meu repertorio social",

        "mostra os achados sociais",
        "mostrar os achados sociais",
        "liste os achados sociais",
        "listar os achados sociais",

        "quais assuntos sociais você salvou",
        "quais assuntos sociais voce salvou",

        "o que você salvou de repertório",
        "o que voce salvou de repertorio",

        "repertório social salvo",
        "repertorio social salvo",
        "achados sociais salvos",
    ]

    return any(keyword in text for keyword in keywords)


def build_recent_social_findings_response(
    db: Session,
    limit: int = 10,
) -> str:
    """
    Monta uma resposta amigável com os achados sociais salvos.
    """
    findings = list_recent_social_web_findings(db, limit=limit)

    if not findings:
        return (
            "Ainda não tenho achados sociais salvos.\n\n"
            "Manda algo como `me puxa um assunto sobre IA` que eu pesquiso, respondo e guardo o achado."
        )

    response = f"Tenho {len(findings)} achado(s) sociais salvo(s):\n\n"

    for item in findings:
        finding_id = item.get("id")
        category = item.get("category") or "sem categoria"
        user_message = item.get("user_message") or "mensagem desconhecida"
        saved_response = item.get("response") or ""
        should_reuse = item.get("should_reuse", True)
        usefulness_score = item.get("usefulness_score") or 0

        reuse_text = "ativo" if should_reuse else "desativado"
        reuse_count = item.get("reuse_count") or 0
        social_score = item.get("social_score") or 0

        response += (
            f"- `#{finding_id}` **{category}** — {user_message} "
            f"— {reuse_text} — utilidade: `{usefulness_score}` "
            f"— usos: `{reuse_count}` — score: `{social_score}`\n"
        )

        if saved_response:
            preview = saved_response[:180].strip()

            if len(saved_response) > 180:
                preview += "..."

            response += f"  - {preview}\n"

    return response.strip()


def is_use_saved_social_finding_question(message: str) -> bool:
    """
    Detecta quando o usuário quer que o Helix use um achado social salvo
    como assunto de conversa.
    """
    text = (message or "").lower().strip()

    keywords = [
        "me puxa um assunto salvo",
        "puxa um assunto salvo",
        "usa um achado social",
        "use um achado social",
        "me fala um assunto salvo",
        "me fale um assunto salvo",
        "me mostra um assunto salvo",
        "me traga um assunto salvo",
        "usa repertório social",
        "use repertório social",
        "usa o repertório social",
        "use o repertório social",
        "puxa do repertório social",
        "puxe do repertório social",
        "me fala algo do repertório social",
        "me fale algo do repertório social",
        "me dá um assunto do repertório",
        "me da um assunto do repertorio",
        "me fala um assunto do repertório",
        "me fale um assunto do repertório",
    ]

    return any(keyword in text for keyword in keywords)


def get_recent_social_web_finding(
    db: Session,
    category: str | None = None,
) -> dict | None:
    """
    Busca um achado social reutilizável.

    Critério:
    - should_reuse = true
    - se tiver categoria, filtra por categoria
    - prioriza por score simples:
        score = usefulness_score - reuse_count

    Assim o Helix evita repetir sempre o mesmo achado só porque ele tem utilidade alta.
    """
    try:
        if category:
            row = db.execute(
                text(
                    """
                    SELECT
                        id,
                        user_message,
                        category,
                        generated_query,
                        response,
                        should_reuse,
                        usefulness_score,
                        reuse_count,
                        last_reused_at,
                        created_at,
                        (
                            COALESCE(usefulness_score, 0)
                            - COALESCE(reuse_count, 0)
                        ) AS social_score
                    FROM social_web_findings
                    WHERE should_reuse = true
                      AND category = :category
                    ORDER BY
                        social_score DESC,
                        COALESCE(usefulness_score, 0) DESC,
                        COALESCE(reuse_count, 0) ASC,
                        created_at DESC
                    LIMIT 1
                    """
                ),
                {"category": category},
            ).fetchone()
        else:
            row = db.execute(
                text(
                    """
                    SELECT
                        id,
                        user_message,
                        category,
                        generated_query,
                        response,
                        should_reuse,
                        usefulness_score,
                        reuse_count,
                        last_reused_at,
                        created_at,
                        (
                            COALESCE(usefulness_score, 0)
                            - COALESCE(reuse_count, 0)
                        ) AS social_score
                    FROM social_web_findings
                    WHERE should_reuse = true
                    ORDER BY
                        social_score DESC,
                        COALESCE(usefulness_score, 0) DESC,
                        COALESCE(reuse_count, 0) ASC,
                        created_at DESC
                    LIMIT 1
                    """
                )
            ).fetchone()

        if not row:
            return None

        return {
            "id": row.id,
            "user_message": row.user_message,
            "category": row.category,
            "generated_query": row.generated_query,
            "response": row.response,
            "should_reuse": row.should_reuse,
            "usefulness_score": row.usefulness_score,
            "reuse_count": row.reuse_count,
            "last_reused_at": row.last_reused_at,
            "created_at": row.created_at,
            "social_score": row.social_score,
        }

    except SQLAlchemyError as exc:
        print(f"Erro ao buscar achado social para reutilização: {exc}")
        db.rollback()
        return None

def clean_saved_social_response(text: str) -> str:
    """
    Remove finais genéricos/assistente demais de achados sociais salvos.
    """
    if not text:
        return ""

    blocked_endings = [
        "Quer discutir mais sobre isso ou tem outro assunto na cabeça?",
        "Quer discutir mais sobre isso?",
        "Tem outro assunto na cabeça?",
        "Se quiser, posso falar mais sobre isso.",
        "Se quiser saber mais, é só pedir.",
        "Posso te contar mais se quiser.",
    ]

    cleaned = text.strip()

    for ending in blocked_endings:
        if cleaned.endswith(ending):
            cleaned = cleaned[: -len(ending)].strip()

    return cleaned

def build_use_saved_social_finding_response(
    db: Session,
    category: str | None = None,
) -> str:
    finding = get_recent_social_web_finding(db, category=category)

    if not finding:
        if category:
            return (
                f"Ainda não tenho um achado social salvo na categoria `{category}` para reutilizar.\n\n"
                "Primeiro manda algo tipo `me puxa um assunto sobre IA`, aí eu pesquiso, respondo e guardo."
            )

        return (
            "Ainda não tenho um achado social salvo para reutilizar.\n\n"
            "Primeiro manda algo tipo `me puxa um assunto sobre IA`, aí eu pesquiso, respondo e guardo."
        )

    response = finding.get("response") or ""
    response = clean_saved_social_response(response)

    if not response:
        return (
            "Achei um registro salvo, mas ele está sem resposta útil. "
            "Parabéns para nós, inventamos o post-it vazio digital."
        )

    finding_id = finding.get("id")
    finding_category = finding.get("category") or "sem categoria"

    if finding_id is not None:
        register_social_finding_reuse(db, finding_id)

    return (
        f"Vou puxar um assunto que eu já tinha guardado (`#{finding_id}`, {finding_category}):\n\n"
        f"{response}"
    )


def extract_social_finding_category(message: str) -> str | None:
    text = (message or "").lower().strip()

    if any(word in text for word in ["ia", "inteligência artificial", "inteligencia artificial", "llm"]):
        return "ai"

    if any(word in text for word in ["programação", "programacao", "python", "javascript", "backend", "frontend"]):
        return "programming"

    if any(word in text for word in ["jogo", "jogos", "game", "games", "steam"]):
        return "games"

    if any(word in text for word in ["anime", "mangá", "manga"]):
        return "anime"

    if any(word in text for word in ["filme", "filmes", "série", "serie", "séries", "series"]):
        return "movies_series"

    if "helix" in text:
        return "helix"

    return None


def extract_social_finding_id(message: str) -> int | None:
    """
    Extrai o ID do achado social a partir da mensagem.
    Exemplos:
    - marque o achado 1 como útil
    - não reutilize o achado social 3
    """
    text = (message or "").lower().strip()

    patterns = [
        r"achado social\s+(\d+)",
        r"achado\s+(\d+)",
        r"repertório social\s+(\d+)",
        r"repertorio social\s+(\d+)",
        r"\b(\d+)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            try:
                return int(match.group(1))
            except ValueError:
                return None

    return None


def is_mark_social_finding_useful_question(message: str) -> bool:
    text = (message or "").lower().strip()

    keywords = [
        "marque o achado",
        "marca o achado",
        "marcar o achado",
        "marque esse achado",
        "marca esse achado",
        "marque o repertório",
        "marca o repertorio",
    ]

    usefulness_words = [
        "útil",
        "util",
        "bom",
        "importante",
        "relevante",
    ]

    return any(keyword in text for keyword in keywords) and any(
        word in text for word in usefulness_words
    )


def is_disable_social_finding_reuse_question(message: str) -> bool:
    text = (message or "").lower().strip()

    keywords = [
        "não reutilize o achado",
        "nao reutilize o achado",
        "não use o achado",
        "nao use o achado",
        "desative o achado",
        "desativar o achado",
        "não reutilize esse achado",
        "nao reutilize esse achado",
        "não use esse achado",
        "nao use esse achado",
    ]

    return any(keyword in text for keyword in keywords)


def is_enable_social_finding_reuse_question(message: str) -> bool:
    text = (message or "").lower().strip()

    keywords = [
        "reative o achado",
        "reativar o achado",
        "volte a usar o achado",
        "pode reutilizar o achado",
        "pode usar o achado",
        "ative o achado",
        "ativar o achado",
    ]

    return any(keyword in text for keyword in keywords)


def update_social_finding_usefulness(
    db: Session,
    finding_id: int,
    score_delta: int = 1,
) -> bool:
    try:
        result = db.execute(
            text(
                """
                UPDATE social_web_findings
                SET usefulness_score = COALESCE(usefulness_score, 0) + :score_delta,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :finding_id
                """
            ),
            {
                "finding_id": finding_id,
                "score_delta": score_delta,
            },
        )

        db.commit()
        return result.rowcount > 0

    except SQLAlchemyError as exc:
        print(f"Erro ao atualizar utilidade do achado social: {exc}")
        db.rollback()
        return False


def set_social_finding_reuse(
    db: Session,
    finding_id: int,
    should_reuse: bool,
) -> bool:
    try:
        result = db.execute(
            text(
                """
                UPDATE social_web_findings
                SET should_reuse = :should_reuse,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :finding_id
                """
            ),
            {
                "finding_id": finding_id,
                "should_reuse": should_reuse,
            },
        )

        db.commit()
        return result.rowcount > 0

    except SQLAlchemyError as exc:
        print(f"Erro ao atualizar reutilização do achado social: {exc}")
        db.rollback()
        return False


def build_mark_social_finding_useful_response(
    db: Session,
    message: str,
) -> str:
    finding_id = extract_social_finding_id(message)

    if finding_id is None:
        return (
            "Preciso do ID do achado social para marcar como útil.\n\n"
            "Exemplo: `marque o achado 1 como útil`"
        )

    ok = update_social_finding_usefulness(
        db=db,
        finding_id=finding_id,
        score_delta=1,
    )

    if not ok:
        return f"Não encontrei nenhum achado social com ID `{finding_id}`."

    return (
        f"Marquei o achado social `{finding_id}` como mais útil.\n\n"
        "Agora ele ganha prioridade moral. Não muita, calma, ainda é só uma linha no banco."
    )


def build_set_social_finding_reuse_response(
    db: Session,
    message: str,
    should_reuse: bool,
) -> str:
    finding_id = extract_social_finding_id(message)

    if finding_id is None:
        return (
            "Preciso do ID do achado social para alterar a reutilização.\n\n"
            "Exemplo: `não reutilize o achado 1`"
        )

    ok = set_social_finding_reuse(
        db=db,
        finding_id=finding_id,
        should_reuse=should_reuse,
    )

    if not ok:
        return f"Não encontrei nenhum achado social com ID `{finding_id}`."

    if should_reuse:
        return f"Reativei o achado social `{finding_id}` para reutilização."

    return f"Desativei o achado social `{finding_id}` para reutilização."

def register_social_finding_reuse(
    db: Session,
    finding_id: int,
) -> bool:
    """
    Registra que um achado social foi reutilizado.
    """
    try:
        result = db.execute(
            text(
                """
                UPDATE social_web_findings
                SET reuse_count = COALESCE(reuse_count, 0) + 1,
                    last_reused_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :finding_id
                """
            ),
            {"finding_id": finding_id},
        )

        db.commit()
        return result.rowcount > 0

    except SQLAlchemyError as exc:
        print(f"Erro ao registrar reutilização do achado social: {exc}")
        db.rollback()
        return False
    
def should_reuse_social_finding(
    finding: dict | None,
    min_score: int = 0,
    max_reuse_count: int = 3,
) -> bool:
    """
    Decide se um achado social salvo ainda vale ser reutilizado.

    Regra inicial:
    - precisa existir
    - precisa estar ativo para reutilização
    - score social precisa ser >= min_score
    - não pode ter sido usado demais
    """
    if not finding:
        return False

    if not finding.get("should_reuse", True):
        return False

    social_score = finding.get("social_score") or 0
    reuse_count = finding.get("reuse_count") or 0

    if social_score < min_score:
        return False

    if reuse_count >= max_reuse_count:
        return False

    return True

def find_reusable_social_finding_for_message(
    db: Session,
    message: str,
) -> dict | None:
    """
    Tenta encontrar um achado social reutilizável baseado na mensagem do usuário.
    """
    category = extract_social_finding_category(message)

    finding = get_recent_social_web_finding(
        db=db,
        category=category,
    )

    if should_reuse_social_finding(finding):
        return finding

    return None

def decide_social_finding_strategy(
    db: Session,
    message: str,
    min_score: int = 0,
    max_reuse_count: int = 3,
) -> dict:
    """
    Decide se o Helix deve reutilizar um achado social salvo
    ou pesquisar algo novo na web.

    Retorna:
    - action: "reuse" ou "research"
    - reason: explicação curta da decisão
    - category: categoria detectada
    - finding: achado encontrado, se existir
    """
    category = extract_social_finding_category(message)

    finding = get_recent_social_web_finding(
        db=db,
        category=category,
    )

    if not finding:
        return {
            "action": "research",
            "reason": "Nenhum achado social reutilizável encontrado para essa categoria.",
            "category": category,
            "finding": None,
        }

    if not finding.get("should_reuse", True):
        return {
            "action": "research",
            "reason": "O achado encontrado está desativado para reutilização.",
            "category": category,
            "finding": finding,
        }

    social_score = finding.get("social_score") or 0
    reuse_count = finding.get("reuse_count") or 0

    if social_score < min_score:
        return {
            "action": "research",
            "reason": (
                f"O achado encontrado tem score baixo: {social_score}. "
                "Melhor pesquisar algo novo."
            ),
            "category": category,
            "finding": finding,
        }

    if reuse_count >= max_reuse_count:
        return {
            "action": "research",
            "reason": (
                f"O achado encontrado já foi reutilizado {reuse_count} vez(es). "
                "Melhor variar o repertório."
            ),
            "category": category,
            "finding": finding,
        }

    return {
        "action": "reuse",
        "reason": (
            f"Achado social válido: score {social_score}, "
            f"reutilizações {reuse_count}."
        ),
        "category": category,
        "finding": finding,
    }
