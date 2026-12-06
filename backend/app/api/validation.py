from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.models import GeneratedTask, ValidationReport
from app.schemas.schemas import ValidationReportOut
from app.services.report_generator import (
    build_validation_report_payload,
    export_report_pdf,
    export_task_package_zip,
)
from app.services.validation_engine import run_task_validation

router = APIRouter(tags=["Validation & Reports"])


@router.post("/api/validation/{task_id}/run", response_model=ValidationReportOut)
def run_validation(task_id: int, db: Session = Depends(get_db)):
    task = (
        db.query(GeneratedTask)
        .options(
            joinedload(GeneratedTask.repository),
            joinedload(GeneratedTask.reference_implementation),
            joinedload(GeneratedTask.test_suites),
        )
        .filter(GeneratedTask.id == task_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    return run_task_validation(db, task)


@router.get("/api/validation/{task_id}")
def get_validation_status(task_id: int, db: Session = Depends(get_db)):
    task = (
        db.query(GeneratedTask)
        .options(
            joinedload(GeneratedTask.reference_implementation),
            joinedload(GeneratedTask.test_suites),
            joinedload(GeneratedTask.validation_reports),
        )
        .filter(GeneratedTask.id == task_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    latest = (
        sorted(task.validation_reports, key=lambda r: r.created_at, reverse=True)[0]
        if task.validation_reports
        else None
    )
    feature_suite = next((s for s in task.test_suites if s.test_type == "feature"), None)
    regression_suite = next((s for s in task.test_suites if s.test_type == "regression"), None)

    return {
        "task_id": task.id,
        "task_code": task.task_code,
        "task_title": task.title,
        "task_status": task.status,
        "reference_implementation": {
            "status": task.reference_implementation.implementation_status if task.reference_implementation else "missing",
            "files_count": len(task.reference_implementation.files) if task.reference_implementation else 0,
            "explanation": task.reference_implementation.explanation if task.reference_implementation else "",
        },
        "feature_suite": feature_suite,
        "regression_suite": regression_suite,
        "latest_report": latest,
        "history": sorted(task.validation_reports, key=lambda r: r.created_at, reverse=True),
    }


@router.get("/api/reports")
def list_reports(db: Session = Depends(get_db)):
    tasks = (
        db.query(GeneratedTask)
        .options(
            joinedload(GeneratedTask.repository),
            joinedload(GeneratedTask.validation_reports),
            joinedload(GeneratedTask.test_suites),
        )
        .order_by(GeneratedTask.created_at.desc())
        .all()
    )
    items = []
    for t in tasks:
        latest = (
            sorted(t.validation_reports, key=lambda r: r.created_at, reverse=True)[0]
            if t.validation_reports
            else None
        )
        items.append(
            {
                "task_id": t.id,
                "task_code": t.task_code,
                "title": t.title,
                "repository_name": t.repository.name if t.repository else None,
                "language": t.programming_language,
                "difficulty": t.difficulty,
                "final_status": latest.final_status if latest else "not_started",
                "build_status": latest.build_status if latest else "not_started",
                "feature_test_status": latest.feature_test_status if latest else "not_started",
                "regression_status": latest.regression_status if latest else "not_started",
                "updated_at": (latest.created_at if latest else t.created_at).isoformat(),
            }
        )
    return items


@router.get("/api/reports/{task_id}")
def get_or_export_report(
    task_id: int,
    format: str = Query(default="json", pattern="^(json|zip|pdf)$"),
    db: Session = Depends(get_db),
):
    task = (
        db.query(GeneratedTask)
        .options(
            joinedload(GeneratedTask.repository),
            joinedload(GeneratedTask.reference_implementation),
            joinedload(GeneratedTask.test_suites),
            joinedload(GeneratedTask.validation_reports),
        )
        .filter(GeneratedTask.id == task_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    if format == "zip":
        data = export_task_package_zip(task)
        return Response(
            content=data,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{task.task_code}_package.zip"'},
        )

    if format == "pdf":
        data = export_report_pdf(task)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{task.task_code}_report.pdf"'},
        )

    return build_validation_report_payload(task)
