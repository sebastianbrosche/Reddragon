/*
 * HOLM audio plugin for the Evennia web client.
 *
 * Listens for out-of-band "audio_cue" messages sent by the server, for example
 * caller.msg(audio_cue=payload) where payload comes from world/audio_cues.py.
 *
 * Music: plays /static/audio/music/<track>.mp3 (or .ogg) when the file exists
 * on disk (HTTP 200), with a smooth crossfade between zone tracks. When no
 * music file has been dropped in yet, music stays silent and the badge says so.
 *
 * Sound effects: plays /static/audio/sfx/<cue>.mp3 (or .ogg) when present, and
 * otherwise falls back to restrained Web Audio synthesis built from the
 * cue's synth_profile (pings, chimes, steel impacts, crystal crackle, a brief
 * tinnitus ring).
 *
 * Draws a compact audio bar: mute toggle, music slider, SFX slider, and a
 * badge showing the current track. Browsers block sound until the player
 * clicks or presses a key, so the first gesture unlocks audio.
 *
 * To load it, add this line to the webclient template scripts block:
 *   <script src={% static "webclient/js/plugins/holm_audio.js" %}></script>
 */
(function () {
    "use strict";

    var STORAGE_KEY = "holm_audio_prefs_v1";
    var PROBE_TTL_MS = 60000;

    var prefs = {
        muted: false,
        music_volume: 0.7,
        sfx_volume: 0.8,
        master_volume: 0.8
    };

    var state = {
        unlocked: false,
        ctx: null,
        musicGain: null,
        sfxGain: null,
        currentMusic: null,     // { audio, zone_id, label, volume }
        currentZone: null,
        currentLabel: "",
        pendingMusic: null,
        probeCache: {},         // url -> { ok, at }
        lastSfxAt: {},          // cue_id -> ms
        duckUntil: 0
    };

    function clamp(v, fallback) {
        v = parseFloat(v);
        if (isNaN(v)) { v = fallback; }
        return Math.max(0, Math.min(1, v));
    }

    function loadPrefs() {
        try {
            var raw = window.localStorage.getItem(STORAGE_KEY);
            if (raw) {
                var saved = JSON.parse(raw);
                prefs.muted = !!saved.muted;
                prefs.music_volume = clamp(saved.music_volume, 0.7);
                prefs.sfx_volume = clamp(saved.sfx_volume, 0.8);
                prefs.master_volume = clamp(saved.master_volume, 0.8);
            }
        } catch (e) { /* storage unavailable, keep defaults */ }
    }

    function savePrefs() {
        try { window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs)); } catch (e) { /* ignore */ }
    }

    function masterFactor() {
        return prefs.muted ? 0 : prefs.master_volume;
    }

    // ---------------------------------------------------------------- audio context

    function ensureContext() {
        if (state.ctx) { return state.ctx; }
        var AC = window.AudioContext || window.webkitAudioContext;
        if (!AC) { return null; }
        state.ctx = new AC();
        state.musicGain = state.ctx.createGain();
        state.sfxGain = state.ctx.createGain();
        state.musicGain.connect(state.ctx.destination);
        state.sfxGain.connect(state.ctx.destination);
        return state.ctx;
    }

    function unlock() {
        if (state.unlocked) { return; }
        state.unlocked = true;
        var ctx = ensureContext();
        if (ctx && ctx.state === "suspended") {
            try { ctx.resume(); } catch (e) { /* ignore */ }
        }
        if (state.pendingMusic) {
            var p = state.pendingMusic;
            state.pendingMusic = null;
            playMusic(p);
        }
        updateBar();
    }

    function installUnlockListeners() {
        var handler = function () { unlock(); };
        ["pointerdown", "mousedown", "keydown", "touchstart"].forEach(function (evt) {
            document.addEventListener(evt, handler, { passive: true });
        });
    }

    // ---------------------------------------------------------------- file probing

    function probe(url) {
        var now = Date.now();
        var cached = state.probeCache[url];
        if (cached && (now - cached.at) < PROBE_TTL_MS) {
            return Promise.resolve(cached.ok);
        }
        if (!window.fetch) { return Promise.resolve(false); }
        return window.fetch(url, { method: "HEAD", cache: "no-cache" }).then(function (resp) {
            var type = (resp.headers && resp.headers.get("content-type")) || "";
            // A missing static file returns 404. Some setups answer with an
            // HTML error page, so also require an audio content type when given.
            var ok = resp.ok && type.indexOf("text/html") === -1;
            state.probeCache[url] = { ok: ok, at: Date.now() };
            return ok;
        }).catch(function () {
            state.probeCache[url] = { ok: false, at: Date.now() };
            return false;
        });
    }

    function findAudioFile(mp3, ogg) {
        if (!mp3) { return Promise.resolve(null); }
        return probe(mp3).then(function (ok) {
            if (ok) { return mp3; }
            if (!ogg) { return null; }
            return probe(ogg).then(function (ok2) { return ok2 ? ogg : null; });
        });
    }

    function oggFor(mp3) {
        if (!mp3) { return null; }
        return mp3.replace(/\.mp3$/i, ".ogg");
    }

    // ---------------------------------------------------------------- music

    function fadeAudio(audio, from, to, ms, onDone) {
        var start = Date.now();
        ms = Math.max(0, ms || 0);
        if (ms === 0) {
            audio.volume = clamp(to, 0);
            if (onDone) { onDone(); }
            return;
        }
        var timer = setInterval(function () {
            var t = Math.min(1, (Date.now() - start) / ms);
            audio.volume = clamp(from + (to - from) * t, 0);
            if (t >= 1) {
                clearInterval(timer);
                if (onDone) { onDone(); }
            }
        }, 50);
    }

    function stopCurrentMusic(ms) {
        var cur = state.currentMusic;
        if (!cur) { return; }
        state.currentMusic = null;
        fadeAudio(cur.audio, cur.audio.volume, 0, ms, function () {
            try { cur.audio.pause(); } catch (e) { /* ignore */ }
            cur.audio.src = "";
        });
    }

    function playMusic(payload) {
        var zone = payload.zone_id || payload.track_id || "";
        var label = payload.label || zone;
        var crossfade = payload.crossfade_ms || 3000;
        state.currentZone = zone;
        state.currentLabel = label;

        if (!state.unlocked) {
            state.pendingMusic = payload;
            state.currentLabel = label + " (click to start sound)";
            updateBar();
            return;
        }

        var mp3 = payload.file_path;
        var ogg = payload.ogg_path || oggFor(mp3);
        findAudioFile(mp3, ogg).then(function (url) {
            if (state.currentZone !== zone) { return; } // superseded by a newer zone
            if (!url) {
                stopCurrentMusic(crossfade);
                state.currentLabel = label + " (track not added yet)";
                updateBar();
                return;
            }
            var audio = new window.Audio(url);
            audio.loop = payload.loop !== false;
            audio.volume = 0;
            audio.preload = "auto";
            // payload.volume already includes the server-side mix. The client
            // sliders scale it relative to their defaults (music 0.7, master 0.8).
            var target = musicLevel(payload.volume);
            var playPromise = audio.play();
            if (playPromise && playPromise.catch) {
                playPromise.catch(function () {
                    state.pendingMusic = payload;
                    state.unlocked = false;
                    updateBar();
                });
            }
            stopCurrentMusic(crossfade);
            state.currentMusic = { audio: audio, zone_id: zone, label: label, base: target, serverVolume: payload.volume };
            fadeAudio(audio, 0, target, crossfade);
            state.currentLabel = label;
            updateBar();
        });
    }

    function musicLevel(serverVolume) {
        var base = serverVolume !== undefined ? clamp(serverVolume, 0.55) : 0.3;
        return clamp(base * (prefs.music_volume / 0.7) * (prefs.master_volume / 0.8) * (prefs.muted ? 0 : 1), 0);
    }

    function refreshMusicVolume() {
        var cur = state.currentMusic;
        if (!cur) { return; }
        cur.audio.volume = musicLevel(cur.serverVolume);
        cur.base = cur.audio.volume;
    }

    function duckMusic(amount, ms) {
        var cur = state.currentMusic;
        if (!cur || !amount) { return; }
        var normal = cur.audio.volume;
        cur.audio.volume = clamp(normal * (1 - clamp(amount, 0)), 0);
        setTimeout(function () {
            if (state.currentMusic === cur) { refreshMusicVolume(); }
        }, ms || 700);
    }

    // ---------------------------------------------------------------- synthesis fallback

    function noiseBuffer(ctx, seconds) {
        var len = Math.max(1, Math.floor(ctx.sampleRate * seconds));
        var buf = ctx.createBuffer(1, len, ctx.sampleRate);
        var data = buf.getChannelData(0);
        for (var i = 0; i < len; i++) { data[i] = Math.random() * 2 - 1; }
        return buf;
    }

    function envGain(ctx, dest, start, attack, duration, peak) {
        var g = ctx.createGain();
        g.gain.setValueAtTime(0.0001, start);
        g.gain.exponentialRampToValueAtTime(Math.max(0.0002, peak), start + Math.max(0.002, attack));
        g.gain.exponentialRampToValueAtTime(0.0001, start + duration);
        g.connect(dest);
        return g;
    }

    function osc(ctx, dest, type, freq, start, duration, sweepTo) {
        var o = ctx.createOscillator();
        o.type = type || "sine";
        o.frequency.setValueAtTime(freq, start);
        if (sweepTo) { o.frequency.exponentialRampToValueAtTime(Math.max(20, sweepTo), start + duration); }
        o.connect(dest);
        o.start(start);
        o.stop(start + duration + 0.05);
        return o;
    }

    function noiseHit(ctx, dest, start, duration, peak, filterType, freq) {
        var src = ctx.createBufferSource();
        src.buffer = noiseBuffer(ctx, duration + 0.05);
        var f = ctx.createBiquadFilter();
        f.type = filterType || "bandpass";
        f.frequency.setValueAtTime(freq || 1500, start);
        var g = envGain(ctx, dest, start, 0.003, duration, peak);
        src.connect(f);
        f.connect(g);
        src.start(start);
        src.stop(start + duration + 0.05);
    }

    function synthesize(profile, volume) {
        var ctx = ensureContext();
        if (!ctx || volume <= 0) { return; }
        profile = profile || { kind: "ping", freqs_hz: [1000], duration_s: 0.3 };
        var kind = profile.kind || "ping";
        var freqs = profile.freqs_hz && profile.freqs_hz.length ? profile.freqs_hz : [1000];
        var dur = profile.duration_s || 0.3;
        var wave = profile.wave || "sine";
        var attack = profile.attack_s || 0.005;
        var noise = profile.noise || 0;
        var sweep = profile.sweep_to_hz;
        var t0 = ctx.currentTime + 0.01;
        var out = state.sfxGain;
        var peak = 0.35 * volume;
        var i, rep, start;

        switch (kind) {
            case "impact":
            case "thud":
            case "snap":
                if (noise > 0) { noiseHit(ctx, out, t0, Math.min(dur, 0.12), peak * noise, "bandpass", freqs[freqs.length - 1]); }
                for (i = 0; i < freqs.length; i++) {
                    var gi = envGain(ctx, out, t0, attack, dur, peak * (i === 0 ? 0.9 : 0.35));
                    osc(ctx, gi, wave, freqs[i], t0, dur, sweep);
                }
                break;
            case "whoosh":
                noiseHit(ctx, out, t0, dur, peak * 0.8, profile.filter || "bandpass", sweep || 1800);
                break;
            case "ring":
            case "clink":
            case "chime":
                for (i = 0; i < freqs.length; i++) {
                    start = profile.arpeggio ? t0 + i * 0.11 : t0;
                    var gc = envGain(ctx, out, start, attack, dur, peak * (0.8 / Math.sqrt(i + 1)));
                    osc(ctx, gc, wave, freqs[i], start, dur, null);
                }
                break;
            case "grunt":
                for (i = 0; i < freqs.length; i++) {
                    var gg = envGain(ctx, out, t0, 0.03, dur, peak * 0.6);
                    var lp = ctx.createBiquadFilter();
                    lp.type = "lowpass";
                    lp.frequency.setValueAtTime(500, t0);
                    lp.connect(gg);
                    osc(ctx, lp, wave, freqs[i], t0, dur, sweep);
                }
                if (noise > 0) { noiseHit(ctx, out, t0, dur, peak * noise * 0.4, "lowpass", 400); }
                break;
            case "tinnitus":
                var gt = ctx.createGain();
                gt.gain.setValueAtTime(0.0001, t0);
                gt.gain.exponentialRampToValueAtTime(Math.max(0.0002, peak * 0.5), t0 + 0.05);
                gt.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
                gt.connect(out);
                osc(ctx, gt, "sine", freqs[0], t0, dur, null);
                noiseHit(ctx, out, t0, 0.15, peak * 0.9, "lowpass", 300);
                break;
            case "ping":
            case "alarm":
                rep = profile.repeat || 1;
                for (var r = 0; r < rep; r++) {
                    start = t0 + r * (profile.repeat_gap_s || 0.15);
                    var f = freqs[Math.min(r, freqs.length - 1)];
                    var gp = envGain(ctx, out, start, attack, dur / Math.max(1, rep * 0.8), peak * (kind === "alarm" ? 0.55 : 0.8));
                    osc(ctx, gp, wave, f, start, dur / Math.max(1, rep * 0.8), null);
                }
                break;
            case "crackle":
                var pops = profile.pops || 5;
                for (i = 0; i < pops; i++) {
                    start = t0 + Math.random() * dur;
                    noiseHit(ctx, out, start, 0.03, peak * 0.6, profile.filter || "highpass", freqs[i % freqs.length]);
                }
                break;
            case "boom":
                noiseHit(ctx, out, t0, 0.4, peak * (noise || 0.5), "lowpass", 250);
                for (i = 0; i < freqs.length; i++) {
                    var gb = envGain(ctx, out, t0, 0.005, dur, peak);
                    osc(ctx, gb, wave, freqs[i], t0, dur, sweep);
                }
                break;
            case "chord":
                for (i = 0; i < freqs.length; i++) {
                    start = t0 + i * 0.015;
                    var gh = envGain(ctx, out, start, 0.01, dur, peak * 0.35);
                    var flt = ctx.createBiquadFilter();
                    flt.type = "lowpass";
                    flt.frequency.setValueAtTime(2200, start);
                    flt.connect(gh);
                    osc(ctx, flt, wave, freqs[i], start, dur, null);
                }
                noiseHit(ctx, out, t0, 0.08, peak * 0.5, "lowpass", 200);
                break;
            case "step":
                var steps = profile.steps || 2;
                for (i = 0; i < steps; i++) {
                    start = t0 + i * (profile.repeat_gap_s || 0.22);
                    noiseHit(ctx, out, start, dur, peak * 0.6, "lowpass", 600);
                    var gs = envGain(ctx, out, start, 0.003, dur, peak * 0.4);
                    osc(ctx, gs, "sine", freqs[0], start, dur, sweep);
                }
                break;
            default:
                var gd = envGain(ctx, out, t0, attack, dur, peak * 0.7);
                osc(ctx, gd, wave, freqs[0], t0, dur, sweep);
        }
    }

    // ---------------------------------------------------------------- sfx

    function playSfx(payload) {
        if (prefs.muted || !state.unlocked) { return; }
        var cue = payload.cue_id || "";
        var now = Date.now();
        var cooldownMs = (payload.cooldown_s || 0) * 1000;
        var last = state.lastSfxAt[cue];
        if (last !== undefined && (now - last) < cooldownMs) { return; }
        state.lastSfxAt[cue] = now;

        var serverVol = payload.volume !== undefined ? clamp(payload.volume, 0.5) : 0.5;
        var volume = clamp(serverVol * (prefs.sfx_volume / 0.8) * (prefs.master_volume / 0.8), 0);
        if (volume <= 0) { return; }
        if (payload.duck_music) { duckMusic(payload.duck_music, 800); }

        var mp3 = payload.file_path;
        var ogg = payload.ogg_path || oggFor(mp3);
        findAudioFile(mp3, ogg).then(function (url) {
            if (url) {
                var a = new window.Audio(url);
                a.volume = volume;
                var p = a.play();
                if (p && p.catch) { p.catch(function () { synthesize(payload.synth_profile, volume); }); }
            } else {
                synthesize(payload.synth_profile, volume);
            }
        });
    }

    // ---------------------------------------------------------------- payload handling

    function extractPayload(args, kwargs) {
        if (kwargs && kwargs.type === "audio_cue") { return kwargs; }
        if (kwargs && kwargs.payload && kwargs.payload.type === "audio_cue") { return kwargs.payload; }
        if (args && args.length) {
            for (var i = 0; i < args.length; i++) {
                var a = args[i];
                if (a && typeof a === "object" && !Array.isArray(a) && (a.type === "audio_cue" || a.kind)) { return a; }
            }
        }
        if (kwargs && kwargs.kind) { return kwargs; }
        return null;
    }

    function onAudioCue(args, kwargs) {
        var payload = extractPayload(args, kwargs);
        if (!payload) { return; }
        var kind = payload.kind;
        if (kind === "sfx") {
            playSfx(payload);
        } else if (kind === "music") {
            if (payload.action === "stop") {
                stopCurrentMusic(payload.fade_ms || 800);
                state.currentZone = null;
                state.currentLabel = "";
                state.pendingMusic = null;
                updateBar();
            } else {
                playMusic(payload);
            }
        } else if (kind === "settings" && payload.prefs) {
            var p = payload.prefs;
            if (p.muted !== undefined || p.enabled !== undefined) {
                prefs.muted = !!p.muted || p.enabled === false;
            }
            if (p.music_volume !== undefined) { prefs.music_volume = clamp(p.music_volume, 0.7); }
            if (p.sfx_volume !== undefined) { prefs.sfx_volume = clamp(p.sfx_volume, 0.8); }
            if (p.master_volume !== undefined) { prefs.master_volume = clamp(p.master_volume, 0.8); }
            savePrefs();
            refreshMusicVolume();
            updateBar();
        }
    }

    // ---------------------------------------------------------------- audio bar UI

    var bar = null;

    function buildBar() {
        if (bar || !document.body) { return; }
        bar = document.createElement("div");
        bar.id = "holm-audio-bar";
        bar.setAttribute("aria-label", "HOLM audio controls");
        bar.style.cssText = [
            "position:fixed", "right:8px", "bottom:8px", "z-index:9000",
            "display:flex", "align-items:center", "gap:6px",
            "padding:3px 8px", "border-radius:6px",
            "background:rgba(12,12,16,0.78)", "color:#d8c9a3",
            "font:11px/1.2 sans-serif", "border:1px solid rgba(216,201,163,0.35)",
            "user-select:none", "max-width:92vw"
        ].join(";");

        var mute = document.createElement("button");
        mute.id = "holm-audio-mute";
        mute.type = "button";
        mute.style.cssText = "background:transparent;border:1px solid rgba(216,201,163,0.4);color:#d8c9a3;border-radius:4px;cursor:pointer;padding:1px 6px;font-size:11px;";
        mute.addEventListener("click", function (ev) {
            ev.stopPropagation();
            unlock();
            prefs.muted = !prefs.muted;
            savePrefs();
            refreshMusicVolume();
            updateBar();
        });

        function slider(id, labelText, key) {
            var wrap = document.createElement("label");
            wrap.style.cssText = "display:flex;align-items:center;gap:3px;margin:0;";
            var span = document.createElement("span");
            span.textContent = labelText;
            var input = document.createElement("input");
            input.type = "range";
            input.id = id;
            input.min = "0";
            input.max = "100";
            input.step = "1";
            input.value = String(Math.round(prefs[key] * 100));
            input.style.cssText = "width:60px;height:12px;margin:0;";
            input.addEventListener("input", function () {
                unlock();
                prefs[key] = clamp(parseInt(input.value, 10) / 100, 0.7);
                savePrefs();
                refreshMusicVolume();
            });
            wrap.appendChild(span);
            wrap.appendChild(input);
            return wrap;
        }

        var badge = document.createElement("span");
        badge.id = "holm-audio-badge";
        badge.style.cssText = "max-width:180px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;opacity:0.85;";

        bar.appendChild(mute);
        bar.appendChild(slider("holm-audio-music", "Music", "music_volume"));
        bar.appendChild(slider("holm-audio-sfx", "SFX", "sfx_volume"));
        bar.appendChild(badge);
        document.body.appendChild(bar);
        updateBar();
    }

    function updateBar() {
        if (!bar) { return; }
        var mute = bar.querySelector("#holm-audio-mute");
        if (mute) {
            mute.textContent = prefs.muted ? "Unmute" : "Mute";
            mute.title = prefs.muted ? "Turn sound on" : "Turn sound off";
        }
        var m = bar.querySelector("#holm-audio-music");
        if (m) { m.value = String(Math.round(prefs.music_volume * 100)); }
        var s = bar.querySelector("#holm-audio-sfx");
        if (s) { s.value = String(Math.round(prefs.sfx_volume * 100)); }
        var badge = bar.querySelector("#holm-audio-badge");
        if (badge) {
            var text = state.currentLabel || "No music";
            if (!state.unlocked && !state.currentLabel) { text = "Click to enable sound"; }
            badge.textContent = prefs.muted ? "Muted" : text;
            badge.title = badge.textContent;
        }
    }

    // ---------------------------------------------------------------- init

    function init() {
        loadPrefs();
        installUnlockListeners();
        buildBar();
        if (typeof Evennia !== "undefined" && Evennia.emitter && Evennia.emitter.on) {
            Evennia.emitter.on("audio_cue", onAudioCue);
        } else if (window.Evennia && window.Evennia.emitter && window.Evennia.emitter.on) {
            window.Evennia.emitter.on("audio_cue", onAudioCue);
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }

    window.plugins = window.plugins || {};
    window.plugins.holm_audio = {
        onAudioCue: onAudioCue,
        unlock: unlock,
        synthesize: synthesize,
        getPrefs: function () { return prefs; },
        getState: function () { return state; }
    };
}());
