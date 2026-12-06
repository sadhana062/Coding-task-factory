from typing import List, Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.models import (
    ActivityLog,
    GeneratedTask,
    ReferenceImplementation,
    Repository,
    TestSuite,
)
from app.schemas.schemas import (
    GeneratedTaskDetail,
    GeneratedTaskSummary,
    ReferenceImplementationOut,
    TaskGenerateRequest,
    TaskUpdateRequest,
    TestSuiteOut,
)
from app.services.feature_test_engine import generate_feature_tests
from app.services.reference_engine import generate_reference_implementation
from app.services.regression_engine import initialize_regression_suite
from app.services.report_generator import export_task_package_zip
from app.services.task_generator import generate_coding_task, persist_task_artifacts_to_disk

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def _serialize_summary(t: GeneratedTask) -> GeneratedTaskSummary:
    return GeneratedTaskSummary(
        id=t.id,
        task_code=t.task_code,
        repository_id=t.repository_id,
        repository_name=t.repository.name if t.repository else None,
        title=t.title,
        description=t.description,
        category=t.category,
        difficulty=t.difficulty,
        programming_language=t.programming_language,
        framework=t.framework,
        target_module=t.target_module,
        generation_mode=t.generation_mode,
        status=t.status,
        created_at=t.created_at,
    )


def _serialize_detail(t: GeneratedTask) -> GeneratedTaskDetail:
    return GeneratedTaskDetail(
        id=t.id,
        task_code=t.task_code,
        repository_id=t.repository_id,
        repository_name=t.repository.name if t.repository else None,
        title=t.title,
        description=t.description,
        category=t.category,
        difficulty=t.difficulty,
        programming_language=t.programming_language,
        framework=t.framework,
        target_module=t.target_module,
        testing_requirements=t.testing_requirements,
        problem_statement=t.problem_statement,
        requirements=t.requirements or {},
        acceptance_criteria=t.acceptance_criteria or [],
        repo_context=t.repo_context or {},
        generation_mode=t.generation_mode,
        status=t.status,
        created_at=t.created_at,
        reference_implementation=t.reference_implementation,
        test_suites=t.test_suites,
        validation_reports=sorted(t.validation_reports, key=lambda r: r.created_at, reverse=True),
    )


@router.post("/generate", response_model=GeneratedTaskDetail, status_code=status.HTTP_201_CREATED)
def generate_task(payload: TaskGenerateRequest, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == payload.repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Selected repository not found.")

    task = generate_coding_task(
        db=db,
        repo=repo,
        category=payload.category,
        difficulty=payload.difficulty,
        feature_description=payload.feature_description or "",
        target_module=payload.target_module or "",
        programming_language=payload.programming_language or "",
        testing_requirements=payload.testing_requirements or "",
        use_ai=bool(payload.use_ai),
    )
    return _serialize_detail(task)


@router.get("", response_model=List[GeneratedTaskSummary])
def list_tasks(
    repository_id: Optional[int] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    language: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(GeneratedTask).options(joinedload(GeneratedTask.repository))
    if repository_id is not None:
        q = q.filter(GeneratedTask.repository_id == repository_id)
    if difficulty:
        q = q.filter(GeneratedTask.difficulty == difficulty)
    if language:
        q = q.filter(GeneratedTask.programming_language == language)
    if category:
        q = q.filter(GeneratedTask.category == category)
    if status_filter:
        q = q.filter(GeneratedTask.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (GeneratedTask.title.ilike(term))
            | (GeneratedTask.task_code.ilike(term))
            | (GeneratedTask.description.ilike(term))
        )

    tasks = q.order_by(GeneratedTask.created_at.desc()).all()
    return [_serialize_summary(t) for t in tasks]


@router.get("/{task_id}", response_model=GeneratedTaskDetail)
def get_task(task_id: int, db: Session = Depends(get_db)):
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
    return _serialize_detail(task)


@router.put("/{task_id}", response_model=GeneratedTaskDetail)
def update_task(task_id: int, payload: TaskUpdateRequest, db: Session = Depends(get_db)):
    task = db.query(GeneratedTask).filter(GeneratedTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")

    data = payload.model_dump(exclude_unset=True)
    for field, val in data.items():
        setattr(task, field, val)

    db.commit()
    db.refresh(task)
    return _serialize_detail(task)


@router.post("/{task_id}/regenerate", response_model=GeneratedTaskDetail)
def regenerate_task_artifacts(task_id: int, db: Session = Depends(get_db)):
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

    repo = task.repository
    analysis_data = repo.analysis_data or {}
    task_spec = {
        "task_code": task.task_code,
        "title": task.title,
        "category": task.category,
        "programming_language": task.programming_language,
        "target_module": task.target_module,
        "problem_statement": task.problem_statement,
        "acceptance_criteria": task.acceptance_criteria,
    }
    ref_data = generate_reference_implementation(Path(repo.local_path), analysis_data, task_spec, use_ai=True)
    feat_data = generate_feature_tests(Path(repo.local_path), analysis_data, task_spec, ref_data, use_ai=True)
    reg_data = initialize_regression_suite(analysis_data)

    if task.reference_implementation:
        task.reference_implementation.files = ref_data["files"]
        task.reference_implementation.diff = ref_data["diff"]
        task.reference_implementation.explanation = ref_data["explanation"]
        task.reference_implementation.implementation_status = ref_data["implementation_status"]
    else:
        db.add(
            ReferenceImplementation(
                task_id=task.id,
                files=ref_data["files"],
                diff=ref_data["diff"],
                explanation=ref_data["explanation"],
                implementation_status=ref_data["implementation_status"],
            )
        )

    for suite in list(task.test_suites):
        db.delete(suite)
    db.flush()

    f_suite = TestSuite(
        task_id=task.id,
        test_type="feature",
        framework=feat_data["framework"],
        test_files=feat_data["test_files"],
        total_tests=feat_data["total_tests"],
        execution_status="not_started",
        error_details=feat_data.get("error_details"),
    )
    r_suite = TestSuite(
        task_id=task.id,
        test_type="regression",
        framework=reg_data["framework"],
        test_files=reg_data["test_files"],
        total_tests=reg_data["total_tests"],
        execution_status="not_started",
    )
    db.add(f_suite)
    db.add(r_suite)
    task.status = "generated" if ref_data["implementation_status"] == "completed" else "draft"
    db.commit()
    db.refresh(task)

    persist_task_artifacts_to_disk(task, task.reference_implementation, [f_suite, r_suite])
    return _serialize_detail(task)


@router.delete("/{task_id}", status_code=status.HTTP_200_OK)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(GeneratedTask).filter(GeneratedTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    code = task.task_code
    db.delete(task)
    db.add(
        ActivityLog(
            event_type="task_delete",
            entity_id=task_id,
            title=f"Deleted task {code}",
            details="Removed task and associated artifacts.",
            status="success",
        )
    )
    db.commit()
    return {"deleted": True, "id": task_id}


@router.get("/{task_id}/implementation", response_model=ReferenceImplementationOut)
def get_task_implementation(task_id: int, db: Session = Depends(get_db)):
    impl = db.query(ReferenceImplementation).filter(ReferenceImplementation.task_id == task_id).first()
    if not impl:
        raise HTTPException(status_code=404, detail="Reference implementation not found for task.")
    return impl


@router.get("/{task_id}/tests", response_model=List[TestSuiteOut])
def get_task_tests(task_id: int, db: Session = Depends(get_db)):
    task = db.query(GeneratedTask).filter(GeneratedTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return db.query(TestSuite).filter(TestSuite.task_id == task_id).all()


@router.get("/{task_id}/export")
def export_task_package(task_id: int, db: Session = Depends(get_db)):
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

    zip_bytes = export_task_package_zip(task)
    db.add(
        ActivityLog(
            event_type="report_export",
            entity_id=task.id,
            title=f"Exported task package {task.task_code}.zip",
            details="Downloaded complete task package bundle.",
            status="success",
        )
    )
    db.commit()

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{task.task_code}_package.zip"'},
    )
