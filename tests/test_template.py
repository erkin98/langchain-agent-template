import re
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml
from copier import run_copy, run_update

TEMPLATE = str(Path(__file__).parents[1])
KINDS = ["simple", "approval"]
AWKWARD = """ "a" 'b' \\ \\n & <b> <!-- ə Ж 😀 {{ c }} {% d %} {# e #} ``` # """
FILLED = {
    "project_name": f"Səs köməkçisi{AWKWARD}",
    "description": f"``` <!-- {AWKWARD * 20}",
    "author_name": f"Əli, O'Neil{AWKWARD}",
    "author_email": "ali.o'neil+bot@mail.example.com",
    "provider": "google_genai",
    "repository": "https://example.com/ə/😀?a='b'&c={{d}}\\(e)#f",
    "licence": "Apache-2.0",
}
EMPTY = {
    "description": "",
    "author_name": "",
    "provider": "anthropic",
    "repository": "",
    "licence": "none",
    "ai_files": False,
}
# Names of libraries the project needs. Without the ending in pyproject.toml these cannot be installed.
LIBRARY_NAMES = ["OpenAI", "langchain", "Pytest", "Sqlite Vec"]
AI_FILES = ["AGENTS.md", "CLAUDE.md", ".claude/settings.json"]
SKIP = {".git", ".venv"}


def sh(cwd, *cmd):
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    assert result.returncode == 0, f"{cmd}\n{result.stdout}{result.stderr}"
    return result.stdout


def files(project):
    return [p for p in project.rglob("*") if p.is_file() and not SKIP & set(p.relative_to(project).parts)]


def copy(project, answers, ref):
    run_copy(TEMPLATE, project, data=answers, defaults=True, vcs_ref=ref, quiet=True)
    recorded = yaml.safe_load((project / ".copier-answers.yml").read_text())
    assert answers.items() <= recorded.items()  # Copier ignores unknown answers


def check(project):
    sh(project, "uv", "sync")
    sh(project, "uv", "run", "ruff", "check", ".")
    sh(project, "uv", "run", "ruff", "format", "--check", ".")
    sh(project, "uv", "run", "mypy")
    sh(project, "uv", "run", "pytest")


def commit(project):
    sh(project, "git", "init", "-q")
    sh(project, "git", "add", "-A")
    sh(project, "git", "commit", "-qm", "mine")


def update(project, answers=None):
    run_update(project, data=answers, defaults=True, overwrite=True, vcs_ref="HEAD", quiet=True)


def pyproject(project):
    return tomllib.loads((project / "pyproject.toml").read_text())["project"]


@pytest.mark.parametrize("kind", KINDS)
def test_copy(tmp_path, kind):
    copy(tmp_path, {"kind": kind}, "HEAD")
    assert "My assistant contributors" in (tmp_path / "LICENSE").read_text()
    assert all((tmp_path / name).exists() for name in AI_FILES)
    check(tmp_path)


@pytest.mark.parametrize("kind", KINDS)
def test_the_picture_in_the_readme_shows_the_real_files(tmp_path, kind):
    copy(tmp_path, {"kind": kind}, "HEAD")
    picture = (Path(TEMPLATE) / "docs/structure.svg").read_text()
    shown = re.findall(r'data-path="([^"]+)" data-kinds="([^"]+)"', picture)
    for path, kinds in shown:
        assert (tmp_path / path).exists() == (kind in kinds.split()), path
    code = {str(p.relative_to(tmp_path)) for p in (tmp_path / "src").rglob("*.py") if p.name != "__init__.py"}
    assert code <= {path for path, _ in shown}


@pytest.mark.parametrize("kind", KINDS)
def test_every_answer_filled_in(tmp_path, kind):
    copy(tmp_path, {"kind": kind, **FILLED}, "HEAD")
    project = pyproject(tmp_path)
    assert project["description"] == FILLED["description"]
    assert project["authors"] == [{"name": FILLED["author_name"], "email": FILLED["author_email"]}]
    assert project["urls"] == {"Repository": FILLED["repository"]}
    readme = (tmp_path / "README.md").read_text()
    assert f"\n\n> {FILLED['description']}\n\n" in readme  # in a quote it can't swallow the rest of the page
    assert f"<{FILLED['repository']}>" in readme
    assert re.search(
        rf"Copyright (\(c\) )?{re.escape(FILLED['author_name'])}\n", (tmp_path / "LICENSE").read_text()
    )
    check(tmp_path)


@pytest.mark.parametrize("kind", KINDS)
def test_every_optional_answer_empty(tmp_path, kind):
    copy(tmp_path, {"kind": kind, **EMPTY}, "HEAD")
    assert not {"description", "authors", "urls"} & pyproject(tmp_path).keys()
    assert (tmp_path / "README.md").read_text().startswith("# My assistant\n\n## Run it\n")
    assert [p for p in files(tmp_path) if "\n\n\n" in p.read_text() and p.suffix != ".py"] == []
    assert not any((tmp_path / name).exists() for name in [*AI_FILES, "LICENSE"])
    # the template's own licence asks for this, whatever the answers are
    notice = " ".join((tmp_path / "THIRD_PARTY_NOTICES.md").read_text().split())
    assert " ".join((Path(TEMPLATE) / "LICENSE").read_text().split()) in notice
    check(tmp_path)


def test_an_author_without_an_email(tmp_path):
    copy(tmp_path, {"author_name": "Əli"}, "HEAD")
    assert pyproject(tmp_path)["authors"] == [{"name": "Əli"}]
    assert " Əli\n" in (tmp_path / "LICENSE").read_text()


def test_the_example_settings_name_every_key(tmp_path):
    copy(tmp_path, {"kind": "approval"}, "HEAD")
    code = "".join(p.read_text() for p in (tmp_path / "src").rglob("*.py"))
    keys = {
        *re.findall(r'environ\.get\("(\w+)"', code),
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "GOOGLE_API_KEY",
    }
    example = tmp_path / ".env.example"
    assert example.exists(), "template/.env.example is missing"
    assert {key for key in keys if key not in example.read_text()} == set()


@pytest.mark.parametrize("name", LIBRARY_NAMES)
def test_a_library_name_still_installs(tmp_path, name):
    copy(tmp_path, {"project_name": name}, "HEAD")
    check(tmp_path)


REFUSED = {
    "project_name": ["123 Bot", "class", "", "two\nlines", "n" * 101],
    "description": ["two\nlines", "two\u2028lines", "a\x7f", " "],
    "author_name": ["two\nlines", "a\tb", " "],
    "author_email": [
        "ali",
        "ali@example",
        "a b@example.com",
        "a..b@example.com",
        "ə@example.com",
        "a@b.com\n",
    ],
    "repository": [
        "git@github.com:me/bot.git",
        "ftp://example.com/bot",
        "https://",
        "https://example.com/my bot",
        "https://example.com/<b>",
        "https://example.com/bot\n",
        "https://me:secret@example.com/bot",
    ],
}


@pytest.mark.parametrize(("question", "answer"), [(q, a) for q, answers in REFUSED.items() for a in answers])
def test_refused_answers(tmp_path, question, answer):
    with pytest.raises(ValueError, match=f"Validation error for question '{question}'"):
        copy(tmp_path, {"author_name": "Ali", question: answer}, "HEAD")


@pytest.mark.parametrize(
    ("before", "change"),
    [
        ({"kind": "simple"}, {"kind": "approval"}),
        ({"kind": "approval"}, {"kind": "simple"}),
        ({"ai_files": True}, {"ai_files": False}),
        ({"ai_files": False}, {"ai_files": True}),
    ],
    ids=str,
)
def test_update_with_a_new_answer_gives_the_same_as_a_new_project(tmp_path, before, change):
    old, new = tmp_path / "old", tmp_path / "new"
    copy(old, {"description": "x", **before}, "HEAD")
    commit(old)
    update(old, change)
    copy(new, {"description": "x", **before, **change}, "HEAD")
    assert {p.relative_to(old): p.read_text() for p in files(old)} == {
        p.relative_to(new): p.read_text() for p in files(new)
    }


# Releases older than the current commit, newest first. A user updates from the first one.
RELEASES = sh(TEMPLATE, "git", "tag", "--list", "v*", "--no-contains", "HEAD", "--sort=-v:refname").split()
needs_release = pytest.mark.skipif(not RELEASES, reason="no earlier release")


@needs_release
@pytest.mark.parametrize("kind", KINDS)
def test_update_without_edits_is_clean(tmp_path, kind):
    copy(tmp_path, {"kind": kind, **FILLED}, RELEASES[0])
    commit(tmp_path)
    update(tmp_path)
    assert [p for p in files(tmp_path) if "<<<<<<< " in p.read_text()] == []
    check(tmp_path)


def mark(path, number):
    """Edit the file as a user could. JSON has no comments, so it gets a key."""
    if path.suffix == ".json":
        note = f'"user-{number}": 1'
        path.write_text(path.read_text().replace("{", "{ " + note + ",", 1))
    else:
        note = f"# user-{number}"
        path.write_text(path.read_text() + note + "\n")
    return note


def edit_all(project):
    return {p: mark(p, n) for n, p in enumerate(files(project)) if p.name != ".copier-answers.yml"}


def lost(marks):
    return [p for p, note in marks.items() if not p.exists() or note not in p.read_text()]


@needs_release
@pytest.mark.parametrize("kind", KINDS)
def test_update_keeps_every_edit(tmp_path, kind):
    copy(tmp_path, {"kind": kind, **FILLED}, RELEASES[0])
    marks = edit_all(tmp_path)
    commit(tmp_path)
    update(tmp_path)
    assert lost(marks) == []


@pytest.mark.parametrize("kind", KINDS)
def test_update_with_a_new_answer_keeps_every_edit(tmp_path, kind):
    copy(tmp_path, {"kind": kind}, "HEAD")
    marks = edit_all(tmp_path)
    commit(tmp_path)
    update(tmp_path, {"description": "Something new"})
    assert lost(marks) == []
    assert "> Something new\n" in (tmp_path / "README.md").read_text()
    assert pyproject(tmp_path)["description"] == "Something new"
