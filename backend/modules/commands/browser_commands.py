import webbrowser

from backend.modules.commands.command_config import SITES
from backend.modules.commands.command_utils import normalize_url


def open_url_command(target: str) -> str:
    url = normalize_url(target)

    if not url:
        return f"URL inválida: {target}"

    webbrowser.open(url)

    return f"Abrindo URL: {url}"


def open_site_or_url(target: str, clean_target: str, target_lower: str) -> str | None:
    for site_name, url in SITES.items():
        if site_name in clean_target or site_name in target_lower:
            webbrowser.open(url)
            return f"Abrindo {site_name}..."

    url = normalize_url(target)

    if url:
        webbrowser.open(url)
        return f"Abrindo {url}..."

    return None