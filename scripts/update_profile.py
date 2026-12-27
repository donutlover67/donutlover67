"""Fill in the "I'm currently ..." line in README.md from phrases.txt.

Uses the owner's most recently pushed public repo (any branch), skipping forks
and this profile repo. A repo with no phrases uses its GitHub description; a
repo with neither is skipped.
"""
import json
import os
import re
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPOT = re.compile(r"(<!--now-->).*?(<!--/now-->)", re.S)


def load_phrases(text):
    phrases, current = {}, None
    for line in map(str.strip, text.splitlines()):
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = phrases.setdefault(line[1:-1].strip().lower(), [])
        elif current is None:
            raise SystemExit(f"phrases.txt: put a [repo name] above this line: {line}")
        else:
            current.append(line)
    return phrases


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


def choose(repos, phrases, this_repo, week):
    repos = [
        r for r in repos
        if not r["private"] and not r["fork"] and r["pushed_at"]
        and r["full_name"].lower() != this_repo.lower()
    ]
    for repo in sorted(repos, key=lambda r: r["pushed_at"], reverse=True):
        options = phrases.get(repo["name"].lower())
        if options:
            return options[week % len(options)]
        description = " ".join((repo["description"] or "").split()).rstrip(".")
        if description:
            print(f"No phrases for {repo['name']}; using its GitHub description.")
            return f"working on a new project: {description}"
        print(f"Skipping {repo['name']}: no phrases and no GitHub description.")
    return None


def main():
    this_repo = os.environ["GITHUB_REPOSITORY"]
    phrases = load_phrases((ROOT / "phrases.txt").read_text(encoding="utf-8"))
    week = date.today().toordinal() // 7
    phrase = choose(fetch_repos(this_repo.split("/")[0]), phrases, this_repo, week)
    if phrase is None:
        print("Nothing to show; leaving README.md alone.")
        return
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    new, count = SPOT.subn(lambda m: m[1] + phrase + m[2], text, count=1)
    if not count:
        raise SystemExit("README.md is missing the <!--now--> and <!--/now--> markers.")
    readme.write_text(new, encoding="utf-8")
    print(f"I'm currently {phrase}")


if __name__ == "__main__":
    main()
