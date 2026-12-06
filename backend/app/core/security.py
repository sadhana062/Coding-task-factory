import ipaddress
import os
import re
import shutil
import socket
import subprocess
import zipfile
from pathlib import Path
from typing import Dict, Any
from urllib.parse import urlparse

from app.core.config import get_settings


class SecurityValidationError(ValueError):
    """Raised when repository input fails security validation."""


FORBIDDEN_URL_CHARS = re.compile(r"[;&|`$<>\\!\n\r\t]")
VALID_GIT_SCHEMES = {"https", "http"}


def validate_git_url(url: str) -> str:
    """Validate repository URL against SSRF, scheme abuse, and shell injection."""
    cleaned = (url or "").strip()
    if not cleaned:
        raise SecurityValidationError("Repository URL cannot be empty.")
    if len(cleaned) > 512:
        raise SecurityValidationError("Repository URL exceeds maximum allowed length.")
    if FORBIDDEN_URL_CHARS.search(cleaned):
        raise SecurityValidationError("Repository URL contains forbidden characters.")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in VALID_GIT_SCHEMES:
        raise SecurityValidationError(
            f"Unsupported URL scheme '{parsed.scheme}'. Only https:// and http:// Git URLs are permitted."
        )
    if not parsed.netloc or not parsed.hostname:
        raise SecurityValidationError("Repository URL must contain a valid hostname.")

    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "127.0.0.1", "::1", "0.0.0.0"}:
        raise SecurityValidationError("Local/loopback repository URLs are blocked for security.")

    # Reject private / link-local IP literals
    try:
        ip = ipaddress.ip_address(hostname)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise SecurityValidationError("Private or reserved IP repository URLs are blocked.")
    except ValueError:
        # Hostname is a domain name; check DNS resolution if available, ignore offline resolution failures
        try:
            resolved = socket.gethostbyname(hostname)
            ip = ipaddress.ip_address(resolved)
            if ip.is_private or ip.is_loopback or ip.is_link_local:
                raise SecurityValidationError("Repository host resolves to a restricted private IP.")
        except socket.gaierror:
            pass

    return cleaned


def safe_extract_zip(zip_path: Path, dest_dir: Path, max_total_bytes: int) -> int:
    """Safely extract a ZIP archive with path-traversal, symlink, and zip-bomb protections."""
    if not zipfile.is_zipfile(zip_path):
        raise SecurityValidationError("Uploaded file is not a valid ZIP archive.")

    dest_resolved = dest_dir.resolve()
    dest_resolved.mkdir(parents=True, exist_ok=True)
    total_uncompressed = 0
    max_files = 5000

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > max_files:
            raise SecurityValidationError(f"ZIP archive contains too many entries (max {max_files}).")

        for info in infos:
            # Normalize and check traversal
            member_name = info.filename.replace("\\", "/")
            if not member_name or member_name.startswith("/") or ":" in member_name.split("/")[0]:
                raise SecurityValidationError(f"Unsafe archive entry path detected: {info.filename}")
            if ".." in Path(member_name).parts:
                raise SecurityValidationError(f"Path traversal detected in archive entry: {info.filename}")

            # Reject symlinks (Unix mode 0o120000 stored in external_attr >> 16)
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode == 0o120000:
                raise SecurityValidationError(f"Symbolic links are not allowed in archives: {info.filename}")

            total_uncompressed += info.file_size
            if total_uncompressed > max_total_bytes:
                raise SecurityValidationError(
                    f"Extracted archive size exceeds limit of {max_total_bytes // (1024 * 1024)} MB."
                )

            target_path = (dest_resolved / member_name).resolve()
            if target_path != dest_resolved and dest_resolved not in target_path.parents:
                raise SecurityValidationError(f"Archive entry escapes destination directory: {info.filename}")

            if info.is_dir():
                target_path.mkdir(parents=True, exist_ok=True)
            else:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target_path, "wb") as dst:
                    shutil.copyfileobj(src, dst, length=65536)

    # Flatten single top-level wrapper folder if present
    entries = [e for e in dest_resolved.iterdir() if e.name != "__MACOSX"]
    if len(entries) == 1 and entries[0].is_dir():
        wrapper = entries[0]
        for child in list(wrapper.iterdir()):
            target = dest_resolved / child.name
            if target.exists():
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            shutil.move(str(child), str(target))
        wrapper.rmdir()

    return total_uncompressed


def sanitize_logs(text: str) -> str:
    """Redact potential API keys, bearer tokens, and secret env vars from logs."""
    if not text:
        return ""
    settings = get_settings()
    sanitized = text
    if settings.AI_API_KEY and len(settings.AI_API_KEY.strip()) > 4:
        sanitized = sanitized.replace(settings.AI_API_KEY.strip(), "[REDACTED_API_KEY]")

    patterns = [
        (r"(?i)(bearer\s+)[a-zA-Z0-9\-_\.]{12,}", r"\1[REDACTED]"),
        (r"(?i)((?:api_key|secret|token|password)\s*[=:]\s*)['\"]?[a-zA-Z0-9\-_\.]{8,}['\"]?", r"\1[REDACTED]"),
        (r"sk-[a-zA-Z0-9]{16,}", "[REDACTED_KEY]"),
        (r"AIza[0-9A-Za-z\-_]{20,}", "[REDACTED_KEY]"),
    ]
    for pattern, repl in patterns:
        sanitized = re.sub(pattern, repl, sanitized)
    return sanitized


def check_docker_status() -> Dict[str, Any]:
    """Check whether Docker CLI and Docker daemon are available."""
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return {
            "available": False,
            "cli_installed": False,
            "daemon_running": False,
            "version": None,
            "reason": "Docker CLI is not installed on this host. Untrusted repository execution is blocked.",
        }
    try:
        proc = subprocess.run(
            [docker_bin, "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if proc.returncode == 0:
            return {
                "available": True,
                "cli_installed": True,
                "daemon_running": True,
                "version": proc.stdout.strip() or "unknown",
                "reason": "Docker daemon is running and ready for isolated container execution.",
            }
        return {
            "available": False,
            "cli_installed": True,
            "daemon_running": False,
            "version": None,
            "reason": f"Docker CLI is installed, but daemon is not reachable: {proc.stderr.strip() or 'not running'}.",
        }
    except Exception as exc:
        return {
            "available": False,
            "cli_installed": True,
            "daemon_running": False,
            "version": None,
            "reason": f"Failed to probe Docker daemon: {exc}",
        }
