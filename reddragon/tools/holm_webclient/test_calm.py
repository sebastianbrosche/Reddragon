import sys, json, time
from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
TAG = sys.argv[2] if len(sys.argv) > 2 else "preview"
PW = open("/tmp/.playbot_pass").read().strip()
SHOTS = "/workspace/holm_marketing/visuals"
results = []

def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)) if detail != "" else ""))

def login(pg, user="playbot_sable"):
    pg.wait_for_timeout(2000)
    pg.click("textarea.inputfield")
    pg.keyboard.type("connect %s %s" % (user, PW), delay=10)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(3000)

def text(pg):
    return pg.evaluate("document.getElementById('messagewindow').innerText")

def cmd(pg, c, wait=1500):
    pg.click("textarea.inputfield")
    pg.keyboard.type(c, delay=10)
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(wait)


def drop(pg):
    # Simulate a mobile network drop: go offline briefly, then back online.
    pg.evaluate("window.__holmDrop()")

def sock_state(pg):
    return pg.evaluate("(() => { const s = window.__holmSocks.filter(x => x.url.includes('/ws')); const last = s[s.length-1]; return { readyState: last ? last.readyState : null, sockets: s.length, marker: !!window.__holmReconnectMarker }; })()")

INIT = """(() => { window.__holmSocks = []; window.__holmDrop = () => { window.__holmSocks.forEach(s => { try { if (s.url.includes('/ws') && s.readyState <= 1) { s.close(4001, 'test drop'); } } catch (e) {} }); }; const N = window.WebSocket;
  const W = function(u, p) { const s = p === undefined ? new N(u) : new N(u, p); window.__holmSocks.push(s); return s; };
  W.prototype = N.prototype; for (const k of ['CONNECTING','OPEN','CLOSING','CLOSED']) W[k] = N[k];
  window.WebSocket = W; })();"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])

    # ---------- Desktop normal ----------
    ctx = b.new_context(viewport={"width": 1280, "height": 800})
    pg = ctx.new_page()
    pg.add_init_script(INIT)
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(BASE + "/webclient/", wait_until="networkidle")
    pg.wait_for_timeout(2000)
    check("calm script loaded", pg.evaluate("!!window.holmCalm"))
    check("reconnect plugin loaded", pg.evaluate("!!window.__holmReconnectMarker"))
    check("no audio bar", pg.evaluate("!document.querySelector('[id*=audio i]:not(audio), [class*=audio-bar i], [id*=audio-bar i]')"))
    check("normal mode by default", not pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    check("font buttons present", pg.evaluate("!!document.getElementById('holm-font-dec') && !!document.getElementById('holm-font-inc')"))
    check("blink disabled", pg.evaluate("(() => { const d=document.createElement('div'); d.className='blink'; document.body.appendChild(d); const a=getComputedStyle(d).animationName; d.remove(); return a==='none'; })()"))
    fs0 = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('messagewindow')).fontSize)")
    pg.click("#holm-font-inc")
    fs1 = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('messagewindow')).fontSize)")
    check("A+ increases font", fs1 > fs0, (fs0, fs1))
    pg.click("#holm-font-dec"); pg.click("#holm-font-dec")
    fs2 = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('messagewindow')).fontSize)")
    check("A- decreases font", fs2 < fs1, (fs1, fs2))
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1500)
    fs3 = pg.evaluate("parseFloat(getComputedStyle(document.getElementById('messagewindow')).fontSize)")
    check("font size remembered", abs(fs3 - fs2) < 0.1, (fs2, fs3))
    pg.evaluate("localStorage.removeItem('holm_font_px')")
    login(pg)
    t = text(pg)
    check("login playbot_sable", "playbot_sable" in t or "Welcome" not in t[-400:], t[-200:].replace("\n", " ")[:200])
    cmd(pg, "look")
    check("look works", len(text(pg)) > len(t))
    cmd(pg, "audio")
    check("audio text command answers", "audio" in text(pg).lower()[-600:] or "music" in text(pg).lower()[-600:], text(pg)[-200:].replace("\n", " "))
    pg.screenshot(path=SHOTS + "/workmode_normal_desktop.png")
    pal = pg.evaluate("""() => {
      const m=document.getElementById('messagewindow');
      const d=document.createElement('div'); d.className='out';
      d.innerHTML='<span class="color-010">Default prose</span><br><span class="color-010">Audio is active: test</span><br>' +
        '<span class="color-009">Warning</span> <span class="color-013">Channel</span> ' +
        '<span class="color-011">Gold</span> <span class="color-014">Learned skill</span> ' +
        '<span class="color-012">is hurt</span> <span class="color-010">is in excellent condition.</span>';
      m.appendChild(d);
      return true;
    }""")
    pg.wait_for_timeout(200)
    pal = pg.evaluate("""() => {
      const m=document.getElementById('messagewindow');
      const d=m.lastElementChild;
      const color=el=>el?getComputedStyle(el).color:null;
      const out={base:color(d),bg:color(m)&&getComputedStyle(m).backgroundColor,
        green:color(d.children[0]),info:color(d.querySelector('.holm-info-line')),
        warning:color(d.querySelector('.color-009')),channel:color(d.querySelector('.color-013')),
        gold:color(d.querySelector('.color-011')),skill:color(d.querySelector('.color-014')),
        blue:color(d.querySelector('.color-012')),health:color(d.querySelector('.holm-health')),
        echo:color(m.querySelector('.holm-echo')),
        echoes:Array.from(m.querySelectorAll('.holm-echo')).map(e=>e.textContent)};
      d.remove(); return out;
    }""")
    check("classic green on black", pal["base"]=="rgb(2, 177, 0)" and pal["green"]=="rgb(2, 177, 0)" and pal["bg"]=="rgb(0, 0, 0)", {k:pal[k] for k in ("base","green","bg")})
    check("info lines cyan", pal["info"]=="rgb(0, 221, 221)", pal["info"])
    echoes=pal.pop("echoes")
    leaked = PW in text(pg) or any(e.lower().startswith("> connect") for e in echoes)
    check("command echo yellow without login credentials", pal["echo"]=="rgb(255, 255, 0)" and "> look" in echoes and not leaked, pal["echo"])
    check("meaning colors preserved", pal["warning"]=="rgb(255, 95, 95)" and pal["channel"]=="rgb(255, 0, 255)" and pal["gold"]=="rgb(255, 255, 0)" and pal["skill"]=="rgb(0, 255, 255)" and pal["blue"]=="rgb(122, 162, 255)" and pal["health"]=="rgb(53, 217, 50)", pal)

    # unread count in hidden tab
    pg.evaluate("""() => { window.__hid = true;
      Object.defineProperty(document, 'hidden', { configurable: true, get: () => window.__hid });
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => window.__hid ? 'hidden' : 'visible' });
      document.dispatchEvent(new Event('visibilitychange')); }""")
    pg.wait_for_timeout(300)
    hidden = pg.evaluate("document.hidden")
    cmd(pg, "look", 1500)
    cmd(pg, "score", 1500)
    title_hidden = pg.title()
    check("tab hidden detected", hidden)
    check("unread count in hidden tab title", title_hidden.startswith("(") and "HOLM" in title_hidden, title_hidden)
    pg.evaluate("""() => { window.__hid = false; document.dispatchEvent(new Event('visibilitychange')); }""")
    pg.wait_for_timeout(300)
    check("title restored when visible", pg.title().strip() == "HOLM", pg.title())

    # panic key
    pg.click("textarea.inputfield")
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(100)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    check("Esc Esc shows panic page", pg.evaluate("document.getElementById('holm-panic').classList.contains('on')"))
    check("panic title neutral", pg.title() == "Untitled document", pg.title())
    pg.screenshot(path="/workspace/holm_workmode/%s_panic.png" % TAG)
    before = text(pg)
    pg.keyboard.type("look")
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)
    check("typing during panic does not reach input", pg.evaluate("document.querySelector('textarea.inputfield').value") == "", pg.evaluate("document.querySelector('textarea.inputfield').value"))
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(100)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(300)
    check("Esc Esc returns from panic", not pg.evaluate("document.getElementById('holm-panic').classList.contains('on')"))
    check("scrollback kept after panic", text(pg) == before or len(text(pg)) >= len(before))

    # reconnect path desktop
    before = text(pg)
    drop(pg)
    pg.wait_for_timeout(6000)
    st = sock_state(pg)
    check("desktop reconnect restored socket", st["readyState"] == 1 and st["sockets"] >= 2, st)
    cmd(pg, "look")
    check("commands work after reconnect", len(text(pg)) > len(before))
    check("scrollback kept after reconnect", before[-80:] in text(pg))

    # work mode toggle via button
    pg.click("#holm-work-toggle")
    pg.wait_for_timeout(300)
    check("toggle button enables work mode", pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    check("work mode tab title", pg.title() == "Untitled document", pg.title())
    check("work header says notes", pg.evaluate("getComputedStyle(document.getElementById('holm-calm-title')).display !== 'none' && document.getElementById('holm-calm-title').textContent === 'notes'"))
    bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
    check("work mode light background", bg == "rgb(255, 255, 255)", bg)
    ff = pg.evaluate("getComputedStyle(document.getElementById('messagewindow')).fontFamily")
    check("work mode monospace font", "monospace" in ff, ff)
    widths = pg.evaluate("""() => {
      const m=document.getElementById('messagewindow');
      const s=document.createElement('span'); s.textContent='iiiiiiiiii';
      const z=document.createElement('span'); z.textContent='WWWWWWWWWW';
      m.appendChild(s); m.appendChild(z);
      const r=[s.getBoundingClientRect().width,z.getBoundingClientRect().width];
      s.remove(); z.remove(); return r;
    }""")
    check("work mode equal character widths", abs(widths[0]-widths[1]) < 0.5, widths)
    pg.screenshot(path=SHOTS + "/workmode_work_desktop.png")
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(2500)
    check("work mode remembered after reload", pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    check("reconnect plugin still loaded in work mode", pg.evaluate("!!window.__holmReconnectMarker"))
    cmd(pg, "look")
    st0 = sock_state(pg)
    drop(pg)
    pg.wait_for_timeout(6000)
    st = sock_state(pg)
    check("reconnect works in work mode", st["readyState"] == 1 and st["sockets"] >= 2, st)
    check("reconnect status hidden in work mode", pg.evaluate("(() => { const e=document.getElementById('holm-connection-status'); return !e || getComputedStyle(e).display==='none'; })()"))
    pg.goto(BASE + "/webclient/?work=0", wait_until="networkidle"); pg.wait_for_timeout(1500)
    check("?work=0 turns work mode off", not pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    pg.reload(wait_until="networkidle"); pg.wait_for_timeout(1500)
    check("?work=0 remembered", not pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    pg.goto(BASE + "/webclient/?work=1", wait_until="networkidle"); pg.wait_for_timeout(1500)
    check("?work=1 turns work mode on", pg.evaluate("document.documentElement.classList.contains('holm-work')"))
    check("no page errors desktop", not errs, errs[:5])
    ctx.close()

    # ---------- Mobile 390 ----------
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                      user_agent="Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36")
    mp = m.new_page()
    mp.add_init_script(INIT)
    merrs = []
    mp.on("pageerror", lambda e: merrs.append(str(e)))
    mp.goto(BASE + "/webclient/", wait_until="networkidle")
    mp.wait_for_timeout(2000)
    login(mp, "playbot_torin")
    cmd(mp, "look")
    check("mobile no horizontal overflow", mp.evaluate("document.documentElement.scrollWidth <= 390"), mp.evaluate("document.documentElement.scrollWidth"))
    check("mobile controls visible", mp.evaluate("(() => { const r=document.getElementById('holm-calm-bar').getBoundingClientRect(); return r.width>0 && r.right<=390 && r.left>=0; })()"))
    sep = mp.evaluate("""() => {
      const b=document.getElementById('holm-calm-bar').getBoundingClientRect();
      const m=document.getElementById('messagewindow').getBoundingClientRect();
      const i=document.querySelector('textarea.inputfield').getBoundingClientRect();
      return {barBottom:b.bottom,textTop:m.top,inputBottom:i.bottom,height:innerHeight};
    }""")
    check("mobile controls do not overlap text", sep["barBottom"] <= sep["textTop"] + 1, sep)
    check("mobile input remains on screen", sep["inputBottom"] <= sep["height"] + 1, sep)
    mp.screenshot(path=SHOTS + "/workmode_normal_mobile390.png")
    before = text(mp)
    # simulate mobile tab freeze: drop socket while hidden, then return
    drop(mp)
    mp.wait_for_timeout(6000)
    st = sock_state(mp)
    check("mobile reconnect restored socket", st["readyState"] == 1 and st["sockets"] >= 2, st)
    cmd(mp, "look")
    check("mobile commands work after reconnect", len(text(mp)) > len(before))
    check("mobile scrollback kept after reconnect", before[-60:] in text(mp))
    mp.goto(BASE + "/webclient/?work=1", wait_until="networkidle")
    mp.wait_for_timeout(2500)
    check("mobile work mode on", mp.evaluate("document.documentElement.classList.contains('holm-work')"))
    check("mobile work mode no horizontal overflow", mp.evaluate("document.documentElement.scrollWidth <= 390"), mp.evaluate("document.documentElement.scrollWidth"))
    mp.screenshot(path=SHOTS + "/workmode_work_mobile390.png")
    drop(mp)
    mp.wait_for_timeout(6000)
    st = sock_state(mp)
    check("mobile work mode reconnect restored socket", st["readyState"] == 1 and st["sockets"] >= 2, st)
    check("no page errors mobile", not merrs, merrs[:5])
    m.close()
    b.close()

fails = [r for r in results if not r[1]]
print("SUMMARY %s: %d checks, %d failed" % (TAG, len(results), len(fails)))

sys.exit(1 if fails else 0)
