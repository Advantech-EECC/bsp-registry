#!/usr/bin/env python3
"""Write the one-page run summary for azure-pipelines.yml.

Reads the run's timeline through the Azure DevOps REST API (with
System.AccessToken), renders a markdown table of every preset in the build
matrix (result, duration, BitBake task and sstate statistics, deploy
outcome, failure-logs artifact) and attaches it to the run's Extensions tab
via ##vso[task.uploadsummary].

The statistics are the "bspstats" attachments the build jobs add with
build_stats.py. INDEX_URL is the artifact index URL printed by the
UpdateIndex job ('bsp deploy index'), shown when that job ran.

Rendering is a pure function (render) so it can be unit-tested.
"""

import datetime
import json
import os
import re
import sys
import urllib.request

ICON = {
    "succeeded": "✅ Succeeded",
    "succeededWithIssues": "⚠️ With issues",
    "failed": "❌ Failed",
    "canceled": "⏹️ Canceled",
    "skipped": "⏭️ Skipped",
    "abandoned": "⏹️ Abandoned",
}
NOT_RUN = "⏳ Not run"
# Attachment type written by build_stats.py.
STATS_ATTACHMENT = "bspstats"
ORDER = ["failed", "canceled", "abandoned", "notrun",
         "succeededWithIssues", "skipped", "succeeded"]


def _ts(value):
    if not value:
        return None
    return datetime.datetime.fromisoformat(value.rstrip("Z").split(".")[0])


def duration(record):
    start, end = _ts(record.get("startTime")), _ts(record.get("finishTime"))
    if not start or not end:
        return ""
    m, s = divmod(int((end - start).total_seconds()), 60)
    h, m = divmod(m, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m {s:02d}s"


def find_job(jobs, key):
    """Timeline job record of matrix leg *key* ("Build BSP <key>")."""
    for r in jobs:
        name, ident = r.get("name") or "", r.get("identifier") or ""
        if name == key or name.endswith(" " + key) or ident.endswith("." + key):
            return r
    return None


def _rank(result):
    return ORDER.index(result) if result in ORDER else 0


def pick_stats(items, preset, attempt):
    """Statistics of *preset* for job *attempt* from build_stats.py *items*.

    Falls back to the latest attempt that has any (a retried job may have
    failed before BitBake ran).
    """
    mine = [i for i in items if i.get("preset") == preset]
    exact = [i for i in mine if i.get("attempt") == attempt]
    if exact:
        return exact[-1]
    return max(mine, key=lambda i: i.get("attempt") or 0, default=None)


def _num(n):
    return f"{n:,}"


def tasks_cell(stats):
    """"run / attempted" BitBake tasks, plus failures."""
    if not stats or "tasks_attempted" not in stats:
        return ""
    cell = f"{_num(stats['tasks_run'])} / {_num(stats['tasks_attempted'])}"
    if stats.get("tasks_failed"):
        cell += f" ({stats['tasks_failed']} failed)"
    return cell


def sstate_cell(stats):
    """Sstate reuse: match % and wanted/missed objects."""
    if not stats or "sstate_match" not in stats:
        return ""
    return (f"{stats['sstate_match']}% "
            f"({_num(stats['sstate_missed'])} of {_num(stats['sstate_wanted'])} missed)")


def render(matrix, records, check_only, deploy, pull_request, overrides=(), target="",
           stats=(), index_url=""):
    """Markdown summary for *matrix* ({key: {"BSP_NAME": ...}}) and timeline *records*.

    *overrides* are the repo override specs the run was built with; *target*
    is the 'bsp build --target' override ("" = registry targets). *stats* are
    the build_stats.py records of the run, *index_url* the artifact index
    refreshed by the run ("" = not refreshed).
    """
    lines = ["# BSP build summary", ""]
    if not matrix:
        lines.append("No presets were selected or matrix generation failed; "
                     "see the *Discover BSP Variants* job.")
        return "\n".join(lines) + "\n"

    jobs = [r for r in records if r.get("type") == "Job"]
    tasks = [r for r in records if r.get("type") == "Task"]

    rows, counts, totals_tasks = [], {}, [0, 0]
    for key, val in matrix.items():
        preset = val.get("BSP_NAME", key)
        rec = find_job(jobs, key) or {}
        result = rec.get("result") or "notrun"
        counts[result] = counts.get(result, 0) + 1
        dep = ""
        if deploy and rec:
            task = next((t for t in tasks if t.get("parentId") == rec.get("id")
                         and t.get("name") == "Deploy artifacts"), {})
            dep = ICON.get(task.get("result") or "", "—")
        logs = f"`failure-logs-{preset}-{rec.get('attempt', 1)}`" if result == "failed" else ""
        st = pick_stats(stats, preset, rec.get("attempt", 1)) if rec else None
        if st and "tasks_attempted" in st:
            totals_tasks[0] += st["tasks_run"]
            totals_tasks[1] += st["tasks_attempted"]
        rows.append((_rank(result), preset, ICON.get(result, NOT_RUN), duration(rec),
                     tasks_cell(st), sstate_cell(st), dep, logs))
    rows.sort()

    mode = "Check only (`bsp build --checkout`)" if check_only else "Full build"
    if pull_request:
        mode += ", pull request"
    totals = ", ".join(
        f"{n} {ICON.get(k, NOT_RUN).split(' ', 1)[1].lower()}"
        for k, n in sorted(counts.items(), key=lambda kv: _rank(kv[0])))
    lines += [f"**Mode:** {mode}  ",
              f"**Deploy:** {'on' if deploy else 'off'}  ",
              *([f"**Repo overrides:** {', '.join(f'`{o}`' for o in overrides)}  "]
                if overrides else []),
              *([f"**Build target:** `{target}`  "] if target and not check_only else []),
              *([f"**Artifact index:** [{index_url}]({index_url})  "] if index_url else []),
              *([f"**BitBake tasks:** {_num(totals_tasks[0])} run of "
                 f"{_num(totals_tasks[1])} (the rest were reused: sstate or up to date)  "]
                if totals_tasks[1] else []),
              f"**Presets:** {totals}",
              ""]

    with_stats = any(r[4] or r[5] for r in rows)
    head = (["Preset", "Result", "Duration"]
            + (["Tasks run / total", "Sstate reuse"] if with_stats else [])
            + (["Deploy"] if deploy else []) + ["Failure logs artifact"])
    lines += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for _, preset, res, dur, tasks, sstate, dep, logs in rows:
        cells = ([f"`{preset}`", res, dur] + ([tasks, sstate] if with_stats else [])
                 + ([dep] if deploy else []) + [logs])
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def clean_url(url):
    """*url* without query/fragment (never publish a SAS token), or ""."""
    url = (url or "").strip()
    if url.startswith("$(") or not re.match(r"https?://", url):
        return ""
    return re.split(r"[?#]", url, 1)[0]


def _get(env, url):
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {env.get('SYSTEM_ACCESSTOKEN', '')}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def _build_api(env, path):
    return (f"{env['SYSTEM_COLLECTIONURI']}{env['SYSTEM_TEAMPROJECT']}"
            f"/_apis/build/builds/{env['BUILD_BUILDID']}/{path}?api-version=7.1")


def fetch_timeline(env):
    return json.loads(_get(env, _build_api(env, "timeline"))).get("records") or []


def fetch_stats(env):
    """build_stats.py records attached to this run (see build_stats.py)."""
    listing = json.loads(_get(env, _build_api(env, f"attachments/{STATS_ATTACHMENT}")))
    items = []
    for att in listing.get("value") or []:
        href = ((att.get("_links") or {}).get("self") or {}).get("href")
        if not href:
            continue
        try:
            item = json.loads(_get(env, href))
        except ValueError:
            continue
        if isinstance(item, dict) and item.get("preset"):
            items.append(item)
    return items


def main():
    env = os.environ
    pull_request = env.get("BUILD_REASON") == "PullRequest"
    check_only = env.get("CHECK_ONLY") == "True" or pull_request
    deploy = env.get("DEPLOY") == "True" and not check_only

    try:
        matrix = json.loads(env.get("BSP_MATRIX") or "{}")
    except ValueError:
        matrix = {}

    records, stats = [], []
    if matrix:
        try:
            records = fetch_timeline(env)
        except Exception as exc:  # summary must never fail the run
            print(f"##vso[task.logissue type=warning]Could not read run timeline: {exc}")
        if not check_only:
            try:
                stats = fetch_stats(env)
            except Exception as exc:  # noqa: BLE001 - statistics are optional
                print(f"##vso[task.logissue type=warning]Could not read build statistics: {exc}")

    overrides = [o for o in re.split(r"[\s,]+", env.get("REPO_OVERRIDES") or "") if o]
    target = (env.get("BSP_TARGET") or "").strip()
    index_url = clean_url(env.get("INDEX_URL")) if deploy else ""
    text = render(matrix, records, check_only, deploy, pull_request, overrides, target,
                  stats, index_url)
    out = os.path.join(env.get("AGENT_TEMPDIRECTORY", "."), "bsp-summary.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    print(f"##vso[task.uploadsummary]{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
