"""Publishing hygiene: nothing private, reserved example hosts only, and CI that stays on hosted runners."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys

import pytest
from conftest import EXPECTED_SKILLS, ROOT

#: Hosts a published file may link to: documentation, the project's own homes, and reserved example names.
LINK_HOSTS = {
    "github.com", "json.schemastore.org", "keepachangelog.com", "semver.org", "www.apache.org",
    "code.claude.com", "claude.com", "claude.ai", "developers.openai.com", "modelcontextprotocol.io",
    "apexaiofficial.com", "core.telegram.org", "telegram.org",
}
RESERVED = re.compile(r"^(?:[a-z0-9<>-]+\.)*(?:example|test|localhost)$|^127\.0\.0\.1$|^\[::1\]$")


def _published_files() -> list:
    try:
        listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):           # not a git checkout: every regular file
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [ROOT / name for name in listed if (ROOT / name).is_file()]


#: sha256 digests of the private names no published file may carry: the store engine's package and
#: distribution names and its repository's name. Digests, so this file does not spell them either.
PRIVATE_NAMES = {
    "62a50130750bc2b7563ea53324c63d1cd53cffa6cf0a2111e5c5087d854e3d53",
    "2a59e86ff493f742617966024304910ceb944089e19ca8441028eeee5b2bd305",
    "23fe7cca3e94114955ade0a62125e9a7639c7ebc56eb26d0113901aa01332384",
    "5150bd95367fb1f265a52f7a7c7e96d082364f228fa93b676c20400fe2b0cb99",
}
#: sha256 digests of the private repositories (``owner/name``, lower case) no published file may link to.
PRIVATE_REPOSITORIES = {"ea1171cf02d5f5eb18766cb35f380dfadfc9a77af6cba04f7ad4a94be1006940"}


def _digest(name: str) -> str:
    return hashlib.sha256(name.encode()).hexdigest()


def _compound_names(text: str):
    """Every run of two or more words joined by ``-`` or ``_`` in ``text``, lower case."""

    for token in re.findall(r"[a-z0-9]+(?:[-_][a-z0-9]+)+", text.lower()):
        parts = re.split(r"([-_])", token)
        words, joins = parts[0::2], parts[1::2]
        for start in range(len(words) - 1):
            name = words[start]
            for end in range(start + 1, len(words)):
                name += joins[end - 1] + words[end]
                yield name


def _private_names(text: str) -> list:
    found = [name for name in _compound_names(text) if _digest(name) in PRIVATE_NAMES]
    for slug in re.findall(r"github\.com[/:]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", text):
        slug = slug.lower().removesuffix(".git")
        if _digest(slug) in PRIVATE_REPOSITORIES:
            found.append(slug)
    return found


FILES = [p for p in _published_files() if p.suffix in {".md", ".json", ".py", ".yml", ".yaml", ""}
         and p.name not in ("LICENSE",)]


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_nothing_private(path) -> None:
    text = path.read_text(encoding="utf-8")
    patterns = {
        "home directory": r"/home/[a-z]|/Users/[A-Za-z]|[A-Z]:\\Users\\",
        "private address": r"\badmin@",
        # Instructions to run a store yourself (self-hosted CI runners are another matter).
        "running a store yourself": r"(?i)self[- ]host(?:ing|ed (?:store|shop|engine|instance))\b|docker (?:run|compose)",
    }
    for label, pattern in patterns.items():
        match = re.search(pattern, text)
        assert not match, f"{path.relative_to(ROOT)}: {label}: {match.group(0)!r}"
    names = _private_names(text)
    assert not names, f"{path.relative_to(ROOT)}: a private engine or repository name ({len(names)} found)"


def test_the_private_name_check_finds_what_it_must(monkeypatch) -> None:
    """The scanner finds a listed name inside a longer one and in a repository link (a public name
    stands in for the private ones), and the lists hold sha256 digests only."""

    assert all(re.fullmatch(r"[0-9a-f]{64}", d) for d in PRIVATE_NAMES | PRIVATE_REPOSITORIES)
    monkeypatch.setattr(sys.modules[__name__], "PRIVATE_NAMES", {_digest("shop-plugin")})
    monkeypatch.setattr(sys.modules[__name__], "PRIVATE_REPOSITORIES", {_digest("apexaiofficial/shop-plugin")})
    assert _private_names("the apexai-shop-plugin-v2 build") == ["shop-plugin"]
    assert _private_names("https://github.com/ApexAiOfficial/shop-plugin.git") == [
        "shop-plugin", "apexaiofficial/shop-plugin"]
    assert _private_names("the public shop-sdk and @ApexAiShop_bot") == []


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_only_reserved_or_documentation_hosts(path) -> None:
    text = path.read_text(encoding="utf-8")
    for netloc in re.findall(r"https?://([^/\s\"'`)<>\]]+(?:\])?)", text):
        host = re.sub(r":\d+$", "", netloc).lower()
        if "{" in host or "$" in host or host in ("www.w3.org",):        # placeholders
            continue
        assert host in LINK_HOSTS or RESERVED.match(host), f"{path.relative_to(ROOT)}: {netloc}"


def test_ci_runs_on_github_hosted_runners_only() -> None:
    for workflow in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = workflow.read_text(encoding="utf-8")
        runners = re.findall(r"runs-on:\s*(.+)", text)
        assert runners and set(runners) == {"ubuntu-latest"}, f"{workflow.name}: {runners}"
        assert "permissions:\n  contents: read" in text, workflow.name


def test_ci_looks_for_every_skill() -> None:
    """CI checks the installed plugin for the skills its ``SKILLS`` list names, and for that many: a new skill that is
    not on the list, or a count written by hand, fails here first."""
    text = (ROOT / ".github" / "workflows" / "validate.yml").read_text(encoding="utf-8")
    [listed] = re.findall(r'^  SKILLS: "([a-z -]+)"$', text, re.M)
    assert sorted(listed.split()) == EXPECTED_SKILLS
    assert 'count=$(wc -w <<< "$SKILLS")' in text and r"Skills \(${count}\)" in text
    assert not re.search(r"Skills \\\(\d", text), "count the list; never write the number"


def test_no_secrets_or_local_state_are_tracked() -> None:
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", ".venv/", "__pycache__/", ".DS_Store"):
        assert pattern in ignored
    placeholder = re.compile(r"^(?:\$\{[^}]+\}|<[^>]+>|\.\.\.|…|\$[A-Z_]+|\"\$[A-Z_]+\")$")
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"\bshp_[A-Za-z0-9]{20,}", text), f"{path.name}: a store token"
        assert not re.search(r"\bsk-ant-[A-Za-z0-9_-]{10,}", text), f"{path.name}: an Anthropic key"
        for value in re.findall(r"Bearer ([^\s\"'`]+)", text):     # a literal token, not a placeholder
            literal = len(value) >= 12 and re.fullmatch(r"[A-Za-z0-9._~+/=-]+", value)
            assert not literal or placeholder.match(value), f"{path.name}: Bearer {value}"
