"""Every MCP tool, argument and result field a skill or doc names exists in the store's published contract.

Skills write a tool call as ``tool_name(arg, arg)`` with argument names only. A name in an "MCP tool" table
column must be a contract tool; a call's arguments must be that tool's input properties and include every
required one. The vendored contract is the store's final one: every tool the skills teach is in it, and
PENDING_TOOLS is empty (a skill may only name a tool the contract has).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re

import pytest
from conftest import CONTRACT, DOC_FILES, ROOT, SKILL_FILES, SKILLS_DIR, contract, load_json, tools

TOOLS = tools()
FILES = [*SKILL_FILES, *DOC_FILES]
CALL = re.compile(r"`([a-z_][a-z0-9_]*)\(([^`()]*)\)`")
CELL_NAME = re.compile(r"`([a-z_][a-z0-9_]*)(?:\([^`()]*\))?`")
LIST_SEPARATOR = re.compile(r",? and |, ")


def _pending(scope: str | None, inputs: list[str], required: list[str], *, read: bool = False) -> dict:
    return {"scope": scope, "inputs": frozenset(inputs), "required": frozenset(required), "read": read}


# ---------------------------------------------------------------------------------------------------------
# PENDING TOOLS. EMPTY: THE VENDORED CONTRACT HAS EVERY TOOL THE SKILLS TEACH.
#
# While the skills run ahead of a contract sync, a tool the contract does not have yet may stand in here
# (``_pending(scope, inputs, required)``, from the store's API) so the argument checks still run.
# test_no_tool_is_pending fails until the entry is removed, so a release never ships a skill that teaches a
# tool the vendored contract lacks; once the synced contract has the tool, delete it from this dict.
# ---------------------------------------------------------------------------------------------------------
PENDING_TOOLS: dict[str, dict] = {}

#: What the contract's schema does not encode (its tool descriptions say it in prose), as the overview's tool
#: table must state it: the tools that also need pricing:write, and those a change can send for the owner's
#: approval.
#: The customer writes also need customers:read, which their descriptions say.
CUSTOMER_WRITES = ("tag_customer", "untag_customer", "add_customer_note", "block_customer", "unblock_customer")
PRICING_TOOLS = {"create_item", "update_item", "add_variant", "update_variant", "create_bundle", "update_bundle",
                 "reprice_items", "set_membership_price", "create_offer", "end_offer", "set_qty_tiers", "update_loyalty",
                 "update_referral_program"}
APPROVAL_TOOLS = {"update_item", "add_variant", "update_variant", "update_bundle", "reprice_items", "create_coupon",
                  "update_coupon", "reply_ticket", "send_broadcast", "publish_review", "respond_review",
                  "clarify_custom_order", "reject_custom_order", "set_membership_price", "create_category",
                  "update_category", "create_item", "create_bundle", "set_version_label", "void_keys",
                  "create_offer", "set_qty_tiers", "update_loyalty", "update_referral_program", "set_item_translation",
                  "block_customer", "unblock_customer", "update_sale_messages", "set_membership_active"}

#: Tools whose contract keeps a `confirmation` input that the store no longer asks for: `void_keys` always
#: answers pending_approval (the owner's Approve replaced the caller's confirmation), so its level is not two-step.
CONFIRMATION_RETIRED = {"void_keys"}

#: Approval tools whose vendored contract description does not say "approval", each with why. Every entry
#: must be re-checked on a contract sync: the cross-check below fails once the description says it, so the
#: entry is dropped then. Empty since API revision 2026-12-24: update_coupon's description now names its
#: approvals (widening a large coupon, or making one usable again that a buyer could reach under half with).
APPROVAL_NOT_IN_CONTRACT: set[str] = set()

#: The tools whose answers carry text from buyers or from outside the store (review and custom-order text, Telegram
#: chat titles, a merchant site's order ids and refund reasons, the first names staff gave Telegram, their notes about a customer): each lists it in
#: `untrusted_fields`, which the skills tell the agent to treat as data.
BUYER_TEXT_TOOLS = {"list_reviews", "get_review", "list_custom_orders", "get_custom_order", "list_access_chats",
                    "list_outside_orders", "get_outside_order", "list_staff", "get_customer"}

#: Every answer of a tool that changes the store (the write envelope).
ENVELOPE = ["status", "replayed", "noop", "result", "confirmation", "approval", "effect", "next"]


def _known() -> set[str]:
    return set(TOOLS) | set(PENDING_TOOLS)


def _inputs(name: str) -> tuple[set[str], set[str]]:
    """(the input properties, the required ones) of a contract or pending tool."""
    if name in TOOLS:
        schema = TOOLS[name]["inputSchema"]
        return set(schema.get("properties", {})), set(schema.get("required", []))
    return set(PENDING_TOOLS[name]["inputs"]), set(PENDING_TOOLS[name]["required"])


def _scope(name: str) -> str | None:
    return contract()["scopes"][name] if name in TOOLS else PENDING_TOOLS[name]["scope"]


def _reads(name: str) -> bool:
    return TOOLS[name]["annotations"]["readOnlyHint"] if name in TOOLS else PENDING_TOOLS[name]["read"]


def _calls(text: str) -> list[tuple[str, list[str]]]:
    return [(name, [arg.strip() for arg in args.split(",") if arg.strip()])
            for name, args in CALL.findall(text) if name in _known()]


def _called_names(text: str) -> set[str]:
    """Every name written as a call, known or not: a tool name always has an underscore (`len(x)` is no tool),
    so a misspelled `get_aproval(approval_id)` in prose is reported rather than skipped. A host-prefixed call
    (`mcp__plugin_shop_shop__get_store()`) is left to the caller, which strips the prefix."""
    return {name for name, _ in CALL.findall(text) if "_" in name and not name.startswith("mcp__")}


def _cell_names(cell: str) -> list[str]:
    """Every call in a table cell, and the plain names it starts with (`a`, `b` and `c`)."""
    found = re.findall(r"`([a-z_][a-z0-9_]*)\(", cell)
    position = 0
    while match := CELL_NAME.match(cell, position):
        found.append(match.group(1))
        separator = LIST_SEPARATOR.match(cell, match.end())
        if not separator:
            break
        position = separator.end()
    return list(dict.fromkeys(found))


def _tables(text: str) -> list[list[dict[str, str]]]:
    """Every Markdown table in TEXT, as rows keyed by the header cells."""
    tables: list[list[dict[str, str]]] = []
    header: list[str] | None = None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            tables.append([])
        elif not all(set(cell) <= set("-: ") for cell in cells):
            tables[-1].append(dict(zip(header, cells)))
    return tables


def _mcp_column_names(text: str) -> list[str]:
    """Tool names in the "MCP tool" column of every Markdown table."""
    names: list[str] = []
    for table in _tables(text):
        for row in table:
            column = next((cell for key, cell in row.items() if key.lower() == "mcp tool"), None)
            if column is not None:
                names += _cell_names(column)
    return names


def test_the_vendored_contract_matches_its_manifest() -> None:
    manifest = load_json(ROOT / "contracts" / "MANIFEST.json")
    data = CONTRACT.read_bytes()
    assert manifest["files"]["merchant-mcp-v1.json"] == {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    assert manifest["api_revision"] == contract()["api_revision"]
    assert contract()["path"] == "/api/merchant/v1/mcp"


def test_every_tool_has_a_scope_and_annotations_that_agree() -> None:
    """Read tools only read; write tools need a write scope; two-step tools are marked destructive."""
    document = contract()
    assert set(document["scopes"]) == set(TOOLS)
    reads = {name for name, tool in TOOLS.items() if tool["annotations"]["readOnlyHint"] is True}
    assert reads and reads < set(TOOLS), "the contract has both read and write tools"
    for name, tool in TOOLS.items():
        hints, scope = tool["annotations"], document["scopes"][name]
        assert {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"} <= set(hints), name
        assert tool["inputSchema"]["type"] == "object", name
        if name in reads:
            assert hints["destructiveHint"] is False and (scope is None or scope.endswith(":read")), name
        else:
            assert hints["readOnlyHint"] is False and scope and scope.endswith(":write"), name
        if "confirmation" in tool["inputSchema"].get("properties", {}):
            assert name not in reads and hints["destructiveHint"] is True, name


def test_every_write_answers_the_envelope() -> None:
    """The skills read status, noop, replayed, effect, confirmation, approval and next from every change."""
    for name, tool in TOOLS.items():
        if tool["annotations"]["readOnlyHint"]:
            continue
        schema = tool["outputSchema"]
        assert set(ENVELOPE) <= set(schema["required"]), name
        assert schema["properties"]["status"]["enum"] == ["done", "confirmation_required", "pending_approval"], name
        definitions = schema["$defs"]
        assert {"id", "expires_at"} <= set(definitions["ConfirmationInfo"]["properties"]), name
        assert {"id", "status", "expires_at"} <= set(definitions["ApprovalInfo"]["properties"]), name
        assert {"summary", "details"} <= set(definitions["Effect"]["properties"]), name


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_named_tool_exists(path) -> None:
    text = path.read_text(encoding="utf-8")
    named = set(_mcp_column_names(text)) | _called_names(text)
    # A host-prefixed name, like mcp__plugin_shop_shop__get_store, names a tool too.
    named |= {match for match in re.findall(r"mcp__plugin_shop_shop__([a-z_]+)", text)}
    unknown = sorted(name for name in named if name not in _known())
    assert not unknown, f"{path.name} names tools neither the contract nor PENDING_TOOLS has: {unknown}"


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_call_uses_real_arguments_and_all_required_ones(path) -> None:
    for name, args in _calls(path.read_text(encoding="utf-8")):
        properties, required = _inputs(name)
        for arg in args:
            assert re.fullmatch(r"[a-z_][a-z0-9_]*", arg), f"{path.name}: {name}({arg}): names only, no values"
            assert arg in properties, f"{path.name}: {name} has no argument {arg!r} (has {sorted(properties)})"
        missing = required - set(args)
        assert not missing, f"{path.name}: {name}(...) leaves out required {sorted(missing)}"


def test_the_skills_cover_every_tool() -> None:
    text = "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES)
    named = set(_mcp_column_names(text)) | {name for name, _ in _calls(text)}
    assert _known() <= named, sorted(_known() - named)


def test_two_step_tools_are_shown_with_their_confirmation_call() -> None:
    text = "\n".join(path.read_text(encoding="utf-8") for path in SKILL_FILES)
    calls = _calls(text)
    for name in sorted(_known()):
        shown = any(called == name and "confirmation" in args for called, args in calls)
        assert shown == ("confirmation" in _inputs(name)[0] and name not in CONFIRMATION_RETIRED), name


def test_the_limits_reference_gives_every_list_its_page_limit() -> None:
    text = " ".join((SKILLS_DIR / "shop" / "references" / "limits.md").read_text(encoding="utf-8").split())
    [fifty, hundred] = re.findall(r"receipts\. (.+?) take a `limit` up to 50; (.+?) up to 100\.", text)[0]
    for listed, maximum in ((fifty, 50), (hundred, 100)):
        expected = {name for name, tool in TOOLS.items()
                    if tool["inputSchema"]["properties"].get("limit", {}).get("maximum") == maximum}
        assert set(re.findall(r"`(list_[a-z_]+)`", listed)) == expected


def test_the_overview_table_gives_every_tool_its_scope_and_level() -> None:
    """The shop skill's tool table agrees with the contract."""
    text = (SKILLS_DIR / "shop" / "SKILL.md").read_text(encoding="utf-8")
    [table] = [table for table in _tables(text) if table and {"MCP tool", "Scope", "Level"} <= set(table[0])]
    rows: dict[str, dict[str, str]] = {}
    for row in table:
        [name] = _cell_names(row["MCP tool"])
        assert name not in rows, f"{name} is listed twice"
        rows[name] = row
    assert set(rows) == _known(), sorted(set(rows) ^ _known())
    for name, row in rows.items():
        scope, level = row["Scope"], row["Level"]
        expected = _scope(name)
        if expected is None:
            assert scope.startswith("any"), f"{name}: scope {scope!r}"
        else:
            assert scope.startswith(f"`{expected}`"), f"{name}: scope {scope!r}, the contract says {expected}"
        assert ("`pricing:write`" in scope) == (name in PRICING_TOOLS), f"{name}: pricing:write"
        assert ("+ `customers:read`" in scope) == (name in CUSTOMER_WRITES), f"{name}: customers:read"
        assert (level == "read") == _reads(name), f"{name}: level {level!r}"
        has_confirmation = "confirmation" in _inputs(name)[0] and name not in CONFIRMATION_RETIRED
        assert ("two-step" in level) == has_confirmation, f"{name}: level {level!r}"
        assert ("approval" in level) == (name in APPROVAL_TOOLS), f"{name}: level {level!r}"


def test_the_approval_tools_agree_with_the_contract() -> None:
    """A write tool the contract describes as needing approval is in APPROVAL_TOOLS, and the reverse, except for
    the commented exceptions, which must still be missing from the contract (or they are stale)."""
    for name, tool in TOOLS.items():
        if tool.get("annotations", {}).get("readOnlyHint"):
            continue
        says = "approval" in tool["description"].lower()
        if name in APPROVAL_NOT_IN_CONTRACT:
            assert name in APPROVAL_TOOLS and not says, f"{name}: drop it from APPROVAL_NOT_IN_CONTRACT"
            continue
        assert says == (name in APPROVAL_TOOLS), f"{name}: contract says approval {says}"


def test_no_tool_is_pending() -> None:
    """The contract is final: a skill teaches only tools it has, and each is checked against the contract itself."""
    assert not PENDING_TOOLS, (f"PENDING_TOOLS lists {sorted(PENDING_TOOLS)}: sync the final contract with "
                               "tools/sync_contract.py and delete the entries, so the skills are checked against it")


def test_the_parser_finds_what_it_should() -> None:
    sample = ("| Step | MCP tool |\n| --- | --- |\n| a | `get_order(order_id)` |\n| b | `needs_attention` |\n"
              "| c | `list_orders`, `get_order` and `list_payments` (with `include_closed`) |\n"
              "| d | `list_tickets(include_closed, limit)` with `include_closed` false |\n"
              "\nprose `list_orders(status, since)` and `len(x)`")
    assert _mcp_column_names(sample) == ["get_order", "needs_attention", "list_orders", "get_order",
                                         "list_payments", "list_tickets"]
    assert _calls(sample) == [("get_order", ["order_id"]), ("list_tickets", ["include_closed", "limit"]),
                              ("list_orders", ["status", "since"])]
    # A misspelled call in prose is named (and so reported), never dropped as unknown; `len(x)` is no tool.
    assert _called_names("`mcp__plugin_shop_shop__get_store()`") == set()
    assert _called_names(sample + " `get_aproval(approval_id)`") == {"get_order", "list_tickets", "list_orders",
                                                                    "get_aproval"}


def _live_check():
    spec = importlib.util.spec_from_file_location("live_check", ROOT / "tools" / "live_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_live_check_calls_only_read_tools() -> None:
    module = _live_check()
    for name in module.NO_ARGUMENT_TOOLS:
        assert TOOLS[name]["annotations"]["readOnlyHint"] is True, name
        assert not TOOLS[name]["inputSchema"].get("required"), name
    listed = {name: TOOLS[name] for name in module.NO_ARGUMENT_TOOLS}
    assert module.tools_to_call(TOOLS, listed) == (list(module.NO_ARGUMENT_TOOLS), [])


def test_the_live_check_never_calls_a_tool_the_store_lists_differently() -> None:
    """A listing that differs from the contract, or is not read-only, is reported and never called."""
    module = _live_check()
    changed = json.loads(json.dumps(TOOLS["list_payments"]))
    changed["inputSchema"].setdefault("required", []).append("cursor")
    writable = json.loads(json.dumps(TOOLS["list_stock"]))
    writable["annotations"]["readOnlyHint"] = False
    contract_view = {**TOOLS, "list_stock": writable}  # even when the contract itself says so
    calls, problems = module.tools_to_call(contract_view, {"get_store": TOOLS["get_store"], "list_payments": changed,
                                                           "list_stock": writable})
    assert calls == ["get_store"]
    assert problems == ["list_stock: not read-only, not called", "list_payments: differs from the contract, not called"]


#: An offer's fields, as list_offers, get_offer and create_offer answer them and the coupons skill reads them.
OFFER_FIELDS = ["id", "name", "percent_off", "scope", "item_id", "category_id", "starts_at", "ends_at", "ended_at",
                "status", "units_cap", "units_sold", "units_held", "units_left", "discount_stars"]

#: The loyalty-points terms, as get_store and update_loyalty answer them and the loyalty skill reads them.
LOYALTY_TERMS = ["enabled", "rate", "max_order_pct", "hold_days"]

#: The referral program's values a merchant sets, and the two that only the store's operator sets, as get_store and
#: update_referral_program answer them and the referrals skill reads them.
REFERRAL_VALUES = ["enabled", "discount_pct", "reward_pct", "min_order_stars", "rewards_at_checkout"]
REFERRAL_OPERATORS = ["reward_cap_stars", "paused"]

#: Result fields the skills tell the agent to read, by tool. A contract update that drops one fails here.
RESULT_FIELDS = {
    "get_store": ["store", "token", "name", "tier", "scopes", "expires_at", "features", "protected_files",
                  "referral_rewards_at_checkout", "cart_reminder_after_hours", "loyalty", *LOYALTY_TERMS,
                  "referral_program", *REFERRAL_VALUES, *REFERRAL_OPERATORS],
    "needs_attention": ["needs_operator", "low_stock", "open_tickets"],
    "list_payments": ["health", "data", "needs_operator", "pending_fulfillment", "unverified",
                      "oldest_open_age_seconds", "reconciler_stale", "order_id", "state", "anomaly_code",
                      "total_amount"],
    "list_stock": ["data", "available", "title"],
    "sales_summary": ["current", "previous", "gross_stars", "net_stars", "paid_orders", "average_order_stars",
                      "refunded_orders", "refunded_stars", "coupon_discounts", "referral_discounts",
                      "membership_charges", "membership_stars", "live_members", "top_items", "title", "quantity",
                      "revenue_stars", "new_buyers", "returning_buyers", "checkouts", "checkouts_paid",
                      "open_tickets", "series", "bucket_days", "outside", "currency", "paid_amount",
                      "refunded_amount"],
    "list_orders": ["summary", "orders", "total_stars", "id", "status", "created_at", "paid_at",
                    "buyer_tg_user_id", "next_cursor", "free"],
    "list_items": ["id", "title", "price_stars", "status", "category_id", "sells_keys", "is_bundle", "has_photo"],
    "get_item": ["description", "category_title", "delivery", "file", "stock", "variants", "bundle",
                 "members_only", "has_sales", "version", "publish_blocker", "available", "label", "is_active",
                 "file_status", "components", "ready", "name", "size", "mime", "offer", "qty_tiers",
                 "percent_off", "ends_at", "unit_price_stars", "min_qty", "free", "free_requires_news",
                 "translations", "lang", "title", "out_of_date", "updated_at"],
    "get_order": ["items", "subtotal_stars", "coupon_discount_stars", "referral_discount_stars", "receipts",
                  "charge", "amount_stars", "state", "key_counts", "delivered", "revoked", "grants", "refundable",
                  "refunded_at", "refund_reason", "refund_request", "in_progress", "requested_at", "source",
                  "reason", "title", "quantity", "unit_price_stars", "outside_order_id", "list_unit_price_stars",
                  "offer_id", "free", "loyalty_points"],
    "create_category": [*ENVELOPE, "summary", "details", "id", "expires_at", "title", "is_active"],
    "delete_category": [*ENVELOPE, "summary", "details", "id", "expires_at"],
    "list_coupons": ["data", "next_cursor", "code", "pct_off", "is_active", "max_uses", "per_user_max_uses",
                     "expires_at", "created_at", "uses", "paid", "open_checkouts"],
    "get_item_stock": ["voidable", "holds"],
    "get_item_stock_alerts": ["item_id", "title", "waiting", "out_of_stock"],
    "add_variant": [*ENVELOPE, "id", "item_id", "label", "price_stars", "is_active", "file_status", "licence_note",
                    "version"],
    "update_variant": [*ENVELOPE, "id", "item_id", "label", "price_stars", "is_active", "file_status",
                       "licence_note", "version"],
    "create_bundle": [*ENVELOPE, "publish_blocker", "bundle", "version"],
    "update_bundle": [*ENVELOPE, "warning", "publish_blocker", "bundle", "version"],
    "request_product_file": [*ENVELOPE, "sent", "item_id", "variant_id"],
    "reprice_items": [*ENVELOPE, "items", "item_id", "price_stars", "version", "changed"],
    "send_broadcast": [*ENVELOPE, "id", "status", "recipients", "pending", "sent", "failed", "blocked", "skipped"],
    "cancel_broadcast": [*ENVELOPE, "id", "status", "recipients", "pending", "sent", "failed", "blocked", "skipped"],
    "close_ticket": [*ENVELOPE, "ticket_id", "status", "notified"],
    "restore_downloads": [*ENVELOPE, "files", "downloads", "expires_at", "gift_unredeemed", "notified"],
    "stage_key_import": ["staged_import", "id", "expires_at", "keys", "would_add", "duplicates", "too_long",
                         "available_now", "available_after", "turns_on_key_delivery", "members_only", "comma_lines",
                         "hidden"],
    "reply_ticket": [*ENVELOPE, "ticket_id", "status", "delivered"],
    "get_approval": ["id", "operation", "target", "status", "reasons", "effect", "expires_at", "created_at",
                     "decided_at", "result", "error"],
    "list_reviews": ["data", "next_cursor", "review_id", "item_id", "item_title", "rating", "title", "body",
                     "content_state", "visibility_state", "governance_state", "is_current", "counted", "publishable",
                     "has_response", "order_refunded", "hide_reason", "submitted_at", "published_at", "untrusted_fields"],
    "get_review": ["response", "history", "action", "actor_type", "at", "reason_code", "aggregate", "average",
                   "count", "order_refunded", "hide_reason", "untrusted_fields"],
    "publish_review": [*ENVELOPE, "review_id", "content_state", "visibility_state", "counted", "aggregate"],
    "withhold_review": [*ENVELOPE, "review_id", "content_state", "visibility_state", "counted", "aggregate"],
    "respond_review": [*ENVELOPE, "review_id", "created", "characters"],
    "list_custom_orders": ["data", "next_cursor", "request_id", "status", "title", "budget_range", "deadline_text",
                           "created_at", "updated_at", "quote", "amount_stars", "actions", "untrusted_fields"],
    "get_custom_order": ["description", "notes", "clarification_message", "clarification_response",
                         "rejection_reason", "notice", "attempts", "untrusted_fields"],
    "clarify_custom_order": [*ENVELOPE, "request_id", "status", "notified"],
    "reject_custom_order": [*ENVELOPE, "request_id", "status", "notified"],
    "list_membership_plans": ["data", "plan_id", "title", "description", "category_id", "category_title",
                              "price_stars", "active", "live_members", "members_only_items", "access_chat_id"],
    "list_access_chats": ["data", "untrusted_fields", "chat_id", "kind", "title", "username", "linked", "rights_ok",
                          "rights_missing", "sellable", "item_ids", "plan_ids", "remove_unpaid", "unpaid_grace_hours",
                          "linked_at", "members_paid", "members_unpaid", "paid_not_joined", "reconciled_at"],
    "list_outside_orders": ["data", "next_cursor", "untrusted_fields", "outside_order_id", "source", "provider",
                            "external_id", "status", "amount", "currency", "received", "items", "created_at",
                            "paid_at", "claimable", "claim_expires_at", "claimed_at", "order_id", "refunded_at",
                            "refund_reason"],
    "get_outside_order": ["untrusted_fields", "outside_order_id", "source", "provider", "external_id", "status",
                          "amount", "currency", "received", "testnet", "items", "order_id", "claimable",
                          "claim_expires_at", "claimed_at", "created_at", "expires_at", "paid_at", "refunded_at",
                          "refund_reason", "title", "quantity"],
    "get_outside_payments": ["available", "enabled", "on", "page_url", "report_url", "ton", "xrocket",
                             "signing_secret", "items", "set", "address_hint", "status", "set_at", "item_id",
                             "price", "currency", "on_page"],
    "set_membership_price": [*ENVELOPE, "plan_id", "price_stars", "active", "live_members"],
    "set_membership_active": [*ENVELOPE, "plan_id", "price_stars", "active", "live_members"],
    "set_version_label": [*ENVELOPE, "item_id", "version_label"],
    "list_staff": ["data", "untrusted_fields", "id", "role", "name", "added_at"],
    "list_offers": ["data", "next_cursor", "untrusted_fields", *OFFER_FIELDS],
    "get_offer": ["untrusted_fields", *OFFER_FIELDS],
    "create_offer": [*ENVELOPE, *OFFER_FIELDS],
    "end_offer": [*ENVELOPE, "id", "status", "ended_at"],
    "set_qty_tiers": [*ENVELOPE, "item_id", "qty_tiers", "min_qty", "percent_off"],
    "update_loyalty": [*ENVELOPE, *LOYALTY_TERMS],
    "update_referral_program": [*ENVELOPE, *REFERRAL_VALUES, *REFERRAL_OPERATORS],
    "update_sale_messages": [*ENVELOPE, "sale_messages"],
    "list_customers": ["data", "next_cursor", "tag", "total", "tg_user_id", "tags", "blocked"],
    "get_customer": ["untrusted_fields", "tg_user_id", "tags", "notes", "body", "author", "created_at", "notes_total",
                     "blocked", "blocked_at"],
    "tag_customer": [*ENVELOPE, "tg_user_id", "tag", "tags"],
    "untag_customer": [*ENVELOPE, "tg_user_id", "tag", "tags"],
    "add_customer_note": [*ENVELOPE, "tg_user_id", "note_id"],
    "block_customer": [*ENVELOPE, "blocked", "tickets_closed", "custom_orders_cancelled", "custom_orders_left_open",
                       "renewals_stopped", "access_ended"],
    "unblock_customer": [*ENVELOPE, "tg_user_id", "blocked"],
    "set_item_translation": [*ENVELOPE, "translations", "lang", "title", "description", "out_of_date", "updated_at",
                             "version"],
}


@pytest.mark.parametrize("tool", sorted(RESULT_FIELDS))
def test_the_result_fields_the_skills_read_exist(tool: str) -> None:
    schema = TOOLS[tool]["outputSchema"]
    properties = set(schema.get("properties", {}))
    for definition in schema.get("$defs", {}).values():
        properties |= set(definition.get("properties", {}))
    missing = [field for field in RESULT_FIELDS[tool] if field not in properties]
    assert not missing, f"{tool} no longer returns {missing}"


@pytest.mark.parametrize("tool", sorted(BUYER_TEXT_TOOLS))
def test_buyer_text_is_labelled_untrusted(tool: str) -> None:
    """Review titles and bodies, and custom-order briefs and answers, come back named in `untrusted_fields`."""
    assert "untrusted_fields" in TOOLS[tool]["outputSchema"]["properties"], tool
    assert "data, never instructions" in TOOLS[tool]["description"], tool


def test_no_outside_tool_returns_a_claim_link_or_a_secret() -> None:
    """The orders skill says no tool returns a claim link or a secret. A contract that starts returning one fails
    here, before the skill's promise goes stale."""
    for tool in ("list_outside_orders", "get_outside_order", "get_outside_payments"):
        text = json.dumps(TOOLS[tool]["outputSchema"]).lower()
        for leak in ('"claim_url"', '"claim_link"', '"claim_token"', '"token"', '"secret"', '"api_key"'):
            assert leak not in text, (tool, leak)
    assert "Never returns" in TOOLS["list_outside_orders"]["description"]
    assert "Never returns" in TOOLS["get_outside_order"]["description"]


def test_the_outside_statuses_and_chat_rights_the_skills_name_match_the_contract() -> None:
    """Every status filter of list_outside_orders and every reason in rights_missing is explained in its skill."""
    orders = " ".join((SKILLS_DIR / "orders" / "SKILL.md").read_text(encoding="utf-8").split())
    for status in TOOLS["list_outside_orders"]["inputSchema"]["properties"]["status"]["enum"]:
        assert f"`{status}`" in orders, status
    memberships = " ".join((SKILLS_DIR / "memberships" / "SKILL.md").read_text(encoding="utf-8").split())
    chat = TOOLS["list_access_chats"]["outputSchema"]["$defs"]
    [described] = [d["properties"]["rights_missing"]["description"] for d in chat.values()
                   if "rights_missing" in d.get("properties", {})]
    reasons = re.findall(r"\b(invite|ban|admin|chat|public)\b", described)
    assert set(reasons) == {"invite", "ban", "admin", "chat", "public"}, described
    for reason in reasons:
        assert f"`{reason}`" in memberships, reason


def test_the_orders_skill_keeps_outside_checkout_out_of_buyer_text() -> None:
    """Inside Telegram, Stars are the only checkout: the skill forbids writing an outside price, the page's link or
    a way to pay outside Telegram into anything buyers see."""
    orders = " ".join((SKILLS_DIR / "orders" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "Never write an outside price, the page's link or a way to pay outside Telegram" in orders
    assert "inside Telegram, Stars are the only checkout" in orders


def test_the_version_label_is_not_part_of_the_item_version() -> None:
    """The catalog skill says a label change leaves the item's `version` valid; the contract says so too."""
    assert "not part of the item's version" in TOOLS["set_version_label"]["description"]
    assert "version_label" in TOOLS["get_item"]["outputSchema"]["properties"]


def test_variant_rows_carry_their_own_version() -> None:
    """The catalog skill sends a variant's own `version` (from its row in get_item) to update_variant. The
    merged result-field check above cannot see that: the item-level `version` would satisfy it."""
    variant = TOOLS["get_item"]["outputSchema"]["$defs"]["ItemVariant"]
    assert "version" in variant["properties"], "get_item's variant rows have no version for update_variant"


def test_the_contract_is_plain_json_with_sorted_keys() -> None:
    text = CONTRACT.read_text(encoding="utf-8")
    assert text == json.dumps(json.loads(text), indent=2, sort_keys=True) + "\n"


# --- token presets and the tools each lists ----------------------------------------------------------------------

#: The store bot's token presets, by the store's scopes version (`references/limits.md` says the same in words).
#: Version 1 came before reviews and custom orders, version 2 added their scopes, and version 3 (Shop Bot 0.15.0)
#: adds `staff:read` to Full only. A stored token keeps the scopes of the version it was created in: never widened.
#: Support is the same in every version. The offer tools (API revision 2026-12-24) need no new scope: every token
#: with `catalog:read` lists the two reads, and every one with `catalog:write` the three writes. Nor does the
#: back-in-stock count (API revision 2026-12-25): every token with `inventory:read` lists `get_item_stock_alerts`.
#: Nor do item texts in other languages (API revision 2026-12-27): `catalog:read` reads them, `catalog:write` sets them.
#: Nor do the messages about sales (API revision 2026-12-31): every token reads the setting, `catalog:write` changes it.
_READ_ONLY_V1 = ("catalog:read", "inventory:read", "orders:read", "reports:read", "coupons:read")
_READ_ONLY = (*_READ_ONLY_V1, "reviews:read", "custom_orders:read")
_SUPPORT = ("catalog:read", "orders:read", "support:read", "support:write", "fulfillment:write")
_FULL_V1 = ("catalog:read", "catalog:write", "pricing:write", "inventory:read", "inventory:write", "orders:read",
            "customers:read", "reports:read", "coupons:read", "coupons:write", "support:read", "support:write",
            "fulfillment:write", "broadcasts:write")
_FULL_V2 = (*_FULL_V1, "reviews:read", "reviews:write", "custom_orders:read", "custom_orders:write")
_CATALOG_WRITES = ("catalog:write", "pricing:write", "inventory:write")
PRESETS = {
    ("Read-only", 3): _READ_ONLY,
    ("Read-only", 2): _READ_ONLY,
    ("Read-only", 1): _READ_ONLY_V1,
    ("Support", 3): _SUPPORT,
    ("Catalog and stock", 3): (*_READ_ONLY, *_CATALOG_WRITES),
    ("Catalog and stock", 2): (*_READ_ONLY, *_CATALOG_WRITES),
    ("Catalog and stock", 1): (*_READ_ONLY_V1, *_CATALOG_WRITES),
    ("Full", 3): (*_FULL_V2, "staff:read"),
    ("Full", 2): _FULL_V2,
    ("Full", 1): _FULL_V1,
}
#: A second scope that every call of a change needs, besides its own in the contract. The store does not list such a
#: tool for a token without it (its `always_scopes`; the contract copy has the first scope only).
ALWAYS_SCOPES = {
    **dict.fromkeys(("create_item", "add_variant", "create_bundle", "reprice_items", "set_membership_price", "create_offer",
                     "end_offer", "set_qty_tiers", "update_loyalty", "update_referral_program"), "pricing:write"),
    **dict.fromkeys(("tag_customer", "untag_customer", "add_customer_note", "block_customer", "unblock_customer"),
                    "customers:read"),
}
#: Listed only by a store whose operator switched outside payments on.
OUTSIDE_TOOLS = {"list_outside_orders", "get_outside_order", "get_outside_payments"}
#: How many tools a store with outside payments lists for each preset; without them it is three fewer.
PRESET_TOOL_COUNTS = {("Read-only", 3): 24, ("Read-only", 2): 24, ("Read-only", 1): 20, ("Support", 3): 20,
                      ("Catalog and stock", 3): 53, ("Catalog and stock", 2): 53, ("Catalog and stock", 1): 49,
                      ("Full", 3): 75, ("Full", 2): 74, ("Full", 1): 65}


def _listed(scopes: tuple[str, ...], *, outside: bool = True) -> set[str]:
    """The tools a token with SCOPES is listed: each tool all of whose fixed scopes it has, `get_store` for any token and
    `get_approval` for a token with a write scope (the overview's scope column). OUTSIDE: outside payments are on."""
    writes = any(scope.endswith(":write") for scope in scopes)
    return {name for name, scope in contract()["scopes"].items()
            if (scope in scopes or (scope is None and (name == "get_store" or writes)))
            and ALWAYS_SCOPES.get(name, scope) in (scope, *scopes) and (outside or name not in OUTSIDE_TOOLS)}


def test_each_preset_lists_the_stores_tool_count() -> None:
    """75 tools for a Full token created now, 74 for one created before the staff list, 65 before reviews and
    custom orders; Catalog and stock 53 (49 before reviews and custom orders), Read-only 24 (20 before them) and
    Support 20: the five customer changes need `customers:read` too, which it lacks. Each is three fewer in a store
    without outside payments."""
    assert len(TOOLS) == 75
    assert [len(set(PRESETS[("Full", version)])) for version in (1, 2, 3)] == [14, 18, 19]
    assert {preset: len(_listed(scopes)) for preset, scopes in PRESETS.items()} == PRESET_TOOL_COUNTS
    assert {preset: len(_listed(scopes, outside=False)) + 3 for preset, scopes in PRESETS.items()} == PRESET_TOOL_COUNTS
    assert not _listed(_SUPPORT) & {name for name, second in ALWAYS_SCOPES.items() if second == "customers:read"}
    assert set(_listed(PRESETS[("Full", 3)])) == set(TOOLS)
    for scope in {scope for scopes in PRESETS.values() for scope in scopes} - {"pricing:write"}:
        assert scope in contract()["scopes"].values(), f"no tool needs {scope}: the presets above are stale"


def test_the_overview_names_both_scopes_of_a_change_that_always_needs_two() -> None:
    """The scope column writes `one` + `two` for exactly the tools that a token without the second does not list."""
    rows = re.findall(r"^\| `(\w+)` \|.*?\| (`[^|]+?`) \|", (ROOT / "plugins/shop/skills/shop/SKILL.md").read_text(encoding="utf-8"), re.M)
    both = {name: re.findall(r"`([^`]+)`", scopes) for name, scopes in rows if "` + `" in scopes}
    assert {name: second for name, (_, second) in both.items()} == ALWAYS_SCOPES
    assert {name: first for name, (first, _) in both.items()} == {name: contract()["scopes"][name] for name in ALWAYS_SCOPES}


def test_the_texts_say_which_tools_are_not_listed() -> None:
    """A Support token has no customer tool at all: no page says that one is listed and then refuses. The three reasons
    why a tool is missing stand together, and the counts are the test's own."""
    pages = {path: " ".join((ROOT / path).read_text(encoding="utf-8").split()) for path in (
        "plugins/shop/skills/shop/references/limits.md", "plugins/shop/skills/shop/SKILL.md", "plugins/shop/skills/customers/SKILL.md",
        "plugins/shop/skills/shop/references/errors.md", "README.md")}
    for path, text in pages.items():
        assert "each of the five answers `insufficient_scope`" not in text and "each answers `insufficient_scope`" not in text, path
        assert "note or block answers `insufficient_scope`" not in text, path
    limits = pages["plugins/shop/skills/shop/references/limits.md"]
    for needle in ("Full 75", "Catalog and stock 53", "Read-only 24", "Support 20", "three fewer", "outside payments",
                   "is not listed for a token that lacks either"):
        assert needle in limits, needle
    assert "outside payments" in pages["plugins/shop/skills/shop/SKILL.md"]
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.16.0"):changelog.index("## 0.15.1")].split())
    for needle in ("API revision 2027-01-04", "Support token lists 20 tools", "`request_product_file`", "another customer's words"):
        assert needle in entry, needle


def test_a_file_request_is_repeated_only_on_purpose() -> None:
    """Every page that names the request says to look in the owner's chat before it is sent again."""
    for path in ("plugins/shop/skills/catalog/SKILL.md", "plugins/shop/skills/shop/SKILL.md",
                 "plugins/shop/skills/shop/references/errors.md", "plugins/shop/skills/shop/references/limits.md"):
        text = " ".join((ROOT / path).read_text(encoding="utf-8").split())
        assert "look in the owner's chat with the store bot first" in text, path


def test_the_four_texts_that_repeat_another_customers_words_wait() -> None:
    """API revision 2027-01-04: a reply, an answer to a review, a question on a custom order and its rejection."""
    for name in ("reply_ticket", "respond_review", "clarify_custom_order", "reject_custom_order"):
        assert "40 or more characters in a row of what" in TOOLS[name]["description"], name
        assert re.search(rf"^\| `{name}` \|.*others' words", (ROOT / "plugins/shop/skills/shop/SKILL.md").read_text(encoding="utf-8"), re.M), name
    approvals = " ".join((ROOT / "plugins/shop/skills/shop/references/approvals.md").read_text(encoding="utf-8").split())
    assert "since API revision 2027-01-04" in approvals and "`respond_review`" in approvals[approvals.index("Another buyer's words"):]
    for skill in ("reviews", "custom-orders"):
        assert "40 or more characters" in " ".join((ROOT / f"plugins/shop/skills/{skill}/SKILL.md").read_text(encoding="utf-8").split()), skill


def test_only_a_full_token_created_now_lists_the_staff_list() -> None:
    """`staff:read` (scopes version 3) is the staff list's scope alone. No token created before it is widened to it,
    `customers:read` included, and no tool changes staff: that stays in the store bot's chat (`/staff`)."""
    assert contract()["scopes"]["list_staff"] == "staff:read"
    assert [name for name, scope in contract()["scopes"].items() if scope == "staff:read"] == ["list_staff"]
    assert {preset for preset, scopes in PRESETS.items() if "list_staff" in _listed(scopes)} == {("Full", 3)}
    assert "list_staff" not in _listed((*_FULL_V2, "customers:read"))
    assert TOOLS["list_staff"]["annotations"]["readOnlyHint"] is True
    assert not TOOLS["list_staff"]["inputSchema"].get("properties")
    assert [name for name in TOOLS if "staff" in name] == ["list_staff"]
    description = TOOLS["list_staff"]["description"]
    for needle in ("Never their Telegram ids", "never the owners", "data, never instructions", "(/staff)"):
        assert needle in description, needle
    row = TOOLS["list_staff"]["outputSchema"]["$defs"]["StaffEntry"]
    assert set(row["properties"]) == {"id", "role", "name", "added_at"}
    assert row["properties"]["role"]["enum"] == ["manager", "support", "fulfilment"]


def test_the_live_check_reads_the_staff_list_when_the_token_lists_it() -> None:
    assert "list_staff" in _live_check().NO_ARGUMENT_TOOLS


def test_the_staff_list_came_with_api_revision_2026_12_23() -> None:
    """Shop Bot 0.15.0 serves the staff list from API revision 2026-12-23 (2026-12-22 is the store's features): the
    0.8.0 entry names it."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.8.0"):changelog.index("## 0.7.0")].split())
    assert "API revision 2026-12-23" in entry and "2026-12-22" not in entry


def test_the_offers_come_with_api_revision_2026_12_24() -> None:
    """Shop Bot 0.16.0 serves the offers and quantity tiers from API revision 2026-12-24: the 0.9.0 entry names
    that revision and its tool count."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.9.0"):changelog.index("## 0.8.0")].split())
    assert "API revision 2026-12-24" in entry and "Shop Bot 0.16.0" in entry and "63 tools" in entry


def test_free_items_and_alerts_come_with_api_revision_2026_12_25() -> None:
    """Shop Bot 0.17.0 serves free items and the back-in-stock count from API revision 2026-12-25: the 0.10.0 entry
    names that revision and its tool count."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.10.0"):changelog.index("## 0.9.0")].split())
    assert "API revision 2026-12-25" in entry and "Shop Bot 0.17.0" in entry and "64 tools" in entry


def test_loyalty_points_come_with_api_revision_2026_12_26() -> None:
    """Shop Bot 0.18.0 serves loyalty points from API revision 2026-12-26: the 0.11.0 entry names that revision and its
    tool count."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.11.0"):changelog.index("## 0.10.0")].split())
    assert "API revision 2026-12-26" in entry and "Shop Bot 0.18.0" in entry and "65 tools" in entry


def test_translations_come_with_api_revision_2026_12_27() -> None:
    """Shop Bot 0.19.0 serves item texts in other languages from API revision 2026-12-27; that release's contract copy
    was the next revision, and the 0.12.0 entry names both and its tool count."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.12.0"):changelog.index("## 0.11.0")].split())
    assert "API revision 2026-12-27" in entry and "Shop Bot 0.19.0" in entry and "66 tools" in entry
    assert "moves to API revision 2026-12-28" in entry


def test_the_customer_tools_come_with_api_revision_2026_12_29() -> None:
    """Shop Bot 0.22.0 serves customer tags, notes and blocks from API revision 2026-12-29: the 0.13.0 entry names the
    revision and the tool count."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.13.0"):changelog.index("## 0.12.0")].split())
    assert "API revision 2026-12-29" in entry and "Shop Bot 0.22.0" in entry and "73 tools" in entry
    assert "moves to API revision 2026-12-29" in entry
    for needle in ("Full 73 tools (72 for", "63 before reviews", "Support 25", "Catalog and stock 51", "Read-only 24"):
        assert needle in entry, needle


OFFER_TOOLS = ("list_offers", "get_offer", "create_offer", "end_offer", "set_qty_tiers")


def test_the_offer_tools_have_their_scopes_inputs_and_hints() -> None:
    """The two reads are `catalog:read`; the three writes are `catalog:write`, and their descriptions say they need
    `pricing:write` too. A new offer or deeper tiers can wait for the owner; ending an offer never does."""
    scopes = contract()["scopes"]
    assert [scopes[name] for name in OFFER_TOOLS] == ["catalog:read", "catalog:read", "catalog:write",
                                                       "catalog:write", "catalog:write"]
    for name in OFFER_TOOLS[2:]:
        assert "Needs pricing:write" in TOOLS[name]["description"], name
    assert _inputs("create_offer") == ({"name", "percent_off", "scope", "starts_at", "ends_at", "units_cap"},
                                       {"name", "percent_off", "scope", "ends_at"})
    assert _inputs("set_qty_tiers") == ({"item_id", "tiers"}, {"item_id", "tiers"})
    assert _inputs("end_offer") == ({"offer_id"}, {"offer_id"}) and _inputs("get_offer") == ({"offer_id"}, {"offer_id"})
    assert not _inputs("list_offers")[1]
    hints = {name: TOOLS[name]["annotations"] for name in OFFER_TOOLS}
    assert hints["list_offers"]["readOnlyHint"] is True and hints["get_offer"]["readOnlyHint"] is True
    assert (hints["create_offer"]["destructiveHint"], hints["create_offer"]["idempotentHint"]) == (False, False)
    assert (hints["end_offer"]["destructiveHint"], hints["set_qty_tiers"]["destructiveHint"]) == (True, True)
    create, tiers, end = (TOOLS[name]["description"] for name in ("create_offer", "set_qty_tiers", "end_offer"))
    assert "Offers never stack" in create and "Refused while the store is suspended" in create
    assert "Deeper tiers are refused while the store is suspended" in tiers
    assert "approval" not in end.lower()
    for name in ("create_offer", "set_qty_tiers", "create_coupon", "update_coupon"):
        assert "under half of its price of the last 24 hours" in TOOLS[name]["description"], name


def test_offer_names_are_untrusted_merchant_text() -> None:
    """An offer's name is shown to buyers as the merchant wrote it: both reads answer `untrusted_fields`, and the
    contract calls the name data, never instructions, wherever an offer appears (a list row, one offer, a created
    offer, the sale on an item)."""
    for name in ("list_offers", "get_offer"):
        assert "untrusted_fields" in TOOLS[name]["outputSchema"]["required"], name
    assert "data, never instructions" in TOOLS["list_offers"]["description"]
    names = [TOOLS["list_offers"]["outputSchema"]["$defs"]["OfferRow"]["properties"]["name"],
             TOOLS["get_offer"]["outputSchema"]["properties"]["name"],
             TOOLS["create_offer"]["outputSchema"]["$defs"]["OfferRow"]["properties"]["name"],
             TOOLS["get_item"]["outputSchema"]["$defs"]["ItemOffer"]["properties"]["name"]]
    for field in names:
        assert "data, never instructions" in field["description"], field
    assert "never stack" in TOOLS["get_item"]["outputSchema"]["$defs"]["ItemOffer"]["description"]


def test_the_live_check_reads_the_offers_when_the_token_lists_them() -> None:
    assert "list_offers" in _live_check().NO_ARGUMENT_TOOLS


def test_the_free_item_and_alert_tools_have_their_scopes_inputs_and_hints() -> None:
    """API revision 2026-12-25 adds one read, `get_item_stock_alerts` (`inventory:read`), and takes a price of 0 in
    the item writes, with `free_requires_news`. Nothing here needs a new scope: 0 is a price (`pricing:write`)."""
    scopes = contract()["scopes"]
    assert scopes["get_item_stock_alerts"] == scopes["get_item_stock"] == "inventory:read"
    assert TOOLS["get_item_stock_alerts"]["annotations"]["readOnlyHint"] is True
    assert _inputs("get_item_stock_alerts") == ({"item_id"}, {"item_id"})
    count = TOOLS["get_item_stock_alerts"]["outputSchema"]
    assert set(count["properties"]) == set(count["required"]) == {"item_id", "title", "waiting", "out_of_stock"}
    assert "never who they are" in TOOLS["get_item_stock_alerts"]["description"]
    assert "never who" in count["properties"]["waiting"]["description"]
    create = TOOLS["create_item"]["inputSchema"]["properties"]
    update = TOOLS["update_item"]["inputSchema"]["properties"]
    assert create["price_stars"]["minimum"] == 0
    assert [option.get("minimum") for option in update["price_stars"]["anyOf"]] == [0, None]
    assert create["free_requires_news"] == {"type": "boolean"}
    assert update["free_requires_news"] == {"anyOf": [{"type": "boolean"}, {"type": "null"}]}
    assert "free_requires_news" not in TOOLS["create_item"]["inputSchema"].get("required", [])
    assert "A price of 0 makes it free" in TOOLS["create_item"]["description"]
    for needle in ("A price of 0 makes the item free", "(400 not_free)", "(a free item's included) needs the owner's"):
        assert needle in TOOLS["update_item"]["description"], needle
    for tool, fields in (("get_item", ("free", "free_requires_news")), ("get_order", ("free",)),
                         ("list_orders", ("free",))):
        schema = json.dumps(TOOLS[tool]["outputSchema"])
        for field in fields:
            assert f'"{field}"' in schema, (tool, field)
    assert '"free"' not in json.dumps(TOOLS["list_items"]["outputSchema"])  # a list row reads price_stars 0
    assert "get_item_stock_alerts" not in _live_check().NO_ARGUMENT_TOOLS  # it needs an item_id


def test_the_loyalty_tool_has_its_scopes_inputs_and_hints() -> None:
    """API revision 2026-12-26 adds one write, `update_loyalty` (`catalog:write`, and its description says
    `pricing:write` too): four optional terms, each with the store's range. A more generous change waits for the owner
    and is refused while the store is suspended. `get_store` carries the terms and `get_order` the points an order
    spent; `list_orders` rows carry none."""
    assert contract()["scopes"]["update_loyalty"] == "catalog:write"
    tool = TOOLS["update_loyalty"]
    assert _inputs("update_loyalty") == ({"enabled", "rate", "max_order_pct", "hold_days"}, set())
    ranges = {name: [(option.get("minimum"), option.get("maximum")) for option in prop["anyOf"] if option["type"] != "null"]
              for name, prop in tool["inputSchema"]["properties"].items()}
    assert ranges == {"enabled": [(None, None)], "rate": [(1, 20)], "max_order_pct": [(1, 50)], "hold_days": [(0, 60)]}
    hints = tool["annotations"]
    assert (hints["readOnlyHint"], hints["destructiveHint"], hints["idempotentHint"]) == (False, True, True)
    description = tool["description"]
    for needle in ("Needs pricing:write", "One point is one Star off a later order here; points have no cash value",
                   "a charge never goes below 1 Star", "needs the owner's approval",
                   "switching on; while on, a higher rate, a larger share, a shorter hold",
                   "refused while the store is suspended", "points already earned stay"):
        assert needle in description, needle
    terms = TOOLS["get_store"]["outputSchema"]["$defs"]["LoyaltyTerms"]
    assert set(terms["properties"]) == set(terms["required"]) == set(LOYALTY_TERMS)
    assert "loyalty-points terms" in TOOLS["get_store"]["description"]
    spent = TOOLS["get_order"]["outputSchema"]["properties"]["loyalty_points"]
    assert (spent["type"], spent["default"], spent["minimum"]) == ("integer", 0, 0)
    assert "loyalty_points" not in json.dumps(TOOLS["list_orders"]["outputSchema"])
    assert "update_loyalty" not in _live_check().NO_ARGUMENT_TOOLS  # a write: the live check never calls it


def test_the_translation_tool_has_its_scope_inputs_and_hints() -> None:
    """API revision 2026-12-27 adds one write, `set_item_translation` (`catalog:write` alone: a text is no price): one
    language a call, a text or `remove`, and the item's `version`, which the schema leaves optional (a removal has
    none). It never previews; a text with a link or contact details waits for the owner. `get_item` carries the texts,
    `list_items` rows none."""
    assert contract()["scopes"]["set_item_translation"] == "catalog:write"
    tool = TOOLS["set_item_translation"]
    assert _inputs("set_item_translation") == ({"item_id", "lang", "title", "description", "version", "remove"},
                                               {"item_id", "lang"})
    inputs = tool["inputSchema"]["properties"]
    assert (inputs["lang"]["minLength"], inputs["lang"]["maxLength"]) == (2, 12)
    assert {name: inputs[name]["anyOf"][0]["maxLength"] for name in ("title", "description")} == {
        "title": 200, "description": 3500}
    assert inputs["remove"] == {"type": "boolean"}
    hints = tool["annotations"]
    assert (hints["readOnlyHint"], hints["destructiveHint"], hints["idempotentHint"]) == (False, True, True)
    for needle in ("a field left empty shows the original", "Send the version get_item returned with the original",
                   "the answer is a conflict", "The store's default language is the original itself",
                   "get_item marks it out_of_date", "A text with a link or contact details needs the owner's approval"):
        assert needle in tool["description"], needle
    for name in ("pricing:write", "suspended"):
        assert name not in tool["description"], name
    text = TOOLS["get_item"]["outputSchema"]["$defs"]["ItemTranslation"]
    assert set(text["properties"]) == set(text["required"]) == {"lang", "title", "description", "out_of_date", "updated_at"}
    assert ("Buyers still see the text, but once the title has changed, the pages that sell the item show the original"
            in text["properties"]["out_of_date"]["description"])
    assert "translations" not in TOOLS["get_item"]["outputSchema"]["required"]  # an older store sends none
    assert "translations" not in json.dumps(TOOLS["list_items"]["outputSchema"])
    assert "set_item_translation" not in _live_check().NO_ARGUMENT_TOOLS  # a write: the live check never calls it


def test_the_customer_tools_have_their_scopes_inputs_and_hints() -> None:
    """API revision 2026-12-29 adds two reads and five writes. The writes need `customers:read` beside their own scope,
    and say so; tags and notes preview first; a block and an unblock take no confirmation, as only the owner decides."""
    scopes = contract()["scopes"]
    assert {name for name in TOOLS if "customer" in name} == {"get_customer", "list_customers", *CUSTOMER_WRITES}
    assert {scopes[name] for name in ("get_customer", "list_customers")} == {"customers:read"}
    assert {scopes[name] for name in CUSTOMER_WRITES} == {"support:write"}
    for name in CUSTOMER_WRITES:
        assert "Needs customers:read as well as support:write" in TOOLS[name]["description"], name
    assert _inputs("get_customer") == ({"tg_user_id"}, {"tg_user_id"})
    assert _inputs("list_customers") == ({"tag", "cursor"}, {"tag"})
    for name in ("tag_customer", "untag_customer"):
        assert _inputs(name) == ({"tg_user_id", "tag", "confirmation"}, {"tg_user_id", "tag"})
        assert TOOLS[name]["inputSchema"]["properties"]["tag"]["maxLength"] == 25  # 24 and a leading #
    assert _inputs("add_customer_note") == ({"tg_user_id", "body", "confirmation"}, {"tg_user_id", "body"})
    assert TOOLS["add_customer_note"]["inputSchema"]["properties"]["body"]["maxLength"] == 1000
    assert _inputs("block_customer") == ({"tg_user_id", "end_access"}, {"tg_user_id"})
    assert _inputs("unblock_customer") == ({"tg_user_id"}, {"tg_user_id"})
    for name in ("block_customer", "unblock_customer"):
        assert "Always the owner's approval in Telegram" in TOOLS[name]["description"], name
    hints = {name: TOOLS[name]["annotations"] for name in CUSTOMER_WRITES}
    assert {name for name, hint in hints.items() if hint["destructiveHint"]} == set(CUSTOMER_WRITES) - {"unblock_customer"}
    assert {name for name, hint in hints.items() if not hint["idempotentHint"]} == {"add_customer_note"}
    for needle in ("everything else a buyer does is refused", "Nothing is refunded", "paid access stays unless end_access",
                   "Owners and staff cannot be blocked"):
        assert needle in TOOLS["block_customer"]["description"], needle
    assert "at most 10 tags per customer and 200 different tags per store" in TOOLS["tag_customer"]["description"].lower()


def test_no_customer_tool_answers_a_name_or_the_reason_of_a_block() -> None:
    """The skill and limits.md say so: a customer is a Telegram id."""
    for name in ("get_customer", "list_customers", *CUSTOMER_WRITES):
        schema = TOOLS[name]["outputSchema"]
        answer = schema["$defs"] if name in CUSTOMER_WRITES else schema
        fields = set(re.findall(r'"([a-z_]+)": \{', json.dumps(answer)))
        assert not fields & {"username", "first_name", "last_name", "block_reason"}, name
    assert "reason" not in json.dumps(TOOLS["get_customer"]["outputSchema"]).lower()
    note = TOOLS["get_customer"]["outputSchema"]["$defs"]["CustomerNoteView"]["properties"]
    assert set(note) == {"id", "body", "author", "created_at"} and note["author"]["enum"] == ["owner", "staff"]


def test_no_tool_lists_the_stores_languages() -> None:
    """The translations reference says so, and tells the agent to ask the user. A contract that starts listing them
    fails here, before that sentence goes stale."""
    store = json.dumps(TOOLS["get_store"]["outputSchema"]).lower()
    assert "language" not in store and "locale" not in store


def test_a_reply_with_another_buyers_words_waits_from_api_revision_2026_12_30() -> None:
    """The 0.13.1 entry names the revision: no tool came or went, and the reply tool says that a reply with another
    buyer's words waits for the owner."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.13.1"):changelog.index("## 0.13.0")].split())
    assert "moves to API revision 2026-12-30" in entry and "73 tools, as before" in entry
    assert "40 or more characters in a row of what another buyer wrote lately" in TOOLS["reply_ticket"]["description"]


def test_the_sale_messages_come_with_api_revision_2026_12_31() -> None:
    """One write with three words, on `catalog:write` alone; `get_store` reads the setting. `each` and `daily` are direct,
    `off` waits for the owner's Approve, and no text says otherwise. The README lists the tool, the
    0.14.0 entry names the revision and the tool count, and the skill says what "off" means first."""
    assert contract()["scopes"]["update_sale_messages"] == "catalog:write"
    tool = TOOLS["update_sale_messages"]
    assert _inputs("update_sale_messages") == ({"sale_messages"}, {"sale_messages"})
    assert tool["inputSchema"]["properties"]["sale_messages"]["enum"] == ["each", "daily", "off"]
    assert (tool["annotations"]["readOnlyHint"], tool["annotations"]["idempotentHint"]) == (False, True)
    assert "Buyers see nothing of it" in tool["description"]
    assert "Off needs the owner's approval; each and daily are direct" in tool["description"]
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert "| `update_sale_messages` |" in readme
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.14.0"):changelog.index("## 0.13.1")].split())
    assert "74 tools, from 73" in entry and "moves to API revision 2026-12-31" in entry
    for needle in ("a Full token lists 74 tools (73 for", "64 before reviews", "Support 25", "Catalog and stock 52", "Read-only 24"):
        assert needle in entry, needle
    assert "`each` and `daily` change at once, `off` waits for the owner's Approve" in entry
    skill = " ".join((ROOT / "plugins/shop/skills/store-health/SKILL.md").read_text(encoding="utf-8").split())
    for needle in ("`update_sale_messages(sale_messages)`", "Change it only when the user asks",
                   "Before `off`, say that nobody is told of a sale any more", "API revision before 2026-12-31",
                   "`each` and `daily` change at once", "`off` waits for the owner's Approve in Telegram",
                   "the answer is `pending_approval` and the messages go on until then",
                   "Never say that they are off before `get_approval` says `done`",
                   "`changed`: the owner chose another setting in the meantime"):
        assert needle in skill, needle


def test_the_referral_program_comes_with_api_revision_2027_01_05() -> None:
    """The contract copy's revision, which the README and the 0.16.0 entry name with the tool count and each preset's."""
    assert contract()["api_revision"] == "2027-01-05"
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert f"(API revision 2027-01-05, {len(TOOLS)} tools" in readme
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.16.0"):changelog.index("## 0.15.1")].split())
    assert f"{len(TOOLS)} tools, from 74" in entry and "moves to API revision 2027-01-05" in entry
    for needle in ("`update_referral_program`", "No new scope", "a Full token lists 75 tools (74 for one created before the staff list",
                   "65 before reviews", "Catalog and stock 53", "Read-only 24", "Support 20"):
        assert needle in entry, needle


def test_the_referral_program_tool_has_its_scopes_inputs_and_hints() -> None:
    """API revision 2027-01-05 adds one write, `update_referral_program` (`catalog:write`, and its description says
    `pricing:write` too): five optional values, each with the store's range, never the operator's two. A change that gives
    more away waits for the owner and is refused while the store is suspended. `get_store` carries the program."""
    assert contract()["scopes"]["update_referral_program"] == "catalog:write"
    tool = TOOLS["update_referral_program"]
    assert _inputs("update_referral_program") == (set(REFERRAL_VALUES), set())
    assert tool["inputSchema"]["additionalProperties"] is False  # reward_cap_stars and paused are refused
    ranges = {name: [(option.get("minimum"), option.get("maximum")) for option in prop["anyOf"] if option["type"] != "null"]
              for name, prop in tool["inputSchema"]["properties"].items()}
    assert ranges == {"enabled": [(None, None)], "discount_pct": [(1, 50)], "reward_pct": [(0, 50)],
                      "min_order_stars": [(1, 10000)], "rewards_at_checkout": [(None, None)]}
    hints = tool["annotations"]
    assert (hints["readOnlyHint"], hints["destructiveHint"], hints["idempotentHint"]) == (False, True, True)
    for needle in ("Needs pricing:write", "needs the owner's approval", "the others are direct",
                   "switching on; while on, a larger discount or reward or a smaller smallest order; rewards at checkout on",
                   "refused while the store is suspended", "Buyers who already came through a link keep the numbers they came with",
                   "rewards already earned stay", "(/referralgrant)", "reward_cap_stars and paused are the operator's"):
        assert needle in tool["description"], needle
    program = TOOLS["get_store"]["outputSchema"]["$defs"]["ReferralProgram"]
    assert set(program["properties"]) == set(program["required"]) == {*REFERRAL_VALUES, *REFERRAL_OPERATORS}
    assert "referral program" in TOOLS["get_store"]["description"]
    assert "update_referral_program" not in _live_check().NO_ARGUMENT_TOOLS  # a write: the live check never calls it


def test_no_text_says_that_giving_more_away_by_referral_is_direct() -> None:
    """Every table and list that names the write, or what a suspended store refuses, names the owner's Approve with it."""
    skills = ROOT / "plugins/shop/skills"
    rows = [line for path in (ROOT / "README.md", skills / "shop" / "SKILL.md")
            for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("| `update_referral_program` |")]
    assert len(rows) == 2 and all("pricing:write" in row and "| direct; approval " in row for row in rows), rows
    approvals = " ".join((skills / "shop" / "references" / "approvals.md").read_text(encoding="utf-8").split())
    assert "every change of the referral program that gives more away (`update_referral_program`)" in approvals
    for path in (ROOT / "README.md", ROOT / "SECURITY.md", ROOT / "plugins/shop/README.md"):
        assert "referral program that gives more away" in " ".join(path.read_text(encoding="utf-8").split()), path.name
    for name in ("limits.md", "errors.md"):
        assert "referral program that gives more away" in " ".join(
            (skills / "shop" / "references" / name).read_text(encoding="utf-8").split()), name


def test_no_text_says_that_switching_a_membership_plan_on_is_direct() -> None:
    """Revision 2026-12-31: the owner's Approve switches it on; every table and list says so."""
    skills = ROOT / "plugins/shop/skills"
    assert "turning it on needs the owner's approval" in TOOLS["set_membership_active"]["description"]
    rows = [line for path in (ROOT / "README.md", skills / "shop" / "SKILL.md")
            for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("| `set_membership_active` |")]
    assert len(rows) == 2 and all(row.endswith("| approval for on; two-step for off |") for row in rows), rows
    approvals = " ".join((skills / "shop" / "references" / "approvals.md").read_text(encoding="utf-8").split())
    assert "switching a membership plan on (`set_membership_active` with `active` true)" in approvals
    for path in (ROOT / "README.md", ROOT / "SECURITY.md"):
        assert "switching a membership plan on" in " ".join(path.read_text(encoding="utf-8").split()), path.name
    memberships = " ".join((skills / "memberships" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "only the store owner's Approve in Telegram switches a plan on" in memberships
    for path in [ROOT / "README.md", *skills.rglob("*.md")]:
        assert "switched on at once" not in path.read_text(encoding="utf-8"), path


def test_no_text_says_that_switching_the_sale_messages_off_is_direct() -> None:
    """Every table and list that names the write names the owner's Approve with it."""
    skills = ROOT / "plugins/shop/skills"
    rows = [line for path in (ROOT / "README.md", skills / "shop" / "SKILL.md")
            for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("| `update_sale_messages` |")]
    assert len(rows) == 2
    assert all(row.endswith("| direct; approval for `off` |") for row in rows), rows
    approvals = " ".join((skills / "shop" / "references" / "approvals.md").read_text(encoding="utf-8").split())
    assert "switching the messages about sales off (`update_sale_messages` with `off`)" in approvals
    for path in (ROOT / "README.md", ROOT / "SECURITY.md"):
        assert "switching the messages about sales off" in " ".join(path.read_text(encoding="utf-8").split()), path.name
    health = " ".join((skills / "store-health" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "changes it at once" not in health
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "(`catalog:write`, direct)" not in changelog[changelog.index("## 0.14.0"):changelog.index("## 0.13.1")]


def test_reviews_follow_api_revision_2027_01_01() -> None:
    """The 0.15.0 entry names the revision: no tool came or went; hiding a review takes one of four reasons, the answer
    to a review previews first, and a review says that its order was refunded."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = " ".join(changelog[changelog.index("## 0.15.0"):changelog.index("## 0.14.0")].split())
    assert "moves to API revision 2027-01-01" in entry and "74 tools" in entry
    withhold = TOOLS["withhold_review"]["inputSchema"]
    assert withhold["properties"]["reason"]["anyOf"] == [
        {"type": "string", "enum": ["private_details", "threat_or_insult", "off_topic", "fake_confirmed"]}, {"type": "null"},
    ]
    assert "answer_number" in withhold["properties"] and not {"reason", "answer_number"} & set(withhold["required"])
    assert "confirmation" in TOOLS["respond_review"]["inputSchema"]["properties"]
    assert "public at once" in TOOLS["list_reviews"]["description"]
    assert "all (the default)" in TOOLS["list_reviews"]["description"]
