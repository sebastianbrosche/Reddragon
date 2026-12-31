# HOLM calm webclient (work mode)

The holm-webclient Cloudflare Worker serves the files in this folder and injects them
into the Evennia webclient page (see reddragon/tools/cf_worker_holm.js).

- calm.css and calm.js are the editable sources.
- build.py embeds them into reddragon/tools/cf_worker_holm.js. Run it from this folder after editing.
- test_calm.py BASE TAG runs the headless Playwright checks (desktop, mobile 390px, reconnect, panic, unread title).

Features: Work mode toggle (button, ?work=1, ?work=0, remembered in localStorage),
Esc Esc panic page, A- and A+ font size, readable line length, no blinking,
gentle scroll, unread line count in the tab title while the tab is hidden.
The WebSocket and the mobile auto-reconnect are not touched.

Deploy: wrangler deploy with CLOUDFLARE_API_TOKEN. Preview: deploy preview/ as a
separate worker holm-webclient-preview that binds the holm-webclient Durable Object,
because version preview URLs are not available for Workers with Durable Objects.

Classic normal mode uses zMUD green (#02B100) on black, cyan information and yellow command echoes.
Work mode uses a monospace font so tables remain aligned.
