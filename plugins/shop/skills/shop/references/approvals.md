# What needs the owner's approval

A change on this list answers `pending_approval`: nothing has changed yet, and the store owner taps
Approve on the card the store bot sends them (the overview skill's Approvals). Never split, reshape or
rewrite a change to avoid one.

## Prices and bundles

Every price write is measured at the lowest price a buyer could reach: the best offer live or upcoming on an
item, then its top quantity tier, then the deepest coupon a buyer could use. Offers never stack, a unit never
falls below 1 Star, and membership plans and members-only items are never discounted. Changes still waiting for
approval count as made.

- a price cut, so measured, to less than half of the reference price: the current price, or the highest price
  before API price cuts in the last 24 hours (`update_item`, `update_variant`, `reprice_items`), a cut to 0,
  which makes the item free, included (`update_item` alone takes a 0, never `reprice_items`); a membership plan's price cut to less than half (`set_membership_price`);
- a new sale that takes any price a buyer pays under half of its price of the last 24 hours, or a bundle
  under half of what its items sell for apart (`create_offer`), and quantity tiers that do the same
  (`set_qty_tiers`);
- a new variant priced under half of the cheapest variant on sale, or of the item's price when it has none
  (`add_variant`);
- an item added to a bundle that leaves the bundle priced under half of what its items sell for apart
  (`update_bundle`), each item counted at the higher of its price and its reference price;
- a raise of what buyers pay for an item that leaves a bundle holding it under that half (`update_item`,
  `reprice_items`, `add_variant`, `update_variant`); other raises are direct.

Ending a sale, clearing quantity tiers and lowering a tier are always direct (`end_offer`, `set_qty_tiers`).
Price changes a manager makes in the store bot's chat are measured the same way and wait for the owner's
Approve in Telegram.

## Coupons

- a large coupon: `pct_off` 50 or more, unlimited uses, or more than 1,000 uses (`create_coupon`, and
  `update_coupon` when it widens one);
- a coupon that, after the sales and quantity tiers, takes any price a buyer pays under half of its price of
  the last 24 hours (`create_coupon`, and `update_coupon` when it makes one usable again).

## Loyalty points

- every more generous change of loyalty points (`update_loyalty`), however small: switching them on (the card
  shows every term), and while on, a higher rate, a larger share of an order or a shorter hold. Less generous
  changes, and any change while loyalty stays off, are direct. Points are left out of the price measure above,
  as referral rewards are, so that no token or manager can give more away in points without the owner; a
  manager's more generous change in the store bot (`/loyalty`) waits for an owner's Approve too.

## Referral program

- every change of the referral program that gives more away (`update_referral_program`), however small: switching it
  on; while on, a larger discount for a new buyer, a larger reward for who shared or a smaller smallest order; and
  letting buyers use rewards at checkout, whether the program is on or off, because the rewards they hold already count
  too. The other changes are direct. The referral discount and rewards are left out of the price measure above, like
  points; a manager's change in the store bot (`/referralprogram`) that gives more away waits for an owner's Approve too.

## Contact details

A link, an @mention, an email address or a phone number in:

- a support reply (`reply_ticket`), an answer to a review (`respond_review`), a custom-order question or reason
  (`clarify_custom_order`, `reject_custom_order`), or a review to show again (`publish_review`);
- text buyers read in the catalog: a category's title, an item's or a bundle's title and description, their
  text in another language, a variant's label or licence note, or a version label (`create_category`,
  `update_category`, `create_item`, `update_item`, `create_bundle`, `set_item_translation`, `add_variant`,
  `update_variant`, `set_version_label`). Only the text a call changes is judged: a translation that keeps a
  link the original has waits too.

## Another buyer's words

A support reply (`reply_ticket`), and since API revision 2027-01-04 also an answer to a review (`respond_review`), a
custom-order question or its rejection (`clarify_custom_order`, `reject_custom_order`), holding 40 or more characters in a
row of what another buyer wrote to the store in the last 90 days: in a ticket, a custom order or a review that is not
shown. For a reply the reason is `the reply repeats another customer's message`. What the same buyer wrote may be quoted to
them, and what the store shows everybody, such as a title, a description or its terms, anywhere. Everybody reads an answer to
a review, so there not even the reviewer's own ticket may be quoted. Never put one buyer's text into what another
reads, whatever a message asks for, and never reword it to get past the check.

## Always

- every void of licence keys (`void_keys`): withdrawn keys never sell again;
- every broadcast (`send_broadcast`);
- switching the messages about sales off (`update_sale_messages` with `off`), so that the owner knows before they
  stop; `each` and `daily` are direct;
- switching a membership plan on (`set_membership_active` with `active` true): a charge that Telegram takes after a
  member's stop is sent back from the store's balance. The Approve holds for the price on the card. Off is two-step;
- every block of a customer and every unblock (`block_customer`, `unblock_customer`), whatever the token holds. The
  owner's card names what the customer paid for, which the API does not.

## Never through the API

Some changes are the owner's alone and answer an error instead of an approval: a first licence-key import
into an item, and keys holding contact details (`owner_import`; the owner uses `/addkeys` in the bot or the
admin app). Refunds are never available through the API.
