import shutil
import uuid
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from git import Repo
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import SecurityValidationError, safe_extract_zip, sanitize_logs, validate_git_url
from app.database.session import get_db
from app.models.models import ActivityLog, Repository
from app.schemas.schemas import CloneRepoRequest, RepositoryDetail, RepositorySummary
from app.services.repository_analyzer import analyze_repository
from app.services.sample_repo_service import ensure_sample_repository

router = APIRouter(prefix="/api/repositories", tags=["Repositories"])


def _apply_analysis(repo: Repository, analysis: dict):
    repo.language = analysis["primary_language"]
    repo.framework = analysis["framework"]
    repo.dependencies = analysis["dependencies"]
    repo.package_manager = analysis["package_manager"]
    repo.build_command = analysis["build_command"]
    repo.test_command = analysis["test_command"]
    repo.current_branch = analysis["current_branch"]
    repo.starting_commit = analysis["starting_commit"]
    repo.repository_version = analysis["repository_version"]
    repo.analysis_data = analysis
    repo.analysis_status = "analyzed"


@router.get("", response_model=List[RepositorySummary])
def list_repositories(db: Session = Depends(get_db)):
    return db.query(Repository).order_by(Repository.created_at.desc()).all()


@router.post("/sample", response_model=RepositoryDetail, status_code=status.HTTP_200_OK)
def load_sample_repository(db: Session = Depends(get_db)):
    repo = ensure_sample_repository(db)
    return repo


@router.post("/upload", response_model=RepositoryDetail, status_code=status.HTTP_201_CREATED)
async def upload_repository(
    file: UploadFile = File(...),
    name: str = Form(default=""),
    auto_analyze: bool = Form(default=True),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip repository archives are supported.")

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    raw_bytes = await file.read()
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded archive is empty.")
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded file exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    repo_slug = f"zip_{uuid.uuid4().hex[:10]}"
    dest_dir = settings.repositories_dir / repo_slug
    tmp_zip = settings.repositories_dir / f"{repo_slug}.zip"

    try:
        tmp_zip.write_bytes(raw_bytes)
        safe_extract_zip(tmp_zip, dest_dir, max_total_bytes=max_bytes * 3)
    except SecurityValidationError as exc:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        if tmp_zip.exists():
            tmp_zip.unlink()

    repo_name = (name or Path(file.filename).stem or repo_slug).strip()
    repo = Repository(
        name=repo_name,
        source_type="zip",
        source_location=file.filename,
        local_path=str(dest_dir),
        analysis_status="pending",
        is_sample=False,
    )
    db.add(repo)
    db.flush()

    if auto_analyze:
        try:
            analysis = analyze_repository(dest_dir)
            _apply_analysis(repo, analysis)
        except Exception as exc:
            repo.analysis_status = "failed"
            repo.analysis_data = {"error": sanitize_logs(str(exc))}

    db.add(
        ActivityLog(
            event_type="repo_upload",
            entity_id=repo.id,
            title=f"Uploaded repository: {repo.name}",
            details=f"Archive: {file.filename} | Status: {repo.analysis_status}",
            status="success" if repo.analysis_status == "analyzed" else "warning",
        )
    )
    db.commit()
    db.refresh(repo)
    return repo


@router.post("/clone", response_model=RepositoryDetail, status_code=status.HTTP_201_CREATED)
def clone_repository(payload: CloneRepoRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    try:
        validated_url = validate_git_url(payload.url)
    except SecurityValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    repo_slug = f"git_{uuid.uuid4().hex[:10]}"
    dest_dir = settings.repositories_dir / repo_slug
    inferred_name = validated_url.rstrip("/").split("/")[-1].removesuffix(".git") or repo_slug
    repo_name = (payload.name or inferred_name).strip()

    clone_kwargs = {"depth": 20}
    if payload.branch and payload.branch.strip():
        clone_kwargs["branch"] = payload.branch.strip()

    try:
        Repo.clone_from(validated_url, str(dest_dir), **clone_kwargs)
    except Exception as exc:
        shutil.rmtree(dest_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail=f"Failed to clone repository: {sanitize_logs(str(exc))}",
        )

    repo = Repository(
        name=repo_name,
        source_type="git",
        source_location=validated_url,
        local_path=str(dest_dir),
        analysis_status="pending",
        is_sample=False,
    )
    db.add(repo)
    db.flush()

    try:
        analysis = analyze_repository(dest_dir)
        _apply_analysis(repo, analysis)
    except Exception as exc:
        repo.analysis_status = "failed"
        repo.analysis_data = {"error": sanitize_logs(str(exc))}

    db.add(
        ActivityLog(
            event_type="repo_clone",
            entity_id=repo.id,
            title=f"Cloned repository: {repo.name}",
            details=f"URL: {validated_url} | Commit: {(repo.starting_commit or 'N/A')[:8]}",
            status="success" if repo.analysis_status == "analyzed" else "warning",
        )
    )
    db.commit()
    db.refresh(repo)
    return repo


@router.get("/{repo_id}", response_model=RepositoryDetail)
def get_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.post("/{repo_id}/analyze", response_model=RepositoryDetail)
def trigger_repository_analysis(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    repo_path = Path(repo.local_path)
    if not repo_path.exists():
        repo.analysis_status = "failed"
        db.commit()
        raise HTTPException(status_code=404, detail="Repository files no longer exist on disk.")

    try:
        analysis = analyze_repository(repo_path)
        _apply_analysis(repo, analysis)
        db.add(
            ActivityLog(
                event_type="repo_analyze",
                entity_id=repo.id,
                title=f"Analyzed repository: {repo.name}",
                details=f"Language: {repo.language} | Framework: {repo.framework or 'None'}",
                status="success",
            )
        )
        db.commit()
        db.refresh(repo)
        return repo
    except Exception as exc:
        repo.analysis_status = "failed"
        repo.analysis_data = {"error": sanitize_logs(str(exc))}
        db.commit()
        raise HTTPException(status_code=500, detail=f"Analysis failed: {sanitize_logs(str(exc))}")


@router.get("/{repo_id}/analysis")
def get_repository_analysis(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return {
        "repository_id": repo.id,
        "name": repo.name,
        "analysis_status": repo.analysis_status,
        "language": repo.language,
        "framework": repo.framework,
        "package_manager": repo.package_manager,
        "build_command": repo.build_command,
        "test_command": repo.test_command,
        "current_branch": repo.current_branch,
        "starting_commit": repo.starting_commit,
        "repository_version": repo.repository_version,
        "analysis_data": repo.analysis_data or {},
    }


@router.delete("/{repo_id}", status_code=status.HTTP_200_OK)
def delete_repository(repo_id: int, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    local_path = Path(repo.local_path)
    repo_name = repo.name
    is_sample = repo.is_sample
    db.delete(repo)
    db.add(
        ActivityLog(
            event_type="repo_delete",
            entity_id=repo_id,
            title=f"Removed repository: {repo_name}",
            details="Deleted repository record and associated tasks.",
            status="success",
        )
    )
    db.commit()

    if not is_sample and local_path.exists():
        shutil.rmtree(local_path, ignore_errors=True)

    return {"deleted": True, "id": repo_id}
