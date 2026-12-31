#!/usr/bin/env python3
"""Update a software factory that is already installed in a project.

Usage:
  update.py <project>                       show what would change; writes nothing
  update.py <project> --apply               write it
  update.py <project> --base <commit>       the commit it was installed from, when
                                            factory/source.json doesn't exist
  update.py <project> --resolved <path>...  after you merged a conflict by hand

Run it from a full clone of the reference repository: the version the project was
installed from is read from git history.

- The board and its server are the same in every project, so they are replaced.
- Scripts, the skill and the agents are merged three ways: the project's file, the
  version it came from and the new one. A file with conflicts is left as it is.
- config.json only gets prices for models it doesn't have.
- checks.sh, jobs/ and everything else are never touched.

Files it changes are first copied to factory/.update/<time>/.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
URL = "https://github.com/yunior8908/ai-agent-factory/tree/main/src/software-factory-claude-code-v2"
REPLACED = ["factory/dashboard.html", "factory/bin/serve"]
MERGED = [
    "factory/bin/job",
    "factory/bin/gate",
    "factory/bin/route",
    ".claude/skills/factory/SKILL.md",
    ".claude/agents/intake.md",
    ".claude/agents/spec-writer.md",
    ".claude/agents/builder.md",
    ".claude/agents/reviewer-code.md",
    ".claude/agents/reviewer-security.md",
    ".claude/agents/reviewer-ux.md",
    ".claude/agents/reviewer-ui.md",
    ".claude/agents/approver.md",
]
CONFIG = "factory/config.json"
RECORD = "factory/source.json"
PRICES = "prices_usd_per_mtok"
IDLE = {"merged", "rejected", "needs-info", "needs-approval", "needs-human", "ready"}


def die(msg):
    sys.exit(f"update: {msg}")


def git(*args):
    return subprocess.run(["git", *args], cwd=SOURCE, capture_output=True)


def full_commit(name):
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", name):
        die(f"{name!r} isn't a commit id")
    res = git("rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
    if res.returncode != 0:
        die(f"commit {name} isn't in this clone. Use a full clone of the reference repository, not a shallow one.")
    return res.stdout.decode().strip()


def at(commit, path):
    """A source file as it was at a commit, or None."""
    res = git("show", f"{commit}:./{path}")
    return res.stdout if res.returncode == 0 else None


def read(path):
    return path.read_bytes() if path.exists() else None


def merge(ours, base, theirs):
    """(merged bytes, clean?)"""
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for name, data in (("project", ours), ("installed-from", base), ("new", theirs)):
            files.append(Path(tmp) / name)
            files[-1].write_bytes(data)
        res = subprocess.run(
            ["git", "merge-file", "-p", "--diff3", "-L", "project", "-L", "installed from", "-L", "new", *files],
            capture_output=True)
    if res.returncode > 127:
        die(f"git merge-file failed: {res.stderr.decode().strip()}")
    return res.stdout, res.returncode == 0


def is_python(data):
    first = data.split(b"\n", 1)[0]
    return first.startswith(b"#!") and b"python" in first


def compiles(data, path):
    try:
        compile(data, path, "exec")
        return True
    except (SyntaxError, ValueError):
        return False


def plan_file(path, ours, base, new):
    """(what to do, new content or None, content with conflict markers or None)"""
    if new is None or ours == new:
        return "current", None, None
    if ours is None:
        if base is not None:
            return "skipped: this project removed it", None, None
        return "add", new, None
    if path in REPLACED:
        edited = base is None or ours != base
        return "replace" + (" (it differs from the installed version; a copy is kept)" if edited else ""), new, None
    if base == new:
        return "current", None, None
    if ours == base:
        return "replace", new, None
    merged, clean = merge(ours, base or b"", new)
    if clean and is_python(merged) and not compiles(merged, path):
        clean = False
    if clean:
        return ("merge", merged, None) if merged != ours else ("current", None, None)
    return "CONFLICT: left as it is", None, merged


def plan_config(ours, base, new):
    """(what to do, new content or None, notes)"""
    if ours is None:
        return "skipped: not found", None, []
    try:
        have = json.loads(ours)
    except ValueError as e:
        return f"skipped: not valid JSON ({e})", None, []
    want = json.loads(new)
    notes = []
    added = sorted(set(want) - set(have) - set(json.loads(base or b"{}")))
    if added:
        notes.append(f"{CONFIG}: new settings to consider: {', '.join(added)}")
    if not isinstance(have.get(PRICES), dict):
        return "skipped: no prices section", None, notes
    missing = {m: p for m, p in want[PRICES].items() if m not in have[PRICES]}
    if not missing:
        return "current", None, notes
    # Inserted as text, so the project's own formatting stays.
    lines = "".join(f"\n    {json.dumps(m)}: {json.dumps(p)}," for m, p in missing.items())
    text = re.sub(rf'("{PRICES}"\s*:\s*\{{)', lambda m: m.group(1) + lines, ours.decode(), count=1)
    names = ", ".join(missing)
    expected = {**have, PRICES: {**missing, **have[PRICES]}}
    try:
        ok = json.loads(text) == expected
    except ValueError:
        ok = False
    if not ok:
        return "skipped", None, notes + [f"{CONFIG}: add these prices by hand: {names}"]
    return f"add prices: {names}", text.encode(), notes


def running_jobs(project):
    jobs = []
    for path in sorted((project / "factory/jobs").glob("*/job.json")):
        try:
            stage = json.loads(path.read_text()).get("stage")
        except ValueError:
            stage = "unreadable"
        if stage not in IDLE:
            jobs.append(f"{path.parent.name} ({stage})")
    return jobs


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    if path.parent.name == "bin":
        mode |= 0o111
    tmp = path.with_name(path.name + ".update-tmp")
    tmp.write_bytes(data)
    tmp.chmod(mode)
    tmp.replace(path)


def load_record(project):
    path = project / RECORD
    if not path.exists():
        return None
    try:
        record = json.loads(path.read_text())
        return {"commit": record["commit"], "behind": dict(record.get("behind") or {})}
    except (ValueError, KeyError, TypeError):
        die(f"{path} isn't readable; fix it, or delete it and pass --base")


def save_record(project, commit, behind):
    record = {"source": URL, "commit": commit}
    if behind:
        record["behind"] = behind
    write(project / RECORD, (json.dumps(record, indent=2) + "\n").encode())


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--base", metavar="COMMIT")
    parser.add_argument("--resolved", nargs="+", metavar="PATH")
    args = parser.parse_args(argv)

    project = args.project.expanduser().resolve()
    if not (project / CONFIG).exists():
        die(f"no factory in {project}: {CONFIG} not found")
    if project == SOURCE:
        die("that's the reference itself, not a project")
    record = load_record(project)

    if args.resolved:
        behind = record["behind"] if record else {}
        unknown = [p for p in args.resolved if p not in behind]
        if unknown:
            die(f"no open conflict in: {', '.join(unknown)}. Open: {', '.join(behind) or 'none'}")
        for p in args.resolved:
            if re.search(rb"^(<{7}|>{7}) ", read(project / p) or b"", re.M):
                die(f"{p} still has conflict markers")
            del behind[p]
        save_record(project, record["commit"], behind)
        print(f"Still open: {', '.join(behind) or 'none'}")
        return 0

    if record and args.base:
        die(f"{RECORD} already says where this came from; leave out --base")
    if not record and not args.base:
        die(f"{project / RECORD} doesn't exist. Pass --base with the commit it was installed from "
            "(`git log -- .` in this folder lists them).")
    if git("status", "--porcelain", "--", ".").stdout.strip():
        die("this clone has uncommitted changes, so the new version has no commit to record")
    base_commit = full_commit(record["commit"] if record else args.base)
    behind = {p: full_commit(c) for p, c in record["behind"].items()} if record else {}
    head = full_commit(git("rev-parse", "HEAD").stdout.decode().strip())

    writes, conflicts, still_behind, rows = {}, {}, {}, []
    for path in REPLACED + MERGED:
        commit = behind.get(path, base_commit)
        what, data, marked = plan_file(path, read(project / path), at(commit, path), read(SOURCE / path))
        rows.append((path, what))
        if data is not None:
            writes[path] = data
        if marked is not None:
            conflicts[path] = marked
            still_behind[path] = commit
    what, data, notes = plan_config(read(project / CONFIG), at(base_commit, CONFIG), read(SOURCE / CONFIG))
    rows.append((CONFIG, what))
    if data is not None:
        writes[CONFIG] = data

    print(f"{project}\n{base_commit[:7]} → {head[:7]}\n")
    width = max(len(p) for p, _ in rows)
    for path, what in rows:
        print(f"  {path.ljust(width)}  {what}")
    for note in notes:
        print(f"\n{note}")
    busy = running_jobs(project)
    if busy:
        print(f"\nWarning: unfinished jobs: {', '.join(busy)}. Update when no /factory run is active.")

    if not args.apply:
        print("\nNothing written. Run again with --apply.")
        return 0

    if writes or conflicts:
        store = project / "factory/.update"
        kept = store / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        write(store / ".gitignore", b"*\n")
        for path in writes:
            old = read(project / path)
            if old is not None:
                write(kept / "before" / path, old)
        for path, marked in conflicts.items():
            write(kept / "conflicts" / path, marked)
        for path, data in writes.items():
            write(project / path, data)
        print(f"\nWrote {len(writes)} files. Previous versions: {kept / 'before'}")
    else:
        print("\nNothing to change.")
    save_record(project, head, still_behind)
    if conflicts:
        print(f"Conflicts with markers, to merge by hand: {kept / 'conflicts'}\n"
              f"Then: update.py {project} --resolved {' '.join(conflicts)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
