import io
import json
import zipfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.core.security import SecurityValidationError, validate_git_url
from app.database.session import Base, engine
from app.main import app
from app.services.regression_engine import compare_baseline_and_updated


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _make_zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path, content in files.items():
            zf.writestr(path, content)
    buf.seek(0)
    return buf.getvalue()


def test_health_and_dashboard_stats(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    data = stats.json()
    assert "metrics" in data
    assert "charts" in data
    assert data["metrics"]["total_repositories"] >= 1  # Sample repo initialized at startup


def test_sample_repository_analysis_and_health(client):
    repos = client.get("/api/repositories").json()
    sample = next((r for r in repos if r["is_sample"]), None)
    assert sample is not None
    assert sample["language"] == "Python"
    assert sample["analysis_status"] == "analyzed"

    analysis_res = client.get(f"/api/repositories/{sample['id']}/analysis")
    assert analysis_res.status_code == 200
    adata = analysis_res.json()["analysis_data"]
    assert "inventory/service.py" in adata["source_files"]
    assert "tests/test_inventory_service.py" in adata["existing_tests"]
    assert adata["health"]["programming_language"]["status"] == "detected"
    assert adata["health"]["test_framework"]["status"] == "detected"


def test_zip_upload_language_and_framework_detection(client):
    # Upload a React + TypeScript ZIP repository
    zip_data = _make_zip_bytes(
        {
            "package.json": json.dumps(
                {
                    "name": "demo-react-app",
                    "version": "1.2.0",
                    "dependencies": {"react": "^18.3.0"},
                    "devDependencies": {"typescript": "^5.5.0", "vitest": "^2.0.0"},
                    "scripts": {"build": "vite build", "test": "vitest run"},
                }
            ),
            "src/utils/mathHelper.ts": "export function add(a: number, b: number): number { return a + b; }\n",
            "tests/mathHelper.test.ts": "import { expect, it } from 'vitest'; it('adds', () => expect(1+1).toBe(2));\n",
        }
    )
    res = client.post(
        "/api/repositories/upload",
        files={"file": ("demo-react.zip", zip_data, "application/zip")},
        data={"name": "demo-react-app", "auto_analyze": "true"},
    )
    assert res.status_code == 201
    repo = res.json()
    assert repo["language"] == "TypeScript"
    assert "React" in (repo["framework"] or "")
    assert repo["repository_version"] == "1.2.0"
    assert repo["analysis_data"]["test_framework"] == "Vitest"

    # Cleanup
    del_res = client.delete(f"/api/repositories/{repo['id']}")
    assert del_res.status_code == 200


def test_java_spring_boot_detection(client):
    zip_data = _make_zip_bytes(
        {
            "pom.xml": """<project xmlns="http://maven.apache.org/POM/4.0.0">
                <version>2.1.0</version>
                <dependencies>
                    <dependency><artifactId>spring-boot-starter-web</artifactId><version>3.2.0</version></dependency>
                    <dependency><artifactId>junit-jupiter</artifactId><version>5.10.0</version></dependency>
                </dependencies>
            </project>""",
            "src/main/java/com/demo/DemoController.java": """package com.demo;
public class DemoController {
    @GetMapping("/ping")
    public String ping() { return "pong"; }
}""",
            "src/test/java/com/demo/DemoControllerTest.java": "public class DemoControllerTest {}\n",
        }
    )
    res = client.post(
        "/api/repositories/upload",
        files={"file": ("spring-demo.zip", zip_data, "application/zip")},
        data={"name": "spring-demo", "auto_analyze": "true"},
    )
    assert res.status_code == 201
    repo = res.json()
    assert repo["language"] == "Java"
    assert "Spring Boot" in (repo["framework"] or "")
    assert repo["package_manager"] == "Maven"
    assert repo["analysis_data"]["test_framework"] == "JUnit"

    client.delete(f"/api/repositories/{repo['id']}")


def test_zip_path_traversal_and_invalid_upload_rejected(client):
    bad_zip = _make_zip_bytes({"../../evil.txt": "malicious"})
    res = client.post(
        "/api/repositories/upload",
        files={"file": ("bad.zip", bad_zip, "application/zip")},
    )
    assert res.status_code == 400
    assert "traversal" in res.json()["detail"].lower()

    not_zip = client.post(
        "/api/repositories/upload",
        files={"file": ("readme.txt", b"hello", "text/plain")},
    )
    assert not_zip.status_code == 400


def test_git_url_security_validation_and_clone_mock(client):
    with pytest.raises(SecurityValidationError):
        validate_git_url("file:///etc/passwd")
    with pytest.raises(SecurityValidationError):
        validate_git_url("http://127.0.0.1:8080/repo.git")
    with pytest.raises(SecurityValidationError):
        validate_git_url("https://github.com/org/repo.git; rm -rf /")

    def fake_clone(url, dest, **kwargs):
        dest_p = Path(dest)
        dest_p.mkdir(parents=True, exist_ok=True)
        (dest_p / "requirements.txt").write_text("fastapi==0.115.6\npytest==8.3.4\n", encoding="utf-8")
        (dest_p / "app.py").write_text("def hello():\n    return 'ok'\n", encoding="utf-8")

    with patch("app.api.repositories.Repo.clone_from", side_effect=fake_clone):
        res = client.post(
            "/api/repositories/clone",
            json={"url": "https://example.com/demo/fastapi-service.git", "name": "cloned-fastapi"},
        )
    assert res.status_code == 201
    data = res.json()
    assert data["source_type"] == "git"
    assert data["language"] == "Python"
    assert "FastAPI" in (data["framework"] or "")
    client.delete(f"/api/repositories/{data['id']}")


def test_end_to_end_task_generation_validation_and_exports(client):
    repos = client.get("/api/repositories").json()
    sample = next(r for r in repos if r["is_sample"])

    # Generate task
    gen_res = client.post(
        "/api/tasks/generate",
        json={
            "repository_id": sample["id"],
            "category": "Business logic",
            "difficulty": "Intermediate",
            "feature_description": "Add validated batch reservation summary helper",
            "target_module": "inventory/service.py",
            "use_ai": False,
        },
    )
    assert gen_res.status_code == 201
    task = gen_res.json()
    task_id = task["id"]
    assert task["generation_mode"] == "template"
    assert task["reference_implementation"]["implementation_status"] == "completed"
    assert "---" in task["reference_implementation"]["diff"]
    assert len(task["test_suites"]) == 2

    # Update task
    upd_res = client.put(f"/api/tasks/{task_id}", json={"difficulty": "Advanced"})
    assert upd_res.status_code == 200
    assert upd_res.json()["difficulty"] == "Advanced"

    # Run validation when Docker is unavailable -> must honestly report 'blocked'
    with patch(
        "app.services.validation_engine.check_docker_status",
        return_value={"available": False, "cli_installed": False, "daemon_running": False, "version": None, "reason": "Docker unavailable in test"},
    ):
        val_res = client.post(f"/api/validation/{task_id}/run")
    assert val_res.status_code == 200
    val_data = val_res.json()
    assert val_data["final_status"] == "blocked"
    assert val_data["build_status"] == "blocked"

    # Run validation with mocked Docker success -> must compute 'passed'
    def fake_docker(work_dir, image, command, timeout_s):
        if "feature" in command:
            return {"exit_code": 0, "duration_ms": 120.0, "stdout": "5 passed in 0.12s", "stderr": "", "timed_out": False}
        if "compileall" in command:
            return {"exit_code": 0, "duration_ms": 40.0, "stdout": "", "stderr": "", "timed_out": False}
        return {"exit_code": 0, "duration_ms": 95.0, "stdout": "3 passed in 0.09s", "stderr": "", "timed_out": False}

    with (
        patch(
            "app.services.validation_engine.check_docker_status",
            return_value={"available": True, "cli_installed": True, "daemon_running": True, "version": "27.0.0", "reason": "ok"},
        ),
        patch("app.services.validation_engine._run_in_docker", side_effect=fake_docker),
    ):
        pass_res = client.post(f"/api/validation/{task_id}/run")
    assert pass_res.status_code == 200
    assert pass_res.json()["final_status"] == "passed"

    # Report JSON, PDF, and Task ZIP Package export
    rep_json = client.get(f"/api/reports/{task_id}?format=json")
    assert rep_json.status_code == 200
    assert rep_json.json()["10_final_status"]["final_status"] == "passed"

    rep_pdf = client.get(f"/api/reports/{task_id}?format=pdf")
    assert rep_pdf.status_code == 200
    assert rep_pdf.content.startswith(b"%PDF")

    pkg_zip = client.get(f"/api/tasks/{task_id}/export")
    assert pkg_zip.status_code == 200
    with zipfile.ZipFile(io.BytesIO(pkg_zip.content), "r") as zf:
        names = set(zf.namelist())
        assert "README.md" in names
        assert "task_requirements.json" in names
        assert "starting_version.json" in names
        assert "validation_report.json" in names
        assert "execution_logs.txt" in names
        assert "reference_implementation/reference.patch" in names

    # Delete task
    del_res = client.delete(f"/api/tasks/{task_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/tasks/{task_id}").status_code == 404


def test_regression_baseline_comparison():
    comp = compare_baseline_and_updated(
        baseline_exit_code=1,
        baseline_failed_tests=["tests/test_legacy.py::test_known_broken"],
        updated_exit_code=1,
        updated_failed_tests=["tests/test_legacy.py::test_known_broken"],
    )
    assert comp["has_new_regressions"] is False
    assert comp["baseline_failures"] == ["tests/test_legacy.py::test_known_broken"]

    comp_new = compare_baseline_and_updated(
        baseline_exit_code=1,
        baseline_failed_tests=["tests/test_legacy.py::test_known_broken"],
        updated_exit_code=1,
        updated_failed_tests=["tests/test_legacy.py::test_known_broken", "tests/test_core.py::test_broke"],
    )
    assert comp_new["has_new_regressions"] is True
    assert comp_new["newly_introduced_failures"] == ["tests/test_core.py::test_broke"]
