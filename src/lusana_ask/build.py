"""Build a live answer sheet page from a questions file.

Usage:
    ask-build questions.json -o out/index.html
    ask-build questions.json --check        # validate only
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from importlib import resources
from pathlib import Path

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
TYPES = {"text", "choice", "multi"}
LANG_RE = re.compile(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$")
# Every piece of fixed text on the page. A sheet can replace any of them with
# "labels" to show the page in another language.
LABELS = {
    "answered", "sectionCount", "loading", "notConnected", "allSaved", "lastSaved", "unsavedOne", "unsavedMany",
    "saving", "saveAll", "copy", "copied", "copyFailed", "save", "notAnswered", "saved", "by",
    "someone", "unsaved", "newerSaved", "choose", "placeholder", "noAnswer", "intro", "footer",
    "answerBy", "savingOff", "slow", "loadFailed", "saveFailed", "speak", "stop", "listening",
    "micOff", "addFile", "uploading", "uploadFailed", "remove", "files",
}


class SheetError(ValueError):
    """The questions file is not valid."""


def validate(sheet: dict) -> list[str]:
    """Return a list of problems. An empty list means the sheet is valid."""
    problems: list[str] = []
    if not isinstance(sheet, dict):
        return ["The file must hold one JSON object."]
    if not str(sheet.get("title", "")).strip():
        problems.append("Add a title.")
    for key in ("intro", "footer", "due"):
        if key in sheet and not isinstance(sheet[key], str):
            problems.append(f"'{key}' must be text.")
    if "voice" in sheet and not isinstance(sheet["voice"], bool):
        problems.append("'voice' must be true or false.")
    lang = sheet.get("lang", "en")
    if not isinstance(lang, str) or not LANG_RE.match(lang):
        problems.append(f"'lang' must be a language code such as en, af, zu or pt-BR, not '{lang}'.")
    labels = sheet.get("labels", {})
    if not isinstance(labels, dict):
        problems.append("'labels' must be an object of text replacements.")
    else:
        for key, value in labels.items():
            if key not in LABELS:
                problems.append(f"Unknown label '{key}'. Known labels: {', '.join(sorted(LABELS))}.")
            elif not isinstance(value, str) or not value.strip():
                problems.append(f"Label '{key}' must be non-empty text.")
    sections = sheet.get("sections")
    if not isinstance(sections, list) or not sections:
        return problems + ["Add at least one section."]

    seen_sections: set[str] = set()
    seen_questions: set[str] = set()
    for si, sec in enumerate(sections, 1):
        where = f"Section {si}"
        sid = str(sec.get("id", ""))
        if not ID_RE.match(sid):
            problems.append(f"{where}: id '{sid}' must be 1-40 lowercase letters, digits, - or _.")
        elif sid in seen_sections:
            problems.append(f"{where}: id '{sid}' is used twice.")
        seen_sections.add(sid)
        if not str(sec.get("title", "")).strip():
            problems.append(f"{where}: add a title.")
        color = sec.get("color")
        if color is not None and not COLOR_RE.match(str(color)):
            problems.append(f"{where}: color '{color}' must look like #c2502e.")
        questions = sec.get("questions")
        if not isinstance(questions, list) or not questions:
            problems.append(f"{where}: add at least one question.")
            continue
        for qi, q in enumerate(questions, 1):
            qwhere = f"{where}, question {qi}"
            qid = str(q.get("id", ""))
            if not ID_RE.match(qid):
                problems.append(f"{qwhere}: id '{qid}' must be 1-40 lowercase letters, digits, - or _.")
            elif qid in seen_questions:
                problems.append(f"{qwhere}: id '{qid}' is used twice. Answers are saved by id, so ids must be unique.")
            seen_questions.add(qid)
            if not str(q.get("text", "")).strip():
                problems.append(f"{qwhere}: add the question text.")
            if "attach" in q and not isinstance(q["attach"], bool):
                problems.append(f"{qwhere}: 'attach' must be true or false.")
            qtype = q.get("type", "text")
            if qtype not in TYPES:
                problems.append(f"{qwhere}: type '{qtype}' must be text, choice or multi.")
            if qtype in {"choice", "multi"}:
                opts = [o for o in q.get("options", []) if str(o).strip()]
                if len(opts) < 2:
                    problems.append(f"{qwhere}: a {qtype} question needs at least two options.")
                if len(set(opts)) != len(opts):
                    problems.append(f"{qwhere}: options must not repeat.")
    return problems


def render(sheet: dict, template: str | None = None) -> str:
    """Return the finished page for a valid sheet."""
    problems = validate(sheet)
    if problems:
        raise SheetError("\n".join(problems))
    if template is None:
        template = resources.files("lusana_ask").joinpath("template.html").read_text(encoding="utf-8")
    # JSON inside a <script> tag: escape "<" so text such as "</script>" cannot end the tag.
    data = json.dumps(sheet, ensure_ascii=False).replace("<", "\\u003c")
    page = template.replace("{{SHEET_JSON}}", data, 1)
    page = page.replace("{{TITLE}}", html.escape(str(sheet["title"])), 1)
    page = page.replace("{{LANG}}", html.escape(str(sheet.get("lang", "en"))), 1)
    return page


def capabilities(sheet: dict) -> dict:
    """The artifact capabilities a published sheet should declare."""
    caps: dict = {"db": {}, "user": {"scopes": ["profile"]}}
    questions = [q for s in sheet["sections"] for q in s["questions"]]
    if sheet.get("voice", True) and any(q.get("type", "text") == "text" for q in questions):
        caps["dictation"] = {}
    if any(q.get("attach") for q in questions):
        caps["assets"] = {"upload": "interact"}
    return caps


def question_ids(sheet: dict) -> list[str]:
    return [q["id"] for s in sheet["sections"] for q in s["questions"]]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ask-build", description="Build a Lusana Ask answer sheet page.")
    p.add_argument("questions", type=Path, help="questions JSON file")
    p.add_argument("-o", "--out", type=Path, help="where to write index.html")
    p.add_argument("--check", action="store_true", help="validate only")
    args = p.parse_args(argv)

    try:
        sheet = json.loads(args.questions.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"Could not read {args.questions}: {e}", file=sys.stderr)
        return 2
    problems = validate(sheet)
    if problems:
        print("The questions file needs fixing:", file=sys.stderr)
        for line in problems:
            print(f"  - {line}", file=sys.stderr)
        return 1
    n = len(question_ids(sheet))
    if args.check:
        print(f"OK: {len(sheet['sections'])} sections, {n} questions.")
        return 0
    out = args.out or Path("index.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(sheet), encoding="utf-8")
    print(f"Wrote {out} ({len(sheet['sections'])} sections, {n} questions).")
    print("Declare these capabilities after publishing: " + json.dumps(capabilities(sheet)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
