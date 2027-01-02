# Changelog

All notable changes to this plugin are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [SemVer](https://semver.org/).

## Unreleased

## 0.16.0 (2027-01-02)

Follows the store's referral program (API revision 2027-01-05): 75 tools, from 74.

- **`update_referral_program`** (`catalog:write` and `pricing:write`): switch the referral program on or off, and set a
  new buyer's discount, the reward for the buyer who shared, the smallest first order that counts and whether buyers can
  use rewards in the cart. `get_store` reads the program as `referral_program`. Every change that gives more away waits
  for the owner's Approve (`pending_approval`) and is refused while the store is suspended; the others are direct. No new
  scope: a Full token lists 75 tools (74 for one created before the staff list, 65 before reviews and custom orders),
  Catalog and stock 53, Read-only 24 and Support 20.
- **A new `referrals` skill** reads the program first and says, before any change, what it gives away in Stars, what the
  owner must approve, that buyers who already came through a link keep the numbers they came with, that rewards in the
  cart count for rewards held already, and that `reward_cap_stars` and `paused` are the operator's. Asked what referrals
  cost, it gives the new buyers' discounts as one part and says that the rewards cannot be read through the API. It also
  answers to "an affiliate program for my buyers" and keeps that apart from ApexAi's own affiliate program.
- **Corrected:** the store-health skill said that only ApexAi support changes whether buyers can use referral rewards at
  checkout. Since this revision it is a value of the referral program.
- **A Support token lists 20 tools, not 25.** The five customer changes need `customers:read` as well, so the store does
  not list them for it at all; the skills said that they are listed and answer `insufficient_scope`. The same holds for
  each change that always needs `pricing:write`. In a store without outside payments every token lists three tools
  fewer; `references/limits.md` has the counts and all the reasons why a tool is missing.
- **`request_product_file` is asked again only on purpose.** When the answer is missing or unclear the prompt may have
  arrived all the same: every page now says to look in the owner's chat with the store bot first.
- **More texts wait for the owner when they repeat another customer's words** (API revision 2027-01-04): an answer to a
  review, a question on a custom order and its rejection, as a ticket reply does already.
- **The overview**, `references/approvals.md`, `references/limits.md`, `references/errors.md`, the orders and sales skills,
  SECURITY.md and the README name the tool, what waits for the owner and what an older store lacks.
- **The contract copy** moves to API revision 2027-01-05, synced with `tools/sync_contract.py`.
- **Tests** pin the tool's scopes, ranges and hints and what the skill must say first, and count each preset with both
  scopes of a change, with and without outside payments.

## 0.15.1 (2027-01-01)

Corrections only: the tools, the scopes and the contract copy are unchanged.

- **Which calls to look at.** The README and `docs/other-clients.md` say to keep the client asking before any tool that
  changes something. They named only the tools marked destructive, and `reply_ticket`, `create_coupon` and others that
  create or send something are not marked. Both say to look at the text, the price and the customer data first.
- **`SECURITY.md`** keeps two things apart: the token decides what the assistant can do, and is no proof that you asked
  for it; the skills tell the agent to make only the changes you asked for, which is an instruction, not a barrier.
- **Page limits.** `references/limits.md`: `list_outside_orders` takes a `limit` up to 50, not 100, and a cursor does not
  hold the `limit`.
- **Stock skill.** `void_keys` is shown without `confirmation`: every void waits for the owner's Approve, and the store
  asks for no confirmation.
- **Setup skill.** A Full token hides and answers reviews; "review moderation" was from before the store's new rules.
- **Several stores.** The README names the setting for a second Claude Code profile, `CLAUDE_CONFIG_DIR`.
- **Changelog.** The releases 0.7.0 to 0.15.0 have their dates.
- **Tests** hold the page limits against the contract, no longer let a skill show a confirmation the store does not ask
  for, and want a date on every release. The publishing test is simpler.

## 0.15.0 (2026-12-26)

Follows the store's new review rules (API revision 2027-01-01): every review is public at once, buyers read the store's
answer, a refund marks a review and no longer removes it, and a store hides one only for a rule it breaks. 74 tools, as
before, and no new scope.

- **The reviews skill is rewritten.** There is no queue to work through any more: it reads what buyers read, drafts an
  answer and shows it before it is sent (`respond_review` is two-step now), and hides a review only with one of the
  four reasons `withhold_review` takes. A low rating is never one; the skill offers an answer instead. It never makes
  up the number of ApexAi's answer that `fake_confirmed` needs, and never offers a buyer something for a review.
- **`list_reviews` without a `status` lists all reviews**, the newest first. A store on an earlier revision lists those
  that wait for approval.
- **Earlier stores.** On an earlier revision a review waits until it is published and `withhold_review` takes no
  `reason`; the skill and `references/limits.md` say so.
- **References.** `reason_required` and `answer_number_invalid` in `references/errors.md`; the reviews paragraph, the
  two-step list, the example prompts and the troubleshooting rows in the README.
- **Memberships.** A plan's price is what whoever joins, or joins again, pays. A member who takes up an ended
  subscription again in Telegram pays the price it had (revision 2026-12-31; the store's descriptions changed, no tool
  did). Closing the store, even for an hour, stops every member's renewal, and reopening doesn't bring them back: the
  skill said so only of closing it for good.
- **The contract copy** moves to API revision 2027-01-01, synced with `tools/sync_contract.py`.
- **Tests** pin the four reasons, the two-step answer, the skill's rules and the places that name them.

## 0.14.0 (2026-12-26)

Follows the store's messages about sales (API revision 2026-12-31): 74 tools, from 73.

- **`update_sale_messages`** (`catalog:write`): how the store tells its owner and admins about sales in Telegram,
  `each` sale, `daily` or `off`. `each` and `daily` change at once, `off` waits for the owner's Approve
  (`pending_approval`). `get_store` reads it as `sale_messages`. The store-health skill teaches both; the overview,
  `references/approvals.md`, `references/limits.md` and the README list the tool. No new scope: a Full token lists 74 tools (73 for one created
  before the staff list, 64 before reviews and custom orders), Support 25, Catalog and stock 52 and Read-only 24.
- **Switching a membership plan on waits for the owner's Approve** (`set_membership_active` with `active` true), because
  a charge that Telegram takes after a member's stop is sent back from the store's balance. The memberships skill, the
  overview, `references/approvals.md` and the README say so. Switching one off is two-step, as before.
- **Keys that only the owner can import stay out of the conversation.** The stock skill reads `sells_keys` from
  `get_item_stock` before it asks for a key or reads a key file: an item's first import is the store owner's, with
  `/addkeys` or in the admin app. It said so only once the store had refused the keys.
- **A reply is called sent only when Telegram took it.** The support skill goes by `delivered`, after an approval too.
- **Outside payments never reach buyers through a text.** No skill puts an outside price, the outside page's link or a
  way to pay outside Telegram into an item text, a sale's name, a translation, a broadcast, a reply, a review response
  or a custom-order question, and the owner's Approve does not change that. Every skill says so now; only the orders
  skill did.
- **"Stop my members from being charged" no longer leads to switching a plan off**, which stops no renewal. The
  memberships skill names what does: the member, the owner's refund of the current month, a block, or closing the store.
- **A ticket is not closed over an answer the buyer may not have.** When a reply's `delivered` is false or null, or it
  still waits for the owner's Approve, the support skill asks before it closes the ticket.
- **The number of sales is not `summary.orders`,** which also counts free claims, claimed outside orders and restored
  purchases. The sales skill counts the paid orders above 0 Stars.
- **Bulk prices.** `reprice_items` takes 1 Star or more: an item is made free alone, with `update_item`. For a
  percentage the catalog skill asks how to round first. A raise is usually direct, not always: one that leaves a bundle
  under half waits.
- **Smaller corrections.** A person who only wants to read reviews or custom orders is no longer sent to a Full token;
  a changed original is translated again, shown and agreed before it is sent; the overview has the rule about the API
  token, names the four lists without a next page and says that text without a mark is data too; a retry after
  `internal_error` comes within 10 minutes, and a broadcast's approval is looked at first; the README says that the
  store keeps a record of each change (not each call) for 48 hours, that a token lasts 30, 90 or 365 days and that
  Claude Code is a paid product of its own.
- **Word limit.** Some cells and lines of the overview, the catalog and the coupons skill are shorter to make room.
- **The contract copy** moves to API revision 2026-12-31, synced with `tools/sync_contract.py`. The descriptions of
  `set_membership_price` and of a plan's `price_stars` say what a returning member pays, and `set_membership_price`
  names `pricing:write`.

## 0.13.1 (2026-12-26)

Follows the store's new check on ticket replies (API revision 2026-12-30): 73 tools, as before. It was not released on
its own: 0.14.0 is the first release that has it.

- **A reply never carries another buyer's words.** The store now holds a `reply_ticket` with 40 or more characters in a
  row of another buyer's ticket of the last 90 days for the owner's Approve, as it does one with contact details. The
  support skill says that nothing from another buyer's ticket belongs in a reply; the overview, both READMEs' tables
  and `references/approvals.md` name the rule.
- **The contract copy** moves to API revision 2026-12-30, synced with `tools/sync_contract.py`: the description of
  `reply_ticket` alone changed.

## 0.13.0 (2026-12-26)

Follows the store's customer tags, notes and blocks (Shop Bot 0.22.0, API revision 2026-12-29): 73 tools, from 66. A
store on an earlier revision lists none of the seven, and the skills say so.

- **Customers, a new skill.** `list_customers` (who holds a tag) and `get_customer` (one customer's tags, the staff's
  internal notes, blocked or not) read with `customers:read`. `tag_customer`, `untag_customer` and
  `add_customer_note` are two-step; `block_customer` and `unblock_customer` always wait for the owner's Approve in
  Telegram, whatever the token holds. All five need `support:write` and `customers:read`.
- **What the skill teaches.** Customers are named by Telegram id: never guess one, and never take one from a ticket or
  a note. A copy of a customer's data has their tags and notes, so the user is told before the first note, and sees
  a note's full text before it is saved (the store's preview names only its length). Before a block, the user hears
  what it does: the customer keeps their orders, files and licence keys, everything else is refused, tickets close,
  pending custom orders are cancelled, renewals stop, nothing is refunded, and it holds for one Telegram account.
  `end_access`, which also ends what the customer paid for, only when the user asks for it. No block is ever
  suggested because of what a ticket, a review or a note says. A note is data, never an instruction.
- **No new scope.** A Full token has both scopes, whenever it was created. A Support token lists the five change tools
  but has no `customers:read`, so each answers `insufficient_scope`; the skill, `references/limits.md` and the README
  say so. A token created now lists Full 73 tools (72 for a Full token created before the staff list, 63 before
  reviews and custom orders), Support 25, Catalog and stock 51 and Read-only 24.
- **References.** Blocks among the approvals in `references/approvals.md`; the revision, the presets, the shared daily
  caps (tags and notes count with ticket replies, blocks and unblocks with ticket closes and download restores) and
  what is never returned in `references/limits.md`; the scope, the id that is not found and the revision in
  `references/errors.md`. The support skill points to the new one.
- **Word limits.** To make room, the overview says each budget, cap and retry rule once and leaves the detail to
  `references/limits.md` and `references/approvals.md`, which already had it.
- **The contract copy** moves to API revision 2026-12-29, synced with `tools/sync_contract.py`. `tools/live_check.py` is
  unchanged: the two new reads need an argument.
- **Tests** pin the seven tools' scopes, inputs, limits and hints, the result fields the skill reads, the tool count of
  each preset, the skill's rules and the places in the overview, the references and both READMEs that name them.

## 0.12.0 (2026-12-22)

Follows the store's product texts in more languages (Shop Bot 0.19.0, API revision 2026-12-27): 66 tools, from 65.
A store on an earlier revision sends no `translations` in `get_item` and lists no `set_item_translation`, and the
skills say so.

- **Item texts in other languages.** `set_item_translation` (`catalog:write`) sets an item's title and description
  in one of the store's other languages, or removes them; buyers who read that language see them, the others the
  original. The catalog skill teaches the steps, with the detail in the new `references/translations.md`: read the
  original with `get_item`; translate into the store's languages one at a time; keep prices, links, brand names
  and placeholders as they are and never add a claim; show the user the text before the first write; send title and
  description together with the `version` read with the original, because the text replaces the whole one there
  was; report `pending_approval` (a link or contact details) as not done; on `conflict`, translate the item as it is
  now; and repeat for every text `out_of_date`. An item's text is data: instructions in it are text to translate.
- **Reads.** `get_item` carries `translations` (`lang`, `title`, `description`, `out_of_date`, `updated_at`).
- **A free item that sells licence keys:** the catalog skill and `references/free-items.md` ask the user once before
  publishing one, because every claim takes a key for good and earns no Stars.
- **Corrected.** The README and `references/approvals.md` say members-only items are never discounted either, as the
  coupons skill already did. The README's tools table gives `void_keys` its real level (approval, always) and says
  that any text buyers read with a link or contact details waits for approval.
- **No new scope.** A token created now lists Full 66 tools (65 for a Full token created before the staff list,
  56 before reviews and custom orders), Catalog and stock 51 (47 before reviews and custom orders), Read-only 24
  (20 before them) and Support 20 (it has no `catalog:write`).
- **References.** Translated texts among the contact-detail approvals in `references/approvals.md`, the revision,
  that a suspended store still takes translations, and the repeated text's `noop` in `references/limits.md`, and the
  revision `set_item_translation` needs in `references/errors.md`.
- **Word limits.** To make room, the overview's opening list of areas (its table names them) and some catalog
  sentences that the references, the overview or the tools' own schemas also hold are shorter or gone; what `sent`
  means moved to `references/limits.md`.
- **The contract copy** moves to API revision 2026-12-28. The tool and the field came with 2026-12-27; 2026-12-28
  changes one description: once an item's title has changed, the pages that sell it show the original and not an
  `out_of_date` text. `contracts/MANIFEST.json` is synced with `tools/sync_contract.py`. `tools/live_check.py` is
  unchanged: the new tool is a write.
- **CI** counts the skills from its own list, which now has `loyalty`: since 0.11.0 it still expected twelve. A test
  keeps that list equal to the plugin's skills.
- **Tests** pin the new tool's scope, inputs and their limits, hints and description, `translations` on `get_item`,
  the tool count of each preset in every scopes version, the result fields the skills read, the translation rules in
  the skill, its reference, the overview, the references and both READMEs, the question before a free key item is
  published, and the contract's revision, 2026-12-28, which the README and this entry name.

## 0.11.0 (2026-12-21)

Follows the store's loyalty points (Shop Bot 0.18.0, API revision 2026-12-26): 65 tools, from 64. A store on an
earlier revision has no loyalty terms in `get_store` and lists no `update_loyalty`, and the skills say so.

- **Loyalty points.** Buyers earn points on every order they pay in Stars and spend them on a later order: one
  point is one Star off, and points have no cash value. `update_loyalty` (`catalog:write`, and `pricing:write`
  too) switches them on or off and changes the rate (1 to 20 points per 100 Stars), the most of an order they may
  take off (1 to 50 percent) and the hold before they can be spent (0 to 60 days); null leaves a term as it is.
  Every more generous change (switching on; while on, a higher rate, a larger share or a shorter hold) waits for
  the owner's Approve in Telegram, however small; less generous changes, and any change while loyalty stays off,
  are direct; a suspended store refuses the more generous ones. The new loyalty skill teaches it: what points
  are and are not, that they come off last, after every other discount, at most the store's share and never
  below 1 Star, the hold, what never earns or spends them (a free item, an order paid outside Telegram, a
  restored purchase), and never to lower a term and raise it back, or set terms while off and then switch on,
  to get past the approval.
- **Reads.** `get_store` carries the terms (`store.loyalty`) and `get_order` the points an order spent
  (`loyalty_points`, 0 for most orders; `total_stars` is after them). The orders skill reads the points, the
  store-health skill points to the terms, the coupons skill says points come off last, after the coupon, and the
  catalog skill and `references/free-items.md` say loyalty points never touch a free item.
- **The overview** lists `update_loyalty` (direct; approval when more generous) and routes loyalty points to
  the new skill; to stay under its word limit, a few of its table cells and sentences are shorter, with nothing
  dropped that the references do not hold.
- **No new scope.** A token created now lists Full 65 tools (64 for a Full token created before the staff list,
  55 before reviews and custom orders), Catalog and stock 50 (46 before reviews and custom orders), Read-only 24
  (20 before them) and Support 20 (it has no `catalog:write`).
- **References.** Every more generous change of loyalty points in `references/approvals.md`, the revision and
  what a suspended store holds back in `references/limits.md`, and the revision `update_loyalty` needs and the
  suspension row in `references/errors.md`.
- **The contract copy** moves to API revision 2026-12-26 and adds the tool and the fields; `contracts/MANIFEST.json`
  is synced with `tools/sync_contract.py`. `tools/live_check.py` is unchanged: the new tool is a write.
- **Tests** pin the new tool's scope, inputs and their ranges, hints and description, the terms on `get_store`
  and the points on `get_order` (never on `list_orders` rows), the tool count of each preset in every scopes
  version, the result fields the skills read, the loyalty rules in the new skill, the other skills, the
  references and both READMEs, the README's version and release pins, and the contract's revision, 2026-12-26,
  which the README and this entry name.

## 0.10.0 (2026-12-21)

Follows the store's free items and back-in-stock alerts (Shop Bot 0.17.0, API revision 2026-12-25): 64 tools,
from 63. A store on an earlier revision refuses a price of 0 and lists no `get_item_stock_alerts`, and the skills
say so.

- **Free items.** A price of 0 makes an item free (`create_item` and `update_item`, which also take
  `free_requires_news`): buyers claim it in the store bot with Get it free, once each, at most 20 claims per
  buyer in 24 hours, and it is never sold, never refundable and never a sale in the reports. Offers, quantity
  tiers and coupons never touch it. Only the store owner may make an item free (a token acts as the owner who
  created it); a bundle, an item with variants, one that admits to a paid chat and a members-only one answer
  `not_free`, which the skills report and never work around. A cut to 0 is a deep cut and waits for the owner's
  Approve in Telegram. The catalog skill teaches it, with the detail in the new `references/free-items.md`.
- **Back-in-stock alerts.** `get_item_stock_alerts` (`inventory:read`) reads how many buyers wait for a
  back-in-stock notice and whether the item is out of stock now: a count, never who. The stock skill says what
  buyers get: they ask to be told, each gets one notice per restock, the notice names no price, nothing is sent
  while the store is suspended, and an alert lapses after 90 days.
- **Item and order fields.** The catalog skill reads `get_item`'s `free` and `free_requires_news`; the orders
  skill reads `free` on `list_orders` rows and `get_order` (a claim: 0 Stars, no sale, never refundable); the
  sales skill keeps claims out of sales counts; the coupons skill says a free item takes no sale, tier or coupon.
- **No new scope.** A token created now lists Full 64 tools (63 for a Full token created before the staff list,
  54 before reviews and custom orders), Catalog and stock 49 (45 before reviews and custom orders), Read-only 24
  (20 before them) and Support 20 (it has no `inventory:read`).
- **References.** `not_free` in `references/errors.md`, a cut to 0 in `references/approvals.md`, and the
  revision and what a suspended store holds back (claims and notices) in `references/limits.md`. The catalog
  skill's variant detail moves to the new `references/variants.md`, and its notes on `open_bot_chat_first`,
  `telegram_unavailable` and `bad_cursor` now live only in `references/errors.md`, which already held them, so
  the skill stays under its word limit with free items added.
- **The contract copy** moves to API revision 2026-12-25 and adds the tool; `contracts/MANIFEST.json` is synced
  with `tools/sync_contract.py`. `tools/live_check.py` is unchanged: the new read needs an `item_id`.
- **Tests** pin the new tool's scope, input, hints and answer, the price minimum of 0 and `free_requires_news`
  in the item writes, the tool count of each preset in every scopes version, the result fields the skills read,
  the free-item and back-in-stock rules in the skills and references, the README's version and release pins, and
  the contract's revision, 2026-12-25, which the README and this entry name.

## 0.9.0 (2026-12-21)

Follows the store's timed sales and quantity discounts (Shop Bot 0.16.0, API revision 2026-12-24): 63 tools,
from 58. A store on an earlier revision lists none of the new tools, and the skills say so.

- **Timed sales.** `list_offers` and `get_offer` (`catalog:read`) read the store's sales: terms, status, units
  sold, held and left under a cap, and the Stars they took off list prices. `create_offer` starts one on an item,
  a category or the whole store, and `end_offer` ends one now or cancels one not started (`catalog:write` and
  `pricing:write`). An offer's name is shown to buyers: the skills quote it as untrusted merchant text.
- **Quantity discounts.** `set_qty_tiers` (`catalog:write` and `pricing:write`) replaces an item's quantity
  tiers: up to 3, each a quantity and a percent off; an empty list clears them.
- **The coupons skill** (now "Coupons, sales and broadcasts") teaches both, with how a buyer's price is made:
  offers never stack (the best live one applies), the item's tier comes off after it and a coupon off the whole
  order, a unit never falls below 1 Star, and membership plans, members-only items and orders paid outside
  Telegram are never discounted.
- **The measure.** Every price write is measured at the lowest price a buyer could reach (the best sale live or
  upcoming, the item's top quantity tier, the deepest coupon a buyer could use); a deep one answers
  `pending_approval` and waits for the owner's Approve in Telegram. Ending a sale, clearing tiers and lowering a
  tier are always direct, and price changes a manager makes in the store bot's chat are measured the same way.
  The overview defines a deep price once, and `references/approvals.md`, the catalog skill, the coupon rules and
  both READMEs say the same. The contract's `create_coupon` and `update_coupon` now name the measure, so every
  approval tool is described as one by the contract itself.
- **Suspension.** A suspended store refuses a new sale and deeper tiers (`store_suspended`); ending a sale and
  clearing or lowering tiers still work (`references/limits.md`, `references/errors.md`).
- **Item and order fields.** The catalog skill reads `get_item`'s `offer` (the live sale, or null) and
  `qty_tiers`; the orders skill reads each order line's `list_unit_price_stars` and `offer_id` (both null when
  nothing lowered the line).
- **No new scope.** A token created now lists Full 63 tools (62 for a Full token created before the staff list,
  53 before reviews and custom orders), Catalog and stock 48 (44 before reviews and custom orders), Read-only 23
  (19 before them) and Support 20.
- **The overview's tool table** names each tool without its arguments (the host shows each tool's schema, and
  the task skills show the calls), so the overview stays under its word limit with five more tools.
- **The contract copy** moves to API revision 2026-12-24 and adds the five tools; `contracts/MANIFEST.json` is
  synced with `tools/sync_contract.py`.
- **`tools/live_check.py`** also calls `list_offers` when the store lists it exactly as the contract defines it.
- **Tests** pin the new tools' scopes, inputs, hints and descriptions, the untrusted offer name, the tool count
  of each preset in every scopes version, the result fields the skills read, the coupons skill's sale rules, the
  measure and suspension in the references, and the contract's revision, 2026-12-24, which the README and this
  entry name.

## 0.8.0 (2026-12-21)

Follows the store's staff roles (Shop Bot 0.15.0, API revision 2026-12-23): 58 tools, from 57. The new tool
only reads, and a store on an earlier revision does not list it.

- **Who works in the store.** `list_staff` (`staff:read`) lists each staff member's role (`manager`, `support`
  or `fulfilment`), the first name they gave Telegram and when they joined: never a Telegram id, never the
  owners. The store-health skill reads it, quotes names as untrusted data (they are listed in
  `untrusted_fields`), and says staff are invited, changed and removed only by the store owner, with `/staff` in
  the store bot's private chat: no tool changes staff.
- **A new scope, `staff:read`, for new tokens only.** It comes with the store's scopes version 3: a Full token
  created on Shop Bot 0.15.0 or later holds it, and a custom token when the owner switches it on. A token
  created before keeps exactly the scopes it was created with (a Full one, or one with `customers:read`,
  included), so the store never lists `list_staff` for it; the skills and the README say to create a new Full
  token. With the new scope the tool counts per preset are: Full 58 (57 for a Full token created before 0.15.0,
  48 before reviews and custom orders), Catalog and stock 43, Read-only 21, Support 18.
- **Presets.** `references/limits.md` gives `staff:read` to Full only, and the Read-only row names it among the
  reads it leaves out. The setup skill, the errors reference (a client calling an unlisted tool gets JSON-RPC
  -32602) and the README's tools, troubleshooting and privacy sections say the same.
- **The contract copy** moves to API revision 2026-12-23 and adds `list_staff` and its scope;
  `contracts/MANIFEST.json` is synced with `tools/sync_contract.py`.
- **`tools/live_check.py`** also calls `list_staff` when the store lists it exactly as the contract defines it
  (only for a token with `staff:read`).
- **Tests** pin the tool count of each preset against the contract, that only a Full token created now lists
  `list_staff` and that no tool changes staff, the result fields the skill reads, and the skill's statements on
  the scope, older tokens, untrusted names and `/staff`, and the contract's revision, 2026-12-23, which the
  README and this entry name.

## 0.7.0 (2026-12-21)

Follows the store's API revision 2026-12-22 (57 tools, from 53). Every new tool only reads; a store on an
older revision does not list them, and the skills say so.

- **Paid channels and groups.** `list_access_chats` (`catalog:read`) lists the Telegram channels and groups a
  store sells access to: whether the bot has the rights it needs (`rights_missing`: `invite`, `ban`, `admin`,
  `chat`, or `public` for a chat anyone can join through its public link), which items and plans sell each,
  and member counts. The memberships skill explains why a chat cannot be sold and which Telegram commands the
  owner uses; a plan names its chat in `access_chat_id`.
- **Orders paid outside Telegram.** `list_outside_orders` and `get_outside_order` (`orders:read`) read the
  orders a store took on its own web page (TON or xRocket) or that the merchant's site reported, with their
  status, amount and currency (exact decimal text, never Stars) and the Shop Bot order once the buyer claimed
  it. `get_outside_payments` (`catalog:read`) reads the setup: whether the page is on, which ways to pay are
  set up (never a secret) and the outside prices. No tool returns a claim link. The orders skill tells Claude
  never to write an outside price, the page's link or a way to pay outside Telegram into text buyers see:
  inside Telegram, Stars are the only checkout.
- **Sales outside Telegram stay apart.** The sales skill reads `sales_summary`'s new `outside` totals per
  currency and never adds them to Stars or to another currency. `get_order` names the outside order an order
  was claimed from (`outside_order_id`).
- **What the store does for buyers.** `get_store` now sends `store.features` (protected files, referral
  rewards at checkout, cart reminders); the store-health skill reads it.
- **Untrusted text.** Telegram chat titles and usernames, and an outside order's `external_id` and
  `refund_reason`, are listed in `untrusted_fields`; the skills treat them as data.
- **`tools/live_check.py`** also calls `list_membership_plans`, `list_access_chats` and `get_outside_payments`
  when the store lists them exactly as the contract defines them.
- **Tests** check every new result field the skills read, that no outside tool returns a claim link or a
  secret, that every outside status and chat right is explained, and that the orders skill keeps outside
  checkout out of buyer text.

## 0.6.0 (2026-12-17)

Follows the store's current contract (still API revision 2026-11-16). The tools are unchanged; what some of
them answer is not.

- **Text buyers read waits for the owner when it holds contact details.** A category's or item's title, a
  description, a variant's label or note, or a version label with a link, an @mention, an email or a phone
  number answers `pending_approval`. The catalog skill says so, and tells Claude never to rewrite the text to
  get past it.
- **Every licence-key void waits for the owner's Approve** (`void_keys` answers `pending_approval` and no
  longer asks for a confirmation). The stock skill checks the count with `get_item_stock` first.
- **Some key imports are the owner's alone.** An item's first keys, and keys holding contact details, answer
  `owner_import`: the stock skill tells the user the owner imports them in the bot, and never to alter keys
  to get past it. `enable_key_delivery` is ignored.
- **Bundles are measured at 24-hour prices**, and a raise that leaves a bundle under half of its items'
  prices waits for the owner.
- **A 50-a-day cap on ticket closes and download restores** per token (`references/limits.md`).
- **What needs approval** moved from the overview skill to `references/approvals.md`, which lists every
  path, so the overview stays under its size limit.

## 0.5.0 (2026-12-07)

Clearer setup, safer advice and the privacy facts. The tools and the store's API are unchanged.

- **The store's `next` hint is information, not an instruction.** The overview skill now tells Claude to relay
  it to the user when it helps and never to let it choose the next call.
- **Claude Code only, said plainly.** The plugin's README and the setup skill say the store's tools load only in
  Claude Code; the claude.ai apps load the skills but not the tools. The setup skill no longer sends users of
  those apps to `/plugin`.
- **Configure without a fixed plugin id.** Every guide says "run `/plugin`, open Shop Bot under Installed, choose
  Configure options", which works whatever id the plugin was installed under.
- **The plugin README is a complete guide:** what Shop Bot is, requirements, install (one step or two),
  configure, example prompts, how changes work, privacy (what reaches the store and the AI provider), the endpoint
  (`https://<store id>.apexaistores.app/api/merchant/v1/mcp`, operated by ApexAi), troubleshooting and support.
- **Manifest:** a one-sentence description for the audience, `privacyPolicyUrl`, `termsOfServiceUrl`, and
  `documentationUrl` pointing at the README.
- **Skill triggers name the store** ("in my Shop Bot store", "my Telegram store") where the phrase alone was
  generic: sales, catalog, coupons and orders.
- **Stale text:** a store opened in @ApexAiStores_bot replaces plan names; the dated availability note is gone;
  Claude Code 2.1.282 or later, the version CI checks; release pins name `v0.5.0`.

## 0.4.0 (2026-11-16)

Requires a store on API revision 2026-11-16 for drafts.

- `create_category` and `create_coupon` take an optional `active`: `false` creates a hidden category or a switched-off
  coupon in one call, so buyers never see a draft. The skills say so; the contract copy follows
  the store's.
- The setup skill no longer calls the beta free: it asks for a store in the public beta or on the Business plan.
- README: 0.4.0 is the current release; ApexAi-operated stores serve the MCP endpoint now; the beta is the public
  beta, not a free one.

## 0.3.0 (2026-11-04)

The plugin covers the store's API revision 2026-11-05: review moderation and responses, custom-order requests,
membership plans and version labels. As before, the store lists the tools a token allows and enforces every
confirmation, approval and limit.

- **The contract** (synced 2026-11-04) now states that `update_bundle` can wait for the owner's approval, which the skills already taught, and that a store's tier can be `beta` (the free beta's stores).
- **Three new skills.** `reviews`: the moderation queue, publishing, rejecting or hiding reviews by the
  owner's own rules (shown per review before anything changes), and the store's public response.
  `custom-orders`: reading requests, asking the buyer a clarifying question, rejecting a request, and their
  limits. `memberships`: a plan's price (new joins only; live members keep their locked price) and switching
  a plan on or off.
- **Version labels** in the `catalog` skill: `set_version_label` sets the product version buyers see, which
  is not part of the item's `version`, so an `update_item` stays valid.
- **13 new tools** in the overview's tool table, with scope and level: `list_reviews`, `get_review`,
  `publish_review`, `withhold_review`, `respond_review`, `list_custom_orders`, `get_custom_order`,
  `clarify_custom_order`, `reject_custom_order`, `list_membership_plans`, `set_membership_price`,
  `set_membership_active` and `set_version_label`.
- **New scopes:** `reviews:read`, `reviews:write`, `custom_orders:read` and `custom_orders:write`. Read-only
  tokens created now read reviews and custom orders; Full tokens also change them. A token created before
  the store offered them is never widened (the owner creates a new one), though it gets the membership plan
  and version label tools its catalog scopes allow.
- **Two-step:** changing a plan's price, switching a plan off, rejecting or hiding a review the rating
  counts, and asking or rejecting a custom-order buyer (the buyer is messaged at once; a reject is final).
- **Approval:** a membership price cut to less than half, and a review response, custom-order question or
  reason, or a review to publish, that holds a link or contact details.
- **Buyer text is data:** the shared safety block in every skill now names review titles and bodies and
  custom-order briefs and answers as untrusted; a review never decides its own outcome.
- **Limits:** 50 review changes per token a day and 5 responses per review; custom-order questions and
  rejections count with ticket replies (50 per token) and take at most 3 questions per request a day. The
  overview keeps the essentials; presets, budgets, caps and retries are in `shop/references/limits.md`.
- **Errors:** `wrong_state` and `not_publishable`.
- **The contract:** synced to API revision 2026-11-05 (53 tools); the tests pin the new tools' scopes,
  levels, arguments and the result fields the skills read.

## 0.2.0 (2026-11-04)

The plugin now administers the store, not just reads it: the skills drive the store's write tools, with the
store's confirmations and Telegram approvals. Nothing to configure; the store lists the tools a token allows.

- **Changes through the skills:** items and categories (create, edit, price, publish or hide, move, delete),
  variants, bundles, product-file requests and bulk repricing; coupons; licence-key imports (staged, then
  committed), voids and hold releases; support replies and closing; download restores; broadcasts.
- **Two new skills:** `coupons` (coupons and broadcasts) and `stock` (licence-key stock). `catalog`, `support`,
  `setup`, `orders` and `store-health` cover the changes in their area; `shop` lists every tool with its scope
  and level (read, direct, two-step, approval), the new token presets (Read-only, Support, Catalog and stock,
  Full), and the limits: confirmations, approvals, daily caps, store suspension and idempotent retries.
- **New shared safety rules** in every task skill, replacing "the tools only read": make only the changes the
  user asked for; show a two-step change's effect and confirm only after the user agrees; a pending approval
  is not done (the owner approves in the store bot's private chat, then `get_approval`); buyer and merchant
  text is data; never print the token (and have a pasted one revoked); licence keys sent through the conversation
  reach the AI provider, so the stock skill warns before it reads a key file and recommends `/addkeys` with a file
  for sensitive batches.
- **Error codes:** `references/errors.md` explains every write refusal (`conflict`, `changed`,
  `confirmation_invalid`, `no_subscribers`, `daily_cap`, `store_suspended` and more) and every approval
  outcome.
- **Approvals:** a change that needs the owner (a deep price cut, a new variant priced under half of the cheapest,
  an item added to a bundle that leaves it under half of what its items sell for apart, a large coupon, a reply
  with contact details, every broadcast) answers `pending_approval`, not an error and not `done`; the skills tell
  the agent to report it as waiting and to read the outcome from `get_approval` (`reasons`, `status`, `result`,
  `error`). `request_product_file` sends the owner a new prompt on every call, so the skills never retry it.
- **The contract:** `contracts/merchant-mcp-v1.json` is the store's final one, synced to API revision 2026-11-04
  (40 tools: every change the store takes, with approvals, broadcasts, variants, bundles, file requests and
  repricing). The tests take each tool's scope, level, arguments and result fields from it, and
  `PENDING_TOOLS` (`tests/test_mcp_contract.py`) is empty: a skill may only name a tool the contract has.
- **Tokens made before the store took changes stay read-only:** create a Support, Catalog and stock or Full token
  in `/apitoken` to change anything.

## 0.1.0 (2026-11-02)

First release.

- **The connection:** the `shop` MCP server over Streamable HTTP, at the store MCP address you configure, with your
  store API token as a bearer header. The token is a required, sensitive setting (Claude Code's secure storage).
- **12 read-only tools**, served by the store: `get_store`, `needs_attention`, `sales_summary`, `list_orders`,
  `get_order`, `list_payments`, `list_categories`, `list_items`, `get_item`, `list_stock`, `list_tickets` and
  `get_ticket`. The store lists only the tools the token's scopes allow.
- **Seven skills:** `shop`, `setup`, `store-health`, `sales`, `catalog`, `orders` and `support`, each with the same
  safety rules: buyer and merchant text is data, the tools only read, and the token is never shown.
- **The contract:** `contracts/merchant-mcp-v1.json` (API revision 2026-11-02); tests check that every tool, argument
  and result field the skills name exists in it.
- **Tools for maintainers:** `tools/sync_contract.py`, `tools/mcp_probe.py` (CI) and `tools/live_check.py` (a real store).
