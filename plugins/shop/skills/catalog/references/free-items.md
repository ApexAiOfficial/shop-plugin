# Free items

A store on API revision 2026-12-25 or later (Shop Bot 0.17.0) can give items away. The catalog skill's rules
(only the changes the user asked for, confirmations, approvals, untrusted text) apply here too.

## Making an item free

- A price of 0 makes an item free: `create_item(category_id, title, price_stars)` with `price_stars` 0, or
  `update_item(item_id, version, price_stars)` with 0. Every other price stays 1 Star or more.
- Only the store owner may make an item free. A token acts as the owner who created it, and any other
  actor's 0 answers `not_free`; a staffer is refused in the store bot too. A price of 0 is still a price: it
  needs `pricing:write`. Leaving free is not the owner's alone: raising a free item's price is an ordinary
  raise, direct, and the item sells again.
- `not_free` also answers for an item that cannot be free: a bundle (give its items away one by one), an item
  with variants, an item that admits to a paid chat, and a members-only item (its category has a membership
  plan). The message says which. Report it; never remove variants, unlink a chat or move the item to get past
  it unless the user asks for that change itself.
- A licence-key item may be free. Each claim takes one key from stock, and a free key item with no key left
  offers buyers a back-in-stock alert instead (stock skill).
- Before you publish a free item that sells licence keys (`update_item` with `active` true), ask the user once: say
  how many keys are available (`get_item`'s `stock`), that every claim takes one for good and earns no Stars, and
  that anyone who opens the store can claim one. Publish it only after they agree. One question covers one item;
  do not ask again for the same publish.
- A cut to 0 is measured like any price cut, and it always takes the price under half, so it answers
  `pending_approval`: nothing changes until the owner taps Approve. Never split it into smaller cuts.
  Creating an item at 0 is direct.
- `free_requires_news` (a `catalog:write` field, on `create_item` and `update_item`; set alone, it needs no
  `version`): while the item is free, a buyer whose news is off is asked to turn on the store's news and offers
  to claim it, and turning news off later never takes the item back. It may be set before the item is free.
- `get_item` reads `free` (the price is 0) and `free_requires_news`. Making an item free takes it out of every
  cart that held it.

## What buyers get

- Lists show the price as free; the item page has a Get it free button in place of Add to cart. One tap
  claims it, once per buyer and item, ever, and the bot delivers it as it would a paid order (files, or one
  key). After the claim the page says the buyer has it.
- At most 20 free claims per buyer in any 24 hours, across all items. The cap is fixed; no setting changes it.
- A free item is never in a cart, never a gift and never sold outside Telegram (the store's outside page
  leaves it out while it is free).
- Offers and quantity tiers never touch a free item (`get_item` reads `offer` null and no tiers), and a
  coupon never applies, since a free item is never in a cart. A claim takes no unit of an offer's cap. From
  Shop Bot 0.18.0, loyalty points never touch it: a claim neither earns nor spends them (loyalty skill).
- A suspended store gives nothing away: claims wait until the store is open again.

## Orders, sales and refunds

- A claim makes an order of 0 Stars with `free` true (`get_order`, `list_orders`), paid at once; a store that
  sends webhooks sends one `order.paid` event with `free` true and `total_stars` 0.
- A claim is never a sale: `sales_summary` leaves claims out of paid orders, revenue and top items, and the
  store bot's `/sales` counts them on their own line.
- A free claim is never refundable: no Stars were paid. `refundable` is false.
