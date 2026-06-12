from pathlib import Path
from datetime import datetime
from collections import Counter, defaultdict
import ast
import os
import re


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "docs" / "audits"

IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".idea",
}

LARGE_FUNCTION_LINES = 60
VERY_LARGE_FUNCTION_LINES = 120

LARGE_CLASS_LINES = 200
VERY_LARGE_CLASS_LINES = 400

MANY_IMPORTS_LIMIT = 25
MANY_FUNCTIONS_LIMIT = 20

TODO_PATTERNS = [
    "TODO",
    "FIXME",
    "HACK",
    "BUG",
    "XXX",
    "REFACTOR",
    "TEMP",
]


def safe_relative(path: Path) -> str:
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def should_ignore_path(path: Path) -> bool:
    return any(part in IGNORE_DIRS for part in path.parts)


def count_lines(path: Path) -> int:
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as file:
            return sum(1 for _ in file)
    except Exception:
        return 0


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def get_python_files():
    python_files = []

    for root, dirs, files in os.walk(PROJECT_ROOT):
        root_path = Path(root)

        dirs[:] = [
            d for d in dirs
            if d not in IGNORE_DIRS and not should_ignore_path(root_path / d)
        ]

        if should_ignore_path(root_path):
            continue

        for filename in files:
            path = root_path / filename

            if path.suffix.lower() == ".py" and not should_ignore_path(path):
                python_files.append(path)

    return sorted(python_files)


def get_node_line_count(node):
    start = getattr(node, "lineno", None)
    end = getattr(node, "end_lineno", None)

    if start is None or end is None:
        return 0

    return end - start + 1


def extract_import_name(node):
    names = []

    if isinstance(node, ast.Import):
        for alias in node.names:
            names.append(alias.name)

    elif isinstance(node, ast.ImportFrom):
        module = node.module or ""
        if node.level:
            module = "." * node.level + module

        names.append(module)

    return names


def is_internal_import(import_name: str) -> bool:
    clean = import_name.lstrip(".")
    return (
        clean.startswith("backend")
        or clean.startswith("services")
        or clean.startswith("core")
        or clean.startswith("api")
        or clean.startswith("schemas")
        or clean.startswith("models")
    )


def detect_responsibility_keywords(text: str):
    lower = text.lower()

    keyword_groups = {
        "chat": ["chat", "message", "conversation", "prompt", "response"],
        "memória": ["memory", "memories", "remember", "context"],
        "voz/tts": ["tts", "voice", "audio", "speak", "speech"],
        "web": ["web", "url", "http", "request", "fetch", "search"],
        "obsidian": ["obsidian", "vault", "markdown", ".md"],
        "sistema/pc": ["cpu", "ram", "disk", "gpu", "process", "system"],
        "apps": ["app", "application", "shortcut", "registry", "launcher"],
        "banco": ["database", "session", "query", "commit", "sql", "postgres"],
        "segurança": ["safe", "safety", "confirm", "danger", "permission"],
        "arquivos": ["file", "path", "folder", "directory", "read_text", "write_text"],
        "social/persona": ["persona", "personality", "tone", "social", "repertoire"],
    }

    found = []

    for group, keywords in keyword_groups.items():
        count = sum(lower.count(keyword) for keyword in keywords)
        if count >= 3:
            found.append((group, count))

    return sorted(found, key=lambda item: item[1], reverse=True)


def find_todos(path: Path, text: str):
    found = []

    for line_number, line in enumerate(text.splitlines(), start=1):
        upper_line = line.upper()

        for pattern in TODO_PATTERNS:
            if pattern in upper_line:
                found.append({
                    "file": safe_relative(path),
                    "line": line_number,
                    "marker": pattern,
                    "text": line.strip()[:160],
                })
                break

    return found


def analyze_python_file(path: Path):
    rel = safe_relative(path)
    text = read_text(path)
    total_lines = count_lines(path)

    result = {
        "path": path,
        "relative": rel,
        "total_lines": total_lines,
        "syntax_error": None,
        "imports": [],
        "internal_imports": [],
        "external_imports": [],
        "functions": [],
        "classes": [],
        "large_functions": [],
        "very_large_functions": [],
        "large_classes": [],
        "very_large_classes": [],
        "todos": [],
        "responsibilities": [],
        "risk_score": 0,
        "risk_reasons": [],
    }

    if not text.strip():
        return result

    result["todos"] = find_todos(path, text)
    result["responsibilities"] = detect_responsibility_keywords(text)

    try:
        tree = ast.parse(text)
    except SyntaxError as error:
        result["syntax_error"] = f"{error.msg} na linha {error.lineno}"
        result["risk_score"] += 10
        result["risk_reasons"].append("Erro de sintaxe ao analisar AST.")
        return result

    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports = extract_import_name(node)

            for item in imports:
                result["imports"].append(item)

                if is_internal_import(item):
                    result["internal_imports"].append(item)
                else:
                    result["external_imports"].append(item)

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            line_count = get_node_line_count(node)

            function_info = {
                "name": node.name,
                "line": getattr(node, "lineno", 0),
                "lines": line_count,
                "args": len(node.args.args),
                "is_async": isinstance(node, ast.AsyncFunctionDef),
            }

            result["functions"].append(function_info)

            if line_count >= VERY_LARGE_FUNCTION_LINES:
                result["very_large_functions"].append(function_info)
            elif line_count >= LARGE_FUNCTION_LINES:
                result["large_functions"].append(function_info)

        elif isinstance(node, ast.ClassDef):
            line_count = get_node_line_count(node)

            class_info = {
                "name": node.name,
                "line": getattr(node, "lineno", 0),
                "lines": line_count,
                "methods": len([
                    child for child in node.body
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]),
            }

            result["classes"].append(class_info)

            if line_count >= VERY_LARGE_CLASS_LINES:
                result["very_large_classes"].append(class_info)
            elif line_count >= LARGE_CLASS_LINES:
                result["large_classes"].append(class_info)

    import_count = len(set(result["imports"]))
    function_count = len(result["functions"])
    class_count = len(result["classes"])
    responsibility_count = len(result["responsibilities"])

    if total_lines >= 1000:
        result["risk_score"] += 5
        result["risk_reasons"].append("Arquivo com 1000+ linhas.")

    if total_lines >= 2000:
        result["risk_score"] += 5
        result["risk_reasons"].append("Arquivo com 2000+ linhas.")

    if result["very_large_functions"]:
        result["risk_score"] += 5
        result["risk_reasons"].append("Contém função muito grande.")

    if result["large_functions"]:
        result["risk_score"] += 3
        result["risk_reasons"].append("Contém função grande.")

    if result["very_large_classes"]:
        result["risk_score"] += 5
        result["risk_reasons"].append("Contém classe muito grande.")

    if result["large_classes"]:
        result["risk_score"] += 3
        result["risk_reasons"].append("Contém classe grande.")

    if import_count >= MANY_IMPORTS_LIMIT:
        result["risk_score"] += 3
        result["risk_reasons"].append("Muitos imports no mesmo arquivo.")

    if function_count >= MANY_FUNCTIONS_LIMIT:
        result["risk_score"] += 3
        result["risk_reasons"].append("Muitas funções no mesmo arquivo.")

    if responsibility_count >= 4:
        result["risk_score"] += 4
        result["risk_reasons"].append("Muitas responsabilidades aparentes.")

    if result["todos"]:
        result["risk_score"] += 1
        result["risk_reasons"].append("Contém TODO/FIXME/HACK/etc.")

    if "routes" in rel.lower() and total_lines >= 200:
        result["risk_score"] += 3
        result["risk_reasons"].append("Rota possivelmente com lógica demais.")

    return result


def analyze_project():
    python_files = get_python_files()
    analyses = []

    import_usage = Counter()
    internal_import_usage = Counter()
    external_import_usage = Counter()

    syntax_errors = []
    all_large_functions = []
    all_very_large_functions = []
    all_large_classes = []
    all_very_large_classes = []
    all_todos = []

    for path in python_files:
        analysis = analyze_python_file(path)
        analyses.append(analysis)

        for item in analysis["imports"]:
            import_usage[item] += 1

        for item in analysis["internal_imports"]:
            internal_import_usage[item] += 1

        for item in analysis["external_imports"]:
            external_import_usage[item] += 1

        if analysis["syntax_error"]:
            syntax_errors.append(analysis)

        for function in analysis["large_functions"]:
            all_large_functions.append((analysis, function))

        for function in analysis["very_large_functions"]:
            all_very_large_functions.append((analysis, function))

        for class_info in analysis["large_classes"]:
            all_large_classes.append((analysis, class_info))

        for class_info in analysis["very_large_classes"]:
            all_very_large_classes.append((analysis, class_info))

        all_todos.extend(analysis["todos"])

    risky_files = sorted(
        analyses,
        key=lambda item: (item["risk_score"], item["total_lines"]),
        reverse=True
    )

    return {
        "python_files": python_files,
        "analyses": analyses,
        "import_usage": import_usage,
        "internal_import_usage": internal_import_usage,
        "external_import_usage": external_import_usage,
        "syntax_errors": syntax_errors,
        "large_functions": sorted(all_large_functions, key=lambda item: item[1]["lines"], reverse=True),
        "very_large_functions": sorted(all_very_large_functions, key=lambda item: item[1]["lines"], reverse=True),
        "large_classes": sorted(all_large_classes, key=lambda item: item[1]["lines"], reverse=True),
        "very_large_classes": sorted(all_very_large_classes, key=lambda item: item[1]["lines"], reverse=True),
        "todos": all_todos,
        "risky_files": risky_files,
    }


def md_table(headers, rows):
    if not rows:
        return "_Nenhum item encontrado._\n"

    output = []
    output.append("| " + " | ".join(headers) + " |")
    output.append("| " + " | ".join(["---"] * len(headers)) + " |")

    for row in rows:
        safe_row = [
            str(cell).replace("|", "\\|").replace("\n", " ")
            for cell in row
        ]
        output.append("| " + " | ".join(safe_row) + " |")

    return "\n".join(output) + "\n"


def build_report(data):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    analyses = data["analyses"]
    total_python_files = len(data["python_files"])

    report = []

    report.append("# Raio-X de Lógica Python do Helix")
    report.append("")
    report.append(f"**Gerado em:** {now}")
    report.append(f"**Raiz analisada:** `{PROJECT_ROOT}`")
    report.append("")
    report.append("> Este relatório é somente leitura. Nenhum arquivo foi apagado, movido ou alterado.")
    report.append("")

    report.append("---")
    report.append("")

    report.append("## 1. Resumo geral")
    report.append("")
    report.append(md_table(
        ["Métrica", "Valor"],
        [
            ["Arquivos Python analisados", total_python_files],
            ["Arquivos com erro de sintaxe", len(data["syntax_errors"])],
            ["Funções grandes", len(data["large_functions"])],
            ["Funções muito grandes", len(data["very_large_functions"])],
            ["Classes grandes", len(data["large_classes"])],
            ["Classes muito grandes", len(data["very_large_classes"])],
            ["TODO/FIXME/HACK encontrados", len(data["todos"])],
        ]
    ))

    report.append("")
    report.append("## 2. Arquivos com maior risco de refatoração")
    report.append("")
    risk_rows = []

    for item in data["risky_files"][:30]:
        if item["risk_score"] <= 0:
            continue

        responsibilities = ", ".join(
            f"{name}({count})"
            for name, count in item["responsibilities"][:5]
        )

        risk_rows.append([
            item["relative"],
            item["total_lines"],
            item["risk_score"],
            len(item["functions"]),
            len(item["classes"]),
            len(set(item["imports"])),
            responsibilities or "-",
            "; ".join(item["risk_reasons"]) or "-",
        ])

    report.append(md_table(
        [
            "Arquivo",
            "Linhas",
            "Risco",
            "Funções",
            "Classes",
            "Imports",
            "Responsabilidades aparentes",
            "Motivos",
        ],
        risk_rows
    ))

    report.append("")
    report.append("## 3. Funções muito grandes")
    report.append("")
    report.append(f"Critério: funções com **{VERY_LARGE_FUNCTION_LINES}+ linhas**.")
    report.append("")
    very_large_function_rows = []

    for analysis, function in data["very_large_functions"][:50]:
        very_large_function_rows.append([
            analysis["relative"],
            function["name"],
            function["line"],
            function["lines"],
            "sim" if function["is_async"] else "não",
        ])

    report.append(md_table(
        ["Arquivo", "Função", "Linha", "Linhas", "Async"],
        very_large_function_rows
    ))

    report.append("")
    report.append("## 4. Funções grandes")
    report.append("")
    report.append(f"Critério: funções com **{LARGE_FUNCTION_LINES}+ linhas**.")
    report.append("")
    large_function_rows = []

    for analysis, function in data["large_functions"][:80]:
        large_function_rows.append([
            analysis["relative"],
            function["name"],
            function["line"],
            function["lines"],
            "sim" if function["is_async"] else "não",
        ])

    report.append(md_table(
        ["Arquivo", "Função", "Linha", "Linhas", "Async"],
        large_function_rows
    ))

    report.append("")
    report.append("## 5. Classes muito grandes")
    report.append("")
    report.append(f"Critério: classes com **{VERY_LARGE_CLASS_LINES}+ linhas**.")
    report.append("")
    very_large_class_rows = []

    for analysis, class_info in data["very_large_classes"][:50]:
        very_large_class_rows.append([
            analysis["relative"],
            class_info["name"],
            class_info["line"],
            class_info["lines"],
            class_info["methods"],
        ])

    report.append(md_table(
        ["Arquivo", "Classe", "Linha", "Linhas", "Métodos"],
        very_large_class_rows
    ))

    report.append("")
    report.append("## 6. Classes grandes")
    report.append("")
    report.append(f"Critério: classes com **{LARGE_CLASS_LINES}+ linhas**.")
    report.append("")
    large_class_rows = []

    for analysis, class_info in data["large_classes"][:50]:
        large_class_rows.append([
            analysis["relative"],
            class_info["name"],
            class_info["line"],
            class_info["lines"],
            class_info["methods"],
        ])

    report.append(md_table(
        ["Arquivo", "Classe", "Linha", "Linhas", "Métodos"],
        large_class_rows
    ))

    report.append("")
    report.append("## 7. Imports internos mais usados")
    report.append("")
    internal_rows = [
        [name, count]
        for name, count in data["internal_import_usage"].most_common(50)
    ]
    report.append(md_table(["Import interno", "Uso"], internal_rows))

    report.append("")
    report.append("## 8. Imports externos mais usados")
    report.append("")
    external_rows = [
        [name, count]
        for name, count in data["external_import_usage"].most_common(50)
    ]
    report.append(md_table(["Import externo", "Uso"], external_rows))

    report.append("")
    report.append("## 9. Arquivos com erro de sintaxe")
    report.append("")
    syntax_rows = [
        [item["relative"], item["syntax_error"]]
        for item in data["syntax_errors"]
    ]
    report.append(md_table(["Arquivo", "Erro"], syntax_rows))

    report.append("")
    report.append("## 10. TODO/FIXME/HACK encontrados")
    report.append("")
    todo_rows = [
        [item["file"], item["line"], item["marker"], item["text"]]
        for item in data["todos"][:100]
    ]
    report.append(md_table(["Arquivo", "Linha", "Marcador", "Texto"], todo_rows))

    report.append("")
    report.append("## 11. Leitura inicial")
    report.append("")

    top_risks = [
        item for item in data["risky_files"]
        if item["risk_score"] > 0
    ][:10]

    if not top_risks:
        report.append("Nenhum risco relevante detectado. Ou o projeto está limpo, ou o scanner ainda está ingênuo demais.")
    else:
        report.append("Arquivos que merecem atenção primeiro:")
        report.append("")

        for index, item in enumerate(top_risks, start=1):
            report.append(
                f"{index}. `{item['relative']}` — risco {item['risk_score']}, "
                f"{item['total_lines']} linhas."
            )

    report.append("")
    report.append("## 12. Próximos passos sugeridos")
    report.append("")
    report.append("1. Revisar os arquivos com maior risco.")
    report.append("2. Começar por módulos periféricos antes do `chat_service.py`.")
    report.append("3. Extrair funções muito grandes para arquivos menores.")
    report.append("4. Separar responsabilidades repetidas por domínio.")
    report.append("5. Criar testes mínimos antes de refatorar arquivos críticos.")
    report.append("")
    report.append("---")
    report.append("")
    report.append("Fim da tomografia. O Helix continua vivo, só julgando em silêncio.")
    report.append("")

    return "\n".join(report)


def save_report(report_text: str) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_path = REPORTS_DIR / f"helix_python_logic_audit_{timestamp}.md"

    report_path.write_text(report_text, encoding="utf-8")

    return report_path


def main():
    print("🧠 Iniciando análise de lógica Python do Helix...")
    print(f"📁 Raiz analisada: {PROJECT_ROOT}")
    print("")

    data = analyze_project()
    report = build_report(data)
    report_path = save_report(report)

    print("✅ Análise de lógica concluída.")
    print(f"📄 Relatório gerado em: {report_path}")
    print("")
    print("Resumo rápido:")
    print(f"- Arquivos Python: {len(data['python_files'])}")
    print(f"- Erros de sintaxe: {len(data['syntax_errors'])}")
    print(f"- Funções grandes: {len(data['large_functions'])}")
    print(f"- Funções muito grandes: {len(data['very_large_functions'])}")
    print(f"- Classes grandes: {len(data['large_classes'])}")
    print(f"- Classes muito grandes: {len(data['very_large_classes'])}")
    print(f"- TODO/FIXME/HACK: {len(data['todos'])}")

    risky = [
        item for item in data["risky_files"]
        if item["risk_score"] > 0
    ][:5]

    if risky:
        print("")
        print("Top arquivos para revisar:")
        for item in risky:
            print(f"- {item['relative']} | risco {item['risk_score']} | {item['total_lines']} linhas")


if __name__ == "__main__":
    main()