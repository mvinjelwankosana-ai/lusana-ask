import json
import re
from pathlib import Path

import pytest

from lusana_ask import SheetError, question_ids, render, validate
from lusana_ask.build import main

EXAMPLE = Path(__file__).parent.parent / "examples" / "tailor-admin.json"


def load():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def embedded(page: str) -> dict:
    m = re.search(r'<script type="application/json" id="sheet">(.*?)</script>', page, re.S)
    assert m, "sheet JSON missing"
    return json.loads(m.group(1))


def test_example_is_valid():
    assert validate(load()) == []


def test_render_embeds_the_sheet_and_title():
    sheet = load()
    page = render(sheet)
    assert embedded(page) == sheet
    assert "<title>Admin setup: your answers</title>" in page
    assert "{{" not in page


def test_script_tag_cannot_be_closed_by_question_text():
    sheet = load()
    sheet["sections"][0]["questions"][0]["text"] = "Try </script><script>alert(1)</script>"
    page = render(sheet)
    assert page.count("</script>") == 2  # the JSON block and the page script only
    assert embedded(page)["sections"][0]["questions"][0]["text"].startswith("Try </script>")


def test_title_is_escaped():
    sheet = load()
    sheet["title"] = "Fees & <dates>"
    assert "<title>Fees &amp; &lt;dates&gt;</title>" in render(sheet)


def test_duplicate_question_ids_are_refused():
    sheet = load()
    sheet["sections"][1]["questions"][0]["id"] = "d1"
    problems = validate(sheet)
    assert any("used twice" in p for p in problems)
    with pytest.raises(SheetError):
        render(sheet)


@pytest.mark.parametrize("bad", ["", "Has Space", "UPPER", "x" * 41, "-start"])
def test_bad_ids_are_refused(bad):
    sheet = load()
    sheet["sections"][0]["questions"][0]["id"] = bad
    assert validate(sheet)


def test_choice_needs_two_options_and_known_type():
    sheet = load()
    sheet["sections"][0]["questions"][1]["options"] = ["Only one"]
    sheet["sections"][0]["questions"][2]["type"] = "date"
    problems = " ".join(validate(sheet))
    assert "at least two options" in problems
    assert "must be text, choice or multi" in problems


def test_question_ids_in_order():
    assert question_ids(load()) == ["d1", "d2", "d3", "m1", "m2", "e1", "e2", "e3", "a1", "x1"]


def test_cli_writes_page(tmp_path, capsys):
    out = tmp_path / "sheet" / "index.html"
    assert main([str(EXAMPLE), "-o", str(out)]) == 0
    assert embedded(out.read_text(encoding="utf-8")) == load()
    assert "10 questions" in capsys.readouterr().out


def test_cli_check_reports_problems(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"title": "", "sections": []}), encoding="utf-8")
    assert main([str(bad), "--check"]) == 1
    assert "Add a title" in capsys.readouterr().err


from lusana_ask import LABELS, capabilities

TEMPLATE = (Path(__file__).parent.parent / "src" / "lusana_ask" / "template.html").read_text(encoding="utf-8")


def test_every_label_is_on_the_page():
    for key in LABELS:
        assert f"{key}:" in TEMPLATE, f"label {key} missing from the template"


def test_labels_translate_the_page():
    sheet = load()
    sheet["lang"] = "af"
    sheet["labels"] = {"save": "Stoor", "notAnswered": "Nog nie beantwoord nie"}
    page = render(sheet)
    assert '<html lang="af">' in page
    assert embedded(page)["labels"]["save"] == "Stoor"


def test_unknown_label_and_bad_language_are_refused():
    sheet = load()
    sheet["labels"] = {"svae": "Stoor"}
    sheet["lang"] = "Afrikaans"
    problems = " ".join(validate(sheet))
    assert "Unknown label 'svae'" in problems
    assert "language code" in problems


def test_capabilities_follow_the_questions():
    sheet = load()
    caps = capabilities(sheet)
    assert caps["db"] == {} and caps["user"] == {"scopes": ["profile"]}
    assert caps["dictation"] == {}
    assert caps["assets"] == {"upload": "interact"}
    sheet["voice"] = False
    for s in sheet["sections"]:
        for q in s["questions"]:
            q.pop("attach", None)
    caps = capabilities(sheet)
    assert "dictation" not in caps and "assets" not in caps


def test_attach_must_be_true_or_false():
    sheet = load()
    sheet["sections"][0]["questions"][0]["attach"] = "yes"
    assert any("'attach' must be true or false" in p for p in validate(sheet))
