from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Repository(Base):
    __tablename__ = "repositories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    source_type = Column(String(50), nullable=False)  # zip | git | sample
    source_location = Column(String(1024), nullable=False)
    local_path = Column(String(1024), nullable=False)

    language = Column(String(100), nullable=True)
    framework = Column(String(150), nullable=True)
    dependencies = Column(JSON, default=list)
    package_manager = Column(String(100), nullable=True)
    build_command = Column(String(512), nullable=True)
    test_command = Column(String(512), nullable=True)

    current_branch = Column(String(150), nullable=True)
    starting_commit = Column(String(100), nullable=True)
    repository_version = Column(String(100), nullable=True)

    analysis_status = Column(String(50), default="pending", nullable=False)
    analysis_data = Column(JSON, default=dict)
    is_sample = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    tasks = relationship("GeneratedTask", back_populates="repository", cascade="all, delete-orphan")


class GeneratedTask(Base):
    __tablename__ = "generated_tasks"

    id = Column(Integer, primary_key=True, index=True)
    task_code = Column(String(50), unique=True, index=True, nullable=False)
    repository_id = Column(Integer, ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(100), nullable=False)
    difficulty = Column(String(50), nullable=False)
    programming_language = Column(String(100), nullable=False)
    framework = Column(String(150), nullable=True)
    target_module = Column(String(512), nullable=True)
    testing_requirements = Column(Text, nullable=True)

    problem_statement = Column(Text, nullable=False)
    requirements = Column(JSON, default=dict)
    acceptance_criteria = Column(JSON, default=list)
    repo_context = Column(JSON, default=dict)

    generation_mode = Column(String(50), default="template", nullable=False)
    status = Column(String(50), default="generated", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    repository = relationship("Repository", back_populates="tasks")
    reference_implementation = relationship(
        "ReferenceImplementation",
        back_populates="task",
        uselist=False,
        cascade="all, delete-orphan",
    )
    test_suites = relationship("TestSuite", back_populates="task", cascade="all, delete-orphan")
    validation_reports = relationship("ValidationReport", back_populates="task", cascade="all, delete-orphan")


class ReferenceImplementation(Base):
    __tablename__ = "reference_implementations"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("generated_tasks.id", ondelete="CASCADE"), unique=True, nullable=False)

    files = Column(JSON, default=list)
    diff = Column(Text, default="")
    explanation = Column(Text, default="")
    implementation_status = Column(String(50), default="completed", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    task = relationship("GeneratedTask", back_populates="reference_implementation")


class TestSuite(Base):
    __tablename__ = "test_suites"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("generated_tasks.id", ondelete="CASCADE"), nullable=False, index=True)

    test_type = Column(String(50), nullable=False)  # feature | regression
    framework = Column(String(100), nullable=True)
    test_files = Column(JSON, default=list)
    total_tests = Column(Integer, default=0, nullable=False)
    passed_tests = Column(Integer, default=0, nullable=False)
    failed_tests = Column(Integer, default=0, nullable=False)
    blocked_tests = Column(Integer, default=0, nullable=False)
    baseline_failures = Column(Integer, default=0, nullable=False)
    new_regression_failures = Column(Integer, default=0, nullable=False)
    execution_duration_ms = Column(Float, nullable=True)
    execution_output = Column(Text, nullable=True)
    error_details = Column(Text, nullable=True)
    execution_status = Column(String(50), default="not_started", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    task = relationship("GeneratedTask", back_populates="test_suites")


class ValidationReport(Base):
    __tablename__ = "validation_reports"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("generated_tasks.id", ondelete="CASCADE"), nullable=False, index=True)

    build_command = Column(String(512), nullable=True)
    build_exit_code = Column(Integer, nullable=True)
    build_status = Column(String(50), default="not_started", nullable=False)
    feature_test_status = Column(String(50), default="not_started", nullable=False)
    regression_status = Column(String(50), default="not_started", nullable=False)
    execution_logs = Column(Text, default="")
    evidence = Column(JSON, default=dict)
    final_status = Column(String(50), default="not_started", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    task = relationship("GeneratedTask", back_populates="validation_reports")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    entity_id = Column(Integer, nullable=True)
    title = Column(String(300), nullable=False)
    details = Column(Text, nullable=True)
    status = Column(String(50), default="success", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
