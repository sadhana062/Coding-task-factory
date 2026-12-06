import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import (
    ActivityLog,
    GeneratedTask,
    ReferenceImplementation,
    Repository,
    TestSuite,
)
from app.services.ai_service import ai_service
from app.services.feature_test_engine import generate_feature_tests
from app.services.reference_engine import generate_reference_implementation
from app.services.regression_engine import initialize_regression_suite
from app.services.repository_analyzer import analyze_repository


def _select_target_module(analysis_data: Dict[str, Any], requested_module: str) -> str:
    source_files: List[str] = analysis_data.get("source_files") or []
    modules: List[Dict[str, Any]] = analysis_data.get("modules") or []

    if requested_module:
        cleaned = requested_module.strip().replace("\\", "/")
        if cleaned in source_files:
            return cleaned
        for sf in source_files:
            if sf.endswith(cleaned):
                return sf

    # Prefer modules with defined functions/classes/routes
    for mod in modules:
        if mod.get("functions") or mod.get("classes") or mod.get("routes"):
            return mod["file"]

    return source_files[0] if source_files else ""


def _build_template_task_spec(
    repo: Repository,
    analysis_data: Dict[str, Any],
    category: str,
    difficulty: str,
    feature_description: str,
    target_module: str,
    programming_language: str,
    testing_requirements: str,
    task_code: str,
) -> Dict[str, Any]:
    lang = programming_language or analysis_data.get("primary_language") or repo.language or "Unknown"
    framework = analysis_data.get("framework") or repo.framework
    mod_name = Path(target_module).stem if target_module else "core"

    modules = analysis_data.get("modules") or []
    mod_info = next((m for m in modules if m["file"] == target_module), {})
    symbols = [c["name"] for c in mod_info.get("classes", [])] + [
        f["name"] for f in mod_info.get("functions", [])
    ]
    existing_interfaces = [
        f"{r['method']} {r['path']} -> {r['handler']}" for r in (mod_info.get("routes") or [])
    ] + symbols[:8]

    category_verb = {
        "New feature development": "Extend",
        "API development": "Add structured endpoint/handler support to",
        "Database functionality": "Add validated persistence & query helpers to",
        "Authentication": "Add input verification & access guard logic to",
        "Business logic": "Implement deterministic business rule processing in",
        "Performance improvement": "Optimize bounded batch processing in",
        "Error handling": "Harden input validation and error reporting in",
        "Bug fixing": "Fix boundary-case handling and null-filtering in",
    }.get(category, "Enhance")

    title = f"{category_verb} {mod_name} ({category})"
    if feature_description and len(feature_description.strip()) > 6:
        short_desc = feature_description.strip().splitlines()[0][:72]
        title = f"{short_desc}"

    desc = (
        feature_description.strip()
        if feature_description and feature_description.strip()
        else (
            f"Implement a {difficulty.lower()}-level {category.lower()} enhancement in `{target_module or repo.name}` "
            f"compatible with {lang}" + (f" ({framework})" if framework else "") + "."
        )
    )

    problem_statement = (
        f"The `{repo.name}` repository ({lang}" + (f" / {framework}" if framework else "") + ") "
        f"currently exposes `{target_module or 'its core modules'}`"
        + (f" with symbols {', '.join(symbols[:4])}" if symbols else "")
        + f". As part of {category.lower()}, the codebase needs an explicit, validated processing and "
        f"boundary-safe extension point that preserves all existing behavior."
    )
    if feature_description and feature_description.strip():
        problem_statement += f"\n\nRequested scope: {feature_description.strip()}"

    functional_reqs = [
        f"Add validated execution capability inside `{target_module or 'the target module'}` without modifying existing public signatures.",
        "Validate incoming payloads for type correctness, optional `items` collection types, and positive integer `limit` bounds.",
        "Filter null/undefined entries safely and report accurate `processed` and `skipped` counts.",
        "Return structured metadata identifying the task code, target module, and validation summary.",
    ]
    non_functional_reqs = [
        "Preserve 100% backward compatibility with all existing tests and interfaces.",
        "Reuse existing repository dependencies without introducing external runtime packages.",
        f"Maintain {lang} code style and clean modular structure.",
    ]
    edge_cases = [
        "Empty `items` list should succeed with 0 processed items.",
        "Null or missing entries inside `items` must be excluded without raising unhandled exceptions.",
        "Non-object/non-dict payloads must raise an explicit validation error.",
        "Zero, negative, or boolean `limit` values must be rejected.",
    ]
    acceptance_criteria = [
        f"Target module `{target_module or 'selected module'}` implements the required validation and execution behavior.",
        "All generated feature tests pass for positive, negative, boundary, and error-handling cases.",
        "All existing baseline repository tests continue to pass with zero newly introduced regressions.",
        "Build/syntax verification completes with exit code 0 inside isolated execution.",
    ]
    if testing_requirements and testing_requirements.strip():
        acceptance_criteria.append(f"Additional testing requirement satisfied: {testing_requirements.strip()}")

    return {
        "task_code": task_code,
        "title": title,
        "description": desc,
        "category": category,
        "difficulty": difficulty,
        "programming_language": lang,
        "framework": framework,
        "target_module": target_module,
        "testing_requirements": testing_requirements,
        "problem_statement": problem_statement,
        "requirements": {
            "functional": functional_reqs,
            "non_functional": non_functional_reqs,
            "expected_behavior": "Valid payloads return structured processed results; invalid inputs fail fast with explicit errors.",
            "edge_cases": edge_cases,
        },
        "acceptance_criteria": acceptance_criteria,
        "repo_context": {
            "repository_name": repo.name,
            "starting_branch": repo.current_branch,
            "starting_commit": repo.starting_commit,
            "starting_version": repo.repository_version,
            "relevant_files": [target_module] if target_module else (analysis_data.get("source_files") or [])[:5],
            "existing_interfaces": existing_interfaces,
            "dependencies": [d["name"] for d in (repo.dependencies or [])[:25]],
        },
    }


def persist_task_artifacts_to_disk(task: GeneratedTask, ref_impl: ReferenceImplementation, suites: List[TestSuite]):
    settings = get_settings()
    task_dir = settings.generated_tasks_dir / task.task_code
    task_dir.mkdir(parents=True, exist_ok=True)

    task_json = {
        "task_code": task.task_code,
        "title": task.title,
        "description": task.description,
        "category": task.category,
        "difficulty": task.difficulty,
        "programming_language": task.programming_language,
        "framework": task.framework,
        "target_module": task.target_module,
        "problem_statement": task.problem_statement,
        "requirements": task.requirements,
        "acceptance_criteria": task.acceptance_criteria,
        "repo_context": task.repo_context,
        "generation_mode": task.generation_mode,
        "status": task.status,
    }
    (task_dir / "task.json").write_text(json.dumps(task_json, indent=2), encoding="utf-8")

    if ref_impl:
        (task_dir / "reference.patch").write_text(ref_impl.diff or "", encoding="utf-8")
        impl_dir = task_dir / "reference_files"
        impl_dir.mkdir(exist_ok=True)
        for f in ref_impl.files or []:
            rel = str(f["path"]).lstrip("/")
            out = impl_dir / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(f.get("content", ""), encoding="utf-8")

    for suite in suites:
        if suite.test_type == "feature":
            tests_dir = task_dir / "feature_tests"
            tests_dir.mkdir(exist_ok=True)
            for tf in suite.test_files or []:
                rel = str(tf["path"]).lstrip("/")
                out = tests_dir / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(tf.get("content") or "", encoding="utf-8")


def generate_coding_task(
    db: Session,
    repo: Repository,
    category: str,
    difficulty: str,
    feature_description: str = "",
    target_module: str = "",
    programming_language: str = "",
    testing_requirements: str = "",
    use_ai: bool = True,
) -> GeneratedTask:
    """Execute the 12-step reusable coding task generation pipeline."""
    # Step 1: Ensure repository is analyzed
    repo_path = Path(repo.local_path)
    if repo.analysis_status != "analyzed" or not repo.analysis_data:
        analysis_data = analyze_repository(repo_path)
        repo.language = analysis_data["primary_language"]
        repo.framework = analysis_data["framework"]
        repo.dependencies = analysis_data["dependencies"]
        repo.package_manager = analysis_data["package_manager"]
        repo.build_command = analysis_data["build_command"]
        repo.test_command = analysis_data["test_command"]
        repo.current_branch = analysis_data["current_branch"]
        repo.starting_commit = analysis_data["starting_commit"]
        repo.repository_version = analysis_data["repository_version"]
        repo.analysis_data = analysis_data
        repo.analysis_status = "analyzed"
        db.commit()
    else:
        analysis_data = repo.analysis_data

    # Step 2-4: Identify target module and existing interfaces
    selected_module = _select_target_module(analysis_data, target_module)
    task_code = f"CTF-{uuid.uuid4().hex[:6].upper()}"

    # Step 5-7: Generate requirements (AI if configured, else deterministic template grounded in repo metadata)
    generation_mode = "template"
    task_spec = _build_template_task_spec(
        repo=repo,
        analysis_data=analysis_data,
        category=category,
        difficulty=difficulty,
        feature_description=feature_description,
        target_module=selected_module,
        programming_language=programming_language,
        testing_requirements=testing_requirements,
        task_code=task_code,
    )

    if use_ai and ai_service.is_ai_configured():
        target_snippet = ""
        if selected_module and (repo_path / selected_module).exists():
            target_snippet = (repo_path / selected_module).read_text(encoding="utf-8", errors="ignore")[:4000]
        sys_prompt = (
            "You are a software architect designing realistic, testable coding tasks from an existing repository. "
            "Never invent files, APIs, or dependencies that do not exist in the repository context. "
            "Return JSON with keys: title, description, problem_statement, functional_requirements (list), "
            "non_functional_requirements (list), expected_behavior, edge_cases (list), acceptance_criteria (list)."
        )
        usr_prompt = (
            f"Repository: {repo.name} | Language: {task_spec['programming_language']} | Framework: {task_spec['framework']}\n"
            f"Category: {category} | Difficulty: {difficulty}\n"
            f"Target Module: {selected_module}\n"
            f"Existing files: {analysis_data.get('source_files', [])[:20]}\n"
            f"User description: {feature_description or 'None provided'}\n"
            f"Target file snippet:\n```\n{target_snippet}\n```"
        )
        ai_res = ai_service.generate_json(sys_prompt, usr_prompt)
        if ai_res and ai_res.get("title") and ai_res.get("acceptance_criteria"):
            generation_mode = "ai"
            task_spec["title"] = str(ai_res["title"])[:280]
            task_spec["description"] = str(ai_res.get("description") or task_spec["description"])
            task_spec["problem_statement"] = str(ai_res.get("problem_statement") or task_spec["problem_statement"])
            task_spec["requirements"] = {
                "functional": ai_res.get("functional_requirements") or task_spec["requirements"]["functional"],
                "non_functional": ai_res.get("non_functional_requirements") or task_spec["requirements"]["non_functional"],
                "expected_behavior": str(ai_res.get("expected_behavior") or task_spec["requirements"]["expected_behavior"]),
                "edge_cases": ai_res.get("edge_cases") or task_spec["requirements"]["edge_cases"],
            }
            task_spec["acceptance_criteria"] = list(ai_res.get("acceptance_criteria"))

    # Step 8: Reference Implementation
    ref_data = generate_reference_implementation(repo_path, analysis_data, task_spec, use_ai=use_ai)

    # Step 9: Feature Tests
    feature_data = generate_feature_tests(repo_path, analysis_data, task_spec, ref_data, use_ai=use_ai)

    # Step 10: Regression Suite Initialization
    regression_data = initialize_regression_suite(analysis_data)

    # Persist to DB
    task = GeneratedTask(
        task_code=task_code,
        repository_id=repo.id,
        title=task_spec["title"],
        description=task_spec["description"],
        category=task_spec["category"],
        difficulty=task_spec["difficulty"],
        programming_language=task_spec["programming_language"],
        framework=task_spec["framework"],
        target_module=task_spec["target_module"],
        testing_requirements=task_spec["testing_requirements"],
        problem_statement=task_spec["problem_statement"],
        requirements=task_spec["requirements"],
        acceptance_criteria=task_spec["acceptance_criteria"],
        repo_context=task_spec["repo_context"],
        generation_mode=generation_mode,
        status="generated" if ref_data["implementation_status"] == "completed" else "draft",
    )
    db.add(task)
    db.flush()

    ref_impl = ReferenceImplementation(
        task_id=task.id,
        files=ref_data["files"],
        diff=ref_data["diff"],
        explanation=ref_data["explanation"],
        implementation_status=ref_data["implementation_status"],
    )
    db.add(ref_impl)

    feature_suite = TestSuite(
        task_id=task.id,
        test_type="feature",
        framework=feature_data["framework"],
        test_files=feature_data["test_files"],
        total_tests=feature_data["total_tests"],
        execution_status=feature_data["execution_status"],
        error_details=feature_data.get("error_details"),
    )
    regression_suite = TestSuite(
        task_id=task.id,
        test_type="regression",
        framework=regression_data["framework"],
        test_files=regression_data["test_files"],
        total_tests=regression_data["total_tests"],
        execution_status=regression_data["execution_status"],
        error_details=regression_data.get("error_details"),
    )
    db.add(feature_suite)
    db.add(regression_suite)

    db.add(
        ActivityLog(
            event_type="task_generate",
            entity_id=task.id,
            title=f"Generated task {task.task_code}: {task.title}",
            details=f"Repository: {repo.name} | Mode: {generation_mode} | Implementation: {ref_impl.implementation_status}",
            status="success" if ref_impl.implementation_status == "completed" else "warning",
        )
    )
    db.commit()
    db.refresh(task)

    persist_task_artifacts_to_disk(task, ref_impl, [feature_suite, regression_suite])
    return task
