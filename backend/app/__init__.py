import os
import shutil
from pathlib import Path


def _configure_git_executable() -> None:
    if shutil.which("git"):
        return
    candidates = [
        Path.home() / "AppData/Local/Microsoft/WinGet/Links/git.exe",
        Path("C:/Program Files/Git/cmd/git.exe"),
        Path("C:/Program Files/Git/bin/git.exe"),
    ]
    winget_pkgs = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_pkgs.exists():
        for pkg in winget_pkgs.glob("Git.MinGit*"):
            candidates.append(pkg / "cmd" / "git.exe")

    for cand in candidates:
        if cand.exists():
            os.environ["GIT_PYTHON_GIT_EXECUTABLE"] = str(cand)
            os.environ["PATH"] = f"{cand.parent}{os.pathsep}{os.environ.get('PATH', '')}"
            return

    os.environ.setdefault("GIT_PYTHON_REFRESH", "quiet")


_configure_git_executable()
