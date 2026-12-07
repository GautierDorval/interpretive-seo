"""Verify bilingual normative text against a version ledger and a trusted Git base."""
import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = "content/normative-history.json"
DEFINITION = "content/pages/definition.json"
HISTORIC = "c0a4d18ed34ea2325cb3b9b638febd659aea387a"
ROLES = ("formulation", "objects", "scope")
LANGUAGES = ("en", "fr")


def git(*args):
    return subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}", *args],
                                   cwd=ROOT, encoding="utf-8")


def at(ref, path):
    return git("show", f"{ref}:{path}")


def digest(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def fields(document, lang, historical=False):
    local = document[lang]
    if historical:
        # All five paragraph groups made up the published 0.5.0 definition.
        return {"summary": local["summary"], "sections": [s["paragraphs"] for s in local["sections"]]}
    sections = [s for s in local["sections"] if "normativeRole" in s]
    if tuple(s["normativeRole"] for s in sections) != ROLES:
        raise ValueError(f"{lang}: expected one ordered section for each of {ROLES}")
    result = {"summary": local["summary"]}
    for section in sections:
        texts = section["paragraphs"]
        if not texts or not all(isinstance(p, str) and p.strip() for p in texts):
            raise ValueError(f"{lang}: empty normative wording")
        result[section["normativeRole"]] = texts
    return result


def entry(document, historical=False):
    bilingual = {lang: fields(document, lang, historical) for lang in LANGUAGES}
    return {"recipe": "published-0.5" if historical else "bilingual-definition-v1",
            "sha256": {**{lang: digest(text) for lang, text in bilingual.items()}, "combined": digest(bilingual)}}


def version_number(value):
    if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value):
        raise ValueError(f"Invalid version: {value}")
    return tuple(map(int, value.split(".")))


def validate(current, document, ledger, changelog, prior, previous, old_changelog):
    if ledger.get("format") != 1 or set(ledger) != {"format", "versions"}:
        raise ValueError("Unknown normative ledger structure")
    history = ledger["versions"]
    if any(history.get(v) != record for v, record in prior.items()):
        raise ValueError("A previously registered definition disappeared or changed")
    if current not in history or history[current] != entry(document, current == "0.5.0"):
        raise ValueError("The definition does not match its registered version")
    new = set(history) - set(prior)
    if new != ({current} if current != previous else set()):
        raise ValueError("Register exactly the new current edition")
    if new and version_number(current) <= version_number(previous):
        raise ValueError("A new normative edition must advance the version")
    if new and history[current]["sha256"] == prior[previous]["sha256"]:
        raise ValueError("A documentary edit does not require a new concept version")
    heading = re.compile(r"^## v" + re.escape(current) + r" \S+ \d{4}-\d{2}-\d{2}\s*$", re.M)
    if len(heading.findall(changelog)) != 1:
        raise ValueError(f"Expected one dated changelog entry for {current}")
    first = re.search(r"^## v\d+\.", old_changelog, re.M)
    if first and old_changelog[first.start():].strip() not in changelog:
        raise ValueError("A previous changelog entry was rewritten")


def event_base():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        return event["pull_request"]["base"]["sha"]
    if event["before"] == "0" * 40 and event.get("created"):
        # A new branch has no previous tip. Compare with its fork point from the default branch.
        default = "refs/remotes/origin/" + event["repository"]["default_branch"]
        return git("merge-base", "HEAD", default).strip()
    return event["before"]


def verify(base):
    if not base or not re.fullmatch(r"[0-9a-f]{40}", base) or base == "0" * 40:
        raise ValueError("Provide a full, existing base commit")
    if git("rev-parse", "--is-shallow-repository").strip() != "false":
        raise ValueError("Full Git history is required")
    git("merge-base", "--is-ancestor", HISTORIC, base)
    git("merge-base", "--is-ancestor", base, "HEAD")
    historic = entry(json.loads(at(HISTORIC, DEFINITION)), True)
    previous = at(base, "VERSION").strip().removeprefix("v")
    if git("ls-tree", "--name-only", base, "--", LEDGER).strip():
        old = json.loads(at(base, LEDGER))
        if old["format"] != 1:
            raise ValueError("Unknown base ledger")
        prior = old["versions"]
    else:
        if previous != "0.5.0" or entry(json.loads(at(base, DEFINITION)), True) != historic:
            raise ValueError("Cannot bootstrap from an unregistered definition")
        prior = {"0.5.0": historic}
    if prior.get("0.5.0") != historic:
        raise ValueError("Published 0.5.0 differs from its frozen source")
    def read(name):
        return (ROOT / name).read_text(encoding="utf-8")
    current = read("VERSION").strip().removeprefix("v")
    validate(current, json.loads(read(DEFINITION)), json.loads(read(LEDGER)), read("CHANGELOG.md"),
             prior, previous, at(base, "CHANGELOG.md"))
    print(f"Normative ledger verified for {current} against {base}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--base")
    group.add_argument("--github-event", action="store_true")
    args = parser.parse_args()
    verify(event_base() if args.github_event else args.base)
