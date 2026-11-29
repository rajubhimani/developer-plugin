"""Run the paid evals only where a change calls for it, and remember what passed.

Each case in evals/ runs real Claude sessions, so running everything after every edit is wasteful and
running nothing misses regressions. This keeps evals/record.json: for each case, what it was tested
against and how it did.

    python3 scripts/evals.py status          what needs a run, and why (free)
    python3 scripts/evals.py run             run only those cases (costs money)
    python3 scripts/evals.py run --all       run every case in full
    python3 scripts/evals.py run --case 'lang-*'
    python3 scripts/evals.py gate            exit 1 unless every case passed for the current files (free)

A case needs a full run (three runs) when its own files, the skill or agent it checks, or that skill's
files changed. When only another skill's description changed, the shared skill list moved, so one run
is enough; if that one run fails, the case is run in full. A case passes with two of three runs; a case
tagged `critical` must pass every run.

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORD = "evals/record.json"
FULL_RUNS = 3
RETRY_RUNS = 6  # a case that failed must do better over more runs, so one lucky retry cannot clear it
LIMIT_MARKERS = ("usage limit", "hour limit", "weekly limit", "rate limit", "hit your limit", "connection error")


def cases(root: Path = ROOT) -> list[Path]:
    """Return every eval case folder."""
    return sorted(p for p in (root / "evals").iterdir() if (p / "prompt.md").is_file())


def header(path: Path) -> str:
    """Return the front matter of a markdown file."""
    match = re.match(r"^---\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
    return match.group(1) if match else ""


def tags(case: Path) -> set[str]:
    """Return a case's tags."""
    match = re.search(r"(?m)^tags: \[(.*)\]$", header(case / "prompt.md"))
    return {t.strip() for t in match.group(1).split(",") if t.strip()} if match else set()


def grader_matches(case: Path, tool: str) -> list[str]:
    """Return the input_match values of a case's tool_used graders for one tool."""
    found = []
    for grader in sorted((case / "graders").glob("*.md")):
        head = header(grader)
        if re.search(rf"(?m)^tool: {tool}$", head) and (match := re.search(r"(?m)^input_match: (\S+)$", head)):
            found.append(match.group(1))
    return found


def dependencies(case: Path, root: Path = ROOT) -> list[Path]:
    """Return the files whose change calls for a full run of this case."""
    files = [p for p in sorted(case.rglob("*")) if p.is_file()]
    for name in grader_matches(case, "Skill"):
        folder = root / "skills" / name
        if name == "languages":  # only the language this case is about, when the name says which
            files.append(folder / "SKILL.md")
            files.append(root / "skills" / "coding-standards" / "SKILL.md")
            refs = sorted(p for p in (folder / "references").iterdir() if p.is_dir())
            wanted = [r for r in refs if case.name in (f"lang-{r.name}",) or case.name.startswith(f"{r.name}-")]
            for ref in wanted or refs:
                files += [p for p in sorted(ref.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
        elif folder.is_dir():
            files += [p for p in sorted(folder.rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for match in grader_matches(case, "Read"):  # an agent case may check only that a guide was read
        guide = re.match(r"languages/references/([a-z-]+)/", match)
        if guide:
            files.append(root / "skills" / "languages" / "SKILL.md")
            files += sorted((root / "skills" / "languages" / "references" / guide[1]).glob("*.md"))
    for match in grader_matches(case, "Agent"):
        agent = root / "claude-agents" / f"{match}.md"
        if agent.is_file():
            files.append(agent)
    return [f for f in files if f.is_file()]


def digest(parts: list[str]) -> str:
    """Return a short stable hash of some strings."""
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()[:16]


def fingerprint(case: Path, root: Path = ROOT) -> str:
    """Hash the files a case depends on (line endings ignored)."""
    return digest([f"{f.relative_to(root).as_posix()}\n{f.read_text(encoding='utf-8', errors='replace')}"
                   for f in dependencies(case, root)])


def listing(root: Path = ROOT) -> str:
    """Hash what every session sees (names, descriptions, start-up hook); a change can move which skill is picked."""
    lines = [f"{name} {path.read_text(encoding='utf-8')}" for name in ("hooks/hooks.json", "scripts/session_note.py")
             if (path := root / name).is_file()]
    for path in sorted([*(root / "skills").glob("*/SKILL.md"), *(root / "claude-agents").glob("*.md")]):
        head = header(path)
        description = re.search(r"(?m)^description: (.*)$", head)
        lines.append(f"{path.relative_to(root).as_posix()} {description.group(1) if description else ''}")
    return digest(lines)


def load(root: Path = ROOT) -> dict:
    """Read the record."""
    try:
        return json.loads((root / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(record: dict, root: Path = ROOT) -> None:
    """Write the record, sorted so diffs stay small."""
    (root / RECORD).write_text(json.dumps(record, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def enough(case: Path, passed: int, runs: int) -> bool:
    """True when this many passing runs is a pass for the case."""
    if runs <= 0:
        return False
    return passed == runs if "critical" in tags(case) else passed * 3 >= runs * 2


def state(case: Path, record: dict, root: Path = ROOT) -> str:
    """Return ok, new, changed, failed or listing for one case."""
    entry = record.get(case.name)
    if entry is None:
        return "new"
    if entry.get("fingerprint") != fingerprint(case, root):
        return "changed"
    if not enough(case, entry.get("passed", 0), entry.get("runs", 0)):
        return "failed"
    if entry.get("runs", 0) < FULL_RUNS:
        return "partial"
    return "ok" if entry.get("listing") == listing(root) else "listing"


def plan(root: Path = ROOT) -> list[tuple[Path, str, int]]:
    """Return (case, state, runs needed) for every case that needs a run."""
    record = load(root)
    out = []
    for case in cases(root):
        why = state(case, record, root)
        if why != "ok":
            out.append((case, why, {"listing": 1, "failed": RETRY_RUNS}.get(why, FULL_RUNS)))
    return out


def run_case(case: Path, runs: int, root: Path = ROOT) -> dict:
    """Run one case with claude and return passed, runs, cost, failures and whether to stop."""
    out = Path(tempfile.mkdtemp(prefix="eval-"))
    try:
        done = subprocess.run(
            [shutil.which("claude") or "claude", "plugin", "eval", ".", "--case", case.name, "--trust-plugin",
             "--runs", str(runs), "--threshold", "0", "-j", str(runs), "--ablation", "none", "--no-publish", "--keep-temp",
             "--output-dir", str(out)], cwd=root, capture_output=True, text=True, check=False, timeout=900)
        result = json.loads((out / "aggregate-result.json").read_text(encoding="utf-8"))
        got = summarise(result)
        if got["failed"] or got["stop"]:
            keep(case.name, result, root)
        discard(result)
        return got
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        detail = done.stderr[-300:] if "done" in locals() else str(exc)
        return {"passed": 0, "runs": 0, "cost": 0.0, "failed": [], "stop": True, "error": detail or str(exc)}
    finally:
        shutil.rmtree(out, ignore_errors=True)


def traces(result: dict) -> list[Path]:
    """Return the trace files a result names."""
    return [Path(r["tracePath"]) for c in result.get("cases", []) for r in c.get("arms", {}).get("with", []) if r.get("tracePath")]


def keep(name: str, result: dict, root: Path = ROOT) -> Path:
    """Save a failed case's result and traces under evals/results/failures/ so the cause can be read later."""
    folder = root / "evals" / "results" / "failures" / f"{name}-{dt.datetime.now():%Y%m%dT%H%M%S%f}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "result.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    for number, trace in enumerate(traces(result), 1):
        if trace.is_file():
            shutil.copyfile(trace, folder / f"run-{number}.jsonl")
    print(f"      kept for diagnosis: {folder.relative_to(root).as_posix()}", flush=True)
    return folder


def discard(result: dict) -> None:
    """Remove the temporary folders kept for the traces (only ones claude's eval made)."""
    for trace in traces(result):
        folder = trace.parent.parent
        if folder.name.startswith("e-") and folder.parent.resolve() == Path("/tmp").resolve():
            for path in [folder, *folder.rglob("*")]:
                try:
                    path.chmod(path.stat().st_mode | 0o700)
                except OSError:
                    pass
            shutil.rmtree(folder, ignore_errors=True)


def summarise(result: dict) -> dict:
    """Reduce an aggregate result; a run passes when it has no error and every grader passed."""
    passed = counted = 0
    cost, failed, error = 0.0, set(), ""
    for case in result.get("cases", []):
        for run in case.get("arms", {}).get("with", []):
            cost += run.get("costUsd") or 0.0
            problem = str(run.get("error") or "")
            if any(marker in problem.lower() for marker in LIMIT_MARKERS):
                error = problem  # says nothing about the skill: do not count this run
                continue
            counted += 1
            bad = [g["name"] for g in run.get("graders", []) if not g.get("passed")]
            failed.update(bad or ([problem[:80]] if problem else []))
            passed += not bad and not problem
    return {"passed": passed, "runs": counted, "cost": cost, "failed": sorted(failed), "stop": bool(error), "error": error}


def run(selected: list[tuple[Path, int]], max_cost: float, jobs: int, root: Path = ROOT, runner=run_case,
        retry: bool = True) -> int:
    """Run the cases, record each result, and stop at the cost limit or a usage limit."""
    record, now = load(root), listing(root)
    spent, problems, left = 0.0, [], list(selected)

    def one(item: tuple[Path, int]) -> tuple[Path, int, dict]:
        case, runs = item
        got = runner(case, runs, root)
        if not got["stop"] and retry and runs < FULL_RUNS and got["passed"] < got["runs"]:  # one miss may be noise
            more = runner(case, RETRY_RUNS if "critical" in tags(case) else FULL_RUNS, root)
            more["cost"] += got["cost"]
            return case, more["runs"] or FULL_RUNS, more
        return case, runs, got

    while left:
        if spent >= max_cost:
            problems.append(f"stopped at the cost limit (${max_cost:.2f}); {len(left)} cases not run")
            break
        batch, left = left[:jobs], left[jobs:]
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            results = list(pool.map(one, batch))
        stop = ""
        for case, asked, got in results:
            spent += got["cost"]
            if got["stop"]:
                stop = got["error"] or "a run could not be completed"
                continue
            previous = record.get(case.name, {})
            same = previous.get("fingerprint") == fingerprint(case, root)
            entry = {"fingerprint": fingerprint(case, root), "listing": now, "passed": got["passed"],
                     "runs": got["runs"], "date": dt.date.today().isoformat()}
            if asked < FULL_RUNS and same and got["passed"] == got["runs"]:  # a smoke run keeps the full result
                entry.update(passed=previous.get("passed", got["passed"]), runs=previous.get("runs", got["runs"]))
            record[case.name] = entry
            good = enough(case, got["passed"], got["runs"])
            print(f"{'pass' if good else 'FAIL'}  {case.name:34} {got['passed']}/{got['runs']}  ${got['cost']:.2f}"
                  + (f"  missed: {', '.join(got['failed'])}" if got["failed"] else ""), flush=True)
            if not good:
                problems.append(f"{case.name} passed {got['passed']} of {got['runs']}")
        save(record, root)
        if stop:
            problems.append(f"stopped: {stop[:200]}. Run again later; finished cases are recorded")
            break
    print(f"spent about ${spent:.2f}")
    for line in problems:
        print("FAIL", line)
    return 1 if problems else 0


def main(argv: list[str]) -> int:
    """Run the chosen command."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("status", "run", "gate"))
    parser.add_argument("--all", action="store_true", help="run every case in full")
    parser.add_argument("--case", help="run the cases whose name matches this pattern, in full")
    parser.add_argument("--runs", type=int, help="runs per case, for a quick first look (fewer than 3 never counts as a pass)")
    parser.add_argument("--max-cost", type=float, default=10.0, help="stop after about this many dollars")
    parser.add_argument("--jobs", type=int, default=3, help="cases run at once")
    args = parser.parse_args(argv)
    pending = plan()
    if args.command == "run":
        if args.all or args.case:
            chosen = [(c, FULL_RUNS) for c in cases() if args.all or fnmatch.fnmatch(c.name, args.case)]
        else:
            chosen = [(c, runs) for c, _, runs in pending]
        if not chosen:
            print("nothing to run: every case has passed for the current files")
            return 0
        if args.runs:
            chosen = [(c, args.runs) for c, _ in chosen]
        print(f"{len(chosen)} cases, {sum(r for _, r in chosen)} sessions, roughly ${sum(r for _, r in chosen) * 0.14:.2f}")
        return run(chosen, args.max_cost, args.jobs, retry=not args.runs)
    for case, why, runs in pending:
        print(f"{why:8} {case.name}  ({runs} run{'s' if runs > 1 else ''})")
    sessions = sum(r for _, _, r in pending)
    print(f"{len(pending)} of {len(cases())} cases need a run: {sessions} sessions, roughly ${sessions * 0.14:.2f}")
    if args.command == "gate" and pending:
        print("FAIL run `make evals` before releasing (or release with SKIP_EVALS=\"reason\")")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
