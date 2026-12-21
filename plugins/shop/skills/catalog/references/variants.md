# Variants

A variant is one option of an item (a size, a licence tier), with its own label, price and, optionally, its
own file. The catalog skill's rules (only the changes the user asked for, confirmations, approvals, untrusted
text) apply here too.

- `add_variant(item_id, label, price_stars)`: a label of 1 to 40 characters, a price of 1 to 10,000 Stars.
  The variant is added switched on, last in the item's list. A price under half of the cheapest variant on
  sale (or of the item's price, when it has no variant) needs the owner's approval: the answer is
  `pending_approval`, and no variant exists until the owner approves.
- `update_variant(variant_id, version, label, price_stars, note, active)`: take the variant's `version`
  from its row in `get_item`, never the item's `version`; `note` "" clears the note. On `conflict`, read
  `get_item` again and take the variant's new `version` from its row, as for items.
- `add_variant` and `update_variant` answer the variant itself as `result`: `id`, `item_id`, `label`,
  `price_stars`, `is_active`, `file_status` (`own_file`, `item_file` or `not_offered`), `licence_note` and its
  new `version`; use that `version` for the next edit.
- An item with variants cannot be free (`not_free`): a free item is one item at 0 Stars, never sold in options.
