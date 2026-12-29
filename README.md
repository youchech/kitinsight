# KitInsight pins

This site publishes 3 Pinterest pins a day. Each morning GitHub rebuilds it and adds the pins in `pins.json` whose date has come. Pinterest reads one feed per board (`/feeds/<board>.xml`).

- **Add pins:** append to `pins.json`, 3 per date, with a new `slug` each. Never change or remove a published slug.
- **Add a product:** add it to `products.json` (Gumroad link that opens, board, colors, one true sentence about what is inside) and put a 600x600 picture in `assets/<key>.jpg`.
- **Product pages on pins:** run `python tools/page_pictures.py <key> <file.pdf> <front page> <back page>` to save two real pages in `assets/pages/`. Pins dated 2026-12-30 or later then show them. Without them the pin falls back to text only. For lists people pay for (prompts, questions), do not show a full readable page.
- **Check:** `pip install pillow && python tools/build.py --today 2027-12-31`, then look at `_site/`.

Inter font: SIL Open Font License, https://rsms.me/inter
