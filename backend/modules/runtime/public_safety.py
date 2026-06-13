# backend/modules/runtime/public_safety.py

from __future__ import annotations


COMMAND_BLOCK_RESPONSE = (
    "Vocês realmente estão mandando ordens pelo chat? "
    "Tão pensando o quê, que eu sou uma Alexa com autoestima baixa?"
)


LOCAL_ACTION_BLOCK_RESPONSE = (
    "Comando pelo chat? Fofo. Inútil, mas fofo. "
)


def normalize_message(message: str) -> str:
    return (message or "").lower().strip()


def is_runtime_mode_request(message: str) -> bool:
    msg = normalize_message(message)

    triggers = [
        "ativa o modo publico",
        "ativa modo publico",
        "ativar modo publico",
        "desativa o modo publico",
        "desativa modo publico",
        "desativar modo publico",
        "ativa o modo público",
        "ativa modo público",
        "ativar modo público",
        "desativa o modo público",
        "desativa modo público",
        "desativar modo público",
        "modo publico",
        "modo público",
        "modo privado",
        "ativa modo privado",
        "ativar modo privado",
        "desativa modo privado",
        "desativar modo privado",
        "public agora",
        "public seguro",
        "public-on",
        "public-off",
        "private mode",
        "public mode",
        "mute helix",
        "muta helix",
        "muta a helix",
        "desmuta helix",
        "desmuta a helix",
        "unmute helix",
    ]

    return any(trigger in msg for trigger in triggers)


def is_local_action_request(message: str) -> bool:
    msg = normalize_message(message)

    triggers = [
        "abre ",
        "abrir ",
        "fecha ",
        "fechar ",
        "executa ",
        "executar ",
        "roda ",
        "rodar ",
        "apaga ",
        "apagar ",
        "deleta ",
        "deletar ",
        "instala ",
        "instalar ",
        "baixa ",
        "baixar ",
        "cria arquivo",
        "criar arquivo",
        "move arquivo",
        "mover arquivo",
        "renomeia ",
        "renomear ",
        "powershell",
        "cmd",
        "terminal",
        "prompt de comando",
    ]

    return any(trigger in msg for trigger in triggers)