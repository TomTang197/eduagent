from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CJK_PATTERN = re.compile(r"[\u3400-\u9fff]")
ALLOWED_PARTS = {".git", "node_modules", "dist", "build", "__pycache__"}
ALLOWED_FILES = {"zh-CN.json", ".DS_Store"}
TEXT_SUFFIXES = {
    ".py",
    ".ts",
    ".vue",
    ".md",
    ".yml",
    ".yaml",
    ".json",
    ".toml",
    ".env",
    ".example",
    ".html",
    ".css",
    ".mjs",
    "",
}


def is_allowed(path: Path) -> bool:
    if any(part in ALLOWED_PARTS for part in path.parts):
        return True
    return path.name in ALLOWED_FILES


def main() -> int:
    violations: list[str] = []
    for path in ROOT.rglob("*"):
        if path.is_dir() or is_allowed(path):
            continue
        if path.suffix not in TEXT_SUFFIXES and path.name not in {"Makefile", ".gitignore"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if CJK_PATTERN.search(text):
            violations.append(str(path.relative_to(ROOT)))
    if violations:
        print("Non-English engineering text found:")
        for violation in violations:
            print(f"- {violation}")
        return 1
    print("English engineering asset check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
