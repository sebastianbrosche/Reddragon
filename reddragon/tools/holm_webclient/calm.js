/* HOLM calm client: work mode, panic key, font size, unread tab count.
 * Injected by the holm-webclient Worker. Does not touch the WebSocket, so
 * the mobile auto-reconnect keeps working unchanged. */
(function () {
  "use strict";
  if (window.__holmCalm) { return; }
  window.__holmCalm = true;

  var LS_WORK = "holm_work_mode";
  var LS_FONT = "holm_font_px";
  var BASE_TITLE = " HOLM ";
  var WORK_TITLE = "Untitled document";
  var root = document.documentElement;

  function lsGet(k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* ignore */ } }

  // Work mode: ?work=1 or ?work=0 overrides and is remembered.
  var work = lsGet(LS_WORK) === "1";
  try {
    var q = new URLSearchParams(window.location.search);
    if (q.has("work")) {
      var v = (q.get("work") || "1").toLowerCase();
      work = !(v === "0" || v === "off" || v === "false");
      lsSet(LS_WORK, work ? "1" : "0");
    }
  } catch (e) { /* ignore */ }

  var font = parseInt(lsGet(LS_FONT) || "", 10);
  if (!(font >= 11 && font <= 26)) { font = 0; }
  if (font) { root.style.setProperty("--holm-fs", font + "px"); }

  var unread = 0;
  var panic = false;

  function applyTitle() {
    var base = work ? WORK_TITLE : BASE_TITLE.trim();
    if (panic) { document.title = "Untitled document"; return; }
    document.title = (document.hidden && unread > 0) ? "(" + unread + ") " + base : base;
  }

  function setWork(on) {
    work = !!on;
    lsSet(LS_WORK, work ? "1" : "0");
    root.classList.toggle("holm-work", work);
    var b = document.getElementById("holm-work-toggle");
    if (b) {
      b.setAttribute("aria-pressed", work ? "true" : "false");
      b.textContent = "Work";
      b.title = work ? "Leave work mode" : "Work mode: looks like a notes document";
    }
    setFavicon(work);
    applyTitle();
    if (b && window.matchMedia && window.matchMedia("(max-width: 600px)").matches) {
      window.requestAnimationFrame(function () { window.dispatchEvent(new Event("resize")); });
    }
  }

  var origIcon = null;
  function setFavicon(on) {
    var link = document.querySelector("link[rel~='icon']");
    if (!link) {
      link = document.createElement("link");
      link.rel = "icon";
      document.head.appendChild(link);
    }
    if (origIcon === null) { origIcon = link.getAttribute("href") || ""; }
    if (on) {
      var svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><rect x='3' y='1' width='10' height='14' rx='1' fill='%23fff' stroke='%239aa0a6'/><path d='M5 5h6M5 8h6M5 11h4' stroke='%239aa0a6'/></svg>";
      link.setAttribute("href", "data:image/svg+xml," + svg);
    } else if (origIcon) {
      link.setAttribute("href", origIcon);
    }
  }

  root.classList.toggle("holm-work", work);

  function setFont(delta) {
    var cur = font || Math.round(parseFloat(window.getComputedStyle(document.body).fontSize)) || 15;
    font = Math.max(11, Math.min(26, cur + delta));
    root.style.setProperty("--holm-fs", font + "px");
    lsSet(LS_FONT, String(font));
  }

  function buildBar() {
    if (document.getElementById("holm-calm-bar")) { return; }
    var bar = document.createElement("div");
    bar.id = "holm-calm-bar";
    var title = document.createElement("span");
    title.id = "holm-calm-title";
    title.textContent = "notes";
    bar.appendChild(title);
    function btn(id, label, aria, fn) {
      var b = document.createElement("button");
      b.type = "button";
      b.id = id;
      b.textContent = label;
      b.setAttribute("aria-label", aria);
      b.tabIndex = 0;
      b.addEventListener("click", function (e) { e.preventDefault(); fn(); var i = document.querySelector("textarea.inputfield"); if (i) { i.focus(); } });
      bar.appendChild(b);
      return b;
    }
    btn("holm-font-dec", "A-", "Smaller text", function () { setFont(-1); });
    btn("holm-font-inc", "A+", "Larger text", function () { setFont(1); });
    var w = btn("holm-work-toggle", "Work", "Toggle work mode", function () { setWork(!work); });
    w.setAttribute("aria-pressed", "false");
    document.body.appendChild(bar);

    var p = document.createElement("div");
    p.id = "holm-panic";
    p.setAttribute("aria-hidden", "true");
    p.innerHTML = "<div class='holm-panic-head'>Untitled document</div><div class='holm-panic-body'></div>";
    document.body.appendChild(p);

    setWork(work);
    // Let the pane layout measure the space left by the separate mobile control row.
    if (window.matchMedia && window.matchMedia("(max-width: 600px)").matches) {
      window.requestAnimationFrame(function () { window.dispatchEvent(new Event("resize")); });
    }
  }

  function setPanic(on) {
    panic = !!on;
    var p = document.getElementById("holm-panic");
    if (p) {
      p.classList.toggle("on", panic);
      p.setAttribute("aria-hidden", panic ? "false" : "true");
    }
    root.classList.toggle("holm-panic-on", panic);
    applyTitle();
    if (!panic) {
      var i = document.querySelector("textarea.inputfield");
      if (i) { try { i.focus(); } catch (e) { /* ignore */ } }
      scrollBottom(false);
    }
  }

  // Panic key: Esc twice within 600 ms.
  var lastEsc = 0;
  window.addEventListener("keydown", function (e) {
    if (panic && e.key !== "Escape") {
      // Keep stray typing out of the game while the neutral page is up.
      e.preventDefault();
      e.stopPropagation();
      return;
    }
    if (e.key !== "Escape") { lastEsc = 0; return; }
    var now = Date.now();
    if (now - lastEsc < 600) {
      lastEsc = 0;
      e.preventDefault();
      e.stopPropagation();
      setPanic(!panic);
    } else {
      lastEsc = now;
    }
  }, true);
  // While the panic screen is up, swallow typing so nothing leaks to the game,
  // except the Escape presses that bring the game back.
  window.addEventListener("keypress", function (e) {
    if (panic) { e.preventDefault(); e.stopPropagation(); }
  }, true);
  window.addEventListener("keyup", function (e) {
    if (panic && e.key !== "Escape") { e.stopPropagation(); }
  }, true);

  function scrollPane() {
    var m = document.getElementById("messagewindow");
    if (!m) { return null; }
    var el = m;
    while (el && el !== document.body) {
      var oy = window.getComputedStyle(el).overflowY;
      if ((oy === "auto" || oy === "scroll") && el.scrollHeight > el.clientHeight + 2) { return el; }
      el = el.parentElement;
    }
    return m.parentElement && m.parentElement.parentElement ? m.parentElement.parentElement : m;
  }

  function scrollBottom(smooth) {
    var el = scrollPane();
    if (!el) { return; }
    try {
      el.scrollTo({ top: el.scrollHeight, behavior: smooth ? "smooth" : "auto" });
    } catch (e) {
      el.scrollTop = el.scrollHeight;
    }
  }

  var scrollQueued = false;
  function gentleScroll() {
    if (scrollQueued) { return; }
    scrollQueued = true;
    window.requestAnimationFrame(function () {
      scrollQueued = false;
      var el = scrollPane();
      if (!el) { return; }
      var gap = el.scrollHeight - el.clientHeight - el.scrollTop;
      // Only follow new text when the reader is near the bottom, and glide
      // only for small steps so big bursts do not crawl.
      if (gap < el.clientHeight * 0.6) { scrollBottom(gap < el.clientHeight * 0.5 && !panic); }
    });
  }

  var seen = 0;
  function countNew(node) {
    if (node.nodeType !== 1) { return node.nodeType === 3 && node.nodeValue.trim() ? 1 : 0; }
    if (node.id === "holm-calm-bar" || node.id === "holm-panic" || node.id === "holm-connection-status") { return 0; }
    var kids = node.children ? node.children.length : 0;
    if (node.parentElement && node.parentElement.id === "messagewindow") { return 1; }
    return kids > 1 ? kids : 1;
  }

  // Classify informational lines while preserving existing meaning colors.
  var infoPattern = /^(?:info|information|note|tip|hint|audio|music|sound effects|connected|reconnected|reconnecting)\b/i;
  var healthPattern = /^(?:is in (?:excellent|good) condition|is in excellent shape|is in good shape)\.?$/i;

  function decorate(msg) {
    if (!msg || msg.nodeType !== 1 || msg.classList.contains("holm-echo")) { return; }
    Array.prototype.forEach.call(msg.querySelectorAll(".color-010, .color-002"), function (e) {
      if (healthPattern.test((e.textContent || "").trim())) { e.classList.add("holm-health"); }
    });
    var atStart = true;
    var walker = document.createTreeWalker(msg, 5);
    var nodes = [];
    while (walker.nextNode()) { nodes.push(walker.currentNode); }
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      if (n.nodeType === 1) {
        if (n.tagName === "BR") { atStart = true; }
        continue;
      }
      var p = n.parentElement;
      if (!p) { continue; }
      var parts = (n.nodeValue || "").split(/(\n)/);
      var changed = false;
      var frag = document.createDocumentFragment();
      var green = p.classList.contains("out") || p.classList.contains("color-010") ||
        p.classList.contains("color-002") || p.classList.contains("normal") || p.id === "messagewindow";
      for (var k = 0; k < parts.length; k++) {
        var part = parts[k];
        if (part === "\n") {
          atStart = true;
          frag.appendChild(document.createTextNode(part));
          continue;
        }
        if (atStart && green && infoPattern.test(part.trim()) && !p.closest(".holm-info-line")) {
          var sp = document.createElement("span");
          sp.className = "holm-info-line";
          sp.textContent = part;
          frag.appendChild(sp);
          changed = true;
        } else {
          frag.appendChild(document.createTextNode(part));
        }
        if (part.trim()) { atStart = false; }
      }
      if (changed) { p.replaceChild(frag, n); }
    }
  }

  var echoLoggedIn = false;
  var echoHooks = false;
  function safeEcho(line) {
    var s = String(line || "");
    var low = s.trim().toLowerCase();
    if (!low) { return false; }
    if (/^(?:@)?(?:connect|co|conn|login|log in|create|username|password|passwd|pass|save|resetpass|changepass|setpassword|su|auth|token|secret)(?:\s|$|\/)/.test(low)) { return false; }
    if (/(?:password|passwd|passphrase|api[_ -]?key|secret|token)\b/.test(low)) { return false; }
    var field = document.querySelector("textarea.inputfield");
    if (field && (field.getAttribute("type") === "password" || field.classList.contains("password"))) { return false; }
    return true;
  }

  function installEcho() {
    var ev = window.Evennia || (typeof Evennia !== "undefined" ? Evennia : null);
    if (echoHooks || !ev || !ev.msg || !ev.emit) { return; }
    echoHooks = true;
    var prevEmit = ev.emit;
    ev.emit = function (name, args, kwargs) {
      try {
        if (name === "logged_in") { echoLoggedIn = true; }
        if (name === "logged_out") { echoLoggedIn = false; }
      } catch (e) { /* display only */ }
      return prevEmit.apply(this, arguments);
    };
    var prevMsg = ev.msg;
    ev.msg = function (name, args, kwargs, callback) {
      try {
        if (name === "text" && args && typeof args[0] === "string") {
          var line = args[0];
          if (!echoLoggedIn) {
            var m = document.getElementById("messagewindow");
            if (m && /You become |Sharing .+ with another of your sessions|You are now playing/i.test(m.textContent || "")) {
              echoLoggedIn = true;
            }
          }
          if (echoLoggedIn && safeEcho(line)) {
            var target = document.getElementById("messagewindow");
            if (target) {
              var near = true;
              var pane = scrollPane();
              if (pane) { near = pane.scrollHeight - pane.clientHeight - pane.scrollTop < pane.clientHeight * 0.6; }
              var d = document.createElement("div");
              d.className = "inp holm-echo";
              d.textContent = "> " + line;
              target.appendChild(d);
              if (near) { target.scrollTop = target.scrollHeight; }
            }
          }
          if (/^\s*@?quit(?:\/all)?\s*$/i.test(line)) { echoLoggedIn = false; }
        }
      } catch (e) { /* echoing must never block a command */ }
      return prevMsg.apply(this, arguments);
    };
  }

  function watch() {
    var target = document.getElementById("messagewindow") || document.body;
    if (!target || !window.MutationObserver) { return; }
    var mo = new MutationObserver(function (muts) {
      var added = 0;
      for (var i = 0; i < muts.length; i++) {
        var m = muts[i];
        for (var j = 0; j < m.addedNodes.length; j++) {
          var addedNode = m.addedNodes[j];
          // Ignore our own display-only markup.
          var parent = m.target;
          if (parent && parent.nodeType === 1 && (
              (addedNode.nodeType === 1 && addedNode.classList.contains("holm-info-line")) ||
              (addedNode.nodeType === 3 && parent.closest && parent.closest("#messagewindow > *") && m.removedNodes.length))) { continue; }
          added += countNew(addedNode);
        }
      }
      if (!added) { return; }
      for (var a = 0; a < muts.length; a++) {
        if (muts[a].target === target && target && target.id === "messagewindow") {
          for (var b = 0; b < muts[a].addedNodes.length; b++) {
            var nd = muts[a].addedNodes[b];
            if (nd.nodeType === 1 && !(nd.classList && nd.classList.contains("holm-info-line"))) { decorate(nd); }
          }
        }
      }
      seen += added;
      if (document.hidden) {
        unread += added;
        applyTitle();
      }
      gentleScroll();
    });
    mo.observe(target, { childList: true, subtree: true });
  }

  document.addEventListener("visibilitychange", function () {
    if (!document.hidden) { unread = 0; }
    applyTitle();
  });
  window.addEventListener("focus", function () {
    if (!document.hidden) { unread = 0; applyTitle(); }
  });

  function ready() {
    buildBar();
    watch();
    installEcho();
    window.addEventListener("load", installEcho);
    var initial = document.getElementById("messagewindow");
    if (initial) {
      Array.prototype.forEach.call(initial.children, decorate);
    }
    applyTitle();
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ready);
  } else {
    ready();
  }

  window.holmCalm = {
    setWork: setWork,
    isWork: function () { return work; },
    setPanic: setPanic,
    isPanic: function () { return panic; },
    unread: function () { return unread; },
    font: function () { return font; }
  };
}());
