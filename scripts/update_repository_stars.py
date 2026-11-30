#!/usr/bin/env python3
"""Refresh repository star counts in a static page before deploying it."""

import argparse
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


STAR_SPAN = re.compile(
    r'(?P<opening><span\b[^>]*\bdata-repository-stars="'
    r'(?P<repository>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)"[^>]*>)'
    r'[^<]*(?P<closing></span>)'
)


def fetch_star_count(repository, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "brightest66-homepage-stars",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = "Bearer " + token

    request = Request("https://api.github.com/repos/" + repository, headers=headers)
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                count = json.load(response).get("stargazers_count")
            if type(count) is not int or count < 0:
                raise ValueError("Invalid GitHub star count for " + repository)
            return count
        except HTTPError as error:
            if error.code not in {500, 502, 503, 504} or attempt == 2:
                raise
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)


def update_page(path, token):
    source = path.read_text(encoding="utf-8")
    repositories = dict.fromkeys(match["repository"] for match in STAR_SPAN.finditer(source))
    if not repositories:
        raise ValueError("No repository star elements found in " + str(path))

    # Fetch and validate every count before changing the file. A failed fetch
    # fails the build, so Pages keeps the previous successful deployment.
    counts = {repository: fetch_star_count(repository, token) for repository in repositories}
    updated = STAR_SPAN.sub(
        lambda match: (
            match["opening"] + format(counts[match["repository"]], ",") + match["closing"]
        ),
        source,
    )
    path.write_text(updated, encoding="utf-8")
    for repository, count in counts.items():
        print(f"{repository}: {count} stars")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path, help="HTML file to update")
    args = parser.parse_args()
    update_page(args.page, os.environ.get("GH_TOKEN", ""))


if __name__ == "__main__":
    main()
