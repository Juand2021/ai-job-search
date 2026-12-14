#!/usr/bin/env python3
"""Keep the user's personal data out of git.

The public repository ships every profile file (CLAUDE.md, the job-application
skill files, the search queries and the four master CVs) as a template. On the
user's own computer those same paths hold the user's real data. This tool keeps
a copy of each personalized file in `personal/` (gitignored) and marks the
working-tree file `skip-worktree`, so `git add -A` / `git commit -a` never stage
it. A local pre-commit hook blocks any commit that still contains a private
phrase listed in `personal/frases-privadas.txt`.

Subcommands (run from anywhere inside the repo):

  estado              show, per profile file, whether it is the template or
                      personalized, whether git hides it, and whether
                      personal/ has a copy
  guardar             copy every personalized profile file into personal/ and
                      hide it from git (run after /setup or any profile edit)
  aplicar [--desde D] copy the files from D (default personal/) over the
                      templates and hide them from git (new computer, fresh
                      clone, or after `quitar`). With --desde, the files are
                      also copied into personal/
  quitar              save first, then un-hide and restore the templates, so
                      `git pull` / `git merge` can update them; run `aplicar`
                      afterwards
  revisar             install the pre-commit hook and scan every tracked file
                      for private phrases; exit 1 if any is found
  hook                (used by the pre-commit hook) scan the staged changes

Exit codes: 0 ok, 1 private data found or a step failed, 2 usage.
Standard library only.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

PROFILE_FILES = [
    "CLAUDE.md",
    ".claude/skills/job-application-assistant/01-candidate-profile.md",
    ".claude/skills/job-application-assistant/02-behavioral-profile.md",
    ".claude/skills/job-application-assistant/04-job-evaluation.md",
    ".claude/skills/job-application-assistant/05-cv-templates.md",
    ".claude/skills/job-application-assistant/06-cover-letter-templates.md",
    ".claude/skills/job-application-assistant/07-interview-prep.md",
    ".claude/skills/job-scraper/search-queries.md",
    "cv/main_example.tex",
    "cv/main_example_es.tex",
    "cv/main_example_swe.tex",
    "cv/main_example_swe_es.tex",
]
PERSONAL_DIR = "personal"
PHRASES_FILE = "frases-privadas.txt"
HOOK_MARKER = "# datos_personales.py pre-commit hook"
HOOK = f"""#!/bin/sh
{HOOK_MARKER}
# Blocks a commit that contains a phrase from personal/{PHRASES_FILE}.
if command -v python3 >/dev/null 2>&1 && python3 -c "" >/dev/null 2>&1; then
  exec python3 tools/datos_personales.py hook
fi
exec python tools/datos_personales.py hook
"""


def personal_rel(rel: str) -> str:
    """Where a profile file is kept inside personal/. `.claude/...` is stored as
    `claude/...`: a visible folder name, and one that tools refusing to write
    under `.claude` can still create."""
    return "claude/" + rel[len(".claude/"):] if rel.startswith(".claude/") else rel


def find_personal(base: Path, rel: str) -> Path:
    """The copy of `rel` under `base`, accepting the older `.claude/` layout."""
    preferred = base / personal_rel(rel)
    return preferred if preferred.is_file() or not (base / rel).is_file() else base / rel


def git(root: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def repo_root() -> Path:
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit("Run this inside the ai-job-search git repository.")
    return Path(out.stdout.strip())


def template_text(root: Path, rel: str) -> str | None:
    result = subprocess.run(
        ["git", "show", f"HEAD:{rel}"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    return result.stdout if result.returncode == 0 else None


def is_hidden(root: Path, rel: str) -> bool:
    out = git(root, "ls-files", "-v", "--", rel, check=False)
    return out.startswith("S ")


def set_hidden(root: Path, rel: str, hidden: bool) -> None:
    if not git(root, "ls-files", "--", rel, check=False).strip():
        return  # not tracked: git cannot pick it up anyway
    git(root, "update-index", "--skip-worktree" if hidden else "--no-skip-worktree", "--", rel)


def read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def personalized(root: Path, rel: str) -> bool:
    current = read(root / rel)
    return current is not None and current != template_text(root, rel)


def load_phrases(root: Path) -> list[str]:
    text = read(root / PERSONAL_DIR / PHRASES_FILE) or ""
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def cmd_estado(root: Path) -> int:
    personal = root / PERSONAL_DIR
    print(f"{'archivo':<70} {'contenido':<13} {'git lo ve':<10} copia en personal/")
    for rel in PROFILE_FILES:
        state = "personalizado" if personalized(root, rel) else "plantilla"
        seen = "no" if is_hidden(root, rel) else "SI"
        copy = "si" if find_personal(personal, rel).is_file() else "no"
        print(f"{rel:<70} {state:<13} {seen:<10} {copy}")
    phrases = load_phrases(root)
    print(f"\nfrases privadas vigiladas: {len(phrases)} (personal/{PHRASES_FILE})")
    hook = read(root / ".git" / "hooks" / "pre-commit") or ""
    print("hook pre-commit: " + ("instalado" if HOOK_MARKER in hook else "NO instalado (corre `revisar`)"))
    return 0


def cmd_guardar(root: Path) -> int:
    saved = 0
    for rel in PROFILE_FILES:
        if not personalized(root, rel):
            continue
        dest = root / PERSONAL_DIR / personal_rel(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / rel, dest)
        set_hidden(root, rel, True)
        saved += 1
        print(f"guardado: {rel}")
    print(f"{saved} archivo(s) personal(es) en {PERSONAL_DIR}/ y ocultos para git.")
    return 0


def cmd_aplicar(root: Path, source: Path | None) -> int:
    src = (source or root / PERSONAL_DIR).resolve()
    if not src.is_dir():
        print(f"No existe {src}. Copia tu carpeta personal/ en la raiz del repo, o corre /setup.", file=sys.stderr)
        return 1
    applied = 0
    for rel in PROFILE_FILES:
        origin = find_personal(src, rel)
        if not origin.is_file():
            continue
        shutil.copyfile(origin, root / rel)
        set_hidden(root, rel, True)
        if source is not None:
            dest = root / PERSONAL_DIR / personal_rel(rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if origin.resolve() != dest.resolve():
                shutil.copyfile(origin, dest)
        applied += 1
        print(f"aplicado: {rel}")
    if source is not None:
        extra = src / PHRASES_FILE
        dest = root / PERSONAL_DIR / PHRASES_FILE
        if extra.is_file() and extra.resolve() != dest.resolve():
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(extra, dest)
    install_hook(root)
    print(f"{applied} archivo(s) personal(es) aplicados y ocultos para git.")
    return 0


def cmd_quitar(root: Path) -> int:
    cmd_guardar(root)
    for rel in PROFILE_FILES:
        if template_text(root, rel) is None:
            continue
        if is_hidden(root, rel):
            set_hidden(root, rel, False)
        git(root, "checkout", "--", rel)
    print("Plantillas restauradas. Actualiza el repo y luego corre `aplicar`.")
    return 0


def install_hook(root: Path) -> None:
    hooks = Path(git(root, "rev-parse", "--git-path", "hooks").strip())
    if not hooks.is_absolute():
        hooks = root / hooks
    hooks.mkdir(parents=True, exist_ok=True)
    path = hooks / "pre-commit"
    existing = read(path)
    if existing and HOOK_MARKER not in existing:
        print(f"Ya hay un pre-commit propio en {path}; no lo reemplazo. Agrega: python3 tools/datos_personales.py hook")
        return
    path.write_text(HOOK, encoding="utf-8", newline="\n")
    path.chmod(0o755)


def find_phrases(text: str, phrases: list[str]) -> list[str]:
    low = text.lower()
    return [p for p in phrases if p.lower() in low]


def cmd_revisar(root: Path) -> int:
    install_hook(root)
    phrases = load_phrases(root)
    if not phrases:
        print(f"Aviso: personal/{PHRASES_FILE} esta vacio o no existe; agrega tu nombre, correo, telefono... (una frase por linea).")
    hits = []
    for rel in git(root, "ls-files", "-z").split("\0"):
        if not rel:
            continue
        # Check what git would commit: the index copy, not a hidden working-tree file.
        blob = subprocess.run(
            ["git", "show", f":{rel}"], cwd=root, capture_output=True
        ).stdout.decode("utf-8", errors="replace")
        for phrase in find_phrases(blob, phrases):
            hits.append((rel, phrase))
    for rel in PROFILE_FILES:
        if personalized(root, rel) and not is_hidden(root, rel):
            hits.append((rel, "archivo personalizado visible para git (corre `guardar`)"))
    for rel, phrase in hits:
        print(f"PRIVADO: {rel}: {phrase}")
    if hits:
        return 1
    print("OK: ningun archivo que git sube contiene tus frases privadas.")
    return 0


def cmd_hook(root: Path) -> int:
    phrases = load_phrases(root)
    staged = git(root, "diff", "--cached", "-U0", "--no-color", check=False)
    added = "\n".join(l[1:] for l in staged.splitlines() if l.startswith("+") and not l.startswith("+++"))
    names = git(root, "diff", "--cached", "--name-only", check=False).splitlines()
    problems = [f"frase privada: {p}" for p in find_phrases(added, phrases)]
    problems += [f"archivo de datos personales: {n}" for n in names if n.startswith(PERSONAL_DIR + "/")]
    if problems:
        print("Commit bloqueado por datos personales:", file=sys.stderr)
        for p in problems:
            print("  - " + p, file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("estado", "guardar", "quitar", "revisar", "hook"):
        sub.add_parser(name)
    ap = sub.add_parser("aplicar")
    ap.add_argument("--desde", type=Path, default=None)
    args = parser.parse_args(argv)
    root = repo_root()
    try:
        if args.cmd == "aplicar":
            return cmd_aplicar(root, args.desde)
        return {"estado": cmd_estado, "guardar": cmd_guardar, "quitar": cmd_quitar,
                "revisar": cmd_revisar, "hook": cmd_hook}[args.cmd](root)
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
