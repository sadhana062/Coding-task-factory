import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.core.config import get_settings
from app.core.security import sanitize_logs
from app.models.models import GeneratedTask


def build_validation_report_payload(task: GeneratedTask) -> Dict[str, Any]:
    """Assemble the complete 10-section structured validation report for a coding task."""
    repo = task.repository
    ref_impl = task.reference_implementation
    feature_suite = next((s for s in task.test_suites if s.test_type == "feature"), None)
    regression_suite = next((s for s in task.test_suites if s.test_type == "regression"), None)
    latest_val = (
        sorted(task.validation_reports, key=lambda r: r.created_at, reverse=True)[0]
        if task.validation_reports
        else None
    )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "1_task_overview": {
            "task_id": task.id,
            "task_code": task.task_code,
            "title": task.title,
            "description": task.description,
            "category": task.category,
            "difficulty": task.difficulty,
            "programming_language": task.programming_language,
            "framework": task.framework,
            "generation_mode": task.generation_mode,
            "status": task.status,
            "created_at": task.created_at.isoformat(),
        },
        "2_repository_details": {
            "repository_id": repo.id,
            "name": repo.name,
            "source_type": repo.source_type,
            "source_location": repo.source_location,
            "language": repo.language,
            "framework": repo.framework,
            "package_manager": repo.package_manager,
            "dependencies_count": len(repo.dependencies or []),
            "is_sample": repo.is_sample,
        },
        "3_starting_repository_version": {
            "branch": repo.current_branch,
            "starting_commit": repo.starting_commit,
            "repository_version": repo.repository_version,
            "snapshot_sha256": (repo.analysis_data or {}).get("snapshot_sha256"),
        },
        "4_task_requirements": {
            "problem_statement": task.problem_statement,
            "requirements": task.requirements,
            "acceptance_criteria": task.acceptance_criteria,
            "target_module": task.target_module,
            "testing_requirements": task.testing_requirements,
        },
        "5_reference_implementation_summary": {
            "implementation_status": ref_impl.implementation_status if ref_impl else "missing",
            "explanation": ref_impl.explanation if ref_impl else "",
            "changed_files": [
                {"path": f.get("path"), "action": f.get("action"), "language": f.get("language")}
                for f in (ref_impl.files if ref_impl else [])
            ],
            "diff": ref_impl.diff if ref_impl else "",
        },
        "6_feature_test_results": {
            "framework": feature_suite.framework if feature_suite else None,
            "execution_status": feature_suite.execution_status if feature_suite else "not_started",
            "total_tests": feature_suite.total_tests if feature_suite else 0,
            "passed_tests": feature_suite.passed_tests if feature_suite else 0,
            "failed_tests": feature_suite.failed_tests if feature_suite else 0,
            "blocked_tests": feature_suite.blocked_tests if feature_suite else 0,
            "duration_ms": feature_suite.execution_duration_ms if feature_suite else None,
            "error_details": sanitize_logs(feature_suite.error_details or "") if feature_suite else None,
        },
        "7_regression_test_results": {
            "framework": regression_suite.framework if regression_suite else None,
            "execution_status": regression_suite.execution_status if regression_suite else "not_started",
            "total_tests": regression_suite.total_tests if regression_suite else 0,
            "passed_tests": regression_suite.passed_tests if regression_suite else 0,
            "failed_tests": regression_suite.failed_tests if regression_suite else 0,
            "blocked_tests": regression_suite.blocked_tests if regression_suite else 0,
            "baseline_failures": regression_suite.baseline_failures if regression_suite else 0,
            "new_regression_failures": regression_suite.new_regression_failures if regression_suite else 0,
            "duration_ms": regression_suite.execution_duration_ms if regression_suite else None,
            "error_details": sanitize_logs(regression_suite.error_details or "") if regression_suite else None,
        },
        "8_build_results": {
            "build_command": latest_val.build_command if latest_val else repo.build_command,
            "build_exit_code": latest_val.build_exit_code if latest_val else None,
            "build_status": latest_val.build_status if latest_val else "not_started",
        },
        "9_validation_evidence": {
            "execution_logs": sanitize_logs(latest_val.execution_logs or "") if latest_val else "Validation has not been executed yet.",
            "evidence": latest_val.evidence if latest_val else {},
        },
        "10_final_status": {
            "final_status": latest_val.final_status if latest_val else "not_started",
            "validated_at": latest_val.created_at.isoformat() if latest_val else None,
        },
    }

    # Save latest JSON report into /reports directory
    settings = get_settings()
    report_path = settings.reports_dir / f"{task.task_code}_report.json"
    report_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def export_task_package_zip(task: GeneratedTask) -> bytes:
    """Create a complete downloadable ZIP package containing requirements, version, impl, tests, logs, and report."""
    report_payload = build_validation_report_payload(task)
    ref_impl = task.reference_implementation
    feature_suite = next((s for s in task.test_suites if s.test_type == "feature"), None)
    regression_suite = next((s for s in task.test_suites if s.test_type == "regression"), None)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        readme_md = (
            f"# {task.task_code}: {task.title}\n\n"
            f"- **Repository**: {task.repository.name}\n"
            f"- **Language / Framework**: {task.programming_language} / {task.framework or 'N/A'}\n"
            f"- **Category / Difficulty**: {task.category} / {task.difficulty}\n"
            f"- **Starting Branch / Commit**: {task.repository.current_branch or 'N/A'} / {task.repository.starting_commit or 'N/A'}\n"
            f"- **Final Validation Status**: {report_payload['10_final_status']['final_status']}\n\n"
            f"## Problem Statement\n\n{task.problem_statement}\n"
        )
        zf.writestr("README.md", readme_md)
        zf.writestr("task_requirements.json", json.dumps(report_payload["4_task_requirements"], indent=2))
        zf.writestr("starting_version.json", json.dumps(report_payload["3_starting_repository_version"], indent=2))
        zf.writestr("validation_report.json", json.dumps(report_payload, indent=2))
        zf.writestr("execution_logs.txt", report_payload["9_validation_evidence"]["execution_logs"])

        if ref_impl:
            zf.writestr("reference_implementation/reference.patch", ref_impl.diff or "")
            zf.writestr("reference_implementation/explanation.txt", ref_impl.explanation or "")
            for f in ref_impl.files or []:
                rel = str(f.get("path", "file.txt")).lstrip("/")
                zf.writestr(f"reference_implementation/files/{rel}", f.get("content", ""))

        if feature_suite:
            for tf in feature_suite.test_files or []:
                rel = str(tf.get("path", "test_feature.txt")).lstrip("/")
                zf.writestr(f"feature_tests/{rel}", tf.get("content") or "")

        if regression_suite:
            zf.writestr(
                "regression_tests.json",
                json.dumps(
                    {
                        "summary": report_payload["7_regression_test_results"],
                        "existing_test_files": regression_suite.test_files,
                    },
                    indent=2,
                ),
            )

    buf.seek(0)
    return buf.getvalue()


def export_report_pdf(task: GeneratedTask) -> bytes:
    """Generate a clean PDF validation report using ReportLab."""
    report = build_validation_report_payload(task)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"{task.task_code} Validation Report")
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"CODING TASK FACTORY — Validation Report ({task.task_code})", styles["Title"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"<b>Task:</b> {task.title}", styles["Heading2"]))
    story.append(Paragraph(f"<b>Repository:</b> {task.repository.name} ({task.programming_language})", styles["Normal"]))
    story.append(
        Paragraph(
            f"<b>Starting Commit:</b> {task.repository.starting_commit or 'N/A'} | "
            f"<b>Version:</b> {task.repository.repository_version or 'N/A'}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("Problem Statement", styles["Heading3"]))
    story.append(Paragraph(task.problem_statement.replace("\n", "<br/>"), styles["Normal"]))
    story.append(Spacer(1, 12))

    summary_data = [
        ["Check Stage", "Status", "Details"],
        [
            "Reference Implementation",
            report["5_reference_implementation_summary"]["implementation_status"],
            f"{len(report['5_reference_implementation_summary']['changed_files'])} file(s)",
        ],
        [
            "Build Verification",
            report["8_build_results"]["build_status"],
            f"Exit code: {report['8_build_results']['build_exit_code']}",
        ],
        [
            "Feature Tests",
            report["6_feature_test_results"]["execution_status"],
            f"{report['6_feature_test_results']['passed_tests']}/{report['6_feature_test_results']['total_tests']} passed",
        ],
        [
            "Regression Tests",
            report["7_regression_test_results"]["execution_status"],
            f"New regressions: {report['7_regression_test_results']['new_regression_failures']}",
        ],
        [
            "Final Validation Status",
            report["10_final_status"]["final_status"].upper(),
            report["10_final_status"]["validated_at"] or "Not yet executed",
        ],
    ]
    tbl = Table(summary_data, colWidths=[160, 110, 220])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1224")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 14))

    story.append(Paragraph("Execution Logs (Excerpt)", styles["Heading3"]))
    log_excerpt = (report["9_validation_evidence"]["execution_logs"] or "")[:2500].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>")
    story.append(Paragraph(log_excerpt, styles["Code"]))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
