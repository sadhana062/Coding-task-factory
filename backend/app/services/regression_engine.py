from typing import Any, Dict, List


def initialize_regression_suite(analysis_data: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare the baseline regression test suite record from analyzed repository tests."""
    existing_tests: List[str] = analysis_data.get("existing_tests") or []
    test_framework = analysis_data.get("test_framework")
    return {
        "framework": test_framework,
        "test_files": [
            {"path": p, "content": None, "test_cases": []} for p in existing_tests
        ],
        "total_tests": len(existing_tests),
        "passed_tests": 0,
        "failed_tests": 0,
        "blocked_tests": 0,
        "baseline_failures": 0,
        "new_regression_failures": 0,
        "execution_status": "not_started",
        "error_details": None,
    }


def compare_baseline_and_updated(
    baseline_exit_code: int,
    baseline_failed_tests: List[str],
    updated_exit_code: int,
    updated_failed_tests: List[str],
) -> Dict[str, Any]:
    """Compare baseline test failures vs updated test failures to isolate newly introduced regressions."""
    baseline_set = set(baseline_failed_tests)
    updated_set = set(updated_failed_tests)

    newly_introduced = sorted(updated_set - baseline_set)
    resolved_from_baseline = sorted(baseline_set - updated_set)
    preexisting_failures = sorted(baseline_set & updated_set)

    # If a suite failed with exit_code != 0 but individual test names couldn't be parsed:
    unparsed_regression = (
        updated_exit_code != 0
        and baseline_exit_code == 0
        and len(newly_introduced) == 0
    )

    return {
        "baseline_exit_code": baseline_exit_code,
        "updated_exit_code": updated_exit_code,
        "baseline_failures": preexisting_failures,
        "newly_introduced_failures": newly_introduced,
        "resolved_baseline_failures": resolved_from_baseline,
        "has_new_regressions": bool(newly_introduced) or unparsed_regression,
    }
