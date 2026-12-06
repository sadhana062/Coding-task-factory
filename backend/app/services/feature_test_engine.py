from pathlib import Path
from typing import Any, Dict, List

from app.services.ai_service import ai_service


def _module_to_python_import(rel_path: str) -> str:
    no_ext = rel_path[:-3] if rel_path.endswith(".py") else rel_path
    parts = [p for p in Path(no_ext).parts if p not in {"."}]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def generate_feature_tests(
    repo_path: Path,
    analysis_data: Dict[str, Any],
    task_spec: Dict[str, Any],
    ref_impl: Dict[str, Any],
    use_ai: bool = True,
) -> Dict[str, Any]:
    """Generate automated feature tests covering positive, negative, boundary, and error-handling cases."""
    language = task_spec.get("programming_language") or analysis_data.get("primary_language") or "Unknown"
    test_framework = analysis_data.get("test_framework")
    impl_status = ref_impl.get("implementation_status", "manual_required")
    meta = ref_impl.get("metadata") or {}

    if impl_status != "completed" or not ref_impl.get("files"):
        return {
            "framework": test_framework,
            "test_files": [],
            "total_tests": 0,
            "execution_status": "not_started",
            "error_details": "Reference implementation is incomplete; automated feature tests require a completed reference implementation.",
        }

    if use_ai and ai_service.is_ai_configured() and meta.get("module_path"):
        impl_snippet = ref_impl["files"][0].get("content", "")[:5000]
        sys_prompt = (
            "You are a senior QA automation engineer writing feature tests for an existing repository. "
            "Cover positive, negative, boundary condition, and error handling cases. "
            "Return JSON with keys: framework (string), test_files (list of {path, content, test_cases: list[str]})."
        )
        usr_prompt = (
            f"Language: {language}\nTest framework: {test_framework}\n"
            f"Task: {task_spec['title']} ({task_spec['task_code']})\n"
            f"Target implementation file ({meta.get('module_path')}):\n```\n{impl_snippet}\n```"
        )
        ai_res = ai_service.generate_json(sys_prompt, usr_prompt)
        if ai_res and isinstance(ai_res.get("test_files"), list) and ai_res["test_files"]:
            tf_list = []
            total = 0
            for tf in ai_res["test_files"]:
                cases = tf.get("test_cases") or []
                total += max(len(cases), 1)
                tf_list.append(
                    {
                        "path": str(tf.get("path", "")).replace("\\", "/").lstrip("/"),
                        "content": str(tf.get("content", "")),
                        "test_cases": cases,
                    }
                )
            return {
                "framework": ai_res.get("framework") or test_framework,
                "test_files": tf_list,
                "total_tests": total,
                "execution_status": "not_started",
                "error_details": None,
            }

    task_slug = task_spec["task_code"].lower().replace("-", "_")

    if language == "Python":
        module_path = meta.get("module_path") or task_spec.get("target_module") or ""
        exported = meta.get("exported_functions") or []
        if len(exported) >= 2 and module_path.endswith(".py"):
            validator_fn, exec_fn = exported[0], exported[1]
            import_path = _module_to_python_import(module_path)
            test_rel = f"tests/test_feature_{task_slug}.py"
            test_code = f'''import importlib
import pytest

mod = importlib.import_module("{import_path}")
{validator_fn} = getattr(mod, "{validator_fn}")
{exec_fn} = getattr(mod, "{exec_fn}")


def test_{task_slug}_positive_processing():
    """Positive case: processes valid payload and returns expected metadata."""
    result = {exec_fn}({{"items": ["alpha", "beta", "gamma"], "limit": 2}})
    assert result["task_code"] == "{task_spec["task_code"]}"
    assert result["processed_count"] == 2
    assert result["items"] == ["alpha", "beta"]
    assert result["validation"]["valid"] is True


def test_{task_slug}_boundary_empty_items():
    """Boundary condition: handles empty items list cleanly."""
    result = {exec_fn}({{"items": []}})
    assert result["processed_count"] == 0
    assert result["skipped_count"] == 0
    assert result["items"] == []


def test_{task_slug}_filters_null_entries():
    """Boundary condition: skips None entries while tracking skipped count."""
    result = {exec_fn}({{"items": ["ok", None, "ready"], "limit": 5}})
    assert result["processed_count"] == 2
    assert result["skipped_count"] == 1
    assert result["items"] == ["ok", "ready"]


def test_{task_slug}_negative_invalid_payload_type():
    """Negative case: rejects non-dict payloads."""
    with pytest.raises(ValueError, match="dictionary"):
        {exec_fn}(["invalid"])


def test_{task_slug}_error_invalid_limit():
    """Error handling: rejects zero, negative, or boolean limit values."""
    with pytest.raises(ValueError, match="positive integer"):
        {exec_fn}({{"items": ["a"], "limit": 0}})
    with pytest.raises(ValueError, match="positive integer"):
        {validator_fn}({{"limit": True}})
'''
            cases = [
                f"test_{task_slug}_positive_processing",
                f"test_{task_slug}_boundary_empty_items",
                f"test_{task_slug}_filters_null_entries",
                f"test_{task_slug}_negative_invalid_payload_type",
                f"test_{task_slug}_error_invalid_limit",
            ]
            return {
                "framework": test_framework or "Pytest",
                "test_files": [{"path": test_rel, "content": test_code, "test_cases": cases}],
                "total_tests": len(cases),
                "execution_status": "not_started",
                "error_details": None,
            }

    if language in {"JavaScript", "TypeScript"}:
        module_path = meta.get("module_path") or task_spec.get("target_module") or ""
        exported = meta.get("exported_functions") or []
        if len(exported) >= 2:
            val_fn, exec_fn = exported[0], exported[1]
            ext = "ts" if language == "TypeScript" else "js"
            test_rel = f"tests/feature_{task_slug}.test.{ext}"
            rel_import = "../" + module_path.rsplit(".", 1)[0]
            if meta.get("commonjs"):
                import_stmt = f'const {{ {val_fn}, {exec_fn} }} = require("{rel_import}");'
            else:
                import_stmt = f'import {{ {val_fn}, {exec_fn} }} from "{rel_import}";'

            fw = test_framework or "Vitest"
            runner_import = 'import { describe, it, expect } from "vitest";\n' if fw == "Vitest" and not meta.get("commonjs") else ""
            test_code = f'''{runner_import}{import_stmt}

describe("{task_spec["task_code"]} - {task_spec["title"]}", () => {{
  it("processes valid input items within limit (positive)", () => {{
    const res = {exec_fn}({{ items: ["a", "b", "c"], limit: 2 }});
    expect(res.taskCode).toBe("{task_spec["task_code"]}");
    expect(res.processedCount).toBe(2);
    expect(res.items).toEqual(["a", "b"]);
  }});

  it("handles empty items boundary condition", () => {{
    const res = {exec_fn}({{ items: [] }});
    expect(res.processedCount).toBe(0);
    expect(res.items).toEqual([]);
  }});

  it("throws on non-object payload (negative)", () => {{
    expect(() => {exec_fn}(null)).toThrow();
  }});

  it("throws on invalid limit boundary (error handling)", () => {{
    expect(() => {val_fn}({{ limit: 0 }})).toThrow();
  }});
}});
'''
            cases = [
                "processes valid input items within limit (positive)",
                "handles empty items boundary condition",
                "throws on non-object payload (negative)",
                "throws on invalid limit boundary (error handling)",
            ]
            return {
                "framework": fw,
                "test_files": [{"path": test_rel, "content": test_code, "test_cases": cases}],
                "total_tests": len(cases),
                "execution_status": "not_started",
                "error_details": None,
            }

    return {
        "framework": test_framework,
        "test_files": [],
        "total_tests": 0,
        "execution_status": "not_started",
        "error_details": f"Automated template feature test generation is not supported for {language}.",
    }
