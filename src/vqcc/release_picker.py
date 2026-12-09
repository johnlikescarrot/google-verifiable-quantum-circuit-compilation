"""Pick the highest locally-verified archive out of GitHub Releases.

Why this is a module and not a shell loop
-----------------------------------------
Both `apex_submit.yml` (release fallback for the upload) and `dfth_feasibility.yml`
(incumbent archive for the warm start) need "the best archive this repository has
published". The shell version of that logic — `gh release list --json ...` piped through
`grep` and `python -c` — failed silently twice on Actions runners: once on a
`[ cond ] && break` returning 1 under `set -e`, and once on `gh release list` not
supporting `--json` in the runner's gh version.

This module does the same job against the documented REST API with `urllib`, so it has no
CLI-version dependency, no shell quoting, and can be unit-tested off-line:

* `list_release_candidates(token, repo)` — releases that carry a `submission.zip`
  (and, when asked, a `verification_summary.json`), newest first;
* `pick_best(candidates, ...)` — rank by the parsed `worst_salt_gm_score` from the
  summary, never by the tag name or the release title;
* `download_asset(url, dest, token)` — stream the chosen `submission.zip`.

Ranking is deliberately *fail-closed*: a candidate whose summary cannot be parsed is
skipped rather than assumed good, exactly like `vqcc.select_submission`.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from vqcc.verifier_runner import DEFAULT_SALTS

API_ROOT = "https://api.github.com"

#: The salts a summary must cover before its archive may be handed to a
#: submitter.  ``vqcc.arena_submit`` refuses anything narrower, so selecting a
#: narrower archive here produces a run that verifies, selects, downloads 151 MB
#: and then dies at the upload gate -- which is exactly what happened on
#: 2026-12-09 with a two-salt ``solve-*`` release.
REQUIRED_SALTS: tuple[str, ...] = tuple(DEFAULT_SALTS)


def summary_salts(summary: Mapping[str, Any]) -> tuple[str, ...]:
    """The salt set a verification summary reports (``salts_tested`` or ``salts``)."""
    raw = summary.get("salts_tested")
    if raw is None:
        raw = summary.get("salts")
    if raw is None:
        raw = summary.get("tested_salts")
    if raw is None:
        return ()
    if isinstance(raw, str):
        # Canonical parsing, identical to ``vqcc.build_submission``: the default
        # salt is the *empty string*, so filtering falsy parts would drop it and
        # make a four-salt summary look like a three-salt one.
        return tuple(part.strip() for part in raw.split(","))
    if isinstance(raw, (list, tuple)):
        return tuple(str(item) for item in raw)
    return ()


def covers_required_salts(
    summary: Mapping[str, Any],
    required: Sequence[str] = REQUIRED_SALTS,
) -> bool:
    """True when ``summary`` verified every salt the submitter demands."""
    if not required:
        return True
    return set(required) <= set(summary_salts(summary))


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    url: str
    size: int = 0


@dataclass(frozen=True)
class ReleaseCandidate:
    tag: str
    created_at: str
    assets: tuple[ReleaseAsset, ...]

    def asset(self, name: str) -> ReleaseAsset | None:
        for a in self.assets:
            if a.name == name:
                return a
        return None


def _request(url: str, token: str | None, *, accept: str = "application/vnd.github+json") -> Any:
    req = urllib.request.Request(url, headers={"Accept": accept})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "vqcc-release-picker")
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - fixed https host
        payload = resp.read()
    return json.loads(payload.decode("utf-8"))


def list_release_candidates(
    repo: str,
    token: str | None = None,
    *,
    limit: int = 100,
    require_summary: bool = True,
    fetch: Callable[[str], Any] | None = None,
) -> list[ReleaseCandidate]:
    """Return releases carrying a usable archive, newest first.

    ``fetch`` is injectable for tests; it receives a URL and returns decoded JSON.
    """
    getter = fetch or (lambda url: _request(url, token))
    raw = getter(f"{API_ROOT}/repos/{repo}/releases?per_page={min(100, max(1, limit))}")
    out: list[ReleaseCandidate] = []
    for rel in raw or []:
        assets = tuple(
            ReleaseAsset(
                name=str(a.get("name") or ""),
                url=str(a.get("url") or a.get("browser_download_url") or ""),
                size=int(a.get("size") or 0),
            )
            for a in (rel.get("assets") or [])
        )
        names = {a.name for a in assets}
        if "submission.zip" not in names:
            continue
        if require_summary and "verification_summary.json" not in names:
            continue
        out.append(
            ReleaseCandidate(
                tag=str(rel.get("tag_name") or ""),
                created_at=str(rel.get("created_at") or ""),
                assets=assets,
            )
        )
        if len(out) >= limit:
            break
    out.sort(key=lambda c: c.created_at, reverse=True)
    return out


def pick_best(
    candidates: Sequence[ReleaseCandidate],
    summaries: dict[str, dict[str, Any]],
    *,
    required_salts: Sequence[str] | None = None,
) -> tuple[ReleaseCandidate, float] | None:
    """Highest `worst_salt_gm_score`; skip any candidate without a parsed summary.

    ``required_salts`` drops summaries that did not verify every salt in the set
    -- a cheaper archive verified on two salts is not a better archive, it is an
    unsubmittable one -- and additionally demands ``all_salts_pass is True``,
    because salt coverage alone does not mean the verification passed.  Pass it
    (or use :func:`resolve_best_release`, which defaults to the full Stage-B set)
    wherever the pick can be uploaded; omit it only for a research ranking.
    """
    required = tuple(required_salts) if required_salts else ()
    best: tuple[ReleaseCandidate, float] | None = None
    for cand in candidates:
        summary = summaries.get(cand.tag)
        if not isinstance(summary, dict):
            continue
        if required:
            if summary.get("all_salts_pass") is not True:
                continue
            if not covers_required_salts(summary, required):
                continue
        try:
            gm = float(summary.get("worst_salt_gm_score"))
        except (TypeError, ValueError):
            continue
        if not gm > 0.0:
            continue
        if best is None or gm > best[1]:
            best = (cand, gm)
    return best


def download_asset(url: str, dest: Path, token: str | None = None) -> Path:
    """Stream a release asset to ``dest`` (works for API asset URLs)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"Accept": "application/octet-stream"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "vqcc-release-picker")
    with urllib.request.urlopen(req, timeout=300) as resp, dest.open("wb") as fh:  # noqa: S310
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            fh.write(chunk)
    return dest


def read_summary_asset(url: str, token: str | None = None) -> dict[str, Any]:
    """Fetch and parse a small JSON asset."""
    req = urllib.request.Request(url, headers={"Accept": "application/octet-stream"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    req.add_header("User-Agent", "vqcc-release-picker")
    with urllib.request.urlopen(req, timeout=120) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def resolve_best_release(
    repo: str,
    token: str | None = None,
    *,
    fetch: Callable[[str], Any] | None = None,
    read_json: Callable[[str], dict[str, Any]] | None = None,
    limit: int = 100,
    required_salts: Sequence[str] | None = REQUIRED_SALTS,
) -> tuple[ReleaseCandidate, float, dict[str, Any]] | None:
    """End-to-end: list, read every summary, rank, return the winner.

    By default only summaries covering :data:`REQUIRED_SALTS` are eligible, so a
    caller can never walk away with an archive the uploader will reject.  Pass
    ``required_salts=None`` (CLI: ``--allow-partial-salts``) for research use.
    """
    cands = list_release_candidates(repo, token, limit=limit, fetch=fetch)
    if not cands:
        return None
    reader = read_json or (lambda url: read_summary_asset(url, token))
    summaries: dict[str, dict[str, Any]] = {}
    for cand in cands:
        asset = cand.asset("verification_summary.json")
        if asset is None or not asset.url:
            continue
        try:
            summaries[cand.tag] = reader(asset.url)
        except (urllib.error.URLError, ValueError, OSError):
            continue
    best = pick_best(cands, summaries, required_salts=required_salts)
    if best is None:
        return None
    cand, gm = best
    return cand, gm, summaries[cand.tag]


def resolve_best_release_gh(
    repo: str,
    *,
    token: str | None = None,
    required_salts: Sequence[str] | None = REQUIRED_SALTS,
    limit: int = 100,
    runner: Callable[[Sequence[str]], None] | None = None,
    workdir: Path | str | None = None,
) -> tuple[ReleaseCandidate, float, dict[str, Any]] | None:
    """Same ranking as :func:`resolve_best_release`, with summaries via ``gh``.

    ``read_summary_asset`` follows the API's redirect to
    ``release-assets.githubusercontent.com`` itself.  On a runner that host is
    reached more reliably through the ``gh`` CLI, which carries the token and
    retries; this variant downloads each summary with ``gh release download``
    and then applies the *same* :func:`pick_best` gate, so the ranking cannot
    drift between transports.
    """
    import subprocess
    import tempfile

    cands = list_release_candidates(repo, token=token, limit=limit, fetch=None)
    if not cands:
        return None
    summaries: dict[str, dict[str, Any]] = {}
    base = Path(workdir) if workdir is not None else Path(tempfile.mkdtemp(prefix="vqcc-summaries-"))
    for cand in cands:
        if cand.asset("verification_summary.json") is None:
            continue
        target = base / cand.tag
        target.mkdir(parents=True, exist_ok=True)
        args = [
            "gh",
            "release",
            "download",
            cand.tag,
            "--pattern",
            "verification_summary.json",
            "--dir",
            str(target),
            "--clobber",
        ]
        try:
            if runner is not None:
                runner(args)
            else:
                proc = subprocess.run(args, capture_output=True, text=True, check=False)
                if proc.returncode != 0:
                    continue
            summaries[cand.tag] = json.loads(
                (target / "verification_summary.json").read_text(encoding="utf-8")
            )
        except (OSError, ValueError):
            continue
    best = pick_best(cands, summaries, required_salts=required_salts)
    if best is None:
        return None
    cand, gm = best
    return cand, gm, summaries[cand.tag]


def _main(argv: Iterable[str] | None = None) -> int:
    import argparse

    p = argparse.ArgumentParser(description="Resolve the best verified Release archive")
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    p.add_argument("--token", default=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
    p.add_argument("--dest", type=Path, default=Path("artifacts"))
    p.add_argument("--json-out", type=Path, default=None)
    p.add_argument(
        "--allow-partial-salts",
        action="store_true",
        help=(
            "Research escape hatch: accept a summary that does not cover all of "
            f"{list(REQUIRED_SALTS)!r}.  Such an archive cannot be submitted."
        ),
    )
    p.add_argument(
        "--transport",
        choices=("http", "gh"),
        default="http",
        help="how to fetch summaries and the archive (gh is more reliable on runners)",
    )
    args = p.parse_args(list(argv) if argv is not None else None)

    if not args.repo:
        raise SystemExit("--repo (or GITHUB_REPOSITORY) is required")
    required = None if args.allow_partial_salts else REQUIRED_SALTS
    if args.transport == "gh":
        resolved = resolve_best_release_gh(
            args.repo, token=args.token, required_salts=required
        )
    else:
        resolved = resolve_best_release(args.repo, args.token, required_salts=required)
    if resolved is None:
        print("no verified release candidate found")
        return 1
    cand, gm, summary = resolved
    args.dest.mkdir(parents=True, exist_ok=True)
    zip_asset = cand.asset("submission.zip")
    assert zip_asset is not None
    if args.transport == "gh":
        import subprocess

        # ``gh`` carries the token and follows the asset redirect itself; the
        # urllib path has to do both by hand and is the less reliable of the two
        # on a runner.
        proc = subprocess.run(
            [
                "gh",
                "release",
                "download",
                cand.tag,
                "--pattern",
                "submission.zip",
                "--dir",
                str(args.dest),
                "--clobber",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise SystemExit(f"gh release download failed: {proc.stderr.strip()[:400]}")
    else:
        download_asset(zip_asset.url, args.dest / "submission.zip", args.token)
    (args.dest / "verification_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    (args.dest / "selected_release.txt").write_text(f"{cand.tag}\n", encoding="utf-8")
    payload = {
        "tag": cand.tag,
        "created_at": cand.created_at,
        "worst_salt_gm_score": gm,
        "archive_bytes": zip_asset.size,
        "salts_tested": list(summary_salts(summary)),
        "required_salts": list(required) if required else None,
    }
    text = json.dumps(payload, indent=2)
    print(text)
    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
