# Auditoria de lógica Python

Gerado em: 2026-06-04 14:49:21

## Resumo rápido

- Arquivos Python: 95
- Erros de sintaxe: 0
- Funções grandes: 53
- Funções muito grandes: 16
- Classes grandes: 0
- Classes muito grandes: 0
- TODO/FIXME/HACK: 39

## Top arquivos para revisar

- `backend\services\chat_service.py` | risco 54 | 3196 linhas
  - Função muito grande: `interpret_app_registry_intent` linha 889 (172 linhas)
  - Função muito grande: `build_simple_action_plan` linha 1576 (560 linhas)
  - Função muito grande: `process_chat_logic` linha 2242 (955 linhas)
  - Função grande: `extract_obsidian_search_terms` linha 414 (85 linhas)
  - Função grande: `build_dev_environment_response` linha 779 (88 linhas)
  - Função grande: `interpret_app_registry_intent` linha 889 (172 linhas)
  - Função grande: `build_simple_action_plan` linha 1576 (560 linhas)
  - Função grande: `execute_action_plan` linha 2138 (102 linhas)
  - TODO/FIXME/HACK encontrados: 2
- `backend\services\project_context_service.py` | risco 25 | 1652 linhas
  - Função muito grande: `interpret_project_context_intent` linha 1460 (166 linhas)
  - Função grande: `scan_project_structure` linha 412 (107 linhas)
  - Função grande: `search_text_in_project` linha 1226 (103 linhas)
  - Função grande: `interpret_project_context_intent` linha 1460 (166 linhas)
- `backend\services\web_access_service.py` | risco 19 | 1717 linhas
  - Função grande: `fetch_page_text` linha 663 (88 linhas)
  - Função grande: `score_search_result_for_summary` linha 1108 (80 linhas)
- `backend\core\command_executor.py` | risco 19 | 1236 linhas
  - Função grande: `open_resolved_app_from_db` linha 859 (81 linhas)
  - Função grande: `execute_command` linha 1116 (121 linhas)
- `scripts\audit_project.py` | risco 15 | 682 linhas
  - Função muito grande: `build_report` linha 406 (229 linhas)
  - Função grande: `analyze_python_file` linha 180 (139 linhas)
  - Função grande: `build_report` linha 406 (229 linhas)
  - TODO/FIXME/HACK encontrados: 21
- `backend\modules\system\deep_storage_scanner.py` | risco 12 | 401 linhas
  - Função muito grande: `scan_full_drive_exhaustive` linha 13 (180 linhas)
  - Função muito grande: `scan_specific_folder_audit` linha 195 (207 linhas)
  - Função grande: `scan_full_drive_exhaustive` linha 13 (180 linhas)
  - Função grande: `scan_specific_folder_audit` linha 195 (207 linhas)
- `backend\core\tone_router.py` | risco 11 | 754 linhas
  - Função muito grande: `build_tone_instruction` linha 401 (276 linhas)
  - Função grande: `build_tone_instruction` linha 401 (276 linhas)
  - TODO/FIXME/HACK encontrados: 3
- `backend\core\command_interpreter.py` | risco 11 | 682 linhas
  - Função muito grande: `interpret_command` linha 473 (210 linhas)
  - Função grande: `interpret_command` linha 473 (210 linhas)
- `backend\core\memory_service.py` | risco 11 | 597 linhas
  - Função muito grande: `classify_memory` linha 94 (179 linhas)
  - Função grande: `classify_memory` linha 94 (179 linhas)
- `backend\services\pop_culture_service.py` | risco 8 | 388 linhas
  - Função muito grande: `is_pop_culture_question` linha 4 (160 linhas)
  - Função grande: `is_pop_culture_question` linha 4 (160 linhas)
  - Função grande: `should_use_web_for_pop_culture` linha 187 (86 linhas)
- `backend\services\social_findings_service.py` | risco 7 | 819 linhas
  - Função grande: `get_recent_social_web_finding` linha 276 (100 linhas)
- `backend\services\app_resolver_service.py` | risco 7 | 664 linhas
  - Função grande: `resolve_app_target` linha 543 (80 linhas)
- `backend\services\dev_environment_service.py` | risco 7 | 662 linhas
  - Função grande: `save_dev_environment_report_to_obsidian` linha 540 (123 linhas)
- `backend\modules\system\storage_scanner.py` | risco 6 | 458 linhas
  - Função grande: `scan_drive_top_level` linha 168 (95 linhas)
  - Função grande: `scan_storage_map` linha 265 (111 linhas)
  - Função grande: `scan_drive_root_files` linha 378 (81 linhas)
- `backend\services\pc_checkup_service.py` | risco 6 | 382 linhas
  - Função grande: `build_automatic_checkup_response` linha 79 (85 linhas)
  - Função grande: `save_pc_checkup_to_obsidian` linha 166 (97 linhas)
  - Função grande: `_build_pc_context` linha 265 (118 linhas)
- `backend\core\router_service.py` | risco 6 | 354 linhas
  - Função muito grande: `route_message` linha 1 (354 linhas)
  - Função grande: `route_message` linha 1 (354 linhas)
- `backend\repertoire\helix_repertoire.py` | risco 6 | 327 linhas
  - Função muito grande: `detect_repertoire_mode` linha 148 (152 linhas)
  - Função grande: `detect_repertoire_mode` linha 148 (152 linhas)
- `backend\core\local_command_parser.py` | risco 6 | 228 linhas
  - Função muito grande: `parse_local_command` linha 4 (225 linhas)
  - Função grande: `parse_local_command` linha 4 (225 linhas)
- `backend\modules\system\storage_audit.py` | risco 6 | 212 linhas
  - Função muito grande: `evaluate_storage_audit` linha 9 (157 linhas)
  - Função grande: `evaluate_storage_audit` linha 9 (157 linhas)
- `backend\modules\system\pc_checkup.py` | risco 6 | 207 linhas
  - Função muito grande: `run_automatic_pc_checkup` linha 9 (199 linhas)
  - Função grande: `run_automatic_pc_checkup` linha 9 (199 linhas)

## Erros de sintaxe

- Nenhum erro de sintaxe encontrado.