from collections import defaultdict
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.security import check_docker_status
from app.database.session import check_db_health, get_db
from app.models.models import (
    ActivityLog,
    GeneratedTask,
    ReferenceImplementation,
    Repository,
    TestSuite,
    ValidationReport,
)
from app.schemas.schemas import SettingsUpdateRequest
from app.services.ai_service import ai_service, runtime_config

router = APIRouter(tags=["Dashboard & System"])


@router.get("/api/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    tasks = (
        db.query(GeneratedTask)
        .options(joinedload(GeneratedTask.repository))
        .order_by(GeneratedTask.created_at.desc())
        .all()
    )
    ref_impls = db.query(ReferenceImplementation).all()
    suites = db.query(TestSuite).all()
    reports = db.query(ValidationReport).order_by(ValidationReport.created_at.desc()).all()
    activities = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(15).all()

    total_repos = len(repos)
    analyzed_repos = sum(1 for r in repos if r.analysis_status == "analyzed")
    total_tasks = len(tasks)
    completed_refs = sum(1 for r in ref_impls if r.implementation_status == "completed")

    feature_tests_passed = sum(
        s.passed_tests for s in suites if s.test_type == "feature" and s.execution_status == "passed"
    )
    regression_checks_passed = sum(
        1 for s in suites if s.test_type == "regression" and s.execution_status == "passed"
    )

    # Latest report per task
    latest_by_task = {}
    for rep in reports:
        if rep.task_id not in latest_by_task:
            latest_by_task[rep.task_id] = rep

    failed_validation_tasks = sum(
        1 for rep in latest_by_task.values() if rep.final_status in {"failed", "blocked"}
    )
    passed_validation_tasks = sum(
        1 for rep in latest_by_task.values() if rep.final_status == "passed"
    )
    blocked_validation_tasks = sum(
        1 for rep in latest_by_task.values() if rep.final_status == "blocked"
    )
    not_started_tasks = max(total_tasks - len(latest_by_task), 0)

    # Chart A: Task Generation Activity grouped by date (YYYY-MM-DD)
    by_date = defaultdict(int)
    for t in tasks:
        day = t.created_at.strftime("%Y-%m-%d")
        by_date[day] += 1
    task_activity_chart = [{"date": d, "tasks": count} for d, count in sorted(by_date.items())]

    # Chart B: Validation Success Rate
    validation_chart = [
        {"name": "Passed", "value": passed_validation_tasks, "color": "#10B981"},
        {"name": "Failed", "value": max(failed_validation_tasks - blocked_validation_tasks, 0), "color": "#EF4444"},
        {"name": "Blocked", "value": blocked_validation_tasks, "color": "#F59E0B"},
        {"name": "Not Started", "value": not_started_tasks, "color": "#64748B"},
    ]

    # Chart C: Repository Distribution by language
    lang_counts = defaultdict(int)
    for r in repos:
        lang = r.language or "Unanalyzed"
        lang_counts[lang] += 1
    repo_distribution_chart = [
        {"language": lang, "count": cnt} for lang, cnt in sorted(lang_counts.items(), key=lambda x: -x[1])
    ]

    return {
        "metrics": {
            "total_repositories": total_repos,
            "analyzed_repositories": analyzed_repos,
            "total_generated_tasks": total_tasks,
            "completed_reference_implementations": completed_refs,
            "feature_tests_passed": feature_tests_passed,
            "regression_checks_passed": regression_checks_passed,
            "failed_validation_tasks": failed_validation_tasks,
            "passed_validation_tasks": passed_validation_tasks,
        },
        "charts": {
            "task_generation_activity": task_activity_chart,
            "validation_success_rate": validation_chart,
            "repository_distribution": repo_distribution_chart,
        },
        "recent_activities": [
            {
                "id": a.id,
                "event_type": a.event_type,
                "entity_id": a.entity_id,
                "title": a.title,
                "details": a.details,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
            }
            for a in activities
        ],
        "recent_repositories": [
            {
                "id": r.id,
                "name": r.name,
                "language": r.language,
                "framework": r.framework,
                "analysis_status": r.analysis_status,
                "is_sample": r.is_sample,
                "created_at": r.created_at.isoformat(),
            }
            for r in repos[:5]
        ],
        "recent_tasks": [
            {
                "id": t.id,
                "task_code": t.task_code,
                "title": t.title,
                "repository_name": t.repository.name if t.repository else None,
                "difficulty": t.difficulty,
                "category": t.category,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
            }
            for t in tasks[:5]
        ],
        "recent_reports": [
            {
                "id": r.id,
                "task_id": r.task_id,
                "final_status": r.final_status,
                "build_status": r.build_status,
                "feature_test_status": r.feature_test_status,
                "regression_status": r.regression_status,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports[:5]
        ],
    }


@router.get("/api/search")
def global_search(q: str = Query(default="", min_length=1), db: Session = Depends(get_db)):
    term = f"%{q.strip()}%"
    repos = db.query(Repository).filter(Repository.name.ilike(term)).limit(5).all()
    tasks = (
        db.query(GeneratedTask)
        .filter((GeneratedTask.title.ilike(term)) | (GeneratedTask.task_code.ilike(term)))
        .limit(8)
        .all()
    )
    return {
        "repositories": [{"id": r.id, "name": r.name, "language": r.language} for r in repos],
        "tasks": [{"id": t.id, "task_code": t.task_code, "title": t.title, "status": t.status} for t in tasks],
    }


@router.get("/api/settings")
def get_app_settings():
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "environment": settings.APP_ENV,
        "ai": ai_service.get_status(),
        "execution": {
            "docker": check_docker_status(),
            "docker_timeout_seconds": runtime_config.docker_timeout_seconds,
            "docker_memory_limit": runtime_config.docker_memory_limit,
            "docker_cpu_limit": runtime_config.docker_cpu_limit,
            "network_disabled": settings.DOCKER_NETWORK_DISABLED,
            "max_upload_size_mb": settings.MAX_UPLOAD_SIZE_MB,
        },
        "database": check_db_health(),
    }


@router.put("/api/settings")
def update_app_settings(payload: SettingsUpdateRequest):
    if payload.ai_provider is not None:
        runtime_config.ai_provider = payload.ai_provider.strip()
    if payload.ai_model is not None:
        runtime_config.ai_model = payload.ai_model.strip()
    if payload.ai_base_url is not None:
        runtime_config.ai_base_url = payload.ai_base_url.strip()
    if payload.docker_timeout_seconds is not None:
        runtime_config.docker_timeout_seconds = payload.docker_timeout_seconds
    if payload.docker_memory_limit is not None:
        runtime_config.docker_memory_limit = payload.docker_memory_limit.strip()
    if payload.docker_cpu_limit is not None:
        runtime_config.docker_cpu_limit = payload.docker_cpu_limit
    if payload.use_template_fallback is not None:
        runtime_config.use_template_fallback = payload.use_template_fallback
    return get_app_settings()


@router.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "database": check_db_health(),
        "docker": check_docker_status(),
    }
