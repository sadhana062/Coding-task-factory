# CODING TASK FACTORY — Architecture & Design

## Overview

CODING TASK FACTORY separates control plane APIs, repository persistence, AI/template synthesis, isolated execution, and reporting:

1. **Control Plane (`backend/app/api/`)**:
   - Exposes REST endpoints for repositories, task generation, validation, reports, dashboard metrics, global search, and settings.
2. **Repository Analyzer (`backend/app/services/repository_analyzer.py`)**:
   - Inspects directory trees, configuration manifests (`package.json`, `requirements.txt`, `pyproject.toml`, `pom.xml`, `build.gradle`, `Cargo.toml`), Python ASTs, JS/TS/Java exports & routes, existing tests, and Git commits.
   - Produces an honest Repository Health report distinguishing `detected`, `missing`, and `unsupported` attributes.
3. **Reusable Task Pipeline (`backend/app/services/task_generator.py`)**:
   - Grounds task requirements, acceptance criteria, reference implementations, and feature/regression tests in actual repository files and symbols.
   - Supports configured LLM providers (`openai`, `gemini`, `anthropic`, `openai_compatible`) with automatic fallback to deterministic AST-grounded template generation.
4. **Isolated Validation Engine (`backend/app/services/validation_engine.py`)**:
   - Probes Docker Engine availability before executing untrusted repository code.
   - Runs baseline tests, build verification, feature tests, and post-change regression tests inside `--network none`, `--cap-drop ALL`, resource-capped containers.
   - Compares baseline vs updated test failures so pre-existing baseline failures are never misclassified as newly introduced regressions.
   - Reports `blocked` honestly when Docker is unavailable on the host.
5. **Export & Reporting (`backend/app/services/report_generator.py`)**:
   - Generates structured 10-section JSON reports, ReportLab PDF summaries, and self-contained ZIP task packages with sanitized execution logs.
