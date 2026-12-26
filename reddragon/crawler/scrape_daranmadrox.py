#!/usr/bin/env python3
"""Mirror Daran Madrox's Islands of Myth guide (daranmadrox.batcave.net/games/iom/)
into /workspace/reddragon/reference/daranmadrox/.

Usage:
  python3 scrape_daranmadrox.py            # crawl + download + parse
  python3 scrape_daranmadrox.py --parse    # re-parse already mirrored raw files

Polite: identifying User-Agent, 0.4 s delay between requests, one request at a
time. Stays strictly inside http(s)://daranmadrox.batcave.net/games/iom/.
Wayback Machine is used only when the live host returns 404 or times out.
"""
import hashlib
import json
import os
import re
import sys
import time
from collections import deque
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse, urlunparse, unquote

import requests
from bs4 import BeautifulSoup

HOST = "daranmadrox.batcave.net"
PREFIX = "/games/iom/"
BASE = "http://daranmadrox.batcave.net/games/iom/"
SEEDS = [
    BASE,
    BASE + "index.html",
    BASE + "guide/",
    BASE + "guide/index.html",
    BASE + "guide/character/levels.html",
    BASE + "eqstats/",
    BASE + "monsters/",
    BASE + "faces/",
]
ROOT = "/workspace/reddragon/reference/daranmadrox"
RAW = os.path.join(ROOT, "raw")
PARSED = os.path.join(ROOT, "parsed")
UA = "ReddragonRefMirror/1.0 (personal offline reference archive of the IoM guide)"
DELAY = 0.4
TIMEOUT = 25
ASSET_EXT = {".html", ".htm", ".txt", ".css", ".js", ".gif", ".jpg", ".jpeg", ".png",
             ".bmp", ".map", ".svg", ".pdf", ".zip", ".ico"}
SKIP_EXT = {".php", ".cgi", ".asp"}

session = requests.Session()
# The host answers 403 for images requested without a Referer (hotlink guard),
# so every request carries a Referer from inside the guide.
session.headers.update({"User-Agent": UA, "Accept": "*/*", "Referer": BASE + "guide/"})


# Old homes of the same guide. Their <base href> still points here on a few
# pages, so relative links resolve to these hosts. Same path layout, so they
# are rewritten to the batcave host and fetched from there.
ALIAS_HOSTS = {"daranmadrox.zxq.net", "daranmadrox.elementfx.com"}


def canon_host(url):
    p = urlparse(url)
    if p.netloc.lower() in ALIAS_HOSTS and (p.path == "/games/iom" or p.path.startswith(PREFIX)):
        return urlunparse((p.scheme, HOST, p.path, p.params, p.query, p.fragment))
    return url


def in_scope(url):
    url = canon_host(url)
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        return False
    if p.netloc.lower() != HOST:
        return False
    path = unquote(p.path)
    if ".." in path.split("/"):
        return False
    return path == "/games/iom" or path.startswith(PREFIX)


def normalize(url):
    p = urlparse(canon_host(url))
    path = p.path
    if path == "/games/iom":
        path = PREFIX
    return urlunparse(("http", HOST, path, "", "", ""))


def local_path(url):
    path = unquote(urlparse(url).path)
    rel = path[len(PREFIX):] if path.startswith(PREFIX) else ""
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    return rel


def wayback(url):
    api = "https://archive.org/wayback/available?url=" + url
    try:
        r = session.get(api, timeout=TIMEOUT)
        snap = r.json().get("archived_snapshots", {}).get("closest", {})
        if not snap.get("available"):
            return None
        surl = snap["url"].replace("http://web.archive.org", "https://web.archive.org")
        # id_ returns the original bytes without the Wayback toolbar
        surl = re.sub(r"/web/(\d+)/", r"/web/\1id_/", surl, count=1)
        time.sleep(DELAY)
        rr = session.get(surl, timeout=60)
        if rr.status_code == 200:
            return rr
    except Exception as e:
        print("wayback error", url, e)
    return None


def fetch(url):
    """Return (response_or_None, status, source)."""
    last_err = None
    for attempt in range(2):
        try:
            r = session.get(url, timeout=TIMEOUT, allow_redirects=True)
            if r.status_code == 404:
                wb = wayback(url)
                if wb is not None:
                    return wb, 200, "wayback"
            return r, r.status_code, "live"
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = e
            time.sleep(2)
    wb = wayback(url)
    if wb is not None:
        return wb, 200, "wayback"
    return None, "timeout: %s" % last_err, "none"


def links_from_html(html, page_url):
    soup = BeautifulSoup(html, "lxml")
    base = soup.find("base", href=True)
    base_url = urljoin(page_url, base["href"].strip()) if base else page_url
    out = []
    for tag, attr in (("a", "href"), ("area", "href"), ("link", "href"), ("img", "src"),
                      ("frame", "src"), ("iframe", "src"), ("script", "src")):
        for el in soup.find_all(tag):
            v = el.get(attr)
            if not v:
                continue
            v = v.strip()
            if v.startswith(("mailto:", "javascript:", "#")):
                continue
            out.append(urljoin(base_url, v))
    # css url(...) references
    for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", html):
        out.append(urljoin(base_url, m.group(1).strip()))
    return out


def links_from_css(text, css_url):
    return [urljoin(css_url, m.group(1).strip())
            for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", text)]


def crawl():
    os.makedirs(RAW, exist_ok=True)
    queue = deque(normalize(s) for s in SEEDS)
    seen = set(queue)
    manifest = []
    failures = []
    external = set()
    while queue:
        url = queue.popleft()
        r, status, source = fetch(url)
        time.sleep(DELAY)
        if r is None or status != 200:
            failures.append({"url": url, "status": status})
            print("FAIL", status, url)
            continue
        ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        rel = local_path(url)
        dest = os.path.join(RAW, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(r.content)
        manifest.append({
            "url": url, "path": rel, "content_type": ctype, "bytes": len(r.content),
            "sha256": hashlib.sha256(r.content).hexdigest(), "source": source,
            "last_modified": r.headers.get("Last-Modified"),
        })
        print("OK", len(r.content), rel)
        ext = os.path.splitext(rel)[1].lower()
        found = []
        if "html" in ctype or ext in (".html", ".htm"):
            found = links_from_html(r.content.decode("latin-1"), url)
        elif "css" in ctype or ext == ".css":
            found = links_from_css(r.content.decode("latin-1"), url)
        for link in found:
            if not in_scope(link):
                if urlparse(link).scheme in ("http", "https"):
                    external.add(link)
                continue
            n = normalize(link)
            lext = os.path.splitext(urlparse(n).path)[1].lower()
            if lext in SKIP_EXT:
                continue
            if n not in seen:
                seen.add(n)
                queue.append(n)
    by_path = {}
    for entry in manifest:
        by_path.setdefault(entry["path"], entry)
    manifest = list(by_path.values())
    os.makedirs(PARSED, exist_ok=True)
    with open(os.path.join(ROOT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({
            "source": BASE,
            "mirrored_at": datetime.now(timezone.utc).isoformat(),
            "user_agent": UA,
            "files": sorted(manifest, key=lambda m: m["path"]),
            "failures": failures,
            "external_links_not_followed": sorted(external),
        }, f, indent=2, ensure_ascii=False)
    print("downloaded", len(manifest), "failed", len(failures))
    return manifest, failures


# ---------------------------------------------------------------- parsing

CATEGORIES = ["character", "levels", "equipment", "maps", "guilds", "quirks",
              "quests", "skills", "spells", "other"]


def decode(b):
    for enc in ("utf-8", "latin-1"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("latin-1", "replace")


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def soup_of(path):
    with open(os.path.join(RAW, path), "rb") as f:
        return BeautifulSoup(decode(f.read()), "lxml")


def content_node(soup):
    return soup.find(id="content") or soup.body or soup


def page_title(soup, path):
    node = content_node(soup)
    h2 = node.find(["h2", "h1"]) if node else None
    if h2 and clean(h2.get_text()):
        return clean(h2.get_text())
    if soup.title and clean(soup.title.get_text()):
        return clean(soup.title.get_text())
    return os.path.basename(path)


def summary_of(soup):
    node = content_node(soup)
    for bad in node.find_all(["script", "style"]):
        bad.decompose()
    txt = clean(node.get_text(" "))
    return txt[:240] + ("..." if len(txt) > 240 else "")


def categorize(path, title, text):
    p = path.lower()
    t = (title or "").lower()
    if p.startswith("eqstats/") or p.endswith("character/equipment.html") or "eqs_" in p:
        return "equipment"
    if "levels" in p or "reinctax" in p:
        return "levels"
    if p.startswith("guide/maps/") or "/maps/" in p:
        return "maps"
    if p.startswith("guide/guilds/"):
        return "guilds"
    if "quirk" in p or "quirk" in t:
        return "quirks"
    if "quest" in p or "quest" in t:
        return "quests"
    if "spell" in p or "spell" in t:
        return "spells"
    if "skill" in p or "skill" in t or "bardsong" in p:
        return "skills"
    if p.startswith("guide/character/"):
        return "character"
    return "other"


def pre_blocks(soup):
    node = content_node(soup)
    blocks = []
    for el in node.find_all(["pre"]):
        blocks.append(el.get_text())
    for el in node.find_all(class_="pre"):
        if el.name != "pre":
            blocks.append(el.get_text())
    return blocks


def html_tables(soup):
    out = []
    for tb in content_node(soup).find_all("table"):
        rows = []
        for tr in tb.find_all("tr"):
            cells = [clean(td.get_text(" ")) for td in tr.find_all(["td", "th"])]
            if cells:
                rows.append(cells)
        if rows:
            out.append(rows)
    return out


def num(s):
    s = s.replace(",", "").strip()
    try:
        return int(s)
    except ValueError:
        try:
            return float(s)
        except ValueError:
            return s


def parse_levels():
    path = "guide/character/levels.html"
    if not os.path.exists(os.path.join(RAW, path)):
        return None
    soup = soup_of(path)
    blocks = pre_blocks(soup)
    tables = []
    for b in blocks:
        lines = [l.rstrip() for l in b.splitlines()]
        header = None
        rows = []
        prev = {}
        title = None
        for l in lines:
            if not l.strip().startswith("#"):
                continue
            body = l.strip().strip("#").strip()
            if "|" not in body:
                continue
            cells = [c.strip() for c in body.split("|")]
            if header is None or any(re.search(r"[A-Za-z]", c) for c in cells):
                if rows:
                    tables.append({"columns": header, "rows": rows})
                header = [clean(c).lower().replace(" ", "_") for c in cells]
                rows = []
                prev = {}
                continue
            row = {}
            for i, c in enumerate(cells):
                key = header[i] if i < len(header) else "col%d" % i
                if c in ('" "', "''", '"'):
                    row[key] = prev.get(key)
                    row.setdefault("_repeated_from_previous_row", []).append(key)
                else:
                    row[key] = num(c) if c else None
                prev[key] = row[key]
            rows.append(row)
        if header and rows:
            tables.append({"columns": header, "rows": rows})
    text = clean(content_node(soup).get_text(" "))
    m = re.search(r"Player Level Formula\s*(.*?)\s*Player Level Costs", text)
    formula = m.group(1) if m else None
    notes = []
    node = content_node(soup)
    for p in node.find_all("p"):
        if "pre" in (p.get("class") or []):
            continue
        t = clean(p.get_text(" "))
        if t and "Player Level Formula" not in t and t != "Player Level Costs":
            notes.append(t)
    result = {
        "source_url": BASE + "guide/character/levels.html",
        "local_path": "raw/" + path,
        "formula": formula,
        "tables": tables,
        "notes": notes,
        "html_tables": html_tables(soup),
    }
    if tables:
        result["player_level_costs"] = tables[0]["rows"]
        result["level_count"] = len(tables[0]["rows"])
    return result


def _pre_text(soup):
    pre = soup.find("pre")
    if pre is None:
        return ""
    return pre.get_text()


def parse_eqstats():
    """Equipment stats page: ASCII tables drawn with spans inside one <pre>,
    split into slot/type sections by <a id="..."></a> anchors."""
    path = "eqstats/index.html"
    if not os.path.exists(os.path.join(RAW, path)):
        return None
    soup = soup_of(path)
    pre = soup.find("pre")
    if pre is None:
        return None
    updated = soup.find(id="updated")
    sections = []
    history = {}
    current = None
    header = None
    last_item = None
    # iterate anchors and text lines in order
    marker = "\x00"
    for a in pre.find_all("a", id=True):
        a.insert_before(marker + "SECTION:" + a["id"] + marker)
    text = pre.get_text()
    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        m = re.search(marker + r"SECTION:([^\x00]+)" + marker, line)
        if m:
            sid = m.group(1)
            line = re.sub(marker + r"SECTION:[^\x00]+" + marker, "", line)
            if sid == "top":
                continue
            current = {"anchor": sid, "title": None, "columns": None, "items": []}
            if sid in ("changes", "additions", "removed"):
                history[sid] = []
                current = None
                history_key = sid
            else:
                sections.append(current)
                history_key = None
            header = None
            last_item = None
            if not line.strip():
                continue
        s_ = line.strip()
        if not s_:
            continue
        if current is None:
            if "history_key" in locals() and history_key and "back to top" not in s_:
                mm = re.match(r"(\d\d/\d\d/\d\d):\s*(.*)", s_)
                history[history_key].append({"date": mm.group(1), "text": mm.group(2)} if mm else {"date": None, "text": s_})
            elif "back to top" in s_ and "history_key" in locals() and history_key:
                pass
            continue
        if "back to top" in s_:
            current["title"] = clean(s_.split("\u2191")[0])
            continue
        if set(s_) <= set("#|"):
            continue
        if not (s_.startswith("#") and s_.endswith("#")):
            continue
        body = s_[1:-1]
        cells = [c.strip() for c in body.split("|")]
        if header is None and cells and cells[0].lower() == "name":
            header = [re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_") or "col%d" % i for i, c in enumerate(cells)]
            current["columns"] = cells
            continue
        if header is None:
            header = ["col%d" % i for i in range(len(cells))]
        if not cells[0] or (len(cells) == 1 and cells[0].startswith("(")):
            # continuation row: guild specific variant of the item above
            if last_item is not None:
                last_item.setdefault("variants", []).append(
                    {"variant": " | ".join(v for v in cells if v)})
            continue
        item = {header[i] if i < len(header) else "col%d" % i: v for i, v in enumerate(cells)}
        current["items"].append(item)
        last_item = item
    total = sum(len(sec["items"]) for sec in sections)
    variants = sum(len(it.get("variants", [])) for sec in sections for it in sec["items"])
    return {
        "source_url": BASE + "eqstats/",
        "local_path": "raw/" + path,
        "last_updated": clean(updated.get_text()) if updated else None,
        "section_count": len(sections),
        "item_rows": total,
        "variant_rows": variants,
        "sections": sections,
        "history": history,
    }


def parse_dm_equipment():
    path = "dm/eqs_daran.txt"
    if not os.path.exists(os.path.join(RAW, path)):
        return None
    with open(os.path.join(RAW, path), "rb") as f:
        txt = decode(f.read())
    sets = []
    cur = None
    for line in txt.splitlines():
        s_ = line.strip()
        m = re.match(r"#\s+([A-Z][A-Z '\-]+?)\s+#$", s_)
        if m and set(s_) != set("#"):
            cur = {"set": m.group(1).strip(), "pieces": []}
            sets.append(cur)
            continue
        if cur and s_.startswith("#") and "|" in s_:
            inner = s_[1:]
            extra = None
            if "#" in inner:
                inner, extra = inner.split("#", 1)
                extra = extra.strip() or None
            cells = [c.strip() for c in inner.split("|")]
            if len(cells) >= 2 and cells[0]:
                cur["pieces"].append({"slot": cells[0], "item": cells[1], "stats": cells[2] if len(cells) > 2 else None,
                                      "extra": extra})
    return {"source_url": BASE + "dm/eqs_daran.txt", "local_path": "raw/" + path,
            "first_line": clean(txt.splitlines()[0]) if txt.splitlines() else None,
            "set_count": len(sets), "sets": sets, "text": txt}


def parse_monsters():
    path = "monsters/index.html"
    if not os.path.exists(os.path.join(RAW, path)):
        return None
    soup = soup_of(path)
    sections = []
    current = None
    body = soup.body or soup
    updated = soup.find(id="updated")
    for el in body.descendants:
        if getattr(el, "name", None) == "a" and (el.get("id") or (el.get("name") and not el.get("href"))):
            aid = el.get("id") or el.get("name")
            if aid == "top":
                continue
            current = {"anchor": aid, "tables": []}
            sections.append(current)
        elif getattr(el, "name", None) == "table":
            rows = []
            for tr in el.find_all("tr"):
                cells = [clean(td.get_text(" ")) for td in tr.find_all(["td", "th"])]
                if cells:
                    rows.append(cells)
            if not rows:
                continue
            if current is None:
                current = {"anchor": None, "tables": []}
                sections.append(current)
            header = rows[0]
            keys = [re.sub(r"[^a-z0-9]+", "_", h.lower()).strip("_") or "col%d" % i for i, h in enumerate(header)]
            items = [{keys[i] if i < len(keys) else "col%d" % i: v for i, v in enumerate(r)}
                     for r in rows[1:] if r != header]
            current["tables"].append({"columns": header, "items": items})
    total = sum(len(t["items"]) for sct in sections for t in sct["tables"])
    return {"source_url": BASE + "monsters/", "local_path": "raw/" + path,
            "last_updated": clean(updated.get_text()) if updated else None,
            "section_count": len(sections), "monster_rows": total, "sections": sections}


def parse_quests():
    """guide/general/quests.html: one block per quest with status, worth, reward, start, description, note."""
    path = "guide/general/quests.html"
    if not os.path.exists(os.path.join(RAW, path)):
        return []
    soup = soup_of(path)
    out = []
    for a in soup.find_all("a", attrs={"name": True}):
        p_ = a.find_next_sibling("p")
        if p_ is None:
            continue
        name = p_.find("span", class_="section")
        if name is None:
            continue
        q = {"anchor": a["name"], "name": clean(name.get_text(" "))}
        label = ""
        for node in p_.children:
            if getattr(node, "name", None) == "span" and "notes" in (node.get("class") or []):
                key = clean(label).rstrip(":").strip().lower()
                key = re.sub(r"[^a-z]+", "_", key).strip("_")
                val = clean(node.get_text(" "))
                if key in q and key != "name":
                    q[key] = q[key] + " " + val
                else:
                    q[key] = val
                label = ""
            elif getattr(node, "name", None) == "br":
                label = ""
            elif getattr(node, "name", None) == "span":
                continue
            else:
                label += str(node)
        st = q.get("status_type")
        if st:
            q["status"] = clean(st.split("-")[0]) if "-" in st else st
            q["type"] = clean(st.split("-", 1)[1]) if "-" in st else None
        q["source_url"] = BASE + path + "#" + a["name"]
        out.append(q)
    return out


def find_quirk_mentions():
    hits = []
    for dirpath, _, files in os.walk(RAW):
        for fn in files:
            fp = os.path.join(dirpath, fn)
            if os.path.splitext(fn)[1].lower() not in (".html", ".htm", ".txt"):
                continue
            with open(fp, "rb") as f:
                raw = decode(f.read())
            txt = BeautifulSoup(raw, "lxml").get_text("\n") if fn.lower().endswith((".html", ".htm")) else raw
            for line in txt.splitlines():
                if re.search(r"quirk", line, re.I):
                    hits.append({"local_path": "raw/" + os.path.relpath(fp, RAW), "line": clean(line)})
    return hits


def write_json(name, data):
    os.makedirs(PARSED, exist_ok=True)
    with open(os.path.join(PARSED, name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def parse_all():
    with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    files = manifest["files"]
    pages = []
    cats = {c: [] for c in CATEGORIES}
    guilds = {}
    maps = {}
    quests = []
    quirks = []
    skills = []
    spells = []
    character = []
    text_files = []
    images = []
    for m in files:
        rel = m["path"]
        ext = os.path.splitext(rel)[1].lower()
        entry = {"url": m["url"], "local_path": "raw/" + rel, "bytes": m["bytes"]}
        if ext in (".html", ".htm") or "html" in m["content_type"]:
            soup = soup_of(rel)
            title = page_title(soup, rel)
            summ = summary_of(soup_of(rel))
            cat = categorize(rel, title, summ)
            entry.update({"title": title, "category": cat, "summary": summ, "type": "html"})
            blocks = pre_blocks(soup_of(rel))
            if blocks:
                entry["preformatted_blocks"] = len(blocks)
            tabs = html_tables(soup_of(rel))
            if tabs:
                entry["html_tables"] = len(tabs)
            cats[cat].append(rel)
            if rel.startswith("guide/guilds/"):
                parts = rel.split("/")
                g = parts[2] if len(parts) > 3 else "_index"
                guilds.setdefault(g, []).append({
                    "title": title, "url": m["url"], "local_path": "raw/" + rel,
                    "text": clean(content_node(soup_of(rel)).get_text(" ")),
                    "preformatted": [b.strip("\n") for b in blocks],
                    "tables": tabs,
                })
            if rel.startswith("guide/maps/"):
                parts = rel.split("/")
                island = parts[2] if len(parts) > 3 else "_index"
                maps.setdefault(island, []).append({
                    "title": title, "url": m["url"], "local_path": "raw/" + rel,
                    "ascii_maps": [b.strip("\n") for b in blocks],
                    "text": clean(content_node(soup_of(rel)).get_text(" ")),
                })
            if cat == "quests" or "quest" in summ.lower():
                quests.append({"title": title, "url": m["url"], "local_path": "raw/" + rel,
                               "category": cat,
                               "text": clean(content_node(soup_of(rel)).get_text(" ")),
                               "preformatted": [b.strip("\n") for b in blocks]})
            if "quirk" in (title + " " + summ).lower():
                quirks.append({"title": title, "url": m["url"], "local_path": "raw/" + rel})
            if cat == "character":
                character.append({"title": title, "url": m["url"], "local_path": "raw/" + rel,
                                  "text": clean(content_node(soup_of(rel)).get_text(" ")),
                                  "preformatted": [b.strip("\n") for b in blocks],
                                  "tables": tabs})
        elif ext == ".txt":
            with open(os.path.join(RAW, rel), "rb") as f:
                txt = decode(f.read())
            first = next((clean(l) for l in txt.splitlines() if clean(l)), os.path.basename(rel))
            cat = categorize(rel, first, txt[:500])
            entry.update({"title": first[:120], "category": cat, "summary": clean(txt)[:240], "type": "text"})
            cats[cat].append(rel)
            text_files.append({"title": first[:120], "url": m["url"], "local_path": "raw/" + rel,
                               "category": cat, "text": txt})
            if "quest" in (rel + txt[:2000]).lower():
                quests.append({"title": first[:120], "url": m["url"], "local_path": "raw/" + rel,
                               "category": cat, "text": txt})
        elif ext in (".gif", ".jpg", ".jpeg", ".png", ".bmp", ".svg"):
            entry.update({"title": os.path.basename(rel), "category": "maps" if "/maps/" in rel else "other", "type": "image"})
            cats[entry["category"]].append(rel)
            images.append(entry)
        else:
            entry.update({"title": os.path.basename(rel), "category": "other", "type": ext.lstrip(".") or "file"})
            cats["other"].append(rel)
        pages.append(entry)

    levels = parse_levels()
    if levels:
        write_json("levels.json", levels)
    eq = parse_eqstats()
    guide_eq = "guide/character/equipment.html"
    equipment = {"eqstats": eq}
    if os.path.exists(os.path.join(RAW, guide_eq)):
        s = soup_of(guide_eq)
        equipment["guide_equipment_page"] = {
            "source_url": BASE + guide_eq, "local_path": "raw/" + guide_eq,
            "text": clean(content_node(s).get_text(" ")),
            "preformatted": [b.strip("\n") for b in pre_blocks(s)],
            "tables": html_tables(s),
        }
    dm_eq = parse_dm_equipment()
    if dm_eq:
        equipment["daran_equipment_sets"] = dm_eq
    if eq or len(equipment) > 1:
        write_json("equipment.json", equipment)
    mon = parse_monsters()
    if mon:
        write_json("monsters.json", mon)
    write_json("guilds.json", {"guild_count": len([g for g in guilds if g != "_index"]),
                               "guilds": guilds})
    write_json("maps.json", {"island_count": len([g for g in maps if g != "_index"]),
                             "ascii_map_pages": sum(1 for v in maps.values() for x in v if x["ascii_maps"]),
                             "islands": maps})
    quest_list = parse_quests()
    write_json("quests.json", {"source_url": BASE + "guide/general/quests.html",
                               "quest_count": len(quest_list), "quests": quest_list,
                               "pages_mentioning_quests": quests,
                               "count": len(quests), "pages": quests})
    quirk_hits = find_quirk_mentions()
    quirk_eq = []
    if eq:
        for sec in eq["sections"]:
            for it in sec["items"]:
                if any(re.fullmatch(r"quirks?", str(v).strip(), re.I) for v in it.values()):
                    quirk_eq.append(dict(it, slot_section=sec["title"]))
    write_json("quirks.json", {"count": len(quirks), "pages": quirks,
                               "quirk_reward_equipment": quirk_eq,
                               "mentions": quirk_hits,
                               "note": None if quirks else "The mirrored site has no page or section titled quirks. On this site 'Quirk' appears only as an equipment source (the NPC or reward named Quirk) in the equipment stats."})
    write_json("character.json", {"count": len(character), "pages": character})
    write_json("text_files.json", {"count": len(text_files), "files": text_files})

    index = {
        "source": BASE,
        "mirrored_at": manifest.get("mirrored_at"),
        "parsed_at": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "files_mirrored": len(files),
            "html_pages": sum(1 for p in pages if p.get("type") == "html"),
            "text_files": sum(1 for p in pages if p.get("type") == "text"),
            "images": len(images),
            "failed": len(manifest.get("failures", [])),
            "by_category": {c: len(v) for c, v in cats.items()},
        },
        "parsed_files": sorted(os.listdir(PARSED)),
        "categories": {c: sorted(v) for c, v in cats.items()},
        "pages": sorted(pages, key=lambda p: p["local_path"]),
        "failures": manifest.get("failures", []),
        "external_links_not_followed": manifest.get("external_links_not_followed", []),
    }
    write_json("index.json", index)
    print(json.dumps(index["counts"], indent=1))
    return index


if __name__ == "__main__":
    if "--parse" not in sys.argv:
        crawl()
    parse_all()
