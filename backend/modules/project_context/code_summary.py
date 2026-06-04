from __future__ import annotations

import json
from pathlib import Path


def summarize_code_content(relative_path: str, content: str) -> str:
    suffix = Path(relative_path).suffix.lower()
    lines = content.splitlines()

    if not content.strip():
        return "O arquivo está vazio. Trágico, porém organizado."

    summary: list[str] = []

    if suffix == ".py":
        imports = [
            line.strip()
            for line in lines
            if line.strip().startswith(("import ", "from "))
        ]
        functions = []
        classes = []
        routes = []

        for line in lines:
            stripped = line.strip()

            if stripped.startswith("def ") or stripped.startswith("async def "):
                functions.append(stripped)

            elif stripped.startswith("class "):
                classes.append(stripped)

            elif stripped.startswith("@app.") or stripped.startswith("@router."):
                routes.append(stripped)

        summary.append(f"- Linhas: `{len(lines)}`")
        summary.append(f"- Imports detectados: `{len(imports)}`")
        summary.append(f"- Classes detectadas: `{len(classes)}`")
        summary.append(f"- Funções detectadas: `{len(functions)}`")
        summary.append(f"- Rotas/decorators detectados: `{len(routes)}`")

        if routes:
            summary.append("\nRotas/decorators principais:")
            for route in routes[:12]:
                summary.append(f"- `{route}`")

        if functions:
            summary.append("\nFunções principais:")
            for function in functions[:15]:
                summary.append(f"- `{function}`")

        if classes:
            summary.append("\nClasses principais:")
            for class_item in classes[:10]:
                summary.append(f"- `{class_item}`")

        return "\n".join(summary)

    if suffix in {".js", ".jsx", ".ts", ".tsx"}:
        functions = [
            line.strip()
            for line in lines
            if "function " in line
            or "=>" in line
            or line.strip().startswith("export")
        ]

        summary.append(f"- Linhas: `{len(lines)}`")
        summary.append(
            f"- Declarações/funções/exportações prováveis: `{len(functions)}`"
        )

        for item in functions[:15]:
            summary.append(f"- `{item[:160]}`")

        return "\n".join(summary)

    if suffix == ".json":
        try:
            data = json.loads(content)

            if isinstance(data, dict):
                keys = ", ".join(list(data.keys())[:20])
                return f"- JSON válido.\n- Chaves principais: {keys}"

            if isinstance(data, list):
                return f"- JSON válido.\n- Lista com `{len(data)}` item(ns)."

        except json.JSONDecodeError:
            return "- Parece JSON, mas não consegui validar o conteúdo."

    return (
        f"- Linhas: `{len(lines)}`\n"
        f"- Tipo: `{suffix or 'sem extensão'}`\n"
        "- Arquivo textual lido com sucesso."
    )