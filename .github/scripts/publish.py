"""Publish only expected data files from a successful, current PR experiment."""
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

from src.report_generator import CHARTS, render

TRACE_FILES = ("metrics.json", "run_metadata.json", "monitoring.json", "comparison.csv")


def command(*args, data=None):
    return subprocess.check_output(args, input=data)


def api(endpoint, *options):
    return json.loads(command("gh", "api", endpoint, *options))


def find_pr(repo, run):
    linked = run["pull_requests"]
    if linked:
        pulls = [api(f"repos/{repo}/pulls/{p['number']}") for p in linked]
    else:
        owner = run["head_repository"]["owner"]["login"]
        pulls = api(f"repos/{repo}/pulls", "-X", "GET", "-f", "state=open",
                    "-f", f"head={owner}:{run['head_branch']}")
    return [p["number"] for p in pulls if p["state"] == "open"
            and p["head"]["sha"] == run["head_sha"] and p["base"]["repo"]["full_name"] == repo
            and p["head"]["repo"]["id"] == run["head_repository"]["id"]]


def read_artifact(repo, run):
    endpoint = f"repos/{repo}/actions/runs/{run['id']}/artifacts"
    artifacts = api(endpoint, "-X", "GET", "-f", "name=experiment-report")["artifacts"]
    current = max((a for a in artifacts if not a["expired"]), key=lambda a: a["id"])
    if current["size_in_bytes"] > 16_000_000:
        raise ValueError("Experiment artifact exceeds 16 MB")
    archive = command("gh", "api", f"repos/{repo}/actions/artifacts/{current['id']}/zip")
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        files = {}
        for name in [*TRACE_FILES, *CHARTS]:
            if name not in zipped.namelist() and name in ("run_metadata.json", "monitoring.json", "comparison.csv"):
                continue
            entry = zipped.getinfo(name)
            if entry.file_size > 4_000_000:
                raise ValueError(f"Oversized artifact member: {name}")
            files[name] = zipped.read(entry)
    return files


def publish_charts(files, number):
    # Publish only fixed filenames. No PR-controlled file is checked out or executed.
    entries = []
    for name, data in files.items():
        if name in CHARTS and not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Expected PNG data for {name}")
        if name.endswith(".json"):
            json.loads(data)
        blob = command("git", "hash-object", "-w", "--stdin", data=data).decode().strip()
        entries.append(f"100644 blob {blob}\t{name}\n")
    tree = command("git", "mktree", data="".join(entries).encode()).decode().strip()
    ref = f"refs/heads/cml-assets/pr-{number}"
    parents = []
    if command("git", "ls-remote", "origin", ref).strip():
        command("git", "fetch", "--depth=1", "origin", ref)
        parents = ["-p", "FETCH_HEAD"]
        if tree == command("git", "rev-parse", "FETCH_HEAD^{tree}").decode().strip():
            return command("git", "rev-parse", "FETCH_HEAD").decode().strip()
    sha = command("git", "commit-tree", tree, *parents, "-m", f"Charts for PR {number}").decode().strip()
    command("git", "push", "origin", f"{sha}:{ref}")
    return sha


def main():
    repo = os.environ["GITHUB_REPOSITORY"]
    run = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["workflow_run"]
    numbers = find_pr(repo, run)
    if not numbers:
        print("No open PR at this run's head revision.")
        return
    files = read_artifact(repo, run)
    result = json.loads(files["metrics.json"])
    for number in numbers:
        sha = publish_charts(files, number)
        root = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/blob/{sha}"
        report = render(result, root)
        report += f"\n[Experiment run for `{run['head_sha'][:8]}`]({run['html_url']})\n"
        if "run_metadata.json" in files:
            report += f"\n[Run metadata]({root}/run_metadata.json) · [Metrics]({root}/metrics.json) · [Monitoring]({root}/monitoring.json)\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "report.md")
            path.write_text(report)
            command("cml", "comment", "update", "--publish=false", f"--target=pr/{number}",
                    "--watermark-title=video-game-experiments", str(path))


if __name__ == "__main__":
    main()
