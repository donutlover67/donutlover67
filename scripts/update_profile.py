"""Fill in the "I'm currently ..." line in README.md with the latest repo's title.

Uses the owner's most recently pushed public repo (any branch), skipping forks
and this profile repo. The opening words come from openers.txt.
"""
import json
import os
import re
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPOT = re.compile(r"(<!--now-->).*?(<!--/now-->)", re.S)


def load_openers(text):
    lines = map(str.strip, text.splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def fetch_repos(owner):
    api = os.environ.get("GITHUB_API_URL", "https://api.github.com")
    request = urllib.request.Request(
        f"{api}/users/{owner}/repos?type=owner&sort=pushed&direction=desc&per_page=100",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def latest(repos, this_repo):
    repos = [
        r for r in repos
        if not r["private"] and not r["fork"] and r["pushed_at"]
        and r["full_name"].lower() != this_repo.lower()
    ]
    return max(repos, key=lambda r: r["pushed_at"], default=None)


def main():
    this_repo = os.environ["GITHUB_REPOSITORY"]
    openers = load_openers((ROOT / "openers.txt").read_text(encoding="utf-8"))
    if not openers:
        raise SystemExit("openers.txt needs at least one line, such as: working on")
    repo = latest(fetch_repos(this_repo.split("/")[0]), this_repo)
    if repo is None:
        print("No public repo to show; leaving README.md alone.")
        return
    opener = openers[date.today().toordinal() // 7 % len(openers)]
    line = f"{opener} [{repo['name']}]({repo['html_url']})"
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    new, count = SPOT.subn(lambda m: m[1] + line + m[2], text, count=1)
    if not count:
        raise SystemExit("README.md is missing the <!--now--> and <!--/now--> markers.")
    readme.write_text(new, encoding="utf-8")
    print(f"I'm currently {line}")


if __name__ == "__main__":
    main()
