from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict


class CloneRepoRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=512)
    name: Optional[str] = Field(default=None, max_length=255)
    branch: Optional[str] = Field(default=None, max_length=150)


class RepositorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    source_type: str
    source_location: str
    language: Optional[str] = None
    framework: Optional[str] = None
    dependencies: List[Any] = Field(default_factory=list)
    package_manager: Optional[str] = None
    build_command: Optional[str] = None
    test_command: Optional[str] = None
    current_branch: Optional[str] = None
    starting_commit: Optional[str] = None
    repository_version: Optional[str] = None
    analysis_status: str
    is_sample: bool
    created_at: datetime


class RepositoryDetail(RepositorySummary):
    local_path: str
    analysis_data: Dict[str, Any] = Field(default_factory=dict)


class TaskGenerateRequest(BaseModel):
    repository_id: int
    category: str = Field(..., min_length=2, max_length=100)
    difficulty: str = Field(..., pattern="^(Beginner|Intermediate|Advanced)$")
    feature_description: Optional[str] = Field(default="", max_length=4000)
    target_module: Optional[str] = Field(default="", max_length=512)
    programming_language: Optional[str] = Field(default="", max_length=100)
    testing_requirements: Optional[str] = Field(default="", max_length=2000)
    use_ai: Optional[bool] = Field(default=True)


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=300)
    description: Optional[str] = None
    category: Optional[str] = None
    difficulty: Optional[str] = Field(default=None, pattern="^(Beginner|Intermediate|Advanced)$")
    target_module: Optional[str] = None
    testing_requirements: Optional[str] = None
    problem_statement: Optional[str] = None
    requirements: Optional[Dict[str, Any]] = None
    acceptance_criteria: Optional[List[str]] = None
    status: Optional[str] = None


class ReferenceImplementationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    files: List[Dict[str, Any]] = Field(default_factory=list)
    diff: str = ""
    explanation: str = ""
    implementation_status: str
    created_at: datetime


class TestSuiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    test_type: str
    framework: Optional[str] = None
    test_files: List[Dict[str, Any]] = Field(default_factory=list)
    total_tests: int
    passed_tests: int
    failed_tests: int
    blocked_tests: int
    baseline_failures: int
    new_regression_failures: int
    execution_duration_ms: Optional[float] = None
    execution_output: Optional[str] = None
    error_details: Optional[str] = None
    execution_status: str
    created_at: datetime


class ValidationReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    build_command: Optional[str] = None
    build_exit_code: Optional[int] = None
    build_status: str
    feature_test_status: str
    regression_status: str
    execution_logs: str = ""
    evidence: Dict[str, Any] = Field(default_factory=dict)
    final_status: str
    created_at: datetime


class GeneratedTaskSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_code: str
    repository_id: int
    repository_name: Optional[str] = None
    title: str
    description: str
    category: str
    difficulty: str
    programming_language: str
    framework: Optional[str] = None
    target_module: Optional[str] = None
    generation_mode: str
    status: str
    created_at: datetime


class GeneratedTaskDetail(GeneratedTaskSummary):
    testing_requirements: Optional[str] = None
    problem_statement: str
    requirements: Dict[str, Any] = Field(default_factory=dict)
    acceptance_criteria: List[str] = Field(default_factory=list)
    repo_context: Dict[str, Any] = Field(default_factory=dict)
    reference_implementation: Optional[ReferenceImplementationOut] = None
    test_suites: List[TestSuiteOut] = Field(default_factory=list)
    validation_reports: List[ValidationReportOut] = Field(default_factory=list)


class SettingsUpdateRequest(BaseModel):
    ai_provider: Optional[str] = None
    ai_model: Optional[str] = None
    ai_base_url: Optional[str] = None
    docker_timeout_seconds: Optional[int] = Field(default=None, ge=10, le=600)
    docker_memory_limit: Optional[str] = None
    docker_cpu_limit: Optional[float] = Field(default=None, ge=0.25, le=8.0)
    use_template_fallback: Optional[bool] = None
