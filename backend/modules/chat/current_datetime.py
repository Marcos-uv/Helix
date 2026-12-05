from __future__ import annotations

from datetime import datetime


WEEKDAYS_PT_BR = (
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
)

MONTHS_PT_BR = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


def build_current_datetime_context(now: datetime | None = None) -> str:
    """Cria contexto temporal usando o relógio e o fuso local da máquina."""

    current = now or datetime.now().astimezone()
    weekday = WEEKDAYS_PT_BR[current.weekday()]
    month = MONTHS_PT_BR[current.month - 1]
    timezone_name = current.tzname() or "fuso local do sistema"
    utc_offset = current.strftime("%z")

    if len(utc_offset) == 5:
        utc_offset = f"{utc_offset[:3]}:{utc_offset[3:]}"

    return (
        "CONTEXTO TEMPORAL ATUAL\n"
        f"Agora é {weekday}, {current.day} de {month} de {current.year}, "
        f"às {current:%H:%M:%S}.\n"
        f"Data ISO local: {current:%Y-%m-%d}.\n"
        f"Fuso local: {timezone_name} (UTC{utc_offset}).\n"
        "Considere essas informações como a data e hora correntes. "
        "Use-as quando forem relevantes, mas não anuncie a data ou a hora sem necessidade."
    )
