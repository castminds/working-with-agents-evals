"""Check the repository for content that should not be published.

Looks for access keys, tracking links, contact details, em dashes, emojis,
and broken local links. Access keys are also searched for in the git history.
Run from the repository root:
    python3 -m scripts.check_content
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_TYPES = {
    "", ".css", ".example", ".html", ".ini", ".js", ".json", ".md", ".py",
    ".svg", ".toml", ".txt", ".yaml",
}
# The Creative Commons and Inter licenses are standard texts, kept as issued.
SKIPPED_FILES = {"license-content", "OFL-inter.txt"}

SECRET_PATTERNS = {
    "access key": (
        r"\b(?:sk-|gsk_|gh[opsu]_|github_pat_|nfp_|AKIA|AIza|xox[abp]-)"
        r"[\w-]{12,}"
    ),
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY",
    "filled-in secret": (
        r"(?i)\b\w*(?:api_key|secret|token|password)[\"']?\s*[=:]\s*"
        r"[\"']?(?=[\w-]*\d)[\w-]{20,}"
    ),
}
STYLE_PATTERNS = {
    "em dash": r"\u2014|&mdash;|&#8212;",
    "emoji": r"[\u2600-\u27bf\U0001f000-\U0001faff]",
    "tracking link": r"[?&](?:utm_[a-z]+|fbclid|gclid|mc_eid)=",
    # Only domains reserved for examples are allowed.
    "email address": (
        r"[\w.+-]+@(?!(?:[\w-]+\.)?example(?:\.com)?\b)[\w-]+\.\w+"
    ),
    "phone number": r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b",
}
# The smiley in the README's opening line is the only emoji allowed.
README_OPENING = "Let's check! \U0001f60a**"
LINK = re.compile(r'(?:href|src)="([^"$]+)"|\]\(([^)]+)\)')


def run_git(*arguments):
    """Return the output of a git command."""
    return subprocess.run(
        ["git", *arguments], cwd=ROOT, check=True, capture_output=True,
        text=True, errors="replace",
    ).stdout


def is_checked(path):
    """Return whether a file holds text that this script should read."""
    # This file is left out because it contains the patterns themselves.
    is_this_file = path == Path(__file__).resolve()
    return (path.exists() and path.suffix in TEXT_TYPES
            and path.name not in SKIPPED_FILES and not is_this_file)


def list_text_files():
    """Return each text file git tracks or would add."""
    names = run_git(
        "ls-files", "--cached", "--others", "--exclude-standard"
    ).splitlines()
    paths = [ROOT / name for name in sorted(names)]
    return [path for path in paths if is_checked(path)]


def find_patterns(name, text, patterns):
    """Return a message for each unwanted pattern in some text."""
    return [
        f"{name}:{number}: {label}"
        for number, line in enumerate(text.splitlines(), start=1)
        for label, pattern in patterns.items()
        if re.search(pattern, line)
    ]


def find_file_problems(name, text):
    """Return a message for each unwanted pattern in one file."""
    if str(name) == "readme.md":
        text = text.replace(README_OPENING, "", 1)
    return find_patterns(name, text, SECRET_PATTERNS | STYLE_PATTERNS)


def find_broken_links(path, text):
    """Return a message for each local link with no matching file."""
    messages = []
    for match in LINK.finditer(text):
        # Keep only the file part of the link, without any section or query.
        target = (match[1] or match[2]).split("#")[0].split("?")[0]
        is_local = target and not re.match(r"[a-z]+:", target)
        if is_local and not (path.parent / target).exists():
            messages.append(f"{path.relative_to(ROOT)}: missing {target}")
    return messages


def find_history_secrets():
    """Return a message for each commit that adds something like a key."""
    messages = []
    for commit in run_git("rev-list", "--all").split():
        # Removed lines were already checked in the commit that added them.
        changes = run_git("show", "--format=%B", "--unified=0", commit)
        added = "\n".join(
            line for line in changes.splitlines() if not line.startswith("-")
        )
        messages += find_patterns(
            f"commit {commit[:7]}", added, SECRET_PATTERNS
        )
    return messages


def main():
    """Report every problem and return the number found."""
    # Check the files as they are now.
    problems = []
    for path in list_text_files():
        text = path.read_text(encoding="utf-8")
        problems += find_file_problems(path.relative_to(ROOT), text)
        if path.suffix in {".html", ".md"}:
            problems += find_broken_links(path, text)

    # A key that was deleted later can still be read in the history.
    problems += find_history_secrets()
    print("\n".join(problems) or "No problems found.")
    return len(problems)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
