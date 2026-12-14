#!/usr/bin/env python3
"""Rewrite the Credly badge section of README.md from Credly's public JSON feed.

Images are emitted as <img> tags with a fixed width and height. Credly's
/size/80x80/ URLs only exist for some badges and redirect to the 600px
original for the rest, so sizing has to be done in the markup.
"""
import html
import json
import os
import re
import sys
import urllib.request
from datetime import datetime

USER = os.environ["CREDLY_USER"]
README = os.environ.get("README_PATH", "README.md")
SIZE = 80
START = "<!--START_SECTION:badges-->"
END = "<!--END_SECTION:badges-->"
# Display order. A badge joins the first group with a word in its name;
# anything unmatched (training badges) goes last.
GROUPS = [("Professional", "Specialty"), ("Associate",), ("Practitioner",)]


def fetch_badges(user):
    badges, page = [], 1
    while True:
        req = urllib.request.Request(
            f"https://www.credly.com/users/{user}/badges.json?page={page}",
            headers={"Accept": "application/json", "User-Agent": "badge-readme"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
        badges += body["data"]
        if page >= body["metadata"]["total_pages"]:
            return badges
        page += 1


def sort_key(badge):
    name = badge["badge_template"]["name"]
    group = next(
        (rank for rank, words in enumerate(GROUPS) if any(w in name for w in words)),
        len(GROUPS),
    )
    return group, -datetime.fromisoformat(badge["issued_at"]).timestamp()


def render(badge):
    name = html.escape(badge["badge_template"]["name"])
    img = html.escape(badge["image_url"] or badge["badge_template"]["image_url"])
    return (
        f'<a href="https://www.credly.com/badges/{badge["id"]}">'
        f'<img src="{img}" alt="{name}" title="{name}" width="{SIZE}" height="{SIZE}">'
        "</a>"
    )


def main():
    badges = fetch_badges(USER)
    if not badges:
        # Never wipe the section because of an empty or broken response.
        sys.exit(f"No badges returned for Credly user {USER!r}")
    badges.sort(key=sort_key)

    with open(README, encoding="utf-8") as f:
        readme = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(readme):
        sys.exit(f"Badge markers not found in {README}")

    section = "\n".join([START, *map(render, badges), END])
    updated = pattern.sub(lambda _: section, readme)
    with open(README, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Wrote {len(badges)} badges; changed={updated != readme}")


if __name__ == "__main__":
    main()
