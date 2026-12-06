import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from app.core.security import check_docker_status, sanitize_logs
from app.models.models import (
    ActivityLog,
    GeneratedTask,
    ReferenceImplementation,
    Repository,
    TestSuite,
    ValidationReport,
)
from app.services.ai_service import runtime_config
from app.services.regression_engine import compare_baseline_and_updated


def _select_docker_image(language: str) -> str:
    lang = (language or "").lower()
    if lang == "python":
        return "python:3.12-slim"
    if lang in {"javascript", "typescript"}:
        return "node:20-slim"
    if lang == "java":
        return "maven:3.9-eclipse-temurin-17"
    if lang == "rust":
        return "rust:1.80-slim"
    if lang == "go":
        return "golang:1.22-alpine"
    return "python:3.12-slim"


def _parse_test_counts(output: str, exit_code: int, fallback_total: int = 0) -> Tuple[int, int, int, List[str]]:
    """Extract passed/failed counts and failed test identifiers from Pytest/Vitest/Jest/JUnit output."""
    failed_names: List[str] = []
    passed = 0
    failed = 0

    # Pytest FAILED lines
    for m in re.finditer(r"^FAILED\s+([^\s]+)", output, re.MULTILINE):
        failed_names.append(m.group(1))

    m_pass = re.search(r"(\d+)\s+passed", output)
    m_fail = re.search(r"(\d+)\s+failed", output)
    m_err = re.search(r"(\d+)\s+error", output)
    if m_pass:
        passed = int(m_pass.group(1))
    if m_fail:
        failed = int(m_fail.group(1))
    if m_err:
        failed += int(m_err.group(1))

    # Jest / Vitest summary fallback
    if not m_pass and not m_fail:
        jm_pass = re.search(r"Tests:\s+.*?(\d+)\s+passed", output)
        jm_fail = re.search(r"Tests:\s+.*?(\d+)\s+failed", output)
        if jm_pass:
            passed = int(jm_pass.group(1))
        if jm_fail:
            failed = int(jm_fail.group(1))

    total = passed + failed
    if total == 0 and fallback_total > 0:
        total = fallback_total
        if exit_code == 0:
            passed = total
        else:
            failed = total
    return total, passed, failed, failed_names


def _run_in_docker(work_dir: Path, image: str, command: str, timeout_s: int) -> Dict[str, Any]:
    """Run command inside a hardened, network-disabled Docker container."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return {
            "exit_code": -1,
            "duration_ms": 0.0,
            "stdout": "",
            "stderr": "Docker binary not found.",
            "timed_out": False,
        }

    cmd = [
        docker_bin,
        "run",
        "--rm",
        "--network",
        "none",
        "--memory",
        runtime_config.docker_memory_limit,
        "--cpus",
        str(runtime_config.docker_cpu_limit),
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "-v",
        f"{work_dir.resolve()}:/workspace",
        "-w",
        "/workspace",
        image,
        "sh",
        "-c",
        command,
    ]

    started = time.perf_counter()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "exit_code": proc.returncode,
            "duration_ms": duration_ms,
            "stdout": sanitize_logs(proc.stdout),
            "stderr": sanitize_logs(proc.stderr),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "exit_code": 124,
            "duration_ms": duration_ms,
            "stdout": sanitize_logs(str(exc.stdout or "")),
            "stderr": f"Container execution timed out after {timeout_s}s.",
            "timed_out": True,
        }
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        return {
            "exit_code": -1,
            "duration_ms": duration_ms,
            "stdout": "",
            "stderr": sanitize_logs(str(exc)),
            "timed_out": False,
        }


def run_task_validation(db: Session, task: GeneratedTask) -> ValidationReport:
    """Execute isolated build, feature tests, and regression tests for a generated task."""
    repo: Repository = task.repository
    ref_impl: Optional[ReferenceImplementation] = task.reference_implementation
    suites: List[TestSuite] = list(task.test_suites)
    feature_suite = next((s for s in suites if s.test_type == "feature"), None)
    regression_suite = next((s for s in suites if s.test_type == "regression"), None)

    docker_status = check_docker_status()
    logs: List[str] = [
        f"=== VALIDATION RUN FOR {task.task_code}: {task.title} ===",
        f"Repository: {repo.name} ({task.programming_language})",
        f"Starting Commit: {repo.starting_commit or 'N/A'} | Version: {repo.repository_version or 'N/A'}",
        f"Docker Status: {'AVAILABLE (' + str(docker_status.get('version')) + ')' if docker_status['available'] else 'UNAVAILABLE'}",
    ]

    # Security Gate: Never run untrusted code directly on main server if Docker is unavailable
    if not docker_status["available"]:
        reason = docker_status["reason"]
        logs.append(f"[BLOCKED] {reason}")
        logs.append(
            "[SECURITY POLICY] Untrusted repository code execution on the host server is disabled. "
            "Install and start Docker to execute build, feature tests, and regression tests in isolated containers."
        )
        if feature_suite:
            feature_suite.execution_status = "blocked"
            feature_suite.blocked_tests = feature_suite.total_tests
            feature_suite.error_details = reason
            feature_suite.execution_output = "\n".join(logs)
        if regression_suite:
            regression_suite.execution_status = "blocked"
            regression_suite.blocked_tests = regression_suite.total_tests
            regression_suite.error_details = reason
            regression_suite.execution_output = "\n".join(logs)

        task.status = "blocked"
        report = ValidationReport(
            task_id=task.id,
            build_command=repo.build_command or "N/A",
            build_exit_code=None,
            build_status="blocked",
            feature_test_status="blocked",
            regression_status="blocked",
            execution_logs=sanitize_logs("\n".join(logs)),
            evidence={
                "docker": docker_status,
                "blocked_reason": reason,
                "build": {"status": "blocked", "command": repo.build_command, "exit_code": None},
                "feature_tests": {"status": "blocked", "total": feature_suite.total_tests if feature_suite else 0},
                "regression_tests": {"status": "blocked", "total": regression_suite.total_tests if regression_suite else 0},
            },
            final_status="blocked",
        )
        db.add(report)
        db.add(
            ActivityLog(
                event_type="validation_run",
                entity_id=task.id,
                title=f"Validation blocked for {task.task_code}",
                details=reason,
                status="blocked",
            )
        )
        db.commit()
        db.refresh(report)
        return report

    # Check if reference implementation is completed
    if not ref_impl or ref_impl.implementation_status != "completed" or not ref_impl.files:
        reason = "Reference implementation is incomplete or requires manual authoring."
        logs.append(f"[FAILED] {reason}")
        task.status = "failed"
        report = ValidationReport(
            task_id=task.id,
            build_command=repo.build_command or "N/A",
            build_exit_code=None,
            build_status="failed",
            feature_test_status="not_started",
            regression_status="not_started",
            execution_logs=sanitize_logs("\n".join(logs)),
            evidence={"docker": docker_status, "error": reason},
            final_status="failed",
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    image = _select_docker_image(task.programming_language)
    timeout_s = runtime_config.docker_timeout_seconds
    repo_src = Path(repo.local_path)

    with tempfile.TemporaryDirectory(prefix=f"ctf_val_{task.task_code}_") as tmp_root:
        tmp_path = Path(tmp_root)
        baseline_dir = tmp_path / "baseline"
        patched_dir = tmp_path / "patched"
        shutil.copytree(repo_src, baseline_dir, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__", ".venv"))
        shutil.copytree(baseline_dir, patched_dir)

        # 1. Run baseline regression suite on original repo copy
        test_cmd = repo.test_command or ("pytest -q" if task.programming_language == "Python" else "npm test")
        logs.append(f"\n[STEP 1: BASELINE REGRESSION] Running `{test_cmd}` in `{image}`...")
        baseline_res = _run_in_docker(baseline_dir, image, test_cmd, timeout_s)
        b_total, b_passed, b_failed, b_failed_names = _parse_test_counts(
            baseline_res["stdout"] + "\n" + baseline_res["stderr"],
            baseline_res["exit_code"],
            fallback_total=regression_suite.total_tests if regression_suite else 0,
        )
        logs.append(f"Baseline exit={baseline_res['exit_code']} ({baseline_res['duration_ms']} ms) | passed={b_passed}, failed={b_failed}")

        # 2. Apply reference implementation & feature tests to patched copy
        for f in ref_impl.files:
            dest = (patched_dir / f["path"]).resolve()
            if patched_dir.resolve() not in dest.parents and dest != patched_dir.resolve():
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(f.get("content", ""), encoding="utf-8")

        feature_test_paths: List[str] = []
        if feature_suite and feature_suite.test_files:
            for tf in feature_suite.test_files:
                dest = (patched_dir / tf["path"]).resolve()
                if patched_dir.resolve() not in dest.parents:
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(tf.get("content") or "", encoding="utf-8")
                feature_test_paths.append(tf["path"])

        # 3. Run build check
        build_cmd = repo.build_command or ("python -m compileall -q ." if task.programming_language == "Python" else "echo 'No build script'")
        logs.append(f"\n[STEP 2: BUILD CHECK] Running `{build_cmd}`...")
        build_res = _run_in_docker(patched_dir, image, build_cmd, timeout_s)
        build_status = "passed" if build_res["exit_code"] == 0 else "failed"
        logs.append(f"Build exit={build_res['exit_code']} ({build_res['duration_ms']} ms) -> {build_status.upper()}")

        # 4. Run feature tests
        if feature_test_paths:
            if task.programming_language == "Python":
                feat_cmd = "pytest -v " + " ".join(feature_test_paths)
            else:
                feat_cmd = f"{test_cmd} -- " + " ".join(feature_test_paths)
        else:
            feat_cmd = test_cmd

        logs.append(f"\n[STEP 3: FEATURE TESTS] Running `{feat_cmd}`...")
        feat_res = _run_in_docker(patched_dir, image, feat_cmd, timeout_s)
        f_total, f_passed, f_failed, f_failed_names = _parse_test_counts(
            feat_res["stdout"] + "\n" + feat_res["stderr"],
            feat_res["exit_code"],
            fallback_total=feature_suite.total_tests if feature_suite else 0,
        )
        feat_status = "passed" if feat_res["exit_code"] == 0 else "failed"
        logs.append(f"Feature tests exit={feat_res['exit_code']} ({feat_res['duration_ms']} ms) | total={f_total}, passed={f_passed}, failed={f_failed}")

        # 5. Run regression tests (original tests on patched codebase)
        existing_test_paths = (repo.analysis_data or {}).get("existing_tests") or []
        if task.programming_language == "Python" and existing_test_paths:
            reg_cmd = "pytest -v " + " ".join(existing_test_paths)
        else:
            reg_cmd = test_cmd

        logs.append(f"\n[STEP 4: REGRESSION TESTS] Running `{reg_cmd}`...")
        reg_res = _run_in_docker(patched_dir, image, reg_cmd, timeout_s)
        r_total, r_passed, r_failed, r_failed_names = _parse_test_counts(
            reg_res["stdout"] + "\n" + reg_res["stderr"],
            reg_res["exit_code"],
            fallback_total=b_total,
        )
        comparison = compare_baseline_and_updated(
            baseline_res["exit_code"],
            b_failed_names,
            reg_res["exit_code"],
            r_failed_names,
        )
        reg_status = "failed" if comparison["has_new_regressions"] else "passed"
        logs.append(
            f"Regression exit={reg_res['exit_code']} ({reg_res['duration_ms']} ms) | "
            f"baseline_failures={len(comparison['baseline_failures'])}, "
            f"new_regressions={len(comparison['newly_introduced_failures'])} -> {reg_status.upper()}"
        )

        if feature_suite:
            feature_suite.total_tests = f_total
            feature_suite.passed_tests = f_passed
            feature_suite.failed_tests = f_failed
            feature_suite.blocked_tests = 0
            feature_suite.execution_duration_ms = feat_res["duration_ms"]
            feature_suite.execution_output = feat_res["stdout"] + "\n" + feat_res["stderr"]
            feature_suite.error_details = feat_res["stderr"] if feat_status == "failed" else None
            feature_suite.execution_status = feat_status

        if regression_suite:
            regression_suite.total_tests = r_total
            regression_suite.passed_tests = r_passed
            regression_suite.failed_tests = r_failed
            regression_suite.blocked_tests = 0
            regression_suite.baseline_failures = len(comparison["baseline_failures"])
            regression_suite.new_regression_failures = len(comparison["newly_introduced_failures"])
            regression_suite.execution_duration_ms = reg_res["duration_ms"]
            regression_suite.execution_output = reg_res["stdout"] + "\n" + reg_res["stderr"]
            regression_suite.error_details = (
                f"Newly introduced failures: {comparison['newly_introduced_failures']}"
                if comparison["has_new_regressions"]
                else None
            )
            regression_suite.execution_status = reg_status

        final_status = (
            "passed"
            if build_status == "passed" and feat_status == "passed" and reg_status == "passed"
            else "failed"
        )
        task.status = "validated" if final_status == "passed" else "failed"

        report = ValidationReport(
            task_id=task.id,
            build_command=build_cmd,
            build_exit_code=build_res["exit_code"],
            build_status=build_status,
            feature_test_status=feat_status,
            regression_status=reg_status,
            execution_logs=sanitize_logs("\n".join(logs)),
            evidence={
                "docker": docker_status,
                "image": image,
                "build": {
                    "command": build_cmd,
                    "exit_code": build_res["exit_code"],
                    "duration_ms": build_res["duration_ms"],
                    "status": build_status,
                    "output": (build_res["stdout"] + "\n" + build_res["stderr"]).strip(),
                },
                "feature_tests": {
                    "command": feat_cmd,
                    "exit_code": feat_res["exit_code"],
                    "duration_ms": feat_res["duration_ms"],
                    "total": f_total,
                    "passed": f_passed,
                    "failed": f_failed,
                    "status": feat_status,
                },
                "regression_tests": {
                    "command": reg_cmd,
                    "exit_code": reg_res["exit_code"],
                    "duration_ms": reg_res["duration_ms"],
                    "total": r_total,
                    "passed": r_passed,
                    "failed": r_failed,
                    "comparison": comparison,
                    "status": reg_status,
                },
            },
            final_status=final_status,
        )
        db.add(report)
        db.add(
            ActivityLog(
                event_type="validation_run",
                entity_id=task.id,
                title=f"Validation {final_status} for {task.task_code}",
                details=f"Build: {build_status} | Feature: {feat_status} | Regression: {reg_status}",
                status="success" if final_status == "passed" else "error",
            )
        )
        db.commit()
        db.refresh(report)
        return report
