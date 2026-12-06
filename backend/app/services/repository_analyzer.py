import ast
import hashlib
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from git import Repo, InvalidGitRepositoryError

from app.core.security import sanitize_logs

IGNORED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    "target",
    ".idea",
    ".vscode",
    "coverage",
}

EXTENSION_LANGUAGE_MAP = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".rs": "Rust",
    ".go": "Go",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".cpp": "C++",
    ".c": "C",
}

CONFIG_FILES = {
    "package.json",
    "requirements.txt",
    "pyproject.toml",
    "setup.py",
    "Pipfile",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "Cargo.toml",
    "go.mod",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "tsconfig.json",
    "vite.config.ts",
    "vite.config.js",
    "pytest.ini",
}


def _is_test_file(rel_path: str) -> bool:
    name = Path(rel_path).name.lower()
    parts = [p.lower() for p in Path(rel_path).parts]
    if any(p in {"test", "tests", "__tests__", "spec", "specs"} for p in parts[:-1]):
        return True
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
        or name.endswith("test.java")
        or name.endswith("tests.java")
    )


def _compute_snapshot_sha256(root: Path) -> str:
    h = hashlib.sha256()
    files: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        for fname in sorted(filenames):
            files.append(Path(dirpath) / fname)
    for fpath in files[:1500]:
        rel = fpath.relative_to(root).as_posix()
        h.update(rel.encode("utf-8", errors="ignore"))
        try:
            data = fpath.read_bytes()
            h.update(hashlib.sha256(data).digest())
        except OSError:
            pass
    return h.hexdigest()


def _build_tree(root: Path, max_nodes: int = 800) -> Tuple[Dict[str, Any], int]:
    counter = [0]

    def walk_node(path: Path) -> Dict[str, Any]:
        rel = path.relative_to(root).as_posix() if path != root else "."
        if path.is_dir():
            children = []
            try:
                entries = sorted(
                    path.iterdir(),
                    key=lambda p: (not p.is_dir(), p.name.lower()),
                )
            except OSError:
                entries = []
            for entry in entries:
                if entry.name in IGNORED_DIRS:
                    continue
                if counter[0] >= max_nodes:
                    break
                counter[0] += 1
                children.append(walk_node(entry))
            return {
                "name": path.name if path != root else root.name,
                "path": rel,
                "type": "dir",
                "children": children,
            }
        ext = path.suffix.lower()
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        return {
            "name": path.name,
            "path": rel,
            "type": "file",
            "size": size,
            "language": EXTENSION_LANGUAGE_MAP.get(ext),
            "is_test": _is_test_file(rel),
        }

    return walk_node(root), counter[0]


def _analyze_python_ast(file_path: Path, rel_path: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "file": rel_path,
        "language": "Python",
        "classes": [],
        "functions": [],
        "imports": [],
        "routes": [],
    }
    try:
        source = file_path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source, filename=rel_path)
    except Exception:
        return info

    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                info["imports"].append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            info["imports"].append(node.module)
        elif isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            info["classes"].append(
                {
                    "name": node.name,
                    "methods": methods,
                    "line": node.lineno,
                    "docstring": ast.get_docstring(node) or "",
                }
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args if a.arg != "self"]
            info["functions"].append(
                {
                    "name": node.name,
                    "args": args,
                    "async": isinstance(node, ast.AsyncFunctionDef),
                    "line": node.lineno,
                    "docstring": ast.get_docstring(node) or "",
                }
            )
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                    if dec.func.attr in {"get", "post", "put", "delete", "patch", "route"}:
                        route_path = ""
                        if dec.args and isinstance(dec.args[0], ast.Constant) and isinstance(dec.args[0].value, str):
                            route_path = dec.args[0].value
                        info["routes"].append(
                            {
                                "method": dec.func.attr.upper(),
                                "path": route_path,
                                "handler": node.name,
                            }
                        )
    return info


def _analyze_js_ts_file(file_path: Path, rel_path: str, lang: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "file": rel_path,
        "language": lang,
        "classes": [],
        "functions": [],
        "imports": [],
        "routes": [],
    }
    try:
        source = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return info

    for m in re.finditer(r"import\s+.*?\s+from\s+['\"]([^'\"]+)['\"]", source):
        info["imports"].append(m.group(1))
    for m in re.finditer(r"require\(['\"]([^'\"]+)['\"]\)", source):
        info["imports"].append(m.group(1))
    for m in re.finditer(r"(?:export\s+)?class\s+([A-Za-z0-9_]+)", source):
        info["classes"].append({"name": m.group(1), "methods": []})
    for m in re.finditer(
        r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)", source
    ):
        args = [a.strip().split(":")[0].strip() for a in m.group(2).split(",") if a.strip()]
        info["functions"].append({"name": m.group(1), "args": args})
    for m in re.finditer(
        r"export\s+const\s+([A-Za-z0-9_]+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>", source
    ):
        args = [a.strip().split(":")[0].strip() for a in m.group(2).split(",") if a.strip()]
        info["functions"].append({"name": m.group(1), "args": args})
    for m in re.finditer(r"(?:app|router)\.(get|post|put|delete|patch)\(['\"]([^'\"]+)['\"]", source):
        info["routes"].append({"method": m.group(1).upper(), "path": m.group(2), "handler": "inline"})
    return info


def _analyze_java_file(file_path: Path, rel_path: str) -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "file": rel_path,
        "language": "Java",
        "classes": [],
        "functions": [],
        "imports": [],
        "routes": [],
    }
    try:
        source = file_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return info

    for m in re.finditer(r"import\s+([a-zA-Z0-9_.]+);", source):
        info["imports"].append(m.group(1))
    for m in re.finditer(r"class\s+([A-Za-z0-9_]+)", source):
        info["classes"].append({"name": m.group(1), "methods": []})
    for m in re.finditer(r"(?:public|private|protected)\s+[\w<>[\]]+\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)", source):
        info["functions"].append({"name": m.group(1), "args": []})
    for m in re.finditer(r"@(GetMapping|PostMapping|PutMapping|DeleteMapping|RequestMapping)\((?:value\s*=\s*)?['\"]([^'\"]+)['\"]", source):
        info["routes"].append({"method": m.group(1).replace("Mapping", "").upper(), "path": m.group(2), "handler": "controller"})
    return info


def _parse_dependencies_and_configs(root: Path, config_paths: List[str]) -> Dict[str, Any]:
    deps: List[Dict[str, str]] = []
    package_manager: Optional[str] = None
    framework_hints: List[str] = []
    build_command: Optional[str] = None
    test_command: Optional[str] = None
    test_framework: Optional[str] = None
    repo_version: Optional[str] = None
    has_react = False
    has_ts = False

    # 1. package.json
    pkg_file = root / "package.json"
    if pkg_file.exists():
        try:
            pkg = json.loads(pkg_file.read_text(encoding="utf-8", errors="ignore"))
            package_manager = "npm"
            if (root / "pnpm-lock.yaml").exists():
                package_manager = "pnpm"
            elif (root / "yarn.lock").exists():
                package_manager = "yarn"

            if pkg.get("version"):
                repo_version = str(pkg["version"])

            all_deps = {}
            all_deps.update(pkg.get("dependencies") or {})
            all_deps.update(pkg.get("devDependencies") or {})
            for name, ver in all_deps.items():
                deps.append({"name": name, "version": str(ver), "source": "package.json"})

            dep_names = {d.lower() for d in all_deps}
            if "react" in dep_names:
                has_react = True
                framework_hints.append("React")
            if "next" in dep_names:
                framework_hints.append("Next.js")
            if "express" in dep_names:
                framework_hints.append("Express")
            if "fastify" in dep_names:
                framework_hints.append("Fastify")
            if "nestjs" in dep_names or "@nestjs/core" in dep_names:
                framework_hints.append("NestJS")
            if "typescript" in dep_names:
                has_ts = True
            if "vitest" in dep_names:
                test_framework = "Vitest"
            elif "jest" in dep_names:
                test_framework = "Jest"
            elif "mocha" in dep_names:
                test_framework = "Mocha"

            scripts = pkg.get("scripts") or {}
            if "build" in scripts:
                build_command = f"{package_manager} run build"
            if "test" in scripts:
                test_command = f"{package_manager} test"
                if not test_framework:
                    test_script = str(scripts["test"]).lower()
                    if "vitest" in test_script:
                        test_framework = "Vitest"
                    elif "jest" in test_script:
                        test_framework = "Jest"
        except Exception:
            pass

    # 2. requirements.txt
    req_file = root / "requirements.txt"
    if req_file.exists():
        package_manager = package_manager or "pip"
        try:
            for line in req_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or line.startswith("-"):
                    continue
                m = re.match(r"^([A-Za-z0-9_.\-]+)\s*([=<>!~]+.*)?$", line)
                if m:
                    name = m.group(1)
                    ver = (m.group(2) or "unspecified").strip()
                    deps.append({"name": name, "version": ver, "source": "requirements.txt"})
                    low = name.lower()
                    if low == "fastapi":
                        framework_hints.append("FastAPI")
                    elif low == "flask":
                        framework_hints.append("Flask")
                    elif low == "django":
                        framework_hints.append("Django")
                    elif low == "pytest":
                        test_framework = test_framework or "Pytest"
        except Exception:
            pass

    # 3. pyproject.toml
    pyproject_file = root / "pyproject.toml"
    if pyproject_file.exists():
        package_manager = package_manager or "pip/pyproject"
        try:
            content = pyproject_file.read_text(encoding="utf-8", errors="ignore")
            ver_match = re.search(r'(?m)^version\s*=\s*["\']([^"\']+)["\']', content)
            if ver_match and not repo_version:
                repo_version = ver_match.group(1)
            if "pytest" in content.lower():
                test_framework = test_framework or "Pytest"
            if "fastapi" in content.lower() and "FastAPI" not in framework_hints:
                framework_hints.append("FastAPI")
            if "flask" in content.lower() and "Flask" not in framework_hints:
                framework_hints.append("Flask")
            if "django" in content.lower() and "Django" not in framework_hints:
                framework_hints.append("Django")
            # Simple dependency extraction from dependencies = [...]
            dep_block = re.search(r"dependencies\s*=\s*\[(.*?)\]", content, re.DOTALL)
            if dep_block:
                for item in re.findall(r'["\']([^"\']+)["\']', dep_block.group(1)):
                    m = re.match(r"^([A-Za-z0-9_.\-]+)(.*)$", item.strip())
                    if m and not any(d["name"].lower() == m.group(1).lower() for d in deps):
                        deps.append({"name": m.group(1), "version": m.group(2).strip() or "unspecified", "source": "pyproject.toml"})
        except Exception:
            pass

    # 4. pom.xml
    pom_file = root / "pom.xml"
    if pom_file.exists():
        package_manager = "Maven"
        build_command = build_command or "mvn test-compile"
        test_command = test_command or "mvn test"
        try:
            xml_root = ET.fromstring(pom_file.read_text(encoding="utf-8", errors="ignore"))
            ns = ""
            if xml_root.tag.startswith("{"):
                ns = xml_root.tag.split("}")[0] + "}"
            ver_el = xml_root.find(f"{ns}version")
            if ver_el is not None and ver_el.text and not repo_version:
                repo_version = ver_el.text.strip()
            for dep in xml_root.findall(f".//{ns}dependency"):
                aid = dep.find(f"{ns}artifactId")
                ver = dep.find(f"{ns}version")
                if aid is not None and aid.text:
                    name = aid.text.strip()
                    deps.append({"name": name, "version": ver.text.strip() if ver is not None and ver.text else "managed", "source": "pom.xml"})
                    if "spring-boot" in name.lower() and "Spring Boot" not in framework_hints:
                        framework_hints.append("Spring Boot")
                    if "junit" in name.lower():
                        test_framework = test_framework or "JUnit"
        except Exception:
            pass

    # 5. build.gradle / build.gradle.kts
    for gradle_name in ("build.gradle", "build.gradle.kts"):
        gf = root / gradle_name
        if gf.exists():
            package_manager = package_manager or "Gradle"
            build_command = build_command or "./gradlew build -x test"
            test_command = test_command or "./gradlew test"
            content = gf.read_text(encoding="utf-8", errors="ignore")
            if "org.springframework.boot" in content and "Spring Boot" not in framework_hints:
                framework_hints.append("Spring Boot")
            if "junit" in content.lower():
                test_framework = test_framework or "JUnit"

    # 6. Cargo.toml
    cargo_file = root / "Cargo.toml"
    if cargo_file.exists():
        package_manager = package_manager or "Cargo"
        build_command = build_command or "cargo build"
        test_command = test_command or "cargo test"
        test_framework = test_framework or "cargo test"
        content = cargo_file.read_text(encoding="utf-8", errors="ignore")
        ver_match = re.search(r'(?m)^version\s*=\s*["\']([^"\']+)["\']', content)
        if ver_match and not repo_version:
            repo_version = ver_match.group(1)

    return {
        "dependencies": deps,
        "package_manager": package_manager,
        "framework_hints": framework_hints,
        "build_command": build_command,
        "test_command": test_command,
        "test_framework": test_framework,
        "repository_version": repo_version,
        "has_react": has_react,
        "has_ts": has_ts,
    }


def analyze_repository(repo_path: Path) -> Dict[str, Any]:
    """Perform comprehensive static & Git analysis of an existing repository."""
    if not repo_path.exists() or not repo_path.is_dir():
        raise FileNotFoundError(f"Repository path does not exist: {repo_path}")

    language_counts: Dict[str, int] = {}
    config_files: List[str] = []
    source_files: List[str] = []
    existing_tests: List[str] = []
    modules: List[Dict[str, Any]] = []
    all_routes: List[Dict[str, Any]] = []

    for dirpath, dirnames, filenames in os.walk(repo_path):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = fpath.relative_to(repo_path).as_posix()

            if fname in CONFIG_FILES:
                config_files.append(rel)

            ext = fpath.suffix.lower()
            lang = EXTENSION_LANGUAGE_MAP.get(ext)
            if lang:
                language_counts[lang] = language_counts.get(lang, 0) + 1
                if _is_test_file(rel):
                    existing_tests.append(rel)
                else:
                    source_files.append(rel)

                    if len(modules) < 120:
                        if lang == "Python":
                            mod = _analyze_python_ast(fpath, rel)
                            modules.append(mod)
                            all_routes.extend(mod["routes"])
                        elif lang in {"JavaScript", "TypeScript"}:
                            mod = _analyze_js_ts_file(fpath, rel, lang)
                            modules.append(mod)
                            all_routes.extend(mod["routes"])
                        elif lang == "Java":
                            mod = _analyze_java_file(fpath, rel)
                            modules.append(mod)
                            all_routes.extend(mod["routes"])

    # Determine primary language
    primary_language = "Unknown"
    if language_counts:
        # Prefer TypeScript over JavaScript if both present and TS files significant, else max count
        primary_language = max(language_counts.items(), key=lambda kv: kv[1])[0]

    parsed = _parse_dependencies_and_configs(repo_path, config_files)
    framework_hints = list(dict.fromkeys(parsed["framework_hints"]))
    if primary_language == "JavaScript" and parsed["has_ts"]:
        primary_language = "TypeScript"
    if not framework_hints and primary_language in {"JavaScript", "TypeScript"} and (repo_path / "package.json").exists():
        framework_hints.append("Node.js")

    framework = ", ".join(framework_hints) if framework_hints else None

    # Default Python test/build commands only when files actually match
    test_framework = parsed["test_framework"]
    test_command = parsed["test_command"]
    build_command = parsed["build_command"]

    if primary_language == "Python":
        if not test_framework and existing_tests:
            test_framework = "Pytest"
        if not test_command and (test_framework == "Pytest" or existing_tests):
            test_command = "pytest -q"
        if not build_command and source_files:
            build_command = "python -m compileall -q ."

    # Git metadata inspection
    current_branch: Optional[str] = None
    starting_commit: Optional[str] = None
    commit_history: List[Dict[str, str]] = []
    git_detected = False

    try:
        git_repo = Repo(str(repo_path))
        git_detected = True
        try:
            current_branch = git_repo.active_branch.name
        except TypeError:
            current_branch = "HEAD (detached)"
        if git_repo.head.is_valid():
            starting_commit = git_repo.head.commit.hexsha
            for commit in list(git_repo.iter_commits(max_count=15)):
                commit_history.append(
                    {
                        "hash": commit.hexsha,
                        "short_hash": commit.hexsha[:8],
                        "message": commit.message.strip().splitlines()[0],
                        "author": str(commit.author),
                        "date": commit.committed_datetime.isoformat(),
                    }
                )
            if not parsed["repository_version"]:
                tags = [t.name for t in git_repo.tags if t.commit.hexsha == starting_commit]
                if tags:
                    parsed["repository_version"] = tags[0]
    except (InvalidGitRepositoryError, Exception):
        git_detected = False

    snapshot_sha256 = _compute_snapshot_sha256(repo_path)
    repo_version = parsed["repository_version"] or (
        f"git:{starting_commit[:8]}" if starting_commit else f"snap:{snapshot_sha256[:12]}"
    )

    tree, total_tree_nodes = _build_tree(repo_path)

    # Accurate Repository Health (never claim detected when missing)
    supported_langs = {"Python", "JavaScript", "TypeScript", "Java", "Rust", "Go"}
    if primary_language == "Unknown":
        lang_health = {"status": "missing", "detail": "No supported source files detected."}
    elif primary_language in supported_langs:
        lang_health = {"status": "detected", "detail": f"Detected {primary_language} ({language_counts[primary_language]} files)."}
    else:
        lang_health = {"status": "unsupported", "detail": f"Detected {primary_language}, which has limited analyzer support."}

    health = {
        "programming_language": lang_health,
        "framework": {
            "status": "detected" if framework else "missing",
            "detail": f"Detected {framework}." if framework else "No web/app framework detected in config or imports.",
        },
        "dependencies": {
            "status": "detected" if parsed["dependencies"] else "missing",
            "detail": f"Detected {len(parsed['dependencies'])} dependencies via {parsed['package_manager']}."
            if parsed["dependencies"]
            else "No dependency manifest entries found.",
        },
        "build_configuration": {
            "status": "detected" if build_command else "missing",
            "detail": f"Build command: {build_command}" if build_command else "No build script or build configuration detected.",
        },
        "test_framework": {
            "status": "detected" if test_framework else "missing",
            "detail": f"Detected {test_framework} ({len(existing_tests)} existing test files)."
            if test_framework
            else "No test framework or test runner configuration detected.",
        },
        "repository_version": {
            "status": "detected" if (parsed["repository_version"] or starting_commit) else "missing",
            "detail": (
                f"Version {repo_version} (commit {starting_commit[:8]})"
                if starting_commit
                else (
                    f"Manifest version {parsed['repository_version']} (no .git history)"
                    if parsed["repository_version"]
                    else f"No version tag or git commit; snapshot hash {snapshot_sha256[:12]} computed."
                )
            ),
        },
    }

    # Feature extension opportunities grounded in real modules
    opportunities: List[Dict[str, str]] = []
    for mod in modules[:10]:
        if mod["functions"] or mod["classes"]:
            first_symbol = (
                mod["classes"][0]["name"]
                if mod["classes"]
                else mod["functions"][0]["name"]
            )
            opportunities.append(
                {
                    "module": mod["file"],
                    "symbol": first_symbol,
                    "suggested_category": "API development" if mod["routes"] else "New feature development",
                    "reason": f"Module `{mod['file']}` exposes `{first_symbol}` with {len(mod['functions'])} function(s) and {len(mod['classes'])} class(es).",
                }
            )

    return {
        "primary_language": primary_language,
        "language_breakdown": language_counts,
        "framework": framework,
        "dependencies": parsed["dependencies"],
        "package_manager": parsed["package_manager"],
        "build_command": build_command,
        "test_command": test_command,
        "test_framework": test_framework,
        "current_branch": current_branch,
        "starting_commit": starting_commit,
        "repository_version": repo_version,
        "snapshot_sha256": snapshot_sha256,
        "git_detected": git_detected,
        "commit_history": commit_history,
        "config_files": config_files,
        "source_files": source_files,
        "existing_tests": existing_tests,
        "modules": modules,
        "routes": all_routes,
        "tree": tree,
        "tree_node_count": total_tree_nodes,
        "health": health,
        "extension_opportunities": opportunities,
        "summary": sanitize_logs(
            f"Scanned {len(source_files)} source files, {len(existing_tests)} test files, "
            f"and {len(config_files)} configuration files."
        ),
    }
