"""The marketplace and manifest agree, and the token reaches the host only as a sensitive setting."""

from __future__ import annotations

import re

from conftest import PLUGIN, ROOT, load_json, without_code_blocks

MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
MANIFEST = PLUGIN / ".claude-plugin" / "plugin.json"
MCP = PLUGIN / ".mcp.json"


def test_the_marketplace_is_shop_plugin_and_points_at_the_plugin() -> None:
    marketplace = load_json(MARKETPLACE)
    assert marketplace["name"] == "shop-plugin"
    assert marketplace["owner"] == {"name": "ApexAiOfficial", "email": "support@apexaiofficial.com"}
    [entry] = marketplace["plugins"]
    assert entry["name"] == "shop"
    assert (ROOT / entry["source"]).resolve() == PLUGIN.resolve()
    assert entry["description"] == load_json(MANIFEST)["description"]


def test_the_manifest() -> None:
    manifest = load_json(MANIFEST)
    assert manifest["name"] == "shop" and re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
    assert manifest["license"] == "Apache-2.0"
    assert manifest["author"] == {"name": "ApexAiOfficial", "email": "support@apexaiofficial.com",
                                  "url": "https://github.com/ApexAiOfficial"}
    assert manifest["homepage"] == manifest["repository"] == "https://github.com/ApexAiOfficial/shop-plugin"
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    # The newest entry, released ("## 0.2.0 (date)") or not ("## Unreleased: 0.2.0", "## [0.3.0] - Unreleased"),
    # names the manifest's version: the version keys Claude Code's plugin cache, so content that changes behaviour
    # never ships under an old one.
    newest = re.search(r"^## (?:Unreleased: |\[)?(\d+\.\d+\.\d+)\b", changelog, re.M)
    assert newest and newest.group(1) == manifest["version"], (newest and newest.group(0), manifest["version"])


def test_user_config_holds_the_token_as_a_required_secret_and_the_address_without_a_default() -> None:
    config = load_json(MANIFEST)["userConfig"]
    assert set(config) == {"mcp_url", "api_token"}
    token = config["api_token"]
    assert token["type"] == "string" and token["sensitive"] is True and token["required"] is True
    assert "default" not in token
    address = config["mcp_url"]
    assert address["required"] is True and not address.get("sensitive") and "default" not in address
    assert "/api/merchant/v1/mcp" in address["description"]
    for option in config.values():
        assert option["title"] and option["description"]


def test_mcp_takes_url_and_bearer_only_from_user_config() -> None:
    servers = load_json(MCP)["mcpServers"]
    assert servers == {"shop": {"type": "http", "url": "${user_config.mcp_url}",
                                "headers": {"Authorization": "Bearer ${user_config.api_token}"}}}
    text = MCP.read_text(encoding="utf-8")
    # No environment variable, no default and no literal credential: only the declared settings.
    assert set(re.findall(r"\$\{([^}]*)\}", text)) == {"user_config.mcp_url", "user_config.api_token"}


def test_nothing_the_host_would_run() -> None:
    """No hooks, bin, commands, agents or scripts: the plugin is skills and connection settings."""
    for path in ("hooks", "bin", "commands", "agents", "scripts", ".app.json"):
        assert not (PLUGIN / path).exists(), path
    assert "hooks" not in load_json(MANIFEST)
    for file in PLUGIN.rglob("*"):
        if file.is_file():
            assert file.suffix in {".md", ".json", ""}, file
            assert file.stat().st_size < 256 * 1024, file


def test_license_and_notice_ship_inside_the_plugin() -> None:
    for name in ("LICENSE", "NOTICE"):
        assert (PLUGIN / name).read_bytes() == (ROOT / name).read_bytes()
    assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "Copyright 2026 ApexAiOfficial" in (ROOT / "NOTICE").read_text(encoding="utf-8")


def test_readmes_are_long_enough_for_the_directory() -> None:
    """Anthropic's directory needs a README of at least 40 words in the plugin folder, outside code blocks."""
    for readme in (ROOT / "README.md", PLUGIN / "README.md"):
        words = re.findall(r"\w+", without_code_blocks(readme.read_text(encoding="utf-8")))
        assert len(words) >= 40, readme


def test_root_readme_documents_install_endpoints_privacy_and_support() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in ("claude plugin marketplace add ApexAiOfficial/shop-plugin",
                   "claude plugin install shop@shop-plugin",
                   "open Shop Bot under Installed, choose Configure options",
                   "## Endpoints contacted", "## Privacy", "## Support", "support@apexaiofficial.com"):
        assert needle in readme, needle


def test_the_directory_listing_fields() -> None:
    """The directory shows these: a short description for the audience, the privacy policy and the terms."""
    manifest = load_json(MANIFEST)
    assert manifest["description"].startswith("For Shop Bot merchants")
    assert len(manifest["description"].split()) <= 30 and "approv" in manifest["description"].lower()
    assert manifest["privacyPolicyUrl"] == "https://apexaiofficial.com/privacy#shop-plugin"
    assert manifest["termsOfServiceUrl"] == "https://apexaiofficial.com/terms"
    assert manifest["documentationUrl"] == "https://github.com/ApexAiOfficial/shop-plugin#readme"


def test_the_plugin_readme_is_a_complete_listing() -> None:
    """The directory reads only the plugin folder and shows its README as the listing: it must say where the plugin
    works, how to install and configure it, what it sends where, how to troubleshoot it, and give working prompts."""
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    for needle in ("Claude Code only", "@ApexAiStores_bot", "/plugin install shop --marketplace ApexAiOfficial/shop-plugin",
                   "claude plugin install shop@shop-plugin", "open Shop Bot under Installed, choose Configure options",
                   "/apitoken new", "https://<store id>.apexaistores.app/api/merchant/v1/mcp", "operated by ApexAi",
                   "sends no telemetry", "goes to your store", "AI provider", "customers:read", "https://apexaiofficial.com/privacy#shop-plugin",
                   "`pending_approval`", "401", "404 or 405", "support@apexaiofficial.com"):
        assert needle in readme, needle
    prompts = re.findall(r'^- "[^"]+', without_code_blocks(readme.split("## Example prompts", 1)[1].split("\n## ", 1)[0]), re.M)
    assert len(prompts) >= 3, prompts
    words = re.findall(r"\w+", without_code_blocks(readme))
    assert 450 <= len(words) <= 900, len(words)


def test_the_listing_names_the_product_in_one_place() -> None:
    """The product's public name may change. The listing names it only in its title and opening sentence, plus the
    /plugin steps that quote the manifest's displayName, so a rename touches those and nothing else."""
    readme = (PLUGIN / "README.md").read_text(encoding="utf-8")
    name = load_json(MANIFEST)["displayName"]
    title, opening, rest = readme.split("\n\n", 2)
    assert title == f"# {name}" and opening.startswith(f"{name} is ")
    assert rest.replace(f"open {name} under Installed", "").count(name) == 0


def test_no_guide_hard_codes_a_plugin_id_for_configure() -> None:
    """A plugin added from the directory loads as shop@synced, so no guide may name one id to configure."""
    for path in (ROOT / "README.md", PLUGIN / "README.md", *PLUGIN.glob("skills/**/*.md")):
        assert "/plugin configure shop@" not in path.read_text(encoding="utf-8"), path.relative_to(ROOT)


def test_the_readme_names_the_manifest_version_and_pins_its_tag() -> None:
    """The README's version row and both release pins follow the manifest, so a release never documents the last one."""
    version = load_json(MANIFEST)["version"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"| Version | {version} ([changelog](CHANGELOG.md)) |" in readme
    assert f"`claude plugin marketplace add ApexAiOfficial/shop-plugin#v{version}`" in readme
    assert f"(for example `#v{version}`)" in readme
    released = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ")[1:]
    assert version == next(heading for heading in released if not heading.startswith("Unreleased")).split()[0]
