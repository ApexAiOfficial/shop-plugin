# Shop Bot

Shop Bot is a Telegram store for digital goods, priced in Telegram Stars, that ApexAi runs for you. With this
plugin, its merchants run their store from Claude Code in plain language: sales and what needs attention,
catalog, translations, prices and discounts, free items, loyalty points, coupons, licence keys, support
tickets, download restores, reviews, custom-order requests, and customer tags, notes and blocks.

**Claude Code only.** The claude.ai apps (chat and Cowork) load the plugin's skills but not the store's tools,
whose address and token come from settings those apps do not ask for.

## Requirements

- Claude Code 2.1.282 or later.
- A store opened in @ApexAiStores_bot on Telegram. The current offer and prices are on
  [apexaiofficial.com/shop](https://apexaiofficial.com/shop).
- An API token from your store bot. Only the store's owner can create one.

## Install

Inside Claude Code:

```
/plugin install shop --marketplace ApexAiOfficial/shop-plugin
```

Or in a terminal:

```bash
claude plugin marketplace add ApexAiOfficial/shop-plugin
claude plugin install shop@shop-plugin
```

## Configure

1. In a private chat with your store bot, send `/apitoken new Claude` and pick what the token may do:
   Read-only (changes nothing), Support (tickets and download restores), Catalog and stock (items, prices,
   discounts, loyalty points, categories, membership plans and keys) or Full (everything, coupons, broadcasts,
   reviews, custom orders, customers and the staff list included). Pick the smallest that covers the job. The bot shows
   the token once, with a copy button, and your store's MCP address.
2. In Claude Code, run `/plugin`, open Shop Bot under Installed, choose Configure options, and enter the
   address and the token. Then run `/reload-plugins`.
3. Ask: "Check my shop connection."

Never paste the token into the chat. Claude Code keeps it in its secure storage, not in `settings.json`.

## Example prompts

- "What needs my attention in the shop today?"
- "How did sales do in the last 30 days compared with the 30 before? Top items?"
- "Create a 'Templates' category and add a 'Notion budget template' item for 250 Stars."
- "Put my Templates category on 20% off until Sunday."
- "Restore the downloads for order 1042, then reply to ticket 31 that the link was reset, and close it."
- "Show the review queue. Publish honest reviews of any rating and reject spam."
- "Which of my paid channels can't be sold right now, and why?"

## How changes work

The token's preset decides what Claude may change, and the store, not the plugin, enforces every rule:

- **Direct:** routine edits (a new item, a description, a reply) happen in one call.
- **Two-step:** deletions and other destructive changes first return the exact effect and change nothing.
  Claude shows you that effect and confirms only after you agree.
- **Approval:** big changes (a price a buyer could reach under half with every discount counted, more generous
  loyalty points, large coupons, broadcasts, voiding licence keys, customer blocks, text buyers read with contact details) wait
  until the store owner taps Approve on the store bot's card in Telegram. Claude reports them as waiting until
  then.

Refunds never go through the plugin, and neither do an item's first licence keys or keys holding contact
details: the store owner imports those in the bot.

## Privacy and data

- **Where it connects.** Only to your store's MCP server,
  `https://<store id>.apexaistores.app/api/merchant/v1/mcp`, operated by ApexAi, with your token as a
  bearer header. The plugin runs no code on your machine, contacts nothing else and sends no telemetry.
- **What reaches your AI provider.** Tool results pass through your Claude Code conversation, so they reach
  the AI provider Claude Code uses and stay in your session history: sales and catalog data, ticket text,
  reviews, custom-order briefs, paid chats' titles, orders paid outside Telegram, staff first names, buyer
  Telegram ids, tags and notes (only with `customers:read`: a Full or custom token) and licence keys you import through the
  chat. For private keys, use `/addkeys` with a file in the store bot. A token with fewer scopes shares less.
- **What your store receives and keeps.** Each tool call Claude makes, with its arguments (a reply's text, an
  item's details, coupon terms, keys you import), goes to your store, which applies it like a change made in
  Telegram. The store keeps your token only as a hash, a short record of each change for 48 hours, and an
  audit log of every change, each token's first use and every buyer lookup. ApexAi receives those tool calls,
  not your Claude Code conversation. Details and retention:
  [privacy policy](https://apexaiofficial.com/privacy#shop-plugin).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| No shop tools in the session | In Claude Code, run `/plugin`, open Shop Bot under Installed, choose Configure options, then `/reload-plugins`. |
| `/mcp` shows `shop` failed with 401 | The token is wrong, expired or revoked. Create a new one with `/apitoken new <name>` and configure it. |
| `/mcp` shows `shop` failed with 404 or 405 | Wrong address, or the API is off for your store. Use the exact address `/apitoken` prints. |
| A change waits for approval (`pending_approval`) | Not an error: nothing has changed yet. The store owner taps Approve within 15 minutes; then ask Claude to check it. |

## Support

Write to support@apexaiofficial.com or open a [GitHub issue](https://github.com/ApexAiOfficial/shop-plugin/issues).
Full documentation, every tool and every error code:
[github.com/ApexAiOfficial/shop-plugin](https://github.com/ApexAiOfficial/shop-plugin#readme).
Terms: [apexaiofficial.com/terms](https://apexaiofficial.com/terms).
