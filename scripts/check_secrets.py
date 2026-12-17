"""Scan Git's staged contents, never print credential values. Standard library only."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    re.compile(r"gsk_" + r"[A-Za-z0-9]{30,}"),
    re.compile(r"AIza" + r"[A-Za-z0-9_-]{30,}"),
    re.compile(r"gh[pousr]_" + r"[A-Za-z0-9]{30,}"),
    re.compile(r"github_pat_" + r"[A-Za-z0-9_]{30,}"),
    re.compile(r"sk-(?:proj-)?" + r"[A-Za-z0-9_-]{30,}"),
    re.compile(r"-----BEGIN " + r"(?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]


def known_local_secrets():
    values = []
    for file in ROOT.glob(".env*"):
        if file.name == ".env.example" or not file.is_file():
            continue
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            value = value.strip().strip("\"'")
            if sep and any(s in key.upper() for s in ("KEY", "SECRET", "TOKEN", "PASSWORD")) and len(value) >= 8:
                values.append(value)
    return values


def prohibited(path):
    p = Path(path)
    return (any(part in {"data", "logs", "venv", ".venv", "tmp", ".agents", ".codex"} for part in p.parts)
            or (p.name.startswith(".env") and p.name != ".env.example")
            or p.suffix.lower() in {".db", ".sqlite", ".pem", ".key", ".pfx", ".p12"}
            or p.name == "secrets.toml")


def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    known = known_local_secrets()
    findings = []
    count = 0
    if not any(paths):
        print("No staged files found; stage the intended files before scanning.")
        return True
    for path in filter(None, paths):
        count += 1
        if prohibited(path):
            findings.append((path, "private/runtime file"))
            continue
        raw = subprocess.check_output(["git", "show", ":" + path], cwd=ROOT)
        text = raw.decode("utf-8", errors="replace")
        if any(p.search(text) for p in PATTERNS) or any(s in text for s in known):
            findings.append((path, "possible credential (redacted)"))
    for path, reason in findings:
        print(f"BLOCKED: {path}: {reason}")
    print(f"Scanned {count} staged files; {len(findings)} findings.")
    return bool(findings)


if __name__ == "__main__":
    raise SystemExit(main())
