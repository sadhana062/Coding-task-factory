export interface Repository {
  id: number;
  name: string;
  source_type: string;
  source_location: string;
  local_path?: string;
  language: string | null;
  framework: string | null;
  dependencies: Array<{ name: string; version: string; source?: string }>;
  package_manager: string | null;
  build_command: string | null;
  test_command: string | null;
  current_branch: string | null;
  starting_commit: string | null;
  repository_version: string | null;
  analysis_status: string;
  is_sample: boolean;
  created_at: string;
  analysis_data?: AnalysisData;
}

export interface TreeNode {
  name: string;
  path: string;
  type: "dir" | "file";
  size?: number;
  language?: string | null;
  is_test?: boolean;
  children?: TreeNode[];
}

export interface HealthItem {
  status: "detected" | "missing" | "unsupported";
  detail: string;
}

export interface AnalysisData {
  primary_language?: string;
  language_breakdown?: Record<string, number>;
  framework?: string | null;
  dependencies?: Array<{ name: string; version: string; source?: string }>;
  package_manager?: string | null;
  build_command?: string | null;
  test_command?: string | null;
  test_framework?: string | null;
  current_branch?: string | null;
  starting_commit?: string | null;
  repository_version?: string | null;
  snapshot_sha256?: string;
  git_detected?: boolean;
  commit_history?: Array<{
    hash: string;
    short_hash: string;
    message: string;
    author: string;
    date: string;
  }>;
  config_files?: string[];
  source_files?: string[];
  existing_tests?: string[];
  modules?: Array<{
    file: string;
    language: string;
    classes: Array<{ name: string; methods: string[] }>;
    functions: Array<{ name: string; args: string[] }>;
    routes: Array<{ method: string; path: string; handler: string }>;
  }>;
  routes?: Array<{ method: string; path: string; handler: string }>;
  tree?: TreeNode;
  tree_node_count?: number;
  health?: Record<string, HealthItem>;
  extension_opportunities?: Array<{
    module: string;
    symbol: string;
    suggested_category: string;
    reason: string;
  }>;
  summary?: string;
}

export interface ReferenceImplementation {
  id: number;
  task_id: number;
  files: Array<{
    path: string;
    action: string;
    language?: string;
    original_content?: string;
    content: string;
  }>;
  diff: string;
  explanation: string;
  implementation_status: string;
  created_at: string;
}

export interface TestSuite {
  id: number;
  task_id: number;
  test_type: "feature" | "regression";
  framework: string | null;
  test_files: Array<{
    path: string;
    content: string | null;
    test_cases?: string[];
  }>;
  total_tests: number;
  passed_tests: number;
  failed_tests: number;
  blocked_tests: number;
  baseline_failures: number;
  new_regression_failures: number;
  execution_duration_ms: number | null;
  execution_output: string | null;
  error_details: string | null;
  execution_status: string;
  created_at: string;
}

export interface ValidationReport {
  id: number;
  task_id: number;
  build_command: string | null;
  build_exit_code: number | null;
  build_status: string;
  feature_test_status: string;
  regression_status: string;
  execution_logs: string;
  evidence: Record<string, any>;
  final_status: string;
  created_at: string;
}

export interface GeneratedTask {
  id: number;
  task_code: string;
  repository_id: number;
  repository_name: string | null;
  title: string;
  description: string;
  category: string;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  programming_language: string;
  framework: string | null;
  target_module: string | null;
  testing_requirements?: string | null;
  problem_statement?: string;
  requirements?: {
    functional?: string[];
    non_functional?: string[];
    expected_behavior?: string;
    edge_cases?: string[];
  };
  acceptance_criteria?: string[];
  repo_context?: {
    repository_name?: string;
    starting_branch?: string | null;
    starting_commit?: string | null;
    starting_version?: string | null;
    relevant_files?: string[];
    existing_interfaces?: string[];
    dependencies?: string[];
  };
  generation_mode: string;
  status: string;
  created_at: string;
  reference_implementation?: ReferenceImplementation | null;
  test_suites?: TestSuite[];
  validation_reports?: ValidationReport[];
}

export interface DashboardStats {
  metrics: {
    total_repositories: number;
    analyzed_repositories: number;
    total_generated_tasks: number;
    completed_reference_implementations: number;
    feature_tests_passed: number;
    regression_checks_passed: number;
    failed_validation_tasks: number;
    passed_validation_tasks: number;
  };
  charts: {
    task_generation_activity: Array<{ date: string; tasks: number }>;
    validation_success_rate: Array<{ name: string; value: number; color: string }>;
    repository_distribution: Array<{ language: string; count: number }>;
  };
  recent_activities: Array<{
    id: number;
    event_type: string;
    entity_id: number | null;
    title: string;
    details: string | null;
    status: string;
    created_at: string;
  }>;
  recent_repositories: Array<{
    id: number;
    name: string;
    language: string | null;
    framework: string | null;
    analysis_status: string;
    is_sample: boolean;
    created_at: string;
  }>;
  recent_tasks: Array<{
    id: number;
    task_code: string;
    title: string;
    repository_name: string | null;
    difficulty: string;
    category: string;
    status: string;
    created_at: string;
  }>;
  recent_reports: Array<{
    id: number;
    task_id: number;
    final_status: string;
    build_status: string;
    feature_test_status: string;
    regression_status: string;
    created_at: string;
  }>;
}

export interface AppSettings {
  app_name: string;
  app_version: string;
  environment: string;
  ai: {
    provider: string;
    model: string;
    base_url: string;
    api_key_configured: boolean;
    api_key_masked: string;
    use_template_fallback: boolean;
    active_mode: string;
  };
  execution: {
    docker: {
      available: boolean;
      cli_installed: boolean;
      daemon_running: boolean;
      version: string | null;
      reason: string;
    };
    docker_timeout_seconds: number;
    docker_memory_limit: string;
    docker_cpu_limit: number;
    network_disabled: boolean;
    max_upload_size_mb: number;
  };
  database: {
    connected: boolean;
    dialect: string;
    status: string;
  };
}
