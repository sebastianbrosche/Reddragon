
// HOLM calm client assets (work mode, panic key, font size, unread tab count).
// Served by this Worker and injected into the webclient HTML page.
const HOLM_CALM_VERSION = "20261231-8172259cb5";
const HOLM_CALM_CSS = "/* HOLM calm client and work mode. Injected by the holm-webclient Worker. */\n\n/* Calm defaults for everyone */\nhtml { scroll-behavior: smooth; }\n.blink { animation: none !important; -webkit-animation: none !important; visibility: visible !important; }\n.player-is-typing { animation: none !important; }\n#messagewindow, #messagewindow .content, .lm_content, #main, #main-sub {\n  scroll-behavior: smooth;\n}\nhtml { --holm-fs: 15px; }\nbody { font-size: var(--holm-fs) !important; line-height: 1.5 !important; }\n#messagewindow { font-size: var(--holm-fs); }\n#messagewindow .out, #messagewindow .inp, #messagewindow .sys, #messagewindow .err { line-height: 1.5; }\n/* Readable line length: pad the text column, keep the pane background full width. */\n#messagewindow {\n  padding-left: max(1rem, calc((100% - 92ch) / 2)) !important;\n  padding-right: max(1rem, calc((100% - 92ch) / 2)) !important;\n}\n#inputform {\n  padding-left: max(0px, calc((100% - 92ch) / 2));\n  padding-right: max(0px, calc((100% - 92ch) / 2));\n  box-sizing: border-box;\n}\n#inputfield { font-size: max(16px, var(--holm-fs)) !important; }\n\n/* Small control strip */\n#holm-calm-bar {\n  position: fixed;\n  top: 4px;\n  right: 34px;\n  z-index: 8000;\n  display: flex;\n  gap: 4px;\n  align-items: center;\n  font: 12px/1 -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif;\n  opacity: 0.55;\n  transition: opacity 0.2s ease;\n}\n#holm-calm-bar:hover, #holm-calm-bar:focus-within { opacity: 1; }\n#holm-calm-bar button {\n  min-width: 28px;\n  height: 24px;\n  padding: 0 7px;\n  border: 1px solid rgba(160,160,160,0.45);\n  border-radius: 4px;\n  background: rgba(30,30,30,0.75);\n  color: #ccc;\n  font: inherit;\n  cursor: pointer;\n  touch-action: manipulation;\n}\n#holm-calm-bar button[aria-pressed=\"true\"] { border-color: #999; }\n#holm-calm-title { display: none; }\n\n/* Classic terminal colors: zMUD green on black. */\nhtml:not(.holm-work) body, html:not(.holm-work) #clientwrapper, html:not(.holm-work) .lm_content { background-color: #000 !important; }\nhtml:not(.holm-work) body, html:not(.holm-work) #messagewindow, html:not(.holm-work) #messagewindow .out, html:not(.holm-work) .prompt { color: #02B100; }\nhtml:not(.holm-work) #messagewindow { color: #02B100 !important; background-color: #000 !important; }\nhtml:not(.holm-work) #messagewindow .out, html:not(.holm-work) .prompt { color: #02B100 !important; background-color: #000 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-002, .color-010) { color: #02B100 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-001) { color: #ff6b6b !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-002, .color-010, .color-046, .color-047) { color: #02B100 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-003) { color: #d8c000 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-004) { color: #80a8ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-005) { color: #e080e0 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-006) { color: #40c8c8 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-009) { color: #ff5f5f !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-012) { color: #7aa2ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-017) { color: #7d7dca !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-018) { color: #7878ea !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-019, .color-020, .color-021) { color: #7373ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-022) { color: #039903 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-023) { color: #009898 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-024) { color: #0098d8 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-025) { color: #008aff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-026) { color: #2180ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-027) { color: #307dff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-028) { color: #20b820 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-052) { color: #c26969 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-053) { color: #be5ebe !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-054) { color: #bb57e5 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-055) { color: #b154ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-056) { color: #a35eff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-057) { color: #9c61ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-058) { color: #989800 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-059) { color: #989898 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-060) { color: #9898d8 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-061) { color: #8a8aff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-062) { color: #7171ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-088) { color: #e44f4f !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-089) { color: #e13db1 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-090) { color: #df2bdf !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-091) { color: #d030ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-092) { color: #b94cff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-093) { color: #af54ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-094) { color: #d89800 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-095) { color: #d89898 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-096) { color: #d898d8 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-097) { color: #c58aff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-124, .color-160) { color: #ff2424 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-125) { color: #ff008a !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-126) { color: #ff00c5 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-127) { color: #ff00ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-128) { color: #d12bff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-129) { color: #c442ff !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-130) { color: #ff8a00 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-161) { color: #ff0570 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-162) { color: #ff009a !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-232, .color-233, .color-234, .color-235, .color-238, .color-239) { color: #838383 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-236, .color-237) { color: #848484 !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-240) { color: #8d8d8d !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-241) { color: #9a9a9a !important; }\nhtml:not(.holm-work) :is(#messagewindow, .prompt) :is(.color-242) { color: #a3a3a3 !important; }\nhtml:not(.holm-work) #messagewindow .sys, html:not(.holm-work) #messagewindow .holm-info, html:not(.holm-work) #messagewindow .holm-info-line { color: #00dddd !important; background-color: #000 !important; }\nhtml:not(.holm-work) #messagewindow .holm-info [class*=\"color-010\"], html:not(.holm-work) #messagewindow .holm-info [class*=\"color-002\"] { color: #00dddd !important; }\nhtml:not(.holm-work) #messagewindow .inp, html:not(.holm-work) #messagewindow .inp *, html:not(.holm-work) #messagewindow .holm-echo { color: #ffff00 !important; background-color: #000 !important; white-space: pre-wrap; }\nhtml:not(.holm-work) #inputfield, html:not(.holm-work) textarea.inputfield { color: #ffff00 !important; background: #000 !important; caret-color: #02B100; }\nhtml:not(.holm-work) #messagewindow .holm-health { color: #35d932 !important; }\nhtml:not(.holm-work) #messagewindow .err { color: #ff6b6b !important; }\nhtml:not(.holm-work) #messagewindow.content { border-color: #333 !important; box-shadow: none !important; }\nhtml:not(.holm-work) #messagewindow [class*=\"bgcolor-\"]:not(.holm-echo) .color-000 { color: #000 !important; }\n\n/* Work mode: plain notes document */\nhtml.holm-work, html.holm-work body {\n  background: #ffffff !important;\n  color: #202124 !important;\n}\nhtml.holm-work body, html.holm-work #messagewindow, html.holm-work #messagewindow *,\nhtml.holm-work #inputfield, html.holm-work .prompt, html.holm-work .prompt *,\nhtml.holm-work #holm-calm-bar, html.holm-work button, html.holm-work textarea {\n  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, \"Liberation Mono\", \"DejaVu Sans Mono\", monospace !important;\n  font-variant-ligatures: none;\n}\nhtml.holm-work #messagewindow { white-space: pre-wrap; tab-size: 8; }\nhtml.holm-work #messagewindow,\nhtml.holm-work #messagewindow *,\nhtml.holm-work .prompt, html.holm-work .prompt * {\n  color: #202124 !important;\n  background-color: transparent !important;\n  background: transparent !important;\n  text-shadow: none !important;\n}\nhtml.holm-work #messagewindow .inp, html.holm-work #messagewindow .inp * { color: #5f6368 !important; }\nhtml.holm-work #messagewindow .err, html.holm-work #messagewindow .err *,\nhtml.holm-work #messagewindow .color-001, html.holm-work #messagewindow .color-009 {\n  color: #b3261e !important;\n}\nhtml.holm-work #messagewindow a { text-decoration: underline; }\nhtml.holm-work #messagewindow.content, html.holm-work .content {\n  border: 0 !important;\n  box-shadow: none !important;\n  background: #ffffff !important;\n}\nhtml.holm-work .lm_goldenlayout, html.holm-work .lm_item, html.holm-work .lm_content,\nhtml.holm-work .lm_items, html.holm-work .split, html.holm-work #main, html.holm-work #input {\n  background: #ffffff !important;\n  background-color: #ffffff !important;\n}\nhtml.holm-work #input { border-top: 1px solid #e0e0e0; }\nhtml.holm-work #inputfield, html.holm-work textarea, html.holm-work .inputfield {\n  background: #ffffff !important;\n  color: #202124 !important;\n  border: 1px solid #dadce0 !important;\n  border-radius: 4px;\n}\nhtml.holm-work #inputsend, html.holm-work .inputsend, html.holm-work .btn {\n  background: #ffffff !important;\n  color: #5f6368 !important;\n  border: 1px solid #dadce0 !important;\n}\nhtml.holm-work #holm-connection-status { display: none !important; }\nhtml.holm-work #holm-calm-bar { left: 0; right: 0; top: 0; padding: 6px 12px; opacity: 1;\n  background: #ffffff; border-bottom: 1px solid #ececec; justify-content: flex-end; }\nhtml.holm-work #holm-calm-title {\n  display: block;\n  margin-right: auto;\n  color: #5f6368;\n  font-size: 13px;\n}\nhtml.holm-work #holm-calm-bar button {\n  background: #ffffff;\n  color: #5f6368;\n  border-color: #dadce0;\n}\nhtml.holm-work #messagewindow { padding-top: 14px; }\nhtml.holm-work .lm_header { display: none !important; }\nhtml.holm-work .lm_content { top: 0 !important; height: 100% !important; border: 0 !important; }\nhtml.holm-work .lm_goldenlayout { background: #ffffff !important; }\nhtml.holm-work .lm_splitter { background: #ffffff !important; }\nhtml.holm-work #inputcontrol, html.holm-work .input-group { background: #ffffff !important; }\nhtml.holm-work #clientwrapper { padding-top: 30px; box-sizing: border-box; }\n\n/* Panic screen: neutral blank page */\n#holm-panic {\n  position: fixed;\n  inset: 0;\n  z-index: 2147483647;\n  background: #ffffff;\n  color: #5f6368;\n  font: 14px/1.5 -apple-system, BlinkMacSystemFont, \"Segoe UI\", Roboto, Helvetica, Arial, sans-serif;\n  display: none;\n}\n#holm-panic.on { display: block; }\n#holm-panic .holm-panic-head {\n  padding: 8px 14px;\n  border-bottom: 1px solid #ececec;\n  font-size: 13px;\n}\n#holm-panic .holm-panic-body { padding: 18px 16px; color: #9aa0a6; }\n\n@media (prefers-reduced-motion: reduce) {\n  #messagewindow, .lm_content, #main { scroll-behavior: auto; }\n}\n/* Phones: reserve a separate top row for the controls, outside the scrolling text. */\n@media screen and (max-width: 600px) {\n  html:not(.holm-work) #holm-calm-bar {\n    top: 0; left: 0; right: 0;\n    height: 36px;\n    box-sizing: border-box;\n    padding: 3px 8px;\n    gap: 6px;\n    justify-content: flex-end;\n    background: #000;\n    border-bottom: 1px solid #222;\n    opacity: 1;\n  }\n  html:not(.holm-work) #holm-calm-bar button { height: 29px; }\n  html:not(.holm-work) #clientwrapper {\n    position: absolute;\n    top: 36px;\n    left: 0;\n    right: 0;\n    height: calc(100dvh - 36px) !important;\n    max-height: calc(100dvh - 36px) !important;\n  }\n  #messagewindow { padding-top: .75rem !important; }\n  html.holm-work #holm-calm-bar { top: 0; right: 0; }\n  html.holm-work #clientwrapper {\n    position: absolute;\n    top: 38px;\n    left: 0;\n    right: 0;\n    padding-top: 0;\n    height: calc(100dvh - 38px) !important;\n    max-height: calc(100dvh - 38px) !important;\n  }\n  #holm-connection-status { top: 40px !important; }\n}\n@media screen and (max-width: 480px) {\n  html { --holm-fs: 14px; }\n  #holm-calm-bar button { min-width: 32px; height: 28px; }\n  #messagewindow { padding-left: .6rem !important; padding-right: .6rem !important; }\n}\n";
const HOLM_CALM_JS = "/* HOLM calm client: work mode, panic key, font size, unread tab count.\n * Injected by the holm-webclient Worker. Does not touch the WebSocket, so\n * the mobile auto-reconnect keeps working unchanged. */\n(function () {\n  \"use strict\";\n  if (window.__holmCalm) { return; }\n  window.__holmCalm = true;\n\n  var LS_WORK = \"holm_work_mode\";\n  var LS_FONT = \"holm_font_px\";\n  var BASE_TITLE = \" HOLM \";\n  var WORK_TITLE = \"Untitled document\";\n  var root = document.documentElement;\n\n  function lsGet(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }\n  function lsSet(k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* ignore */ } }\n\n  // Work mode: ?work=1 or ?work=0 overrides and is remembered.\n  var work = lsGet(LS_WORK) === \"1\";\n  try {\n    var q = new URLSearchParams(window.location.search);\n    if (q.has(\"work\")) {\n      var v = (q.get(\"work\") || \"1\").toLowerCase();\n      work = !(v === \"0\" || v === \"off\" || v === \"false\");\n      lsSet(LS_WORK, work ? \"1\" : \"0\");\n    }\n  } catch (e) { /* ignore */ }\n\n  var font = parseInt(lsGet(LS_FONT) || \"\", 10);\n  if (!(font >= 11 && font <= 26)) { font = 0; }\n  if (font) { root.style.setProperty(\"--holm-fs\", font + \"px\"); }\n\n  var unread = 0;\n  var panic = false;\n\n  function applyTitle() {\n    var base = work ? WORK_TITLE : BASE_TITLE.trim();\n    if (panic) { document.title = \"Untitled document\"; return; }\n    document.title = (document.hidden && unread > 0) ? \"(\" + unread + \") \" + base : base;\n  }\n\n  function setWork(on) {\n    work = !!on;\n    lsSet(LS_WORK, work ? \"1\" : \"0\");\n    root.classList.toggle(\"holm-work\", work);\n    var b = document.getElementById(\"holm-work-toggle\");\n    if (b) {\n      b.setAttribute(\"aria-pressed\", work ? \"true\" : \"false\");\n      b.textContent = \"Work\";\n      b.title = work ? \"Leave work mode\" : \"Work mode: looks like a notes document\";\n    }\n    setFavicon(work);\n    applyTitle();\n    if (b && window.matchMedia && window.matchMedia(\"(max-width: 600px)\").matches) {\n      window.requestAnimationFrame(function () { window.dispatchEvent(new Event(\"resize\")); });\n    }\n  }\n\n  var origIcon = null;\n  function setFavicon(on) {\n    var link = document.querySelector(\"link[rel~='icon']\");\n    if (!link) {\n      link = document.createElement(\"link\");\n      link.rel = \"icon\";\n      document.head.appendChild(link);\n    }\n    if (origIcon === null) { origIcon = link.getAttribute(\"href\") || \"\"; }\n    if (on) {\n      var svg = \"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect x='3' y='1' width='10' height='14' rx='1' fill='%23fff' stroke='%239aa0a6'/><path d='M5 5h6M5 8h6M5 11h4' stroke='%239aa0a6'/></svg>\";\n      link.setAttribute(\"href\", \"data:image/svg+xml,\" + svg);\n    } else if (origIcon) {\n      link.setAttribute(\"href\", origIcon);\n    }\n  }\n\n  root.classList.toggle(\"holm-work\", work);\n\n  function setFont(delta) {\n    var cur = font || Math.round(parseFloat(window.getComputedStyle(document.body).fontSize)) || 15;\n    font = Math.max(11, Math.min(26, cur + delta));\n    root.style.setProperty(\"--holm-fs\", font + \"px\");\n    lsSet(LS_FONT, String(font));\n  }\n\n  function buildBar() {\n    if (document.getElementById(\"holm-calm-bar\")) { return; }\n    var bar = document.createElement(\"div\");\n    bar.id = \"holm-calm-bar\";\n    var title = document.createElement(\"span\");\n    title.id = \"holm-calm-title\";\n    title.textContent = \"notes\";\n    bar.appendChild(title);\n    function btn(id, label, aria, fn) {\n      var b = document.createElement(\"button\");\n      b.type = \"button\";\n      b.id = id;\n      b.textContent = label;\n      b.setAttribute(\"aria-label\", aria);\n      b.tabIndex = 0;\n      b.addEventListener(\"click\", function (e) { e.preventDefault(); fn(); var i = document.querySelector(\"textarea.inputfield\"); if (i) { i.focus(); } });\n      bar.appendChild(b);\n      return b;\n    }\n    btn(\"holm-font-dec\", \"A-\", \"Smaller text\", function () { setFont(-1); });\n    btn(\"holm-font-inc\", \"A+\", \"Larger text\", function () { setFont(1); });\n    var w = btn(\"holm-work-toggle\", \"Work\", \"Toggle work mode\", function () { setWork(!work); });\n    w.setAttribute(\"aria-pressed\", \"false\");\n    document.body.appendChild(bar);\n\n    var p = document.createElement(\"div\");\n    p.id = \"holm-panic\";\n    p.setAttribute(\"aria-hidden\", \"true\");\n    p.innerHTML = \"<div class='holm-panic-head'>Untitled document</div><div class='holm-panic-body'></div>\";\n    document.body.appendChild(p);\n\n    setWork(work);\n    // Let the pane layout measure the space left by the separate mobile control row.\n    if (window.matchMedia && window.matchMedia(\"(max-width: 600px)\").matches) {\n      window.requestAnimationFrame(function () { window.dispatchEvent(new Event(\"resize\")); });\n    }\n  }\n\n  function setPanic(on) {\n    panic = !!on;\n    var p = document.getElementById(\"holm-panic\");\n    if (p) {\n      p.classList.toggle(\"on\", panic);\n      p.setAttribute(\"aria-hidden\", panic ? \"false\" : \"true\");\n    }\n    root.classList.toggle(\"holm-panic-on\", panic);\n    applyTitle();\n    if (!panic) {\n      var i = document.querySelector(\"textarea.inputfield\");\n      if (i) { try { i.focus(); } catch (e) { /* ignore */ } }\n      scrollBottom(false);\n    }\n  }\n\n  // Panic key: Esc twice within 600 ms.\n  var lastEsc = 0;\n  window.addEventListener(\"keydown\", function (e) {\n    if (panic && e.key !== \"Escape\") {\n      // Keep stray typing out of the game while the neutral page is up.\n      e.preventDefault();\n      e.stopPropagation();\n      return;\n    }\n    if (e.key !== \"Escape\") { lastEsc = 0; return; }\n    var now = Date.now();\n    if (now - lastEsc < 600) {\n      lastEsc = 0;\n      e.preventDefault();\n      e.stopPropagation();\n      setPanic(!panic);\n    } else {\n      lastEsc = now;\n    }\n  }, true);\n  // While the panic screen is up, swallow typing so nothing leaks to the game,\n  // except the Escape presses that bring the game back.\n  window.addEventListener(\"keypress\", function (e) {\n    if (panic) { e.preventDefault(); e.stopPropagation(); }\n  }, true);\n  window.addEventListener(\"keyup\", function (e) {\n    if (panic && e.key !== \"Escape\") { e.stopPropagation(); }\n  }, true);\n\n  function scrollPane() {\n    var m = document.getElementById(\"messagewindow\");\n    if (!m) { return null; }\n    var el = m;\n    while (el && el !== document.body) {\n      var oy = window.getComputedStyle(el).overflowY;\n      if ((oy === \"auto\" || oy === \"scroll\") && el.scrollHeight > el.clientHeight + 2) { return el; }\n      el = el.parentElement;\n    }\n    return m.parentElement && m.parentElement.parentElement ? m.parentElement.parentElement : m;\n  }\n\n  function scrollBottom(smooth) {\n    var el = scrollPane();\n    if (!el) { return; }\n    try {\n      el.scrollTo({ top: el.scrollHeight, behavior: smooth ? \"smooth\" : \"auto\" });\n    } catch (e) {\n      el.scrollTop = el.scrollHeight;\n    }\n  }\n\n  var scrollQueued = false;\n  function gentleScroll() {\n    if (scrollQueued) { return; }\n    scrollQueued = true;\n    window.requestAnimationFrame(function () {\n      scrollQueued = false;\n      var el = scrollPane();\n      if (!el) { return; }\n      var gap = el.scrollHeight - el.clientHeight - el.scrollTop;\n      // Only follow new text when the reader is near the bottom, and glide\n      // only for small steps so big bursts do not crawl.\n      if (gap < el.clientHeight * 0.6) { scrollBottom(gap < el.clientHeight * 0.5 && !panic); }\n    });\n  }\n\n  var seen = 0;\n  function countNew(node) {\n    if (node.nodeType !== 1) { return node.nodeType === 3 && node.nodeValue.trim() ? 1 : 0; }\n    if (node.id === \"holm-calm-bar\" || node.id === \"holm-panic\" || node.id === \"holm-connection-status\") { return 0; }\n    var kids = node.children ? node.children.length : 0;\n    if (node.parentElement && node.parentElement.id === \"messagewindow\") { return 1; }\n    return kids > 1 ? kids : 1;\n  }\n\n  // Classify informational lines while preserving existing meaning colors.\n  var infoPattern = /^(?:info|information|note|tip|hint|audio|music|sound effects|connected|reconnected|reconnecting)\\b/i;\n  var healthPattern = /^(?:is in (?:excellent|good) condition|is in excellent shape|is in good shape)\\.?$/i;\n\n  function decorate(msg) {\n    if (!msg || msg.nodeType !== 1 || msg.classList.contains(\"holm-echo\")) { return; }\n    Array.prototype.forEach.call(msg.querySelectorAll(\".color-010, .color-002\"), function (e) {\n      if (healthPattern.test((e.textContent || \"\").trim())) { e.classList.add(\"holm-health\"); }\n    });\n    var atStart = true;\n    var walker = document.createTreeWalker(msg, 5);\n    var nodes = [];\n    while (walker.nextNode()) { nodes.push(walker.currentNode); }\n    for (var i = 0; i < nodes.length; i++) {\n      var n = nodes[i];\n      if (n.nodeType === 1) {\n        if (n.tagName === \"BR\") { atStart = true; }\n        continue;\n      }\n      var p = n.parentElement;\n      if (!p) { continue; }\n      var parts = (n.nodeValue || \"\").split(/(\\n)/);\n      var changed = false;\n      var frag = document.createDocumentFragment();\n      var green = p.classList.contains(\"out\") || p.classList.contains(\"color-010\") ||\n        p.classList.contains(\"color-002\") || p.classList.contains(\"normal\") || p.id === \"messagewindow\";\n      for (var k = 0; k < parts.length; k++) {\n        var part = parts[k];\n        if (part === \"\\n\") {\n          atStart = true;\n          frag.appendChild(document.createTextNode(part));\n          continue;\n        }\n        if (atStart && green && infoPattern.test(part.trim()) && !p.closest(\".holm-info-line\")) {\n          var sp = document.createElement(\"span\");\n          sp.className = \"holm-info-line\";\n          sp.textContent = part;\n          frag.appendChild(sp);\n          changed = true;\n        } else {\n          frag.appendChild(document.createTextNode(part));\n        }\n        if (part.trim()) { atStart = false; }\n      }\n      if (changed) { p.replaceChild(frag, n); }\n    }\n  }\n\n  var echoLoggedIn = false;\n  var echoHooks = false;\n  function safeEcho(line) {\n    var s = String(line || \"\");\n    var low = s.trim().toLowerCase();\n    if (!low) { return false; }\n    if (/^(?:@)?(?:connect|co|conn|login|log in|create|username|password|passwd|pass|save|resetpass|changepass|setpassword|su|auth|token|secret)(?:\\s|$|\\/)/.test(low)) { return false; }\n    if (/(?:password|passwd|passphrase|api[_ -]?key|secret|token)\\b/.test(low)) { return false; }\n    var field = document.querySelector(\"textarea.inputfield\");\n    if (field && (field.getAttribute(\"type\") === \"password\" || field.classList.contains(\"password\"))) { return false; }\n    return true;\n  }\n\n  function installEcho() {\n    var ev = window.Evennia || (typeof Evennia !== \"undefined\" ? Evennia : null);\n    if (echoHooks || !ev || !ev.msg || !ev.emit) { return; }\n    echoHooks = true;\n    var prevEmit = ev.emit;\n    ev.emit = function (name, args, kwargs) {\n      try {\n        if (name === \"logged_in\") { echoLoggedIn = true; }\n        if (name === \"logged_out\") { echoLoggedIn = false; }\n      } catch (e) { /* display only */ }\n      return prevEmit.apply(this, arguments);\n    };\n    var prevMsg = ev.msg;\n    ev.msg = function (name, args, kwargs, callback) {\n      try {\n        if (name === \"text\" && args && typeof args[0] === \"string\") {\n          var line = args[0];\n          if (!echoLoggedIn) {\n            var m = document.getElementById(\"messagewindow\");\n            if (m && /You become |Sharing .+ with another of your sessions|You are now playing/i.test(m.textContent || \"\")) {\n              echoLoggedIn = true;\n            }\n          }\n          if (echoLoggedIn && safeEcho(line)) {\n            var target = document.getElementById(\"messagewindow\");\n            if (target) {\n              var near = true;\n              var pane = scrollPane();\n              if (pane) { near = pane.scrollHeight - pane.clientHeight - pane.scrollTop < pane.clientHeight * 0.6; }\n              var d = document.createElement(\"div\");\n              d.className = \"inp holm-echo\";\n              d.textContent = \"> \" + line;\n              target.appendChild(d);\n              if (near) { target.scrollTop = target.scrollHeight; }\n            }\n          }\n          if (/^\\s*@?quit(?:\\/all)?\\s*$/i.test(line)) { echoLoggedIn = false; }\n        }\n      } catch (e) { /* echoing must never block a command */ }\n      return prevMsg.apply(this, arguments);\n    };\n  }\n\n  function watch() {\n    var target = document.getElementById(\"messagewindow\") || document.body;\n    if (!target || !window.MutationObserver) { return; }\n    var mo = new MutationObserver(function (muts) {\n      var added = 0;\n      for (var i = 0; i < muts.length; i++) {\n        var m = muts[i];\n        for (var j = 0; j < m.addedNodes.length; j++) {\n          var addedNode = m.addedNodes[j];\n          // Ignore our own display-only markup.\n          var parent = m.target;\n          if (parent && parent.nodeType === 1 && (\n              (addedNode.nodeType === 1 && addedNode.classList.contains(\"holm-info-line\")) ||\n              (addedNode.nodeType === 3 && parent.closest && parent.closest(\"#messagewindow > *\") && m.removedNodes.length))) { continue; }\n          added += countNew(addedNode);\n        }\n      }\n      if (!added) { return; }\n      for (var a = 0; a < muts.length; a++) {\n        if (muts[a].target === target && target && target.id === \"messagewindow\") {\n          for (var b = 0; b < muts[a].addedNodes.length; b++) {\n            var nd = muts[a].addedNodes[b];\n            if (nd.nodeType === 1 && !(nd.classList && nd.classList.contains(\"holm-info-line\"))) { decorate(nd); }\n          }\n        }\n      }\n      seen += added;\n      if (document.hidden) {\n        unread += added;\n        applyTitle();\n      }\n      gentleScroll();\n    });\n    mo.observe(target, { childList: true, subtree: true });\n  }\n\n  document.addEventListener(\"visibilitychange\", function () {\n    if (!document.hidden) { unread = 0; }\n    applyTitle();\n  });\n  window.addEventListener(\"focus\", function () {\n    if (!document.hidden) { unread = 0; applyTitle(); }\n  });\n\n  function ready() {\n    buildBar();\n    watch();\n    installEcho();\n    window.addEventListener(\"load\", installEcho);\n    var initial = document.getElementById(\"messagewindow\");\n    if (initial) {\n      Array.prototype.forEach.call(initial.children, decorate);\n    }\n    applyTitle();\n  }\n  if (document.readyState === \"loading\") {\n    document.addEventListener(\"DOMContentLoaded\", ready);\n  } else {\n    ready();\n  }\n\n  window.holmCalm = {\n    setWork: setWork,\n    isWork: function () { return work; },\n    setPanic: setPanic,\n    isPanic: function () { return panic; },\n    unread: function () { return unread; },\n    font: function () { return font; }\n  };\n}());\n";

function holmCalmAsset(pathname) {
  if (pathname === "/_holm/calm.css") {
    return new Response(HOLM_CALM_CSS, { headers: { "Content-Type": "text/css; charset=utf-8", "Cache-Control": "public, max-age=300" } });
  }
  if (pathname === "/_holm/calm.js") {
    return new Response(HOLM_CALM_JS, { headers: { "Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "public, max-age=300" } });
  }
  return null;
}

function holmIsWebclientPage(path) {
  const p = path.split("?", 1)[0];
  return p === "/webclient" || p === "/webclient/" || p === "/";
}

function holmInjectCalm(html) {
  if (html.includes("holm-calm-assets") || !html.includes("</head>")) { return html; }
  const tag = '<link id="holm-calm-assets" rel="stylesheet" href="/_holm/calm.css?v=' + HOLM_CALM_VERSION + '">' +
    '<script src="/_holm/calm.js?v=' + HOLM_CALM_VERSION + '"><\/script>\n</head>';
  return html.replace("</head>", tag);
}

export class HolmRelay {
  constructor(state, env) {
    this.state = state;
    this.env = env;
    this.uplink = null;
    this.pendingHttp = new Map();
    this.clients = new Map();
  }

  async fetch(request) {
    const url = new URL(request.url);

    // 1. Local box uplink WebSocket
    if (url.pathname === "/_uplink") {
      const auth = request.headers.get("Authorization") || "";
      const expected = "Bearer " + (this.env.UPLINK_SECRET || "");
      if (!this.env.UPLINK_SECRET || auth !== expected) {
        return new Response("Unauthorized", { status: 401 });
      }
      if ((request.headers.get("Upgrade") || "").toLowerCase() !== "websocket") {
        return new Response("Expected WebSocket", { status: 426 });
      }

      const pair = new WebSocketPair();
      const [client, server] = Object.values(pair);
      server.accept();

      // Replace any stale uplink
      if (this.uplink && this.uplink !== server) {
        try { this.uplink.close(1000, "replaced"); } catch {}
      }
      this.uplink = server;

      server.addEventListener("message", (evt) => {
        this.onUplinkMessage(evt.data);
      });
      server.addEventListener("close", () => {
        if (this.uplink === server) {
          this.uplink = null;
          for (const [, p] of this.pendingHttp) {
            clearTimeout(p.timer);
            p.reject(new Error("uplink closed"));
          }
          this.pendingHttp.clear();
          for (const [, ws] of this.clients) {
            try { ws.close(1011, "uplink disconnected"); } catch {}
          }
          this.clients.clear();
        }
      });

      return new Response(null, { status: 101, webSocket: client });
    }

    if (url.pathname === "/_status") {
      return new Response(
        JSON.stringify({ uplink_connected: Boolean(this.uplink), active_ws_clients: this.clients.size }),
        { headers: { "Content-Type": "application/json" } }
      );
    }

    if (!this.uplink) {
      return new Response(
        "HOLM game server tunnel is offline. Start start_web_tunnel.sh on the host.",
        { status: 503, headers: { "Content-Type": "text/plain; charset=utf-8" } }
      );
    }

    // 2. Player WebSocket connection (/ws)
    if ((request.headers.get("Upgrade") || "").toLowerCase() === "websocket") {
      const pair = new WebSocketPair();
      const [client, server] = Object.values(pair);
      server.accept();

      const sid = crypto.randomUUID();
      this.clients.set(sid, server);

      const fwdHeaders = {};
      for (const h of ["cookie", "sec-websocket-protocol", "user-agent", "origin"]) {
        const v = request.headers.get(h);
        if (v) fwdHeaders[h] = v;
      }

      this.uplink.send(JSON.stringify({
        t: "ws_open",
        sid,
        path: url.pathname + url.search,
        headers: fwdHeaders,
      }));

      server.addEventListener("message", (evt) => {
        if (!this.uplink) return;
        const data = typeof evt.data === "string" ? evt.data : "";
        this.uplink.send(JSON.stringify({ t: "ws_msg", sid, data }));
      });

      server.addEventListener("close", () => {
        this.clients.delete(sid);
        if (this.uplink) {
          try { this.uplink.send(JSON.stringify({ t: "ws_close", sid })); } catch {}
        }
      });

      const respHeaders = new Headers();
      const proto = request.headers.get("Sec-WebSocket-Protocol");
      if (proto) {
        respHeaders.set("Sec-WebSocket-Protocol", proto.split(",")[0].trim());
      }
      return new Response(null, { status: 101, webSocket: client, headers: respHeaders });
    }

    // 3. Regular HTTP request
    const id = crypto.randomUUID();
    const reqHeaders = {};
    for (const [k, v] of request.headers.entries()) {
      const kl = k.toLowerCase();
      if (kl.startsWith("cf-") || kl === "host" || kl === "x-real-ip") continue;
      reqHeaders[k] = v;
    }

    let bodyB64 = "";
    if (request.method !== "GET" && request.method !== "HEAD") {
      const buf = new Uint8Array(await request.arrayBuffer());
      let bin = "";
      for (let i = 0; i < buf.length; i++) bin += String.fromCharCode(buf[i]);
      bodyB64 = btoa(bin);
    }

    const respPromise = new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pendingHttp.delete(id);
        reject(new Error("upstream timeout"));
      }, 25000);
      this.pendingHttp.set(id, { resolve, reject, timer });
    });

    this.uplink.send(JSON.stringify({
      t: "http_req",
      id,
      method: request.method,
      path: url.pathname + url.search,
      headers: reqHeaders,
      body_b64: bodyB64,
    }));

    try {
      const res = await respPromise;
      const outHeaders = new Headers();
      for (const [k, v] of res.headers || []) {
        const kl = k.toLowerCase();
        if (kl === "transfer-encoding" || kl === "connection" || kl === "content-length") continue;
        outHeaders.append(k, v);
      }
      if (request.method === "HEAD" || res.status === 302 || res.status === 304) {
        return new Response(null, { status: res.status, headers: outHeaders });
      }
      const binStr = atob(res.body_b64 || "");
      const bytes = new Uint8Array(binStr.length);
      for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
      return new Response(bytes, { status: res.status, headers: outHeaders });
    } catch (err) {
      return new Response("Gateway Timeout: " + String(err), { status: 504 });
    }
  }

  onUplinkMessage(raw) {
    let msg;
    try {
      msg = JSON.parse(raw);
    } catch {
      return;
    }
    if (msg.t === "ping") {
      if (this.uplink) {
        try { this.uplink.send(JSON.stringify({ t: "pong" })); } catch {}
      }
      return;
    }
    if (msg.t === "http_res") {
      const p = this.pendingHttp.get(msg.id);
      if (p) {
        this.pendingHttp.delete(msg.id);
        clearTimeout(p.timer);
        p.resolve(msg);
      }
      return;
    }
    if (msg.t === "ws_msg") {
      const ws = this.clients.get(msg.sid);
      if (ws) {
        try { ws.send(msg.data); } catch {}
      }
      return;
    }
    if (msg.t === "ws_close") {
      const ws = this.clients.get(msg.sid);
      if (ws) {
        this.clients.delete(msg.sid);
        try { ws.close(1000, "closed"); } catch {}
      }
    }
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const calmAsset = holmCalmAsset(url.pathname);
    if (calmAsset) {
      return calmAsset;
    }
    const id = env.HOLM_RELAY.idFromName("main");
    const stub = env.HOLM_RELAY.get(id);
    const isPage = request.method === "GET" && holmIsWebclientPage(url.pathname) &&
      (request.headers.get("Upgrade") || "").toLowerCase() !== "websocket";
    if (!isPage) {
      return stub.fetch(request);
    }
    // Ask the origin for uncompressed HTML so the calm assets can be injected.
    const fwd = new Request(request);
    fwd.headers.delete("Accept-Encoding");
    const res = await stub.fetch(fwd);
    const ctype = (res.headers.get("Content-Type") || "").toLowerCase();
    if (res.status !== 200 || !ctype.includes("text/html") || res.headers.get("Content-Encoding")) {
      return res;
    }
    const html = holmInjectCalm(await res.text());
    const headers = new Headers(res.headers);
    headers.delete("ETag");
    headers.delete("Last-Modified");
    headers.delete("Content-Length");
    return new Response(html, { status: res.status, statusText: res.statusText, headers });
  },
};
