# Tokens, limits and retries

The detail behind the overview's Tools and Limits sections.

## Token presets

The store owner creates a token in Telegram (`/apitoken` in a private chat with the store bot) from a
preset, or switches each scope on or off for a custom one.

| Preset | Scopes |
| --- | --- |
| Read-only | Every read except `customers:read`, `support:read` and `staff:read`: catalog, stock, orders, reports, coupons, reviews and custom orders. Changes nothing |
| Support | `catalog:read`, `orders:read`, `support:read`, `support:write` and `fulfillment:write`: no buyer ids, coupons, catalog changes, reviews or custom orders |
| Catalog and stock | Read-only plus `catalog:write`, `pricing:write` and `inventory:write` (items and their texts in other languages, prices, sales and quantity discounts, membership plans, loyalty points, the referral program, version labels, keys) |
| Full | Every scope, including `customers:read` (buyer Telegram ids, `list_orders` with `buyer`, and customers' tags, notes and blocks), `coupons:write`, `broadcasts:write`, `reviews:write` and `custom_orders:write`; created on Shop Bot 0.15.0 or later, also `staff:read` (the staff list, `list_staff`) |

- Without `customers:read`, buyer ids come back as `null`. Reviews and custom orders never name their buyer,
  whatever the scopes.
- A stored token is never widened. A token created before the store took changes through the API has no
  write scope. A Full, Read-only or Catalog and stock token created before reviews and custom orders has none
  of their scopes (`/apitoken` says so), but it does get the membership plan and version label tools, which
  need only catalog scopes. For anything it lacks, the owner creates a new token.
- `staff:read` came with Shop Bot 0.15.0 (API revision 2026-12-23, the store's scopes version 3), for the
  staff list alone; an earlier store has no staff list for any token. A token created before keeps exactly the
  scopes it was created with, whatever they are (`customers:read`, which covers buyers, never gives the staff
  list), so it never lists `list_staff`; `/apitoken` marks such a Full token "Made before the staff list". The
  owner creates a new Full token, or a custom one with `staff:read`.
- Sales and quantity discounts came with Shop Bot 0.16.0 (API revision 2026-12-24) and need no new scope: a
  token with `catalog:read` lists `list_offers` and `get_offer`, and one with `catalog:write` lists
  `create_offer`, `end_offer` and `set_qty_tiers` if it has `pricing:write` as well. A store on an earlier
  revision lists none of them.
- Free items and back-in-stock alerts came with Shop Bot 0.17.0 (API revision 2026-12-25) and need no new
  scope: a price of 0 is a price (`pricing:write`), and a token with `inventory:read` lists
  `get_item_stock_alerts`. A store on an earlier revision refuses a price of 0 and lists no
  `get_item_stock_alerts`.
- Loyalty points came with Shop Bot 0.18.0 (API revision 2026-12-26) and need no new scope: every token reads
  the terms in `get_store`, and a token with `catalog:write` and `pricing:write` lists
  `update_loyalty` (the Catalog and stock and Full presets have both). A store on an earlier revision has no
  `loyalty` in `get_store` and lists no `update_loyalty`.
- Item texts in more languages came with Shop Bot 0.19.0 (API revision 2026-12-27) and need no new scope: a token
  with `catalog:read` reads them in `get_item`'s `translations`, and one with `catalog:write` lists
  `set_item_translation`. A store on an earlier revision sends no `translations` and lists no
  `set_item_translation`.
- Customer tags, notes and blocks came with Shop Bot 0.22.0 (API revision 2026-12-29) and need no new scope: a token
  with `customers:read` lists `get_customer` and `list_customers`, and one with `support:write` as well lists `tag_customer`,
  `untag_customer`, `add_customer_note`, `block_customer` and `unblock_customer`. A Full token has both, whenever it was
  created; a Support token has no `customers:read` and lists none of the seven. A store on an earlier revision lists none of them.
- Messages about sales came with API revision 2026-12-31 and need no new scope: every token reads `sale_messages` in
  `get_store`, and a token with `catalog:write` lists `update_sale_messages`. A store on an earlier revision has neither.
- Reviews are public at once from API revision 2027-01-01, with no new scope: `withhold_review` then needs a
  `reason`, `respond_review` takes two calls, and `list_reviews` lists all of them unless you name a `status` (`queue` is empty). A store on an earlier revision
  refuses `reason`.
- The referral program's settings came with API revision 2027-01-05 and need no new scope: every token reads the program in
  `get_store`, and a token with `catalog:write` and `pricing:write` lists `update_referral_program` (the Catalog and stock
  and Full presets have both). A store on an earlier revision has no `referral_program` in `get_store` and lists no
  `update_referral_program`.
- **A change that always needs two scopes is not listed for a token that lacks either:** the overview's scope column joins
  them with "+". One whose second scope depends on what you change (a price in `update_item`) is listed, and answers
  `insufficient_scope` when it is missing.
- **How many tools a token lists** (created now, all switched on): Full 75, Catalog and stock 53, Read-only 24, Support 20. It is
  three fewer in a store without outside payments, which has no `list_outside_orders`, `get_outside_order` or
  `get_outside_payments` for any token.
- A change the store does not offer yet is not listed for any token. When changes through the API are off for
  the store, no change tool is listed at all, whatever the scopes: only reads work, and a new token does not
  help (ApexAi support can say why).

## Pages

Lists return `next_cursor`; pass it back as `cursor` for the next page (with a cursor, `list_orders` keeps
the first page's filters). Not `list_tickets`, `list_membership_plans`, `list_access_chats` and `list_staff`. The
last three answer everything at once; `list_tickets` answers at most 100, so when as many come back as its `limit`,
say that there may be more. `list_orders` returns 25 orders a page and spans at most 92 days, and
`list_payments` 20 receipts. `list_items`, `list_coupons`, `list_offers`, `list_reviews`, `list_custom_orders` and
`list_outside_orders` take a `limit` up to 50; `list_categories`, `list_stock` and `list_tickets` up to 100. A cursor
does not hold the `limit`: send it again with each page. `list_reviews` pages newest first (`queue`
oldest first); `list_customers` has 20 a page, oldest customer first; `list_custom_orders` pages oldest first; `list_offers`
pages live and upcoming sales ending soonest first, or every sale newest first.

## Budgets

- About 5 calls a second per token (bursts of 20): past that, the store answers HTTP 429 before any tool
  runs, so the host reports the call as failed; wait a second or two and make calls more slowly.
- Whole-window reads (`sales_summary`, and `list_orders` with `summary`) also spend a reports budget of one
  a second (bursts of 5), and changes a write budget of one a second (bursts of 10). Past those a tool
  answers `rate_limited` with `retry_after` seconds: wait that long, never retry in a loop.

## Daily caps

Rolling 24 hours. Past a cap the tool answers `daily_cap` with `retry_after`: tell the user when it frees,
and never retry before.

| Cap | Limit |
| --- | --- |
| Changes | 500 per token |
| Coupon changes | 20 per token |
| Review changes (`publish_review`, `withhold_review`, `respond_review`) | 50 per token |
| Ticket replies, custom-order questions and rejections, customer tags and notes, together | 50 per token |
| Replies to one ticket | 10, across tokens |
| Answers to one review | 5, across tokens |
| Questions to one custom order's buyer | 3, across tokens |
| Download restores of one order | 3, across tokens |
| Ticket closes, download restores, blocks and unblocks | 50 per token, together |
| Approval requests | 30 per token, 5 pending at a time |
| Broadcasts | 3 per store, the bot's own included |

## Suspension

While the store is suspended, publishing, switching a membership plan on, creating or widening a coupon,
a new sale or deeper quantity tiers, more generous loyalty points, a referral program that gives more away, and
broadcasts answer `store_suspended`; other changes still work, translations, ending a sale, clearing or lowering
quantity tiers, less generous loyalty points and a referral program that gives less away included. Buyers cannot
claim free items, and no back-in-stock notice is sent, until the store is open again.

## Retries

- A create (a category, item, variant, bundle or sale), a reply or a download restore repeated with identical
  arguments within 10 minutes is not made twice: it answers the first result with `replayed` true. A change
  that waits for approval answers the same approval. Tell the user the first result stands, and ask how a
  second one should differ; never change their text or numbers yourself to get past it.
- A confirmed call (a customer note, say) or a key commit sent again answers its first result (`replayed` true); an edit repeated
  with the same values answers `noop` (the same answer to a review, the same version label, the same translation,
  the same plan price, a tag the customer holds already).
- `request_product_file` is neither: every call sends the owner a new prompt (`sent` true: it went out). Never repeat it on
  your own. When the answer is missing or unclear, look in the owner's chat with the store bot first (the user can); ask
  again only when they want it.
- A refused call is not stored: fix the cause and call again.

## Never returned, and not through the API

- **Never returned:** licence-key text, product files, full Telegram charge ids, the buyer or order behind a
  review, the buyer of a custom-order request, a staff member's Telegram id, a customer's name or username, the reason of a block, the token itself.
- **Not through the API:** refunds, resolving payments, invoices, messages to one buyer (other than a ticket
  reply, or a custom-order question or rejection), custom-order quotes, product photos and file uploads
  (`request_product_file` asks the owner for the file), AI settings. The owner does these in Telegram, with
  the store bot's admin commands or its admin app. Inviting, changing and removing staff is the owner's alone,
  with `/staff` in the store bot's private chat.
