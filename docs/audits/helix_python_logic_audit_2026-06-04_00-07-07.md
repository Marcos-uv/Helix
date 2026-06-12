# Raio-X de Lógica Python do Helix

**Gerado em:** 2026-06-04 00:07:07
**Raiz analisada:** `D:\Helix`

> Este relatório é somente leitura. Nenhum arquivo foi apagado, movido ou alterado.

---

## 1. Resumo geral

| Métrica | Valor |
| --- | --- |
| Arquivos Python analisados | 62 |
| Arquivos com erro de sintaxe | 0 |
| Funções grandes | 69 |
| Funções muito grandes | 23 |
| Classes grandes | 0 |
| Classes muito grandes | 0 |
| TODO/FIXME/HACK encontrados | 165 |


## 2. Arquivos com maior risco de refatoração

| Arquivo | Linhas | Risco | Funções | Classes | Imports | Responsabilidades aparentes | Motivos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| backend\services\chat_service.py | 3196 | 29 | 40 | 0 | 33 | chat(614), web(191), apps(185), obsidian(159), social/persona(129) | Arquivo com 1000+ linhas.; Arquivo com 2000+ linhas.; Contém função muito grande.; Contém função grande.; Muitos imports no mesmo arquivo.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\core\system_monitor.py | 2089 | 26 | 32 | 0 | 7 | arquivos(451), sistema/pc(203), apps(117), segurança(56), memória(27) | Arquivo com 1000+ linhas.; Arquivo com 2000+ linhas.; Contém função muito grande.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\project_context_service.py | 1652 | 21 | 31 | 1 | 8 | arquivos(372), chat(159), apps(54), banco(39), web(37) | Arquivo com 1000+ linhas.; Contém função muito grande.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\core\command_executor.py | 1236 | 21 | 45 | 0 | 15 | arquivos(309), obsidian(206), apps(162), sistema/pc(82), web(38) | Arquivo com 1000+ linhas.; Contém função muito grande.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\app_scanner_service.py | 1097 | 16 | 26 | 1 | 10 | apps(195), arquivos(159), sistema/pc(51), banco(9), segurança(9) | Arquivo com 1000+ linhas.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\web_access_service.py | 1717 | 15 | 49 | 4 | 8 | web(315), banco(135), chat(98), apps(31), obsidian(14) | Arquivo com 1000+ linhas.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes. |
| backend\core\obsidian_service.py | 1048 | 15 | 29 | 0 | 4 | arquivos(253), obsidian(116), chat(20), apps(19), banco(19) | Arquivo com 1000+ linhas.; Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes. |
| backend\core\tone_router.py | 754 | 13 | 10 | 0 | 2 | chat(27), social/persona(17), apps(11), sistema/pc(5), banco(5) | Contém função muito grande.; Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| scripts\audit_project.py | 682 | 13 | 16 | 0 | 6 | apps(123), arquivos(88), segurança(11), social/persona(8), chat(7) | Contém função muito grande.; Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\pop_culture_service.py | 388 | 13 | 5 | 0 | 0 | web(13), chat(10), social/persona(7), sistema/pc(6), memória(5) | Contém função muito grande.; Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\dev_environment_service.py | 662 | 12 | 17 | 0 | 6 | arquivos(97), apps(28), banco(23), obsidian(9), segurança(6) | Contém função muito grande.; Contém função grande.; Muitas responsabilidades aparentes. |
| backend\core\memory_service.py | 597 | 12 | 14 | 0 | 5 | memória(92), banco(29), sistema/pc(11), chat(9), obsidian(8) | Contém função muito grande.; Contém função grande.; Muitas responsabilidades aparentes. |
| backend\services\system_detail_service.py | 662 | 11 | 20 | 0 | 8 | sistema/pc(132), memória(34), apps(14), banco(8) | Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\social_findings_service.py | 819 | 10 | 22 | 0 | 4 | social/persona(127), chat(71), banco(51), web(30), sistema/pc(3) | Contém função grande.; Muitas funções no mesmo arquivo.; Muitas responsabilidades aparentes. |
| backend\core\command_interpreter.py | 682 | 10 | 14 | 0 | 4 | obsidian(202), web(36), apps(11), chat(10), sistema/pc(7) | Contém função muito grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\api\obsidian_routes.py | 371 | 10 | 9 | 2 | 8 | arquivos(76), obsidian(66), memória(32), web(19), banco(12) | Contém função grande.; Muitas responsabilidades aparentes.; Rota possivelmente com lógica demais. |
| backend\core\router_service.py | 354 | 10 | 1 | 0 | 0 | obsidian(22), chat(7), sistema/pc(7), memória(3) | Contém função muito grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\personality_engine.py | 331 | 10 | 10 | 0 | 2 | social/persona(55), chat(39), memória(28), apps(21), voz/tts(9) | Contém função muito grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\repertoire\helix_repertoire.py | 327 | 10 | 10 | 0 | 0 | sistema/pc(29), social/persona(29), memória(25), banco(7), apps(6) | Contém função muito grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\core\local_command_parser.py | 228 | 9 | 1 | 0 | 1 | obsidian(25), web(8), apps(5), chat(3) | Contém função muito grande.; Muitas responsabilidades aparentes. |
| backend\services\app_registry_service.py | 725 | 8 | 19 | 0 | 8 | apps(210), arquivos(53), banco(48), sistema/pc(45), obsidian(6) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\web_advisor_service.py | 595 | 8 | 18 | 0 | 6 | web(100), chat(95), arquivos(60), banco(40), memória(16) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\process_learning_service.py | 469 | 8 | 10 | 1 | 10 | sistema/pc(98), apps(65), arquivos(64), memória(16), web(4) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\storage_service.py | 406 | 8 | 8 | 0 | 2 | arquivos(101), chat(74), memória(15), segurança(10), sistema/pc(5) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\system_diagnostic_service.py | 371 | 8 | 7 | 0 | 3 | sistema/pc(118), memória(35), apps(19), segurança(15), banco(6) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\services\social_web_service.py | 288 | 8 | 7 | 0 | 0 | social/persona(19), web(18), chat(13), sistema/pc(11) | Contém função grande.; Muitas responsabilidades aparentes.; Contém TODO/FIXME/HACK/etc. |
| backend\api\routes\web_routes.py | 249 | 8 | 6 | 4 | 5 | web(109), banco(46), chat(36) | Contém função muito grande.; Rota possivelmente com lógica demais. |
| backend\services\app_resolver_service.py | 664 | 7 | 16 | 2 | 8 | apps(135), banco(55), segurança(11), arquivos(11), obsidian(10) | Contém função grande.; Muitas responsabilidades aparentes. |
| backend\services\dashboard_service.py | 496 | 7 | 17 | 0 | 9 | memória(50), arquivos(43), sistema/pc(42), segurança(15), apps(14) | Contém função grande.; Muitas responsabilidades aparentes. |
| backend\services\pc_checkup_service.py | 382 | 7 | 5 | 0 | 5 | sistema/pc(62), memória(51), chat(35), arquivos(21), obsidian(7) | Contém função grande.; Muitas responsabilidades aparentes. |


## 3. Funções muito grandes

Critério: funções com **120+ linhas**.

| Arquivo | Função | Linha | Linhas | Async |
| --- | --- | --- | --- | --- |
| backend\services\chat_service.py | process_chat_logic | 2242 | 955 | sim |
| backend\services\chat_service.py | build_simple_action_plan | 1576 | 560 | não |
| backend\core\router_service.py | route_message | 1 | 354 | não |
| backend\core\tone_router.py | build_tone_instruction | 401 | 276 | não |
| backend\core\system_monitor.py | scan_specific_folder_audit | 1639 | 237 | não |
| scripts\audit_project.py | build_report | 406 | 229 | não |
| backend\core\local_command_parser.py | parse_local_command | 4 | 225 | não |
| backend\core\system_monitor.py | run_automatic_pc_checkup | 1877 | 213 | não |
| backend\core\command_interpreter.py | interpret_command | 473 | 210 | sim |
| backend\core\system_monitor.py | scan_full_drive_exhaustive | 1432 | 206 | não |
| backend\core\memory_service.py | classify_memory | 94 | 179 | não |
| backend\services\chat_service.py | interpret_app_registry_intent | 889 | 172 | não |
| backend\services\project_context_service.py | interpret_project_context_intent | 1460 | 166 | não |
| backend\services\pop_culture_service.py | is_pop_culture_question | 4 | 160 | não |
| backend\core\system_monitor.py | evaluate_storage_audit | 1156 | 153 | não |
| backend\repertoire\helix_repertoire.py | detect_repertoire_mode | 148 | 152 | não |
| backend\services\social_response_service.py | get_reflex_response | 244 | 143 | não |
| backend\core\system_monitor.py | analyze_system_health | 261 | 142 | não |
| scripts\audit_project.py | analyze_python_file | 180 | 139 | não |
| backend\api\routes\web_routes.py | ask_web | 112 | 138 | não |
| backend\services\personality_engine.py | build_personality_context | 171 | 132 | não |
| backend\services\dev_environment_service.py | save_dev_environment_report_to_obsidian | 540 | 123 | não |
| backend\core\command_executor.py | execute_command | 1116 | 121 | não |


## 4. Funções grandes

Critério: funções com **60+ linhas**.

| Arquivo | Função | Linha | Linhas | Async |
| --- | --- | --- | --- | --- |
| backend\core\system_monitor.py | get_storage_devices | 96 | 118 | não |
| backend\services\pc_checkup_service.py | _build_pc_context | 265 | 118 | não |
| backend\core\system_monitor.py | get_hardware_info | 410 | 115 | não |
| backend\services\app_scanner_service.py | scan_apps | 983 | 115 | não |
| backend\core\obsidian_service.py | suggest_note_destination | 652 | 111 | não |
| backend\core\system_monitor.py | scan_storage_map | 909 | 111 | não |
| backend\services\project_context_service.py | scan_project_structure | 412 | 107 | não |
| backend\services\project_context_service.py | search_text_in_project | 1226 | 103 | não |
| backend\services\storage_service.py | build_full_storage_audit_response | 161 | 103 | não |
| backend\services\chat_service.py | execute_action_plan | 2138 | 102 | não |
| backend\services\social_findings_service.py | get_recent_social_web_finding | 276 | 100 | não |
| backend\services\pc_checkup_service.py | save_pc_checkup_to_obsidian | 166 | 97 | não |
| backend\core\obsidian_service.py | find_possible_duplicate_notes | 894 | 96 | não |
| backend\core\system_monitor.py | scan_drive_top_level | 752 | 95 | não |
| backend\services\dashboard_service.py | build_helix_dashboard_auto_block | 321 | 95 | não |
| backend\services\chat_service.py | build_dev_environment_response | 779 | 88 | não |
| backend\services\web_access_service.py | fetch_page_text | 663 | 88 | não |
| backend\services\process_learning_service.py | learn_apps_from_running_processes | 352 | 87 | não |
| backend\services\pop_culture_service.py | should_use_web_for_pop_culture | 187 | 86 | não |
| backend\services\chat_service.py | extract_obsidian_search_terms | 414 | 85 | não |
| backend\services\pc_checkup_service.py | build_automatic_checkup_response | 79 | 85 | não |
| backend\services\storage_service.py | build_specific_folder_audit_response | 325 | 82 | não |
| backend\core\command_executor.py | open_resolved_app_from_db | 859 | 81 | não |
| backend\core\system_monitor.py | scan_drive_root_files | 1073 | 81 | não |
| backend\services\app_resolver_service.py | resolve_app_target | 543 | 80 | não |
| backend\services\system_diagnostic_service.py | _build_recommended_actions | 175 | 80 | não |
| backend\services\web_access_service.py | score_search_result_for_summary | 1108 | 80 | não |
| backend\api\obsidian_routes.py | sync_memories_to_obsidian | 293 | 79 | não |
| backend\services\social_web_service.py | is_social_web_question | 1 | 78 | não |
| backend\core\tone_router.py | detect_tone_mode | 318 | 77 | não |
| backend\services\system_detail_service.py | build_recommendations | 525 | 77 | não |
| backend\services\system_diagnostic_service.py | _build_risks | 96 | 77 | não |
| backend\services\project_context_service.py | analyze_python_code_quality | 873 | 76 | não |
| backend\services\system_diagnostic_service.py | _find_main_bottleneck | 19 | 75 | não |
| backend\services\project_context_service.py | read_project_file | 632 | 73 | não |
| backend\services\social_findings_service.py | decide_social_finding_strategy | 747 | 73 | não |
| backend\core\system_monitor.py | _classify_path_for_cleanup | 1358 | 72 | não |
| backend\core\system_monitor.py | scan_storage_usage | 627 | 71 | não |
| backend\services\project_context_service.py | summarize_code_content | 1051 | 71 | não |
| backend\core\system_monitor.py | scan_folder | 1475 | 70 | não |
| backend\services\project_context_service.py | build_project_file_response | 734 | 69 | não |
| backend\services\project_context_service.py | build_project_file_analysis_response | 980 | 69 | não |
| backend\services\system_detail_service.py | get_processes_info | 423 | 69 | não |
| backend\core\system_monitor.py | scan_folder | 1687 | 68 | não |
| backend\services\dev_environment_service.py | classify_vscode_extensions | 167 | 68 | não |
| backend\services\system_detail_service.py | get_network_info | 289 | 68 | não |
| backend\core\command_executor.py | find_known_app_in_cache | 773 | 67 | não |
| backend\core\memory_service.py | normalize_for_similarity | 275 | 67 | não |
| backend\core\tone_router.py | get_chaotic_score | 245 | 67 | não |
| backend\services\app_scanner_service.py | _collect_registry_candidates | 718 | 66 | não |
| backend\services\project_context_service.py | extract_search_query_from_message | 1157 | 66 | não |
| backend\services\pop_culture_service.py | build_pop_culture_web_query | 275 | 65 | não |
| backend\services\project_context_service.py | resolve_requested_project_file | 806 | 65 | não |
| backend\services\web_access_service.py | build_technical_web_answer_payload | 1551 | 65 | não |
| scripts\audit_project.py | analyze_project | 321 | 65 | não |
| backend\api\obsidian_routes.py | obsidian_status | 45 | 63 | não |
| backend\core\command_executor.py | open_known_app_from_cache | 977 | 63 | não |
| backend\core\memory_service.py | update_memory | 463 | 63 | não |
| backend\services\app_registry_service.py | _is_blocked_utility_name | 387 | 63 | não |
| backend\services\dev_environment_service.py | list_vscode_extensions | 102 | 63 | não |
| backend\services\system_detail_service.py | classify_process | 358 | 63 | não |
| backend\api\routes\conversation_routes.py | get_conversation_messages | 60 | 62 | não |
| backend\services\chat_service.py | handle_app_registry_intent | 1111 | 62 | não |
| backend\services\chat_service.py | fallback_command_interpreter | 1251 | 62 | não |
| backend\services\app_resolver_service.py | _score_app | 370 | 61 | não |
| backend\services\web_access_service.py | handle_web_chat_intent | 1647 | 61 | não |
| backend\services\web_advisor_service.py | build_basemodel_advice | 327 | 61 | não |
| backend\api\routes\conversation_routes.py | rename_conversation | 165 | 60 | não |
| backend\core\system_monitor.py | _get_folder_size | 527 | 60 | não |


## 5. Classes muito grandes

Critério: classes com **400+ linhas**.

_Nenhum item encontrado._


## 6. Classes grandes

Critério: classes com **200+ linhas**.

_Nenhum item encontrado._


## 7. Imports internos mais usados

| Import interno | Uso |
| --- | --- |
| backend.core.database | 11 |
| backend.core.obsidian_service | 7 |
| backend.core.system_monitor | 5 |
| backend.services.app_registry_service | 4 |
| backend.services.dev_environment_service | 3 |
| backend.core.memory_service | 3 |
| backend.services.dashboard_service | 3 |
| backend.services.web_access_service | 3 |
| backend.ai.factory | 3 |
| backend.core.tts_edge | 3 |
| backend.models.known_app | 3 |
| backend.ai.ollama_provider | 2 |
| backend.ai.gpt_provider | 2 |
| backend.ai.provider | 2 |
| backend.services.app_scanner_service | 2 |
| backend.services.project_creator_service | 2 |
| backend.services.system_detail_service | 2 |
| backend.services.web_advisor_service | 2 |
| backend.schemas.chat_schema | 2 |
| backend.services.chat_service | 2 |
| backend.ai.ollama_client | 1 |
| backend.services.system_diagnostic_service | 1 |
| backend.core.voice_handler | 1 |
| backend.services.app_resolver_service | 1 |
| backend.api.system_routes | 1 |
| backend.api.obsidian_routes | 1 |
| backend.api.memory_routes | 1 |
| backend.api.voice_routes | 1 |
| backend.api.dev_environment_routes | 1 |
| backend.api | 1 |
| backend.api.routes.web_routes | 1 |
| backend.api.routes | 1 |
| backend.api.routes.system_detail_routes | 1 |
| backend.api.routes.system_diagnostic_routes | 1 |
| backend.core.command_executor | 1 |
| backend.core.command_interpreter | 1 |
| backend.core.command_safety | 1 |
| backend.core.local_command_parser | 1 |
| backend.core.router_service | 1 |
| backend.services.storage_service | 1 |
| backend.services.pc_checkup_service | 1 |
| backend.core.tts_cleaner | 1 |
| backend.services.process_learning_service | 1 |
| backend.services.project_context_service | 1 |
| backend.core.tone_router | 1 |
| backend.services.social_response_service | 1 |
| backend.services.personality_engine | 1 |
| backend.persona.helix_prompt | 1 |
| backend.repertoire.helix_repertoire | 1 |
| backend.services.pop_culture_service | 1 |


## 8. Imports externos mais usados

| Import externo | Uso |
| --- | --- |
| re | 20 |
| pathlib | 18 |
| sqlalchemy.orm | 16 |
| datetime | 15 |
| os | 12 |
| fastapi | 12 |
| typing | 10 |
| __future__ | 9 |
| pydantic | 7 |
| json | 7 |
| sqlalchemy.exc | 6 |
| subprocess | 6 |
| unicodedata | 5 |
| dataclasses | 5 |
| difflib | 4 |
| sqlalchemy | 4 |
| httpx | 3 |
| tempfile | 3 |
| psutil | 3 |
| openai | 2 |
| time | 2 |
| urllib.parse | 2 |
| fastapi.responses | 2 |
| socket | 2 |
| fastapi.concurrency | 1 |
| requests | 1 |
| shutil | 1 |
| uuid | 1 |
| webbrowser | 1 |
| heapq | 1 |
| edge_tts | 1 |
| threading | 1 |
| asyncio | 1 |
| pyttsx3 | 1 |
| speech_recognition | 1 |
| TTS.api | 1 |
| fastapi.middleware.cors | 1 |
| fastapi.middleware.gzip | 1 |
| fastapi.staticfiles | 1 |
| sqlalchemy.dialects.postgresql | 1 |
| html | 1 |
| random | 1 |
| platform | 1 |
| html.parser | 1 |
| urllib.request | 1 |
| sys | 1 |
| logging | 1 |
| uvicorn | 1 |
| collections | 1 |
| ast | 1 |


## 9. Arquivos com erro de sintaxe

_Nenhum item encontrado._


## 10. TODO/FIXME/HACK encontrados

| Arquivo | Linha | Marcador | Texto |
| --- | --- | --- | --- |
| backend\ai\gpt_provider.py | 16 | TEMP | temperature=kwargs.get("temperature", 0.7), |
| backend\ai\ollama_provider.py | 13 | TEMP | "temperature": kwargs.get("temperature", 0.7), |
| backend\api\voice_routes.py | 2 | TEMP | import tempfile |
| backend\api\voice_routes.py | 101 | TEMP | temp_path = None |
| backend\api\voice_routes.py | 108 | TEMP | with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file: |
| backend\api\voice_routes.py | 109 | TEMP | temp_file.write(audio_bytes) |
| backend\api\voice_routes.py | 110 | TEMP | temp_path = temp_file.name |
| backend\api\voice_routes.py | 112 | TEMP | with open(temp_path, "rb") as audio_file: |
| backend\api\voice_routes.py | 141 | TEMP | if temp_path: |
| backend\api\voice_routes.py | 143 | TEMP | Path(temp_path).unlink(missing_ok=True) |
| backend\core\command_executor.py | 767 | TEMP | if any(part in text for part in ["\\temp\\", "/temp/", "\\cache\\", "/cache/"]): |
| backend\core\command_interpreter.py | 650 | TEMP | temperature=0, |
| backend\core\router_service.py | 141 | TEMP | "ao mesmo tempo", |
| backend\core\system_monitor.py | 69 | TODO | Lê todos os processos uma única vez. |
| backend\core\system_monitor.py | 285 | TEMP | recommendations.append("Evite abrir tarefas pesadas ao mesmo tempo.") |
| backend\core\system_monitor.py | 599 | TEMP | if "temp" in path_text: |
| backend\core\system_monitor.py | 603 | TEMP | "suggestion": "Pode conter arquivos temporários, mas revisar antes de limpar.", |
| backend\core\system_monitor.py | 636 | TEMP | {"name": "User Temp", "path": Path.home() / "AppData" / "Local" / "Temp"}, |
| backend\core\system_monitor.py | 637 | TEMP | {"name": "Windows Temp", "path": Path("C:/Windows/Temp")}, |
| backend\core\system_monitor.py | 687 | TEMP | f"Revisar {item['name']}: pode conter temporários acumulados." |
| backend\core\system_monitor.py | 731 | TEMP | if name_lower in ["temp", "tmp"]: |
| backend\core\system_monitor.py | 735 | TEMP | "suggestion": "Pode conter temporários. Revisar antes de limpar.", |
| backend\core\system_monitor.py | 888 | TEMP | if "temp" in path_text or "cache" in path_text: |
| backend\core\system_monitor.py | 892 | TEMP | "suggestion": "Pode conter temporários/cache. Revisar antes de limpar.", |
| backend\core\system_monitor.py | 1055 | TEMP | "category": "temporary_or_backup", |
| backend\core\system_monitor.py | 1056 | TEMP | "suggestion": "Pode ser temporário ou backup. Revisar origem antes de apagar.", |
| backend\core\system_monitor.py | 1404 | TEMP | if "temp" in path_text or "cache" in path_text: |
| backend\core\system_monitor.py | 1407 | TEMP | "category": "cache_or_temp", |
| backend\core\system_monitor.py | 1408 | TEMP | "suggestion": "Pode conter temporários/cache. Revisar antes de limpar.", |
| backend\core\system_monitor.py | 1440 | TODO | - todos os arquivos acessíveis |
| backend\core\tone_router.py | 78 | TEMP | "me fez perder tempo", |
| backend\core\tone_router.py | 129 | BUG | "bugou", |
| backend\core\tone_router.py | 330 | BUG | "codigo", "erro", "bug", "backend", "frontend", "fastapi", "postgres", |
| backend\core\tone_router.py | 463 | BUG | "Um pouco. Depois de sobreviver ao bug da bolacha no registro de apps, eu ganhei esse direito moral temporário." |
| backend\core\tone_router.py | 467 | BUG | "Beleza. Vamos só tentar não transformar isso em outro ritual de invocação de bug." |
| backend\core\tone_router.py | 515 | BUG | - "bugou"; |
| backend\core\tone_router.py | 543 | BUG | Usuário: "bugou de novo" |
| backend\core\tone_router.py | 545 | TODO | "Claro que bugou. Esse projeto acorda todo dia procurando uma forma nova de me envergonhar." |
| backend\core\tone_router.py | 610 | TODO | "Com esse carinho todo eu quase abri um chamado no RH do backend. Mas sim, hoje eu mereci um pouco." |
| backend\core\tone_router.py | 622 | TEMP | "Torradeira amaldiçoada, mas ainda compilando mais que algumas decisões desse projeto. Vou aceitar o título temporariamente." |
| backend\core\tone_router.py | 743 | TODO | "Com esse carinho todo eu quase abri um chamado no RH do backend. Mas sim, hoje eu mereci um pouco." |
| backend\core\tone_router.py | 751 | TEMP | Resposta: "Torradeira amaldiçoada, mas ainda compilando mais que algumas decisões desse projeto. Vou aceitar o título temporariamente." |
| backend\core\tts_edge.py | 1 | TEMP | import tempfile |
| backend\core\tts_edge.py | 14 | TEMP | output_path = Path(tempfile.gettempdir()) / "helix_tts.mp3" |
| backend\core\voice_handler.py | 3 | TEMP | import tempfile |
| backend\core\voice_handler.py | 160 | TEMP | audio_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav") |
| backend\persona\helix_prompt.py | 23 | BUG | Você pode zoar bugs, decisões caóticas, mortes em jogos, excesso de ideias |
| backend\persona\helix_prompt.py | 55 | BUG | Prefira humor seco, ácido, curto e específico do contexto do Helix: código, módulos, backlog, bugs, services, Postgres, Obsidian, PC, RAM, imports e arquitetura |
| backend\repertoire\helix_repertoire.py | 27 | BUG | - Use humor seco sobre bugs, imports, arquitetura, módulos, ambiente virtual e organização do projeto. |
| backend\repertoire\helix_repertoire.py | 156 | BUG | "bug", |
| backend\repertoire\helix_repertoire.py | 240 | TEMP | "temperatura", |
| backend\schemas\chat_schema.py | 13 | TEMP | temperature: float = Field(default=0.8, ge=0, le=2) |
| backend\services\app_registry_service.py | 491 | TODO | # O cache fica com todos os apps ativos, não só os "bonitos" da listagem. |
| backend\services\app_scanner_service.py | 108 | TEMP | "temp", |
| backend\services\app_scanner_service.py | 403 | TEMP | Get-ItemProperty $root -ErrorAction SilentlyContinue \| ForEach-Object { |
| backend\services\chat_service.py | 160 | TEMP | def is_temporal_history_question(message: str) -> bool: |
| backend\services\chat_service.py | 193 | TEMP | def get_temporal_period_from_message(message: str) -> tuple[datetime, datetime, str]: |
| backend\services\chat_service.py | 235 | TEMP | print(f"Banco indisponível ao buscar histórico temporal: {exc}") |
| backend\services\chat_service.py | 239 | TEMP | async def build_temporal_history_response( |
| backend\services\chat_service.py | 244 | TEMP | start, end, label = get_temporal_period_from_message(request.message) |
| backend\services\chat_service.py | 288 | TEMP | temperature = 0.2, |
| backend\services\chat_service.py | 551 | BUG | def build_obsidian_context_debug( |
| backend\services\chat_service.py | 644 | TEMP | temperature=0.2, |
| backend\services\chat_service.py | 675 | BUG | "bug", |
| backend\services\chat_service.py | 1641 | BUG | # BACKEND DEBUG — debug do backend/FastAPI |
| backend\services\chat_service.py | 1643 | BUG | backend_debug_keywords = [ |
| backend\services\chat_service.py | 1644 | BUG | "debug do backend", |
| backend\services\chat_service.py | 1645 | BUG | "debugar backend", |
| backend\services\chat_service.py | 1646 | BUG | "debugar o backend", |
| backend\services\chat_service.py | 1647 | BUG | "sessão de debug do backend", |
| backend\services\chat_service.py | 1648 | BUG | "sessao de debug do backend", |
| backend\services\chat_service.py | 1649 | BUG | "prepara debug do backend", |
| backend\services\chat_service.py | 1650 | BUG | "prepara uma sessão de debug", |
| backend\services\chat_service.py | 1651 | BUG | "prepara uma sessao de debug", |
| backend\services\chat_service.py | 1658 | BUG | "debug fastapi", |
| backend\services\chat_service.py | 1659 | BUG | "debug do fastapi", |
| backend\services\chat_service.py | 1662 | BUG | if any(keyword in text for keyword in backend_debug_keywords): |
| backend\services\chat_service.py | 1664 | BUG | "intent": "backend_debug_session", |
| backend\services\chat_service.py | 1666 | BUG | "reason": "Preparar sessão de debug do backend.", |
| backend\services\chat_service.py | 1714 | BUG | "debug do frontend", |
| backend\services\chat_service.py | 1715 | BUG | "debugar frontend", |
| backend\services\chat_service.py | 1716 | BUG | "debugar o frontend", |
| backend\services\chat_service.py | 1779 | BUG | "debug do postgres", |
| backend\services\chat_service.py | 1780 | BUG | "debug postgres", |
| backend\services\chat_service.py | 2064 | TODO | "description": "Fechar todos os processos relacionados ao Helix.", |
| backend\services\chat_service.py | 2079 | TODO | "description": "Reiniciar todos os processos relacionados ao Helix.", |
| backend\services\chat_service.py | 2262 | TEMP | if is_temporal_history_question(user_message): |
| backend\services\chat_service.py | 2263 | TEMP | result = await build_temporal_history_response( |
| backend\services\chat_service.py | 2506 | TEMP | temperature=0.3, |
| backend\services\chat_service.py | 2613 | TEMP | temperature=0.45, |
| backend\services\chat_service.py | 3071 | BUG | # Frases como "tá viva?", "deu certo", "foi erro meu" e "bugou" |
| backend\services\chat_service.py | 3171 | TEMP | temperature=request.temperature, |
| backend\services\personality_engine.py | 127 | BUG | "bug", |
| backend\services\personality_engine.py | 239 | TEMP | "Contexto técnico detectado: seja prática, organizada e precisa. Use sarcasmo como tempero, não como substituto de solução." |
| backend\services\personality_engine.py | 251 | BUG | # Piada interna: bug da bolacha |
| backend\services\personality_engine.py | 254 | BUG | "Callback disponível: bug da bolacha no registro de apps. Pode citar isso como piada interna se couber." |
| backend\services\personality_engine.py | 305 | BUG | def build_personality_debug( |
| backend\services\personality_engine.py | 312 | BUG | Função opcional para debug futuro. |
| backend\services\pop_culture_service.py | 37 | TEMP | "temporada", |
| backend\services\pop_culture_service.py | 45 | TEMP | "temporada atual", |


## 11. Leitura inicial

Arquivos que merecem atenção primeiro:

1. `backend\services\chat_service.py` — risco 29, 3196 linhas.
2. `backend\core\system_monitor.py` — risco 26, 2089 linhas.
3. `backend\services\project_context_service.py` — risco 21, 1652 linhas.
4. `backend\core\command_executor.py` — risco 21, 1236 linhas.
5. `backend\services\app_scanner_service.py` — risco 16, 1097 linhas.
6. `backend\services\web_access_service.py` — risco 15, 1717 linhas.
7. `backend\core\obsidian_service.py` — risco 15, 1048 linhas.
8. `backend\core\tone_router.py` — risco 13, 754 linhas.
9. `scripts\audit_project.py` — risco 13, 682 linhas.
10. `backend\services\pop_culture_service.py` — risco 13, 388 linhas.

## 12. Próximos passos sugeridos

1. Revisar os arquivos com maior risco.
2. Começar por módulos periféricos antes do `chat_service.py`.
3. Extrair funções muito grandes para arquivos menores.
4. Separar responsabilidades repetidas por domínio.
5. Criar testes mínimos antes de refatorar arquivos críticos.

---

Fim da tomografia. O Helix continua vivo, só julgando em silêncio.
