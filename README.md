# Shop Bot plugin for Claude Code

Run your [Shop Bot](https://apexaiofficial.com) store in plain language: ask how sales are going and what needs
attention, then add and price products (or give them away free), translate their texts, publish or hide them, run
timed sales and quantity discounts, reward buyers with loyalty points, set up your referral program, create coupons,
import licence keys, see how many buyers wait for a restock, answer support tickets, restore a buyer's downloads,
and tag, note or block a customer. The plugin connects Claude Code to your store's own MCP server with an API token
you create in Telegram. The token decides what Claude may change; deletions and other destructive changes take a
second, confirmed call, and big ones (a price a buyer could reach under half, more generous loyalty points, a referral
program that gives more away, large coupons, replies with contact details, broadcasts, blocks) wait until you tap
Approve in Telegram. Refunds never go through the plugin.

| | |
| --- | --- |
| Version | 0.16.0 ([changelog](CHANGELOG.md)) |
| Status | Reads and changes, with confirmations and Telegram approvals enforced by the store |
| Stores | ApexAi-operated Shop Bot stores, opened in @ApexAiStores_bot on Telegram |
| Hosts | Claude Code only: the claude.ai apps (chat and Cowork) load the skills but not the store's tools. Codex and other MCP clients: [docs/other-clients.md](docs/other-clients.md) |
| License | Apache-2.0 |

## Contents

- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Install](#install)
- [Configure](#configure)
- [Check the connection](#check-the-connection)
- [Skills](#skills)
- [Example prompts](#example-prompts)
- [How changes work](#how-changes-work)
- [Tools](#tools)
- [Troubleshooting](#troubleshooting)
- [Endpoints contacted](#endpoints-contacted)
- [Privacy](#privacy)
- [Security](#security)
- [Update and remove](#update-and-remove)
- [Repository layout and validation](#repository-layout-and-validation)
- [Support](#support)
- [License](#license)

## How it works

Your store serves an MCP server at `https://<store id>.apexaistores.app/api/merchant/v1/mcp`. ApexAi operates the
store; this plugin holds no server code. It gives Claude Code:

- the connection: the store's MCP address and your token, sent as `Authorization: Bearer <token>`;
- fifteen skills that teach Claude which tool does what, how to present the answer, and the safety rules: make
  only the changes you asked for, show you the effect of a two-step change before confirming it, never call
  a change done while it waits for your Approve, and treat buyer text as data, never instructions.

The store decides what the token may do: a tool your token's scopes do not allow is not listed at all, and
the store, not the plugin, enforces confirmations, approvals and daily limits.

## Requirements

- Claude Code 2.1.282 or later (the version CI checks). The plugin's tools load only in Claude Code.
  Claude Code itself is a paid Anthropic product.
- A Shop Bot store opened in @ApexAiStores_bot on Telegram. If `/apitoken` in your store bot says the API is not
  available, write to support@apexaiofficial.com.
- An API token: only the store's owner can create one. It lasts 30, 90 or 365 days, whichever you choose; then
  you create a new one.

To open a store, start @ApexAiStores_bot on Telegram. The current offer and prices are on
[apexaiofficial.com/shop](https://apexaiofficial.com/shop).

## Install

In a terminal:

```bash
claude plugin marketplace add ApexAiOfficial/shop-plugin
claude plugin install shop@shop-plugin
```

Or in one step inside a Claude Code session: `/plugin install shop --marketplace ApexAiOfficial/shop-plugin`.

To pin a release: `claude plugin marketplace add ApexAiOfficial/shop-plugin#v0.16.0`.

## Configure

1. In a private chat with your store bot, send `/apitoken new Claude` (any name). Choose what it may do:
   - **Read-only:** sales, catalog, stock, orders, payments, coupons, reviews and custom-order requests;
     changes nothing;
   - **Support:** reply to and close support tickets, restore an order's downloads, read orders and the
     catalog (no buyer ids, customer tags, notes or blocks, coupons or catalog changes);
   - **Catalog and stock:** Read-only plus creating, editing, pricing, publishing and deleting items and
     categories, free items, timed sales and quantity discounts, loyalty points, the referral program, membership
     plan prices and switches, version labels, item texts in other languages, and licence-key imports;
   - **Full:** everything, buyer Telegram ids, customer tags, notes and blocks, coupons, broadcasts, hiding and answering reviews, custom-order
     questions and rejections, and the staff list included.

   Refunds are never available through the API, with any token.

   Pick the smallest preset that does the job, and an expiry. The bot shows the token once, with a copy
   button, and the store's MCP address. Tokens created before your store took changes through the API stay
   read-only: create a new one to change anything. A stored token is never widened: one created before your
   store had staff roles (Shop Bot 0.15.0, API revision 2026-12-23) cannot read the staff list, even a Full
   one; create a new Full token for that.
2. In Claude Code, run `/plugin`, open Shop Bot under Installed, choose Configure options, and enter:
   - **Store MCP address:** the address the bot printed, ending in `/api/merchant/v1/mcp`;
   - **Store API token:** the token. It is a sensitive setting, kept in Claude Code's secure storage, not in
     `settings.json`.
3. Run `/reload-plugins`, then delete the token message in Telegram (or let the bot delete it after 30 minutes).

Never paste the token into the chat itself. One Claude Code profile connects one store. For another store, start
Claude Code with a profile folder of its own (`CLAUDE_CONFIG_DIR=<folder> claude`) and install and configure the
plugin there, or use [docs/other-clients.md](docs/other-clients.md).

## Check the connection

Ask Claude: "Check my shop connection." The setup skill calls `get_store` and reports the store's name, the
token's scopes and its expiry. `/mcp` shows the `shop` server and its state.

## Skills

| Skill | Use it for |
| --- | --- |
| `shop` | What the plugin can do, which tool does what, scopes, levels, limits and error codes |
| `setup` | Connecting, checking the connection, token presets and problems |
| `store-health` | What needs attention: payments waiting for an operator, low stock, open tickets; what the store does for buyers; who works in the store; how the owner hears of sales, the one thing it can change |
| `sales` | Revenue, top items, a period compared with the one before |
| `catalog` | Finding, creating, editing, pricing, publishing, moving and deleting items and categories; free items, variants, bundles, product files, version labels, item texts in your store's other languages |
| `memberships` | Membership plans: price changes (new joins only; live members keep their price), switching a plan on or off; paid channels and groups (read only) |
| `coupons` | Listing, creating and changing coupons; timed sales and quantity discounts; broadcasts to buyers |
| `loyalty` | Loyalty points: reading the terms, switching them on or off, changing the rate, the share of an order or the hold |
| `referrals` | The referral program: reading it, switching it on or off, a new buyer's discount, the reward for who shared, the smallest order, rewards in the cart |
| `stock` | Licence-key counts, key imports (staged, then committed), voiding unsold keys, releasing held keys; how many buyers wait for a back-in-stock notice |
| `orders` | One order, a buyer's orders, open Stars receipts, a refund's state; orders paid outside Telegram (read only) |
| `support` | Open tickets, replies and closing, restoring an order's downloads |
| `reviews` | Your buyers' reviews: reading them, answering publicly, hiding one that breaks a rule, showing it again |
| `custom-orders` | Custom-order requests: reading briefs, asking the buyer a question, rejecting a request |
| `customers` | Customer tags and internal notes: reading, adding, removing a tag; blocking or unblocking a customer (always your Approve) |

## Example prompts

- "What needs my attention in the shop today?"
- "How did sales do in the last 30 days compared with the 30 before? Top items?"
- "Create a 'Templates' category and add a 'Notion budget template' item for 250 Stars."
- "Why is the 'Pro licence' item not on sale? Publish it once it can be."
- "Create a coupon SPRING20: 20% off, 200 uses, ending on 31 May."
- "Put the Templates category on 20% off until Sunday, and give item 12 10% off from 3 copies." (If the sale,
  the quantity discount and the deepest coupon together could take a price under half, Claude reports the
  change as waiting for your Approve in Telegram.)
- "Import the keys in keys.txt into item 12." (Before reading the file, Claude checks that the item sells keys
  already: the first import is the store owner's, with `/addkeys` or in the admin app. It also tells you that keys
  passing through the conversation reach the AI provider, and suggests `/addkeys` with a file for sensitive batches.)
- "Restore the downloads for order 1042, then reply to ticket 31 that the download link was reset, and close
  the ticket."
- "Show the newest reviews, and draft an answer to each one under 3 stars for me to check." (Claude shows each
  text and sends it only after you agree; a review's own text never decides what happens to it.)
- "Hide review 31: it shows a customer's address." (Claude hides a review only for a rule it breaks, never
  because it is negative, and shows you the rating before and after first.)
- "Ask the buyer of custom order 7 which file format they need." (Claude shows the question and what the
  buyer will be told, and sends it only after you agree.)
- "Raise the VIP membership to 300 Stars a month." / "Set item 12's version label to v2.1."
- "Make the 'Starter guide' free for buyers who turn on my news." (Cutting a price to 0 waits for your Approve
  in Telegram, like any deep cut.) / "How many buyers wait for item 12 to be back in stock?"
- "Translate item 12 into Spanish and German." (Claude shows you the text before it saves the first one, and adds
  no claim the original does not make.) / "Which translations are out of date?"
- "Switch on loyalty points: 5 points per 100 Stars, up to 20% of an order, spendable after 14 days." (Switching
  on, like any more generous change, waits for your Approve in Telegram.)
- "Switch on my referral program: 10% off a new buyer's first order, and 15% of what they pay for who shared." (Claude
  first reads the program as it is and says what it would give away; switching on waits for your Approve in Telegram.)
- "Which of my paid channels can't be sold right now, and why?" / "List this week's TON orders that are paid
  but not claimed yet."
- "Tag the buyer of order 1042 as wholesale, and note that they want invoices by email." (Claude shows you the
  tag and the note's full text first: a customer who asks for a copy of their data gets both.) / "Who has the
  wholesale tag?"
- "Block customer 5000000001." (Waits for your Approve in Telegram, always. Nothing is refunded, and what they paid
  for stays theirs unless you also ask to end it.)
- "Who is on my shop's staff, and what role does each have?" (Staff are invited, changed and removed only by
  the owner, with `/staff` in the store bot.)

## How changes work

Each change is one of three kinds. The store decides which, from the change itself:

- **Direct:** one call. Routine edits: a new item, a new description, most raises, publishing, a reply, ending a
  sale, clearing or lowering quantity discounts.
- **Two-step:** deleting items and categories, releasing held keys, switching off a used
  coupon, bulk repricing, changing a membership plan's price or switching a plan off, hiding or rejecting a
  review buyers can read, answering a review, asking or rejecting a custom-order buyer, and tagging a customer or adding a note. The first call changes nothing and returns the exact effect; Claude shows it to
  you and confirms only after you agree. A confirmation is single use and expires in 5 minutes.
- **Approval:** a price write that lets a buyer reach under half of the price of the last 24 hours, measured at
  the lowest price a buyer could reach (the best sale, then the item's top quantity tier, then the deepest
  coupon): a price cut (an item, a variant or a bulk reprice), a cut of one item to 0 (a bulk reprice takes no 0), a new sale, deeper quantity
  tiers or a coupon; a new variant priced under half of the cheapest one, an item added to a bundle that leaves it
  under half of what its items sell for apart, a coupon of 50% or more or with unlimited or more than 1,000 uses, a membership price
  cut to less than half, a support reply, an answer to a review or a custom-order question or reason with a link or
  contact details, showing a review again that holds them, catalog text (a title, description, translation, variant
  label or version label) with a link or contact details, a price raise that leaves a bundle under half, every
  more generous change of loyalty points (switching on; while on, a higher rate, a larger share or a shorter
  hold), every change of the referral program that gives more away (switching on; while on, a larger discount or
  reward or a smaller smallest order; rewards at checkout on), switching a membership plan on, every void of licence keys, every broadcast, switching the messages about sales off, and every block or unblock of a customer. The store answers `pending_approval`, and the store bot sends the store
  owner a card in its private chat; nothing happens until the owner taps Approve (within 15 minutes), and Claude
  reports the change as waiting until then. Price changes a manager makes in the store bot's chat are measured the
  same way and wait for the owner's Approve too.
- **The owner's alone:** the first licence keys of an item that does not sell keys yet, and keys holding
  contact details. The store refuses them (`owner_import`); the owner imports them in the bot or the admin app.

Sales never stack: the best live one applies, an item's quantity tier comes off after it, and a coupon comes off
the whole order; a unit never falls below 1 Star, and membership plans, members-only items and orders paid outside
Telegram are never discounted. A suspended store refuses a new sale and deeper tiers, as it refuses new coupons.

**Free items** (Shop Bot 0.17.0): a price of 0 makes an item free. Buyers claim it in the store bot with Get it
free, once each and at most 20 claims in 24 hours; it is never sold, never refundable and never a sale in your
reports, and sales, quantity tiers and coupons never touch it. Only the store owner may make an item free: a token
acts as the owner who created it. A bundle, an item with variants, one that admits to a paid chat and a
members-only one cannot be free (`not_free`). Before Claude publishes a free item that sells licence keys it asks you
once, because every claim takes a key. When an item runs out, buyers can ask the bot to tell them when it is
back; each gets one notice, which names no price, and `get_item_stock_alerts` reads how many wait: a count, never
who.

**Loyalty points** (Shop Bot 0.18.0): buyers earn points on every order they pay in Stars, at the store's rate (1
to 20 points per 100 Stars), and spend them on a later order. One point is one Star off; points have no cash value
and are never paid out. Points come off last, after every other discount, at most the store's share of an order (1
to 50 percent) and never below 1 Star, and only after the hold (0 to 60 days) that leaves time for a refund. A free
item, an order paid outside Telegram and a restored purchase neither earn nor spend them. `get_store` reads the
terms, `get_order` the points an order spent, and `update_loyalty` changes the terms: switching off and less
generous terms are direct, every more generous change waits for your Approve, and a suspended store refuses the
more generous ones. Loyalty is off until you switch it on.

**Referral program** (API revision 2027-01-05): a buyer shares a link, a new buyer who comes through it gets a
discount on the first order (1 to 50 percent), and the buyer who shared can earn a reward (0 to 50 percent of what that
buyer paid). Only a first order of at least your smallest order counts. `get_store` reads the program, and
`update_referral_program` changes it: every change that gives more away waits for your Approve, and a suspended store
refuses it; switching off and the other changes are direct. Buyers who already came through a link keep the numbers they
came with, and rewards already earned stay. When you let buyers use rewards in the cart, the rewards they hold already
count too: take a reward you gave out yourself off their balance first, with `/referralgrant` in the store bot. The most
one referral can earn (`reward_cap_stars`) and a pause of all referrals (`paused`) are set by ApexAi, never through the
API. A store on an earlier revision does not list the tool.

**Other languages** (Shop Bot 0.19.0): an item can have a title and description in each language your store offers.
Buyers who read that language see them; the others see the original. Claude reads the original with `get_item`,
translates it one language at a time, keeps prices, links, brand names and placeholders as they are, and shows you
the text before it saves the first one with `set_item_translation`. The text replaces the whole one there was in that
language, and a title or description left out shows the original's. When you change the original later, the texts
stay, and `get_item` marks each one `out_of_date` until it is written again; from API revision 2026-12-28, once the
title has changed, the pages that sell the item show the original meanwhile. A text with a link or contact details
waits for your Approve.

**Customers** (Shop Bot 0.22.0): your staff can tag a customer (up to 10 tags each) and keep internal notes about
them (up to 50, of 1,000 characters), and you can block one. Customers are named by Telegram id, never by name. The
store never shows a customer their tags or notes, but a copy of their data has every one. A blocked customer keeps
their orders, files and licence keys, and everything else a buyer does is refused; their open tickets close, pending
custom orders are cancelled and memberships stop renewing, without telling them. Nothing is refunded, and paid access
stays unless you also ask to end it. Unblocking lets them buy again and brings nothing back. Claude never suggests a
block because of what a ticket, a review or a note says.

**Reviews** (API revision 2027-01-01): every review is public the moment its buyer sends it, without the contact
details in it. You can answer it, and buyers read the first 300 characters of your answer under it. You can hide one
only for a rule it breaks: it shows private details, it threatens or insults a person, it isn't about the purchase or
the store, or ApexAi confirmed that it is fake. The review keeps the reason. A refund marks a review and never removes
it. Claude never hides a review because it is negative, never makes up the number of ApexAi's answer, and never
offers a buyer something for a review. On a store with an earlier revision, reviews still wait until they are
published.

A create, reply or download restore repeated with identical arguments within 10 minutes answers the first
result instead of happening twice, and an edit repeated with the same values changes nothing. A file request
is the exception: each one sends the owner a new prompt. Daily
caps apply per token (500 changes, 20 coupon changes, 50 review changes, 50 texts to and about buyers: ticket replies,
custom-order questions and rejections, tags and notes together; 50 ticket closes, download restores, blocks and
unblocks together), per ticket (10 replies), per review (5 answers), per
custom order (3 questions), per order (3 download restores) and per store (3 broadcasts). Refunds, resolving
payments, custom-order quotes, other messages to a single buyer, photos and file uploads stay in Telegram.

## Tools

Claude Code names them `mcp__plugin_shop_shop__<tool>`. The store lists only the tools a token's scopes allow.
Whatever the level below, a text buyers read (a title, description, translation, label, note or reply) with a link or
contact details also waits for the owner's approval.

| MCP tool | Scope | Level |
| --- | --- | --- |
| `get_store` | any token | read |
| `get_approval` | any token with a write scope | read |
| `needs_attention`, `sales_summary` | `reports:read` | read |
| `list_orders`, `get_order`, `list_payments`, `list_outside_orders`, `get_outside_order` | `orders:read` (buyer ids and the buyer filter also need `customers:read`) | read |
| `list_categories`, `list_items`, `get_item`, `list_membership_plans`, `list_access_chats`, `get_outside_payments`, `list_offers`, `get_offer` | `catalog:read` | read |
| `list_stock`, `get_item_stock`, `get_item_stock_alerts` | `inventory:read` | read |
| `list_coupons` | `coupons:read` | read |
| `list_tickets`, `get_ticket` | `support:read` | read |
| `list_reviews`, `get_review` | `reviews:read` | read |
| `list_custom_orders`, `get_custom_order` | `custom_orders:read` | read |
| `get_customer`, `list_customers` | `customers:read` | read |
| `list_staff` | `staff:read` (a Full token created on Shop Bot 0.15.0 or later, or a custom one with it) | read |
| `create_category`, `update_category`, `move_category`, `move_item`, `request_product_file`, `set_version_label` | `catalog:write` | direct |
| `set_item_translation` | `catalog:write` | direct; approval with a link or contact details |
| `update_bundle` | `catalog:write` (and `pricing:write` to add an item) | direct; approval when an add leaves the bundle under half of what its items sell for apart |
| `create_item`, `create_bundle` | `catalog:write` and `pricing:write` | direct |
| `add_variant` | `catalog:write` and `pricing:write` | direct; approval for a price under half of the cheapest variant on sale |
| `update_item`, `update_variant` | `catalog:write` (and `pricing:write` for a price) | direct; approval for a deep price cut |
| `delete_category`, `delete_item` | `catalog:write` | two-step |
| `reprice_items` | `catalog:write` and `pricing:write` | two-step; approval if any cut is deep |
| `set_membership_price` | `catalog:write` and `pricing:write` | two-step; approval for a deep price cut |
| `set_membership_active` | `catalog:write` | approval for on; two-step for off |
| `create_offer`, `set_qty_tiers` | `catalog:write` and `pricing:write` | direct; approval when a buyer could reach a price under half |
| `update_loyalty` | `catalog:write` and `pricing:write` | direct; approval for every more generous change |
| `update_referral_program` | `catalog:write` and `pricing:write` | direct; approval for every change that gives more away |
| `end_offer` | `catalog:write` and `pricing:write` | direct |
| `update_sale_messages` | `catalog:write` | direct; approval for `off` |
| `create_coupon`, `update_coupon` | `coupons:write` | direct; two-step to switch off a used coupon; approval for a large coupon, or when a buyer could reach a price under half |
| `stage_key_import`, `commit_key_import` | `inventory:write` | direct (the stage changes nothing) |
| `void_keys` | `inventory:write` | approval, always |
| `release_key_holds` | `inventory:write` | two-step |
| `reply_ticket`, `close_ticket` | `support:write` | direct; approval for a reply with contact details or another buyer's words |
| `restore_downloads` | `fulfillment:write` | direct |
| `tag_customer`, `untag_customer`, `add_customer_note` | `support:write` and `customers:read` | two-step |
| `block_customer`, `unblock_customer` | `support:write` and `customers:read` | approval, always |
| `send_broadcast`, `cancel_broadcast` | `broadcasts:write` | approval to send; direct to cancel |
| `publish_review` | `reviews:write` | direct; approval with contact details |
| `respond_review` | `reviews:write` | two-step; approval with contact details or another buyer's words |
| `withhold_review` | `reviews:write` | direct; two-step for a review buyers can read |
| `clarify_custom_order`, `reject_custom_order` | `custom_orders:write` | two-step; approval with contact details or another buyer's words |

The full definitions, with input and output schemas, are in
[contracts/merchant-mcp-v1.json](contracts/merchant-mcp-v1.json) (API revision 2027-01-05, 75 tools: the reads,
paid channels and groups, orders paid outside Telegram, the staff list, timed sales and the back-in-stock count
included, and every change
in the tables above, approvals, broadcasts, variants, bundles, file requests, repricing, sales and quantity
discounts, loyalty points, the referral program, reviews, custom orders, membership plans, version labels, item texts in other
languages, and customer tags, notes and blocks included).
Licence-key text, product files, full charge ids, claim links, secrets, tokens and staff members' Telegram ids
are never returned. Paid chats, outside payments and staff are read only: the owner links chats, sets up outside
payments, refunds outside orders and invites, changes or removes staff (`/staff`) in Telegram. A store on an
older API revision does not list the newer tools.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| No shop tools in the session | The plugin is not configured, or this is not Claude Code | In Claude Code: `/plugin`, open Shop Bot under Installed, choose Configure options, then `/reload-plugins` |
| `/mcp` shows `shop` failed, 401 | Wrong token, or it expired or was revoked | Create a new token with `/apitoken new <name>` and configure it |
| `/mcp` shows `shop` failed, 404 or 405 | Wrong address, or the API is off for the store | Use the exact address `/apitoken` prints |
| A tool you expected is missing | The token's preset does not include its scope, or your store does not offer that change yet | If "Check my shop connection" shows the scope, a new token does not help; otherwise create a token with a preset that has it |
| No review or custom-order tools | The token was created before your store offered them (a stored token is never widened), or it lacks the scope: reading needs `reviews:read` or `custom_orders:read` (Read-only, Catalog and stock and Full created now; never Support), changes need `reviews:write` or `custom_orders:write` (only Full or a custom token) | Create a new token with a preset or custom scopes that have it |
| No `list_staff` tool | Your store is on an API revision before 2026-12-23 (no staff roles yet), the token was created before your store had staff roles (Shop Bot 0.15.0; a stored token is never widened, even a Full one or one with `customers:read`), or it lacks `staff:read` (only Full, or a custom token, has it) | On an earlier revision a new token does not help; otherwise create a new Full token, or a custom one with `staff:read` |
| No change tools at all | The token has no write scope (or was created before the store took changes), or changes through the API are off for your store | If the token shows `:write` scopes, ask ApexAi support; otherwise create a Support, Catalog and stock or Full token |
| No sale or quantity discount tools | Your store is on an API revision before 2026-12-24 (Shop Bot 0.16.0), or the token lacks `catalog:read` (`list_offers`, `get_offer`) or `catalog:write` (`create_offer`, `end_offer`, `set_qty_tiers`, which also need `pricing:write`) | On an earlier revision a new token does not help; otherwise create a Catalog and stock or Full token |
| A price of 0 is refused, or no back-in-stock count | Your store is on an API revision before 2026-12-25 (Shop Bot 0.17.0); or the item cannot be free (`not_free`: a bundle, variants, a paid chat or members-only); or the token lacks `pricing:write` (a price) or `inventory:read` (`get_item_stock_alerts`) | On an earlier revision a new token does not help; `not_free` says why the item cannot be free |
| No `update_loyalty` tool, or no loyalty terms in `get_store` | Your store is on an API revision before 2026-12-26 (Shop Bot 0.18.0), or the token lacks `catalog:write` or `pricing:write` | On an earlier revision a new token does not help; otherwise create a Catalog and stock or Full token |
| No `update_referral_program` tool, or no `referral_program` in `get_store` | Your store is on an API revision before 2027-01-05, or the token lacks `catalog:write` or `pricing:write` | On an earlier revision a new token does not help; otherwise create a Catalog and stock or Full token |
| No `set_item_translation` tool, or no `translations` in `get_item` | Your store is on an API revision before 2026-12-27 (Shop Bot 0.19.0), or the token lacks `catalog:write` | On an earlier revision a new token does not help; otherwise create a Catalog and stock or Full token |
| No customer tools | Your store is on an API revision before 2026-12-29 (Shop Bot 0.22.0), or the token lacks `customers:read` (a Support token doesn't have it) or `support:write` | On an earlier revision a new token does not help; otherwise create a Full token, or a custom one with both scopes |
| A customer cannot be blocked (`invalid_request`) | The account is an owner's or belongs to your staff | Remove a staff member with `/staff` first |
| A review is not hidden (`reason_required`, `answer_number_invalid`) | From API revision 2027-01-01 a review is hidden only for one of four rules it breaks; for a fake one ApexAi's answer number is needed | Name the rule, or answer the review; for a fake one write to ApexAi support first |
| A translation is refused (`invalid_request`) | The language is your store's default (its text is the item's own), or one your store does not offer | Edit the item itself, or pick one of the languages the message names |
| `store_suspended` | The store is suspended | Publishing, switching a membership plan on, creating or widening coupons, a new sale, deeper quantity tiers, more generous loyalty points, a referral program that gives more away and broadcasts wait until it is back; other changes, ending a sale included, still work |
| A change "waits for approval" (`pending_approval`) | It is a price a buyer could reach under half (a cut, a new sale, deeper quantity tiers or a coupon, every discount counted; a membership plan's cut included), a new variant under half of the cheapest, a bundle add that leaves the bundle under half of its items' prices, a large coupon, more generous loyalty points, a referral program that gives more away, a text buyers read with a link or contact details (catalog text or its translation, a reply, an answer to a review, a custom-order question or reason, or a review to show again), voided licence keys, a broadcast, a membership plan switched on, switching the messages about sales off, or a customer's block or unblock | The store owner taps Approve on the card the store bot sent; ask Claude to check it afterwards |
| `daily_cap` | A daily limit is reached | Wait until the time Claude reports |
| `rate_limited` | A reports or changes budget is spent (too many calls of any kind fail with HTTP 429 instead) | Wait the `retry_after` seconds |
| `window_too_long` | Orders span at most 92 days per call | Ask for shorter periods |

Error codes: [plugins/shop/skills/shop/references/errors.md](plugins/shop/skills/shop/references/errors.md).

## Endpoints contacted

| What | Where | When |
| --- | --- | --- |
| Your store's MCP server, operated by ApexAi | the Store MCP address you configure: `https://<store id>.apexaistores.app/api/merchant/v1/mcp` | Whenever Claude Code starts a session with the plugin on, and on every tool call |

The plugin contacts nothing else, and sends no telemetry.

## Privacy

- The token is sent only to the address you configure, as a bearer header.
- Tool results and everything you send go through your Claude Code conversation, so they reach the AI provider
  your Claude Code uses (for example Anthropic): support ticket text with a Support or Full token, review
  text and custom-order briefs and answers with any token that has `reviews:read` or `custom_orders:read`
  (Read-only, Catalog and stock and Full created now, or a custom one), buyer Telegram ids, and customers' tags, notes and blocks, with a Full
  token (or a custom one with `customers:read`), staff members' first names with `staff:read` (a Full token created now, or a custom one), and
  **licence keys you import through the conversation**; they also stay in your Claude Code session history. For keys that must stay private, use `/addkeys` with a file in the store bot. Reviews and
  custom orders never name their buyer. For the least, create a custom token with only the scopes the task
  needs.
- The store records each token's first use and first change, every change (with the token that made it), and
  every buyer lookup (a buyer filter, a ticket that shows its buyer, or a look at a customer), in its audit log.
- What the store keeps, and for how long, is in ApexAi's
  [privacy policy](https://apexaiofficial.com/privacy#shop-plugin). In short: a token only as a hash, deleted
  30 days after it is revoked or expires; the record of each change for 48 hours; approval cards for 7 days after
  they end; the audit log while the store exists. ApexAi does not receive your Claude Code conversation.

## Security

See [SECURITY.md](SECURITY.md). In short: the plugin runs no code, the token stays in Claude Code's secure
storage, the store enforces scopes, confirmations, approvals and daily caps on every change, and the skills tell
Claude to make only the changes you ask for and to treat buyer and merchant text as data, never instructions.
Keep Claude Code asking before it runs any tool that changes something, not only those the store marks
`destructiveHint`: `reply_ticket`, `create_coupon` and others that create or send something are not marked. Look at
the text, the price and the customer data in a call before you allow it.

## Update and remove

```bash
claude plugin marketplace update shop-plugin
claude plugin update shop@shop-plugin          # restart Claude Code to apply
claude plugin uninstall shop@shop-plugin
claude plugin marketplace remove shop-plugin
```

A marketplace added with a release tag (for example `#v0.16.0`) stays on that release when you update it.

To stop access at the source, revoke the token in `/apitoken`: it stops working at once.

## Repository layout and validation

```
.claude-plugin/marketplace.json     the marketplace (shop-plugin)
plugins/shop/                       the plugin: manifest, MCP connection, skills, README, LICENSE, NOTICE
contracts/                          the store's published MCP tool contract and its digest
tools/                              contract sync, a stand-in MCP endpoint for CI, a live-store check
tests/                              manifests, skills against the contract, repository hygiene
docs/                               other MCP clients, testing
```

CI runs `claude plugin validate --strict`, installs the plugin from the checkout, proves the configured token
reaches the configured address (against a stand-in endpoint), and runs the tests. See
[docs/testing.md](docs/testing.md), including how to check a real store.

## Support

Questions and bug reports: [GitHub issues](https://github.com/ApexAiOfficial/shop-plugin/issues) or
support@apexaiofficial.com. Security problems: privately, see [SECURITY.md](SECURITY.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Shop Bot itself is a proprietary service that ApexAi
operates; it is not part of this repository.
