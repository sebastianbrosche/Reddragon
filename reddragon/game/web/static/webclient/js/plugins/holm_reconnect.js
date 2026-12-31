/*
 * HOLM automatic reconnection for mobile browsers.
 * Reuses Evennia's own WebSocket connection and the existing browser session,
 * so the server restores the logged-in character without another login.
 * The page and its terminal scrollback are never reloaded or cleared.
 */
(function () {
    "use strict";
    if (!window.WebSocket || (window.Evennia && window.Evennia.__holmReconnect)) { return; }

    window.__holmReconnectMarker = true;
    var NativeWebSocket = window.WebSocket;
    var delays = [500, 1000, 2000, 5000];
    var socket = null;
    var retryTimer = null;
    var connectTimer = null;
    var stableTimer = null;
    var probeTimer = null;
    var statusTimer = null;
    var attempt = 0;
    var reconnecting = false;
    var intentional = false;
    var leaving = false;
    var loggedIn = false;
    var hiddenAt = 0;
    var silent = false;
    var reconnects = 0;
    var installed = false;
    var TOKEN_KEY = "holm_resume_token";
    var resumeTimer = null;
    var resumeSentFor = null;

    // Signed, expiring per-account token issued by the server after login.
    // It lets a new connection log back in as the same saved character when
    // Evennia's own browser-session restore did not, without storing a password.
    function readToken() {
        try { return window.localStorage.getItem(TOKEN_KEY) || ""; } catch (e) { return ""; }
    }
    function writeToken(token) {
        try {
            if (token) { window.localStorage.setItem(TOKEN_KEY, token); }
            else { window.localStorage.removeItem(TOKEN_KEY); }
        } catch (e) { /* storage unavailable */ }
    }
    function scheduleResume() {
        clearTimeout(resumeTimer);
        var ws = socket;
        resumeTimer = setTimeout(function () {
            resumeTimer = null;
            if (!ws || ws !== socket || ws.readyState !== NativeWebSocket.OPEN) { return; }
            if (loggedIn || intentional || leaving) { return; }
            if (resumeSentFor === ws) { return; }
            var token = readToken();
            if (!token) { return; }
            resumeSentFor = ws;
            try { ws.send(JSON.stringify(["holm_resume", [token], {}])); } catch (e) { /* ignore */ }
        }, 1200);
    }

    function isGameSocket(url) {
        try {
            var u = new URL(url, window.location.href);
            var w = new URL(window.wsurl || "/ws", window.location.href);
            return u.host === w.host && u.pathname === w.pathname;
        } catch (e) {
            return false;
        }
    }

    class TrackedWebSocket extends NativeWebSocket {
        constructor(url, protocols) {
            if (arguments.length > 1) { super(url, protocols); } else { super(url); }
            if (isGameSocket(url)) {
                socket = this;
                var ws = this;
                ws.addEventListener("open", function () {
                    if (ws !== socket) { return; }
                    scheduleResume();
                    clearTimeout(connectTimer);
                    connectTimer = null;
                    clearTimeout(retryTimer);
                    retryTimer = null;
                    clearTimeout(stableTimer);
                    stableTimer = setTimeout(function () {
                        if (ws === socket && ws.readyState === NativeWebSocket.OPEN) { attempt = 0; }
                    }, 5000);
                    if (reconnecting) {
                        // Give the server a moment to restore authentication.
                        setTimeout(function () {
                            if (ws === socket && reconnecting && ws.readyState === NativeWebSocket.OPEN) {
                                finishReconnect();
                            }
                        }, loggedIn ? 4000 : 300);
                    }
                });
                ws.addEventListener("message", function () {
                    if (ws === socket && probeTimer) {
                        clearTimeout(probeTimer);
                        probeTimer = null;
                    }
                });
                ws.addEventListener("close", function () {
                    if (ws !== socket) { return; }
                    dropped();
                });
            }
        }

        close(code, reason) {
            // The relay may not complete a closing handshake promptly.
            // Do not wait in CLOSING state before restoring the session.
            if (this === socket && !intentional && !leaving) {
                abandon(this);
                dropped();
                return;
            }
            if (arguments.length === 0) { return NativeWebSocket.prototype.close.call(this); }
            if (arguments.length === 1) { return NativeWebSocket.prototype.close.call(this, code); }
            return NativeWebSocket.prototype.close.call(this, code, reason);
        }
    }
    window.WebSocket = TrackedWebSocket;

    function showStatus(text, transient) {
        clearTimeout(statusTimer);
        var el = document.getElementById("holm-connection-status");
        if (!text) {
            if (el) { el.remove(); }
            return;
        }
        if (!document.body) { return; }
        if (!el) {
            el = document.createElement("div");
            el.id = "holm-connection-status";
            el.setAttribute("role", "status");
            el.setAttribute("aria-live", "polite");
            el.style.cssText = "position:fixed;top:4px;left:50%;transform:translateX(-50%);" +
                "z-index:9000;padding:2px 8px;border-radius:3px;background:rgba(30,30,30,0.8);" +
                "color:#ddd;font:12px/1.4 sans-serif;pointer-events:none;white-space:nowrap;";
            document.body.appendChild(el);
        }
        el.textContent = text;
        if (transient) {
            statusTimer = setTimeout(function () { showStatus(""); }, 1800);
        }
    }

    function dropped() {
        clearTimeout(connectTimer);
        clearTimeout(probeTimer);
        clearTimeout(stableTimer);
        connectTimer = null;
        probeTimer = null;
        if (intentional || leaving) { return; }
        reconnecting = true;
        if (!silent) { showStatus("Reconnecting...", false); }
        schedule();
    }

    function finishReconnect() {
        if (!reconnecting) { return; }
        reconnecting = false;
        reconnects++;
        if (silent) {
            showStatus("");
        } else {
            showStatus("Reconnected.", true);
        }
        silent = false;
    }

    function schedule() {
        if (retryTimer || intentional || leaving) { return; }
        var delay = delays[Math.min(attempt, delays.length - 1)];
        retryTimer = setTimeout(function () {
            retryTimer = null;
            reconnectNow();
        }, delay);
    }

    // Discard a dead or half-open socket without letting its late events
    // affect the replacement connection. Code 4000 preserves Evennia's
    // authenticated browser session for the replacement.
    function abandon(ws) {
        if (!ws) { return; }
        var onclose = ws.onclose;
        ws.onopen = null;
        ws.onmessage = null;
        ws.onerror = null;
        ws.onclose = null;
        try {
            Object.defineProperty(ws, "readyState", {
                configurable: true,
                get: function () { return NativeWebSocket.CLOSED; }
            });
        } catch (e) { /* use the native state */ }
        try { NativeWebSocket.prototype.close.call(ws, 4000, "reconnect"); } catch (e) { /* ignore */ }
        if (onclose) {
            try { onclose.call(ws, new Event("close")); } catch (e) { /* ignore */ }
        }
    }

    function reconnectNow() {
        if (!installed || intentional || leaving) { return; }
        clearTimeout(retryTimer);
        retryTimer = null;
        if (socket && (socket.readyState === NativeWebSocket.OPEN ||
                       socket.readyState === NativeWebSocket.CONNECTING)) {
            return;
        }
        if (socket && socket.readyState === NativeWebSocket.CLOSING) {
            abandon(socket);
        }
        attempt++;
        var ev = window.Evennia;
        try {
            ev.connect();
        } catch (e) {
            schedule();
            return;
        }
        var current = socket;
        clearTimeout(connectTimer);
        connectTimer = setTimeout(function () {
            connectTimer = null;
            if (current === socket && current && current.readyState !== NativeWebSocket.OPEN) {
                abandon(current);
                if (!reconnecting) { dropped(); }
                schedule();
            }
        }, 10000);
    }

    function probe() {
        if (!socket || socket.readyState !== NativeWebSocket.OPEN || probeTimer) { return; }
        var ws = socket;
        probeTimer = setTimeout(function () {
            probeTimer = null;
            if (ws !== socket || intentional || leaving) { return; }
            abandon(ws);
            reconnecting = true;
            if (!silent) { showStatus("Reconnecting...", false); }
            reconnectNow();
        }, 4000);
        try {
            // Built-in Evennia request with a silent out-of-band response.
            ws.send(JSON.stringify(["get_inputfuncs", [], {}]));
        } catch (e) {
            clearTimeout(probeTimer);
            probeTimer = null;
            abandon(ws);
            reconnecting = true;
            reconnectNow();
        }
    }

    function resume(fromBackground) {
        if (!installed || intentional || leaving) { return; }
        if (document.visibilityState === "hidden") { return; }
        if (!socket) { return; }
        if (socket.readyState === NativeWebSocket.CLOSED || socket.readyState === NativeWebSocket.CLOSING) {
            if (fromBackground && !reconnecting) { silent = true; }
            reconnecting = true;
            if (silent) { showStatus(""); } else { showStatus("Reconnecting...", false); }
            attempt = 0;
            reconnectNow();
        } else if (socket.readyState === NativeWebSocket.OPEN && fromBackground) {
            silent = false;
            probe();
        }
    }

    function install() {
        var ev = window.Evennia;
        if (installed || !ev || !ev.initialized) { return; }
        installed = true;
        ev.__holmReconnect = true;

        var originalEmit = ev.emit;
        ev.emit = function (name, args, kwargs) {
            if (name === "connection_close" && socket) {
                if (intentional) {
                    showStatus("");
                    return originalEmit.apply(this, arguments);
                }
                // Keep other plugins informed, without printing the default error.
                if (window.plugins) {
                    Object.keys(window.plugins).forEach(function (key) {
                        var plugin = window.plugins[key];
                        if (plugin && typeof plugin.onConnectionClose === "function") {
                            try { plugin.onConnectionClose(args, kwargs); } catch (e) { /* ignore */ }
                        }
                    });
                }
                return;
            }
            if (name === "get_inputfuncs") { return; }
            if (name === "holm_resume_token") {
                var tok = args && typeof args[0] === "string" ? args[0] : "";
                writeToken(tok);
                return;
            }
            if (name === "logged_in") {
                loggedIn = true;
                clearTimeout(resumeTimer);
                resumeTimer = null;
                intentional = false;
                if (reconnecting) {
                    var result = originalEmit.apply(this, arguments);
                    finishReconnect();
                    return result;
                }
            }
            if (name === "connection_open" && reconnecting && !loggedIn) {
                finishReconnect();
            }
            return originalEmit.apply(this, arguments);
        };

        var originalMsg = ev.msg;
        ev.msg = function (name, args, kwargs, callback) {
            var line = name === "text" && args && typeof args[0] === "string" ? args[0].trim().toLowerCase() : "";
            if (name === "websocket_close" || /^@?quit(?:\/all)?$/.test(line)) {
                intentional = true;
                loggedIn = false;
                writeToken("");
                clearTimeout(resumeTimer);
                resumeTimer = null;
                clearTimeout(retryTimer);
                clearTimeout(probeTimer);
                retryTimer = null;
                probeTimer = null;
                reconnecting = false;
                showStatus("");
            }
            if (socket && socket.readyState !== NativeWebSocket.OPEN && !intentional) {
                // Avoid throwing from keepalive and typing notifications while offline.
                resume(false);
                return;
            }
            if (intentional && socket && socket.readyState !== NativeWebSocket.OPEN) {
                return;
            }
            return originalMsg.apply(this, arguments);
        };
    }

    function patchInput() {
        if (typeof plugin_handler === "undefined" || plugin_handler.__holmReconnect) { return; }
        plugin_handler.__holmReconnect = true;
        var originalSend = plugin_handler.onSend;
        plugin_handler.onSend = function (line) {
            var ev = window.Evennia;
            if (installed && socket && ev && !ev.isConnected()) {
                if (intentional) {
                    // After an explicit logout, sending a command reconnects to the login screen.
                    intentional = false;
                    reconnecting = true;
                    reconnectNow();
                } else {
                    resume(false);
                    showStatus("Reconnecting...", false);
                }
                var input = document.getElementById("inputfield");
                if (input && !input.value && line) { input.value = line; }
                return;
            }
            return originalSend.apply(this, arguments);
        };
    }

    var ev = window.Evennia;
    if (ev) {
        var originalInit = ev.init;
        ev.init = function () {
            var result = originalInit.apply(this, arguments);
            install();
            patchInput();
            return result;
        };
        if (ev.initialized) { install(); }
    }

    document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "hidden") {
            hiddenAt = Date.now();
            if (!reconnecting) { silent = true; }
        } else if (document.visibilityState === "visible") {
            var away = hiddenAt ? Date.now() - hiddenAt : 0;
            hiddenAt = 0;
            resume(away > 3000);
            if (!reconnecting) { silent = false; }
        }
    });
    window.addEventListener("focus", function () { resume(false); });
    window.addEventListener("pageshow", function () {
        leaving = false;
        resume(true);
    });
    window.addEventListener("online", function () { resume(false); });
    document.addEventListener("resume", function () { resume(true); });
    window.addEventListener("pagehide", function () {
        leaving = true;
        clearTimeout(retryTimer);
        retryTimer = null;
    });

    // Safety net for mobile browsers that miss events after freezing the tab.
    setInterval(function () {
        if (!installed || intentional || leaving || !socket) { return; }
        if (socket.readyState === NativeWebSocket.CLOSING) {
            abandon(socket);
            dropped();
        } else if (socket.readyState === NativeWebSocket.CLOSED && !retryTimer && !connectTimer) {
            dropped();
        }
    }, 2000);

    window.plugins = window.plugins || {};
    window.plugins.holm_reconnect = {
        reconnectNow: reconnectNow,
        getState: function () {
            return {
                reconnecting: reconnecting,
                reconnects: reconnects,
                attempts: attempt,
                loggedIn: loggedIn,
                intentional: intentional,
                readyState: socket ? socket.readyState : null
            };
        },
        testSocket: function () { return socket; }
    };
}());
