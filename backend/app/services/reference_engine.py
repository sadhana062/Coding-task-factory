import ast
import difflib
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.services.ai_service import ai_service


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
    return slug[:36] or "feature_extension"


def _compute_unified_diff(files: List[Dict[str, Any]]) -> str:
    diffs: List[str] = []
    for f in files:
        path = f["path"]
        orig_lines = (f.get("original_content") or "").splitlines(keepends=True)
        new_lines = (f.get("content") or "").splitlines(keepends=True)
        a_label = f"a/{path}" if f.get("action") == "modify" else "/dev/null"
        b_label = f"b/{path}"
        diff_iter = difflib.unified_diff(orig_lines, new_lines, fromfile=a_label, tofile=b_label)
        diffs.extend(diff_iter)
    return "".join(diffs)


def _validate_python_syntax(code: str) -> bool:
    try:
        ast.parse(code)
        return True
    except SyntaxError:
        return False


def _build_python_template_impl(
    repo_path: Path,
    task_spec: Dict[str, Any],
    target_module: str,
    target_info: Dict[str, Any],
) -> Dict[str, Any]:
    target_file = repo_path / target_module
    original_content = target_file.read_text(encoding="utf-8", errors="ignore") if target_file.exists() else ""

    slug = _slugify(task_spec["title"])
    category_slug = _slugify(task_spec["category"])
    func_name = f"execute_{slug}"
    validator_name = f"validate_{category_slug}_input"

    existing_symbols = [c["name"] for c in target_info.get("classes", [])] + [
        f["name"] for f in target_info.get("functions", [])
    ]
    symbol_note = ", ".join(existing_symbols[:5]) if existing_symbols else Path(target_module).stem

    addition = f'''

# --- CODING TASK FACTORY: {task_spec["task_code"]} ({task_spec["title"]}) ---
def {validator_name}(payload: dict) -> dict:
    """Validate input payload for {task_spec["title"]}."""
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a dictionary.")
    if "items" in payload and not isinstance(payload["items"], list):
        raise ValueError("'items' must be a list when provided.")
    if payload.get("limit") is not None:
        limit = payload["limit"]
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("'limit' must be a positive integer.")
    return {{"valid": True, "checked_keys": sorted(payload.keys())}}


def {func_name}(payload: dict) -> dict:
    """
    Additive feature implementation for {task_spec["task_code"]}.
    Integrates alongside existing symbols in {target_module}: {symbol_note}.
    """
    validation = {validator_name}(payload)
    items = payload.get("items") or []
    limit = payload.get("limit", len(items) if items else 10)
    processed = [item for item in items[:limit] if item is not None]
    return {{
        "task_code": "{task_spec["task_code"]}",
        "category": "{task_spec["category"]}",
        "module": "{target_module}",
        "processed_count": len(processed),
        "skipped_count": len(items) - len(processed),
        "items": processed,
        "validation": validation,
    }}
'''

    new_content = original_content.rstrip() + "\n" + addition if original_content.strip() else addition.lstrip()
    if not _validate_python_syntax(new_content):
        return {
            "files": [],
            "diff": "",
            "explanation": "Target Python file could not be safely extended while preserving valid syntax. Manual implementation required.",
            "implementation_status": "manual_required",
            "metadata": {},
        }

    files = [
        {
            "path": target_module,
            "action": "modify" if target_file.exists() else "create",
            "language": "Python",
            "original_content": original_content,
            "content": new_content,
        }
    ]
    return {
        "files": files,
        "diff": _compute_unified_diff(files),
        "explanation": (
            f"Added `{validator_name}` and `{func_name}` to `{target_module}` as a non-breaking additive extension. "
            f"Preserves all existing symbols ({symbol_note}) and enforces strict payload validation and boundary handling."
        ),
        "implementation_status": "completed",
        "metadata": {
            "module_path": target_module,
            "exported_functions": [validator_name, func_name],
        },
    }


def _build_js_ts_template_impl(
    repo_path: Path,
    task_spec: Dict[str, Any],
    target_module: str,
    target_info: Dict[str, Any],
    language: str,
) -> Dict[str, Any]:
    target_file = repo_path / target_module
    original_content = target_file.read_text(encoding="utf-8", errors="ignore") if target_file.exists() else ""
    is_ts = language == "TypeScript" or target_module.endswith((".ts", ".tsx"))

    slug = _slugify(task_spec["title"])
    camel = "".join(part.capitalize() for part in slug.split("_"))
    fn_name = f"execute{camel}"
    val_name = f"validate{camel}Input"

    if is_ts:
        addition = f"""

// --- CODING TASK FACTORY: {task_spec["task_code"]} ({task_spec["title"]}) ---
export interface TaskPayload_{task_spec["task_code"].replace("-", "_")} {{
  items?: unknown[];
  limit?: number;
}}

export function {val_name}(payload: unknown): {{ valid: boolean; checkedKeys: string[] }} {{
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {{
    throw new Error("Payload must be a plain object.");
  }}
  const record = payload as Record<string, unknown>;
  if (record.items !== undefined && !Array.isArray(record.items)) {{
    throw new Error("'items' must be an array when provided.");
  }}
  if (record.limit !== undefined && (typeof record.limit !== "number" || !Number.isInteger(record.limit) || record.limit < 1)) {{
    throw new Error("'limit' must be a positive integer.");
  }}
  return {{ valid: true, checkedKeys: Object.keys(record).sort() }};
}}

export function {fn_name}(payload: TaskPayload_{task_spec["task_code"].replace("-", "_")}) {{
  const validation = {val_name}(payload);
  const items = Array.isArray(payload.items) ? payload.items : [];
  const limit = payload.limit ?? (items.length || 10);
  const processed = items.slice(0, limit).filter((item) => item !== null && item !== undefined);
  return {{
    taskCode: "{task_spec["task_code"]}",
    category: "{task_spec["category"]}",
    module: "{target_module}",
    processedCount: processed.length,
    skippedCount: items.length - processed.length,
    items: processed,
    validation,
  }};
}}
"""
    else:
        addition = f"""

// --- CODING TASK FACTORY: {task_spec["task_code"]} ({task_spec["title"]}) ---
export function {val_name}(payload) {{
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {{
    throw new Error("Payload must be a plain object.");
  }}
  if (payload.items !== undefined && !Array.isArray(payload.items)) {{
    throw new Error("'items' must be an array when provided.");
  }}
  if (payload.limit !== undefined && (typeof payload.limit !== "number" || !Number.isInteger(payload.limit) || payload.limit < 1)) {{
    throw new Error("'limit' must be a positive integer.");
  }}
  return {{ valid: true, checkedKeys: Object.keys(payload).sort() }};
}}

export function {fn_name}(payload) {{
  const validation = {val_name}(payload);
  const items = Array.isArray(payload.items) ? payload.items : [];
  const limit = payload.limit ?? (items.length || 10);
  const processed = items.slice(0, limit).filter((item) => item !== null && item !== undefined);
  return {{
    taskCode: "{task_spec["task_code"]}",
    category: "{task_spec["category"]}",
    module: "{target_module}",
    processedCount: processed.length,
    skippedCount: items.length - processed.length,
    items: processed,
    validation,
  }};
}}
"""

    # Only append ESM exports if file uses ESM or is empty; if CommonJS, provide CommonJS-safe extension file instead
    uses_commonjs = "module.exports" in original_content and "export " not in original_content
    if uses_commonjs:
        ext_path = str(Path(target_module).with_name(f"{Path(target_module).stem}_extension.js").as_posix())
        ext_file = repo_path / ext_path
        orig_ext = ext_file.read_text(encoding="utf-8", errors="ignore") if ext_file.exists() else ""
        cjs_content = f"""// CODING TASK FACTORY: {task_spec["task_code"]} ({task_spec["title"]})
function {val_name}(payload) {{
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {{
    throw new Error("Payload must be a plain object.");
  }}
  if (payload.items !== undefined && !Array.isArray(payload.items)) {{
    throw new Error("'items' must be an array when provided.");
  }}
  if (payload.limit !== undefined && (typeof payload.limit !== "number" || !Number.isInteger(payload.limit) || payload.limit < 1)) {{
    throw new Error("'limit' must be a positive integer.");
  }}
  return {{ valid: true, checkedKeys: Object.keys(payload).sort() }};
}}

function {fn_name}(payload) {{
  const validation = {val_name}(payload);
  const items = Array.isArray(payload.items) ? payload.items : [];
  const limit = payload.limit ?? (items.length || 10);
  const processed = items.slice(0, limit).filter((item) => item !== null && item !== undefined);
  return {{
    taskCode: "{task_spec["task_code"]}",
    category: "{task_spec["category"]}",
    module: "{target_module}",
    processedCount: processed.length,
    skippedCount: items.length - processed.length,
    items: processed,
    validation,
  }};
}}

module.exports = {{ {val_name}, {fn_name} }};
"""
        files = [
            {
                "path": ext_path,
                "action": "create",
                "language": "JavaScript",
                "original_content": orig_ext,
                "content": cjs_content,
            }
        ]
        return {
            "files": files,
            "diff": _compute_unified_diff(files),
            "explanation": f"Created CommonJS extension module `{ext_path}` implementing `{val_name}` and `{fn_name}` without altering `{target_module}`.",
            "implementation_status": "completed",
            "metadata": {
                "module_path": ext_path,
                "exported_functions": [val_name, fn_name],
                "commonjs": True,
            },
        }

    new_content = original_content.rstrip() + "\n" + addition if original_content.strip() else addition.lstrip()
    files = [
        {
            "path": target_module,
            "action": "modify" if target_file.exists() else "create",
            "language": language,
            "original_content": original_content,
            "content": new_content,
        }
    ]
    return {
        "files": files,
        "diff": _compute_unified_diff(files),
        "explanation": f"Added `{val_name}` and `{fn_name}` to `{target_module}` while preserving all existing exports.",
        "implementation_status": "completed",
        "metadata": {
            "module_path": target_module,
            "exported_functions": [val_name, fn_name],
            "commonjs": False,
        },
    }


def generate_reference_implementation(
    repo_path: Path,
    analysis_data: Dict[str, Any],
    task_spec: Dict[str, Any],
    use_ai: bool = True,
) -> Dict[str, Any]:
    """Generate a reference implementation stored separately from the original repo snapshot."""
    language = task_spec.get("programming_language") or analysis_data.get("primary_language") or "Unknown"
    target_module = task_spec.get("target_module") or ""
    modules = analysis_data.get("modules") or []
    target_info = next((m for m in modules if m["file"] == target_module), {})

    if use_ai and ai_service.is_ai_configured() and target_module:
        target_file = repo_path / target_module
        snippet = ""
        if target_file.exists():
            snippet = target_file.read_text(encoding="utf-8", errors="ignore")[:6000]

        sys_prompt = (
            "You are a senior software engineer creating a minimal, clean reference implementation "
            "for an existing repository. Never invent non-existent files or dependencies. "
            "Return JSON with keys: explanation (string), files (list of {path, action, content}), "
            "exported_functions (list of strings)."
        )
        usr_prompt = (
            f"Task: {task_spec['title']}\n"
            f"Category: {task_spec['category']}\n"
            f"Language: {language}\n"
            f"Target file: {target_module}\n"
            f"Problem Statement: {task_spec['problem_statement']}\n"
            f"Acceptance Criteria: {task_spec['acceptance_criteria']}\n"
            f"Existing file content:\n```\n{snippet}\n```"
        )
        ai_res = ai_service.generate_json(sys_prompt, usr_prompt)
        if ai_res and isinstance(ai_res.get("files"), list) and ai_res["files"]:
            enriched_files = []
            valid = True
            for item in ai_res["files"]:
                rel = str(item.get("path", "")).replace("\\", "/").lstrip("/")
                if not rel or ".." in Path(rel).parts:
                    valid = False
                    break
                disk_file = repo_path / rel
                orig = disk_file.read_text(encoding="utf-8", errors="ignore") if disk_file.exists() else ""
                content = str(item.get("content", ""))
                if rel.endswith(".py") and not _validate_python_syntax(content):
                    valid = False
                    break
                enriched_files.append(
                    {
                        "path": rel,
                        "action": "modify" if disk_file.exists() else "create",
                        "language": language,
                        "original_content": orig,
                        "content": content,
                    }
                )
            if valid and enriched_files:
                return {
                    "files": enriched_files,
                    "diff": _compute_unified_diff(enriched_files),
                    "explanation": str(ai_res.get("explanation") or "AI-generated reference implementation."),
                    "implementation_status": "completed",
                    "metadata": {
                        "module_path": enriched_files[0]["path"],
                        "exported_functions": ai_res.get("exported_functions") or [],
                    },
                }

    # Deterministic template-based reference implementation
    if not target_module:
        return {
            "files": [],
            "diff": "",
            "explanation": "No suitable source module was detected in this repository. Manual implementation is required.",
            "implementation_status": "manual_required",
            "metadata": {},
        }

    if language == "Python":
        return _build_python_template_impl(repo_path, task_spec, target_module, target_info)
    if language in {"JavaScript", "TypeScript"}:
        return _build_js_ts_template_impl(repo_path, task_spec, target_module, target_info, language)

    return {
        "files": [],
        "diff": "",
        "explanation": (
            f"Automatic template reference implementation is not available for {language} in offline mode. "
            "Configure an AI provider or author the reference implementation manually before running validation."
        ),
        "implementation_status": "manual_required",
        "metadata": {},
    }
