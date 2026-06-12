from __future__ import annotations

import ast
from pathlib import Path
from datetime import datetime


ROOT = Path(__file__).resolve().parents[1]

IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
    "frontend",
    "build",
}

REPORT_DIR = ROOT / "docs" / "audits"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def get_python_files() -> list[Path]:
    files = []

    for path in ROOT.rglob("*.py"):
        if any(part in IGNORE_DIRS for part in path.parts):
            continue

        files.append(path)

    return sorted(files)


def analyze_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()

    result = {
        "path": str(path.relative_to(ROOT)),
        "lines": len(lines),
        "syntax_error": None,
        "functions": 0,
        "large_functions": [],
        "very_large_functions": [],
        "classes": 0,
        "large_classes": [],
        "very_large_classes": [],
        "todos": [],
        "risk_score": 0,
    }

    for index, line in enumerate(lines, start=1):
        lowered = line.lower()
        if "todo" in lowered or "fixme" in lowered or "hack" in lowered:
            result["todos"].append(
                {
                    "line": index,
                    "text": line.strip(),
                }
            )

    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        result["syntax_error"] = f"{exc.msg} na linha {exc.lineno}"
        result["risk_score"] += 20
        return result

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result["functions"] += 1

            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            size = max(end - start + 1, 0)

            item = {
                "name": node.name,
                "line": start,
                "size": size,
            }

            if size >= 80:
                result["large_functions"].append(item)
                result["risk_score"] += 2

            if size >= 150:
                result["very_large_functions"].append(item)
                result["risk_score"] += 4

        if isinstance(node, ast.ClassDef):
            result["classes"] += 1

            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            size = max(end - start + 1, 0)

            item = {
                "name": node.name,
                "line": start,
                "size": size,
            }

            if size >= 200:
                result["large_classes"].append(item)
                result["risk_score"] += 3

            if size >= 400:
                result["very_large_classes"].append(item)
                result["risk_score"] += 6

    if result["lines"] >= 500:
        result["risk_score"] += 5

    if result["lines"] >= 1000:
        result["risk_score"] += 10

    if result["lines"] >= 2000:
        result["risk_score"] += 15

    result["risk_score"] += min(len(result["todos"]) // 10, 10)

    return result


def main():
    files = get_python_files()
    results = [analyze_file(path) for path in files]

    syntax_errors = [item for item in results if item["syntax_error"]]

    large_functions = sum(len(item["large_functions"]) for item in results)
    very_large_functions = sum(len(item["very_large_functions"]) for item in results)
    large_classes = sum(len(item["large_classes"]) for item in results)
    very_large_classes = sum(len(item["very_large_classes"]) for item in results)
    todos = sum(len(item["todos"]) for item in results)

    critical = sorted(
        results,
        key=lambda item: (item["risk_score"], item["lines"]),
        reverse=True,
    )

    report_lines = []

    report_lines.append("# Auditoria de lógica Python")
    report_lines.append("")
    report_lines.append(f"Gerado em: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")
    report_lines.append("## Resumo rápido")
    report_lines.append("")
    report_lines.append(f"- Arquivos Python: {len(files)}")
    report_lines.append(f"- Erros de sintaxe: {len(syntax_errors)}")
    report_lines.append(f"- Funções grandes: {large_functions}")
    report_lines.append(f"- Funções muito grandes: {very_large_functions}")
    report_lines.append(f"- Classes grandes: {large_classes}")
    report_lines.append(f"- Classes muito grandes: {very_large_classes}")
    report_lines.append(f"- TODO/FIXME/HACK: {todos}")
    report_lines.append("")

    report_lines.append("## Top arquivos para revisar")
    report_lines.append("")

    for item in critical[:20]:
        if item["risk_score"] <= 0 and item["lines"] < 300:
            continue

        report_lines.append(
            f"- `{item['path']}` | risco {item['risk_score']} | {item['lines']} linhas"
        )

        if item["syntax_error"]:
            report_lines.append(f"  - Erro de sintaxe: {item['syntax_error']}")

        for func in item["very_large_functions"][:5]:
            report_lines.append(
                f"  - Função muito grande: `{func['name']}` linha {func['line']} ({func['size']} linhas)"
            )

        for func in item["large_functions"][:5]:
            report_lines.append(
                f"  - Função grande: `{func['name']}` linha {func['line']} ({func['size']} linhas)"
            )

        if item["todos"]:
            report_lines.append(f"  - TODO/FIXME/HACK encontrados: {len(item['todos'])}")

    report_lines.append("")
    report_lines.append("## Erros de sintaxe")
    report_lines.append("")

    if syntax_errors:
        for item in syntax_errors:
            report_lines.append(f"- `{item['path']}`: {item['syntax_error']}")
    else:
        report_lines.append("- Nenhum erro de sintaxe encontrado.")

    report_path = REPORT_DIR / "audit_python_logic.md"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    print("Resumo rápido")
    print(f"Arquivos Python: {len(files)}")
    print(f"Erros de sintaxe: {len(syntax_errors)}")
    print(f"Funções grandes: {large_functions}")
    print(f"Funções muito grandes: {very_large_functions}")
    print(f"Classes grandes: {large_classes}")
    print(f"Classes muito grandes: {very_large_classes}")
    print(f"TODO/FIXME/HACK: {todos}")
    print()
    print("Top arquivos para revisar")

    for item in critical[:10]:
        print(f"{item['path']} | risco {item['risk_score']} | {item['lines']} linhas")

    print()
    print(f"Relatório salvo em: {report_path}")


if __name__ == "__main__":
    main()