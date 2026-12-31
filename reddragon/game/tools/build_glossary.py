#!/usr/bin/env python3
"""Build the offline HOLM dictionary from local source files. Never uses the network.

Usage:
  python tools/build_glossary.py WORDNET_DIR SIMPLE_WIKTIONARY.jsonl.gz

Simple English Wiktionary (CC BY-SA 4.0) supplies plain learner definitions.
Princeton WordNet 3.0 supplies broader coverage.
"""
import base64
import lzma
import collections
import pickle
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "world" / "glossary_data" / "english.sqlite.gz"
POS = {
    "n": "noun", "v": "verb", "a": "adjective", "r": "adverb",
    "noun": "noun", "verb": "verb", "adj": "adjective", "adv": "adverb",
    "name": "proper noun", "prep": "preposition", "pron": "pronoun",
    "det": "determiner", "conj": "conjunction", "intj": "interjection",
    "phrase": "phrase", "abbrev": "abbreviation", "contraction": "contraction",
    "article": "article", "num": "number", "particle": "particle",
}
VALID = re.compile(r"[a-z][a-z' -]{0,48}")
FORM = re.compile(
    r"^(?:(?:the |a )?(?:simple )?(?:plural|past|present|third[- ]person|singular|"
    r"comparative|superlative|alternative|inflected|archaic|obsolete|misspelling|"
    r"spelling|contraction of|form)\b.*?\bof\s+)(.+)$", re.I)
SKIP_TAGS = {"obsolete", "archaic", "vulgar", "offensive", "slur"}


def clean(s):
    s = re.sub(r"\s*[\u2013\u2014]\s*", ", ", str(s))
    s = s.replace("|", "/").replace("_", " ")
    return " ".join(s.split())


def sentence(s):
    s = clean(s).strip(" ;,")
    if not s:
        return ""
    s = s[0].upper() + s[1:]
    if s[-1] not in ".!?" and not (len(s) > 1 and s[-1] in "\"’”" and s[-2] in ".!?"):
        s += "."
    return s


def shorten(s, limit=190):
    s = clean(s)
    if len(s) <= limit:
        return sentence(s)
    parts = re.split(r";\s+|(?<=[.!?])\s+", s)
    acc = ""
    for p in parts:
        nxt = (acc + "; " + p) if acc else p
        if len(nxt) > limit:
            break
        acc = nxt
    if acc:
        return sentence(acc)
    t = re.sub(r"\s*\([^)]*\)", "", s)
    if len(t) <= limit:
        return sentence(t)
    for p in parts[1:]:
        if 15 <= len(p) <= limit:
            return sentence(p)
    idx = t.rfind(", ", 30, limit)
    if idx > 0:
        return sentence(t[:idx])
    return sentence(t)


SUBJECTS = {
 "i","you","he","she","it","we","they","this","that","these","those","there","the","a","an",
 "my","our","your","his","her","their","its","some","many","no","all","every","everybody",
 "everyone","someone","somebody","nobody","nothing","please","don't","do","did","is","are",
 "was","were","can","could","will","would","what","where","when","why","who","how","let's",
 "he's","she's","it's","they're","we're","i'm","i've","don't","come","go","take","give",
 "look","stop","put","turn","get","keep","let","be","never","always","most","several","one",
}

def pick_example(examples):
    good = []
    for raw in examples:
        e = re.split(r"\s*[\u2014]\s*", str(raw))[0]
        e = clean(e).strip()
        if not e or len(e) > 170 or len(e.split()) < 3 or "..." in e or "…" in e:
            continue
        tokens = e.lower().split()
        punct = e[-1:] in (".", "!", "?", '"', "”")
        if not punct:
            first = tokens[0].strip(",")
            if len(tokens) < 4 or first not in SUBJECTS:
                continue
        if tokens[0] in ("and", "but", "or"):
            continue
        if re.search(r"wiktionary|wikipedia|[{}]", e, re.I):
            continue
        good.append(e)
    if not good:
        return ""
    full = [e for e in good if e[-1:] in (".", "!", "?")]
    return sentence((full or good)[0])


def read_wordnet(root):
    data = {}
    for ext, p in [("noun", "n"), ("verb", "v"), ("adj", "a"), ("adv", "r")]:
        for line in (root / ("data." + ext)).open(encoding="utf8"):
            if line.startswith("  "):
                continue
            left, _, gloss = line.partition(" | ")
            f = left.split()
            off = f[0]
            n = int(f[3], 16)
            words = []
            for i in range(n):
                w = re.sub(r"\([a-z]+\)$", "", f[4 + 2 * i]).replace("_", " ")
                words.append(w)
            pos = 4 + 2 * n
            pc = int(f[pos])
            pos += 1
            parents = []
            for _ in range(pc):
                sym, target, tp = f[pos], f[pos + 1], f[pos + 2]
                if sym in ("@", "@i"):
                    parents.append((tp, target))
                pos += 4
            frames = []
            if p == "v":
                fc = int(f[pos])
                pos += 1
                for _ in range(fc):
                    frames.append(int(f[pos + 1]))
                    pos += 3
            q = gloss.find(';"')
            if q < 0:
                q = gloss.find('; "')
            if q >= 0:
                definition, extext = gloss[:q], gloss[q:]
            elif gloss.startswith('"'):
                definition, extext = "", gloss
            else:
                definition, extext = gloss.strip(), ""
            examples = re.findall(r'"([^"]+)"', extext)
            data[(p, off)] = dict(words=words, definition=definition, examples=examples,
                                  parents=parents, frames=frames, kind=f[2])

    counts = collections.defaultdict(int)
    for line in (root / "index.sense").open(encoding="utf8"):
        key, off, _, count = line.split()
        lemma, rest = key.rsplit("%", 1)
        ss = rest[0]
        p = {"1": "n", "2": "v", "3": "a", "4": "r", "5": "a"}.get(ss)
        if p:
            counts[(lemma.split("(")[0], p, off)] += int(count)

    best = {}
    for ext, p in [("noun", "n"), ("verb", "v"), ("adj", "a"), ("adv", "r")]:
        for line in (root / ("index." + ext)).open(encoding="utf8"):
            if line.startswith("  "):
                continue
            f = line.split()
            lemma = f[0].replace("_", " ")
            if not VALID.fullmatch(lemma):
                continue
            pc = int(f[3])
            offsets = f[6 + pc:6 + pc + int(f[2])]
            for rank, off in enumerate(offsets[:3]):
                d = data.get((p, off))
                if not d or not d["definition"]:
                    continue
                cnt = counts.get((f[0], p, off), 0)
                # Prefer commonly used senses, and senses that come with an example.
                score = (1 if cnt else 0, cnt, -rank, 1 if pick_example(d["examples"]) else 0)
                if lemma not in best or score > best[lemma][0]:
                    best[lemma] = (score, p, d)

    aliases = collections.defaultdict(list)
    for ext in ("noun", "verb", "adj", "adv"):
        for line in (root / (ext + ".exc")).open(encoding="utf8"):
            f = line.split()
            if len(f) >= 2:
                form = f[0].replace("_", " ")
                for base in f[1:]:
                    b = base.replace("_", " ")
                    if b not in aliases[form]:
                        aliases[form].append(b)

    entries = {}
    for lemma, (score, p, d) in best.items():
        display = next((w for w in d["words"] if w.lower() == lemma), lemma)
        pos = POS[p]
        if pos == "noun" and display[:1].isupper() and lemma != "i":
            pos = "proper noun"
        entries[lemma] = dict(word=display if pos == "proper noun" else lemma, pos=pos,
                              meaning=shorten(d["definition"]), example=pick_example(d["examples"]),
                              source="wordnet", freq=score[1], wn=d)
    return entries, aliases, data


def form_targets(s):
    targets = []
    for k in ("form_of", "alt_of"):
        for t in s.get(k, []) or []:
            w = t.get("word") if isinstance(t, dict) else str(t)
            if w:
                targets.append(w.lower())
    if targets:
        return targets
    g = (s.get("glosses") or [""])[-1]
    m = FORM.match(g)
    if m:
        t = m.group(1).strip().split(";")[0].split(",")[0].strip().strip(".")
        t = re.sub(r"\s*\(.*", "", t).strip('"').lower()
        if VALID.fullmatch(t):
            return [t]
    return []


def read_simple(path, wn, aliases):
    records = collections.defaultdict(list)
    forms = collections.defaultdict(list)
    with gzip.open(path, "rt", encoding="utf8") as fh:
        for line in fh:
            d = json.loads(line)
            if d.get("lang_code") != "en" or d.get("pos") not in POS:
                continue
            word = d.get("word", "")
            key = word.lower().replace("’", "'")
            if not VALID.fullmatch(key):
                continue
            pos = POS[d["pos"]]
            if key == "i" and pos != "pronoun":
                continue
            tags = set()
            local_forms = []
            for f in d.get("forms", []):
                fw = f.get("form", "").lower().replace("’", "'")
                ft = f.get("tags", []) or []
                local_forms.append((fw, ft))
                if fw != key and VALID.fullmatch(fw) and set(ft) & {
                    "plural", "past", "participle", "third-person", "comparative", "superlative"
                }:
                    if key not in aliases[fw]:
                        aliases[fw].append(key)
            for f in d.get("forms", []):
                tags.update(f.get("tags", []) or [])
                tags.update(f.get("raw_tags", []) or [])
            forms[key].extend(local_forms)
            for rank, s in enumerate(d.get("senses", [])):
                glosses = s.get("glosses") or []
                if not glosses:
                    continue
                targets = form_targets(s)
                st = set(s.get("tags", []) or [])
                if targets:
                    for t in targets:
                        if t != key and VALID.fullmatch(t) and t not in aliases[key]:
                            aliases[key].append(t)
                    continue
                if st & SKIP_TAGS:
                    continue
                meaning = glosses[-1] if len(glosses) > 1 and len(glosses[-1]) > 20 else glosses[0]
                meaning = clean(meaning).lstrip(":;, ")
                if not meaning or re.search(
                    r"needs someone to|this short (?:section|entry)|Template:|[{}]|"
                    r"help Wiktionary|no definition|definition is missing", meaning, re.I
                ):
                    continue
                ex = pick_example([e.get("text", "") for e in s.get("examples", []) if e.get("text")])
                w = wn.get(key)
                match = bool(w and w["pos"] == pos)
                score = (1 if match else 0, pos not in ("proper noun", "abbreviation"), -rank)
                records[key].append((score, dict(
                    word=word if pos == "proper noun" or key == "i" else key,
                    pos=pos, meaning=shorten(meaning), example=ex, source="wiktionary",
                    freq=w["freq"] if w else 0,
                    transitive=any(str(x).lower() in ("transitive", "transitive verbs", "transitive & intransitive")
                                   for x in (s.get("raw_tags", []) + s.get("tags", []) + s.get("categories", []))),
                    intransitive=any("ntransitive" in str(x) for x in
                                     (s.get("raw_tags", []) + s.get("tags", []) + s.get("categories", []))),
                    uncountable=("uncountable" in tags or "Uncountable" in tags or "non-count" in tags)
                    and not ({"countable", "Countable", "count"} & tags),
                )))
    out = {}
    for key, recs in records.items():
        w = wn.get(key)
        same = [r[1] for r in recs if w and r[1]["pos"] == w["pos"]]
        group = same or [r[1] for r in recs if r[1]["pos"] not in ("proper noun", "abbreviation")] or [recs[0][1]]
        first = group[0]
        # Prefer a nearby sense with a real example when the first sense has none.
        chosen = first
        if not first["example"]:
            for alt in group[1:2]:
                if alt["example"] and alt["pos"] == first["pos"]:
                    chosen = alt
        if w:
            chosen = dict(chosen)
            if w["pos"] == chosen["pos"]:
                chosen["wn"] = w.get("wn") or {}
        out[key] = chosen
    return out, forms


def main():
    wn, aliases, data = read_wordnet(Path(sys.argv[1]))
    simple, forms = read_simple(sys.argv[2], wn, aliases)
    entries = dict(wn)
    for key, e in simple.items():
        w = wn.get(key)
        if not e["example"] and w and w["pos"] == e["pos"]:
            # Use a WordNet example only when the two meanings are reasonably close.
            a = set(re.findall(r"[a-z]{4,}", e["meaning"].lower()))
            b = set(re.findall(r"[a-z]{4,}", w["meaning"].lower()))
            if a & b:
                e["example"] = w["example"]
        entries[key] = e

    # Resolve standalone inflected forms to their base word when possible.
    # Index real example sentences from both dictionaries and the game's room descriptions.
    corpus = collections.defaultdict(str)
    reverse = collections.defaultdict(set)
    for form, bases in aliases.items():
        for base in bases:
            reverse[base].add(form)

    def add_corpus(text):
        text = clean(text)
        for sent in re.split(r"(?<=[.!?])\s+", text):
            sent = sent.strip()
            if not (5 <= len(sent.split()) <= 20) or len(sent) > 140:
                continue
            if not sent[:1].isupper() or sent[-1:] not in (".", "!", "?"):
                continue
            if re.search(r"[%{}<>=#\[\]\\/0-9]", sent):
                continue
            if re.match(r"(And|But|Or|Then|Which|Because)\b", sent):
                pass
            for tok in set(re.findall(r"[a-z]+(?:'[a-z]+)?", sent.lower())):
                old = corpus.get(tok)
                if old is None or len(sent) < len(old):
                    corpus[tok] = sent

    for d in data.values():
        for ex in d["examples"]:
            picked = pick_example([ex])
            if picked:
                add_corpus(picked)

    # Read room descriptions only, avoiding private or developer text.
    db = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    if db and db.exists():
        c = sqlite3.connect("file:" + str(db) + "?mode=ro", uri=True)
        rows = c.execute("""
            select distinct a.db_value from typeclasses_attribute a
            join objects_objectdb_db_attributes oa on oa.attribute_id=a.id
            join objects_objectdb o on o.id=oa.objectdb_id
            where a.db_key='desc' and lower(o.db_typeclass_path) like '%room%'
        """)
        for (v,) in rows:
            try:
                # Room descriptions in Evennia are base64 encoded pickle data.
                val = pickle.loads(base64.b64decode(v)) if v else None
            except Exception:
                val = None
            if isinstance(val, str):
                add_corpus(re.sub(r"\|[a-zA-Z]", "", val))
        c.close()

    ip = {}
    try:
        import inflect
        ip["engine"] = inflect.engine()
    except Exception:
        pass

    stats = collections.Counter()
    for key, e in entries.items():
        if e["example"]:
            stats["dictionary example"] += 1
            continue
        if " " not in key and key in corpus:
            e["example"] = corpus[key]
            stats["corpus example"] += 1
            continue
        e["example"] = generated(key, e, forms.get(key, []), ip.get("engine"))
        stats["generated example"] += 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    c = sqlite3.connect(tmp)
    c.executescript("""
        create table entries(key text primary key, word text, pos text, meaning text,
                             example text, source text, freq integer) without rowid;
        create table aliases(form text, base text, rank integer, primary key(form, base)) without rowid;
    """)
    c.executemany("insert into entries values (?,?,?,?,?,?,?)", (
        (k, e["word"], e["pos"], e["meaning"], e["example"], e["source"], e["freq"])
        for k, e in sorted(entries.items())))
    c.executemany("insert into aliases values (?,?,?)", (
        (f, b, i) for f, bs in sorted(aliases.items()) if VALID.fullmatch(f)
        for i, b in enumerate(bs) if b in entries and b != f))
    c.commit()
    c.execute("vacuum")
    c.close()
    packed = tmp.read_bytes()
    packed_tmp = OUT.with_suffix(".gz.tmp")
    with packed_tmp.open("wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, mtime=0, compresslevel=9) as gz:
            gz.write(packed)
    tmp.unlink()
    packed_tmp.replace(OUT)
    # GitHub's text based publishing stores the same database as base64 chunks.
    parts = OUT.parent / "english_parts"
    parts.mkdir(exist_ok=True)
    for old in parts.glob("part*.txt"):
        old.unlink()
    encoded = base64.b64encode(lzma.compress(packed, preset=6)).decode("ascii")
    chunk = 900000
    for i in range(0, len(encoded), chunk):
        piece = encoded[i:i + chunk]
        lines = [piece[j:j + 120] for j in range(0, len(piece), 120)]
        (parts / f"part{i // chunk + 1:02d}.txt").write_text("\n".join(lines) + "\n", encoding="ascii")
    print("entries", len(entries), "simple", len(simple), dict(stats), "bytes", OUT.stat().st_size)



def generated(key, e, forms, engine):
    w = e["word"]
    pos = e["pos"]
    wn = e.get("wn") or {}
    meaning = e["meaning"].rstrip(".")
    h = sum(ord(ch) for ch in key)
    if pos == "proper noun":
        return f"The traveler had heard many stories about {w}."
    if pos == "noun":
        parents = []
        for pp in wn.get("parents", []):
            p = WORDS.get(pp)
            if p:
                parents.extend(p["words"][:1])
        parent = parents[0] if parents else ""
        abstract_end = key.endswith(("tion", "sion", "ness", "ity", "ism", "ment", "ence", "ance"))
        plural = key.endswith("s") and not key.endswith(("ss", "us", "is", "'s"))
        people = {"person", "adult", "worker", "man", "woman", "someone", "human", "expert",
                  "creator", "relative", "leader", "traveler", "traveller", "soldier", "maker"}
        if e.get("uncountable") or abstract_end or parent in {
            "quality", "state", "attribute", "property", "feeling", "abstraction", "condition",
            "emotion", "ability", "process", "relation", "characteristic", "trait", "attitude"
        }:
            return [
                f"The innkeeper started a long conversation about {w}.",
                f"My friend and I talked about {w} while we rested.",
                f"The old book explains {w} in a few simple lines.",
            ][h % 3]
        if plural:
            return f"We talked about {w} beside the fire."
        if parent in people:
            art = engine.a(w).split(" ")[0] if engine else ("an" if w[0].lower() in "aeiou" else "a")
            return f"The village is famous for {art} {w} who lived there long ago."
        art = "an" if w[:1].lower() in "aeiou" else "a"
        if engine:
            try:
                art = engine.a(w).split(" ")[0]
            except Exception:
                pass
        return [
            f"There was a picture of {art} {w} in the old book.",
            f"The traveler told us a story about {art} {w}.",
            f"Have you ever seen {art} {w} before?",
        ][h % 3]
    if pos == "verb":
        frames = set(wn.get("frames", []))
        direct = frames & {8, 9, 10, 11, 14, 15}
        indirect = frames & {2, 3, 4, 12, 13, 22, 23, 26, 27, 28, 29, 31}
        low = meaning.lower()
        # Definitions written as "If you X, ..." allow a useful standalone pattern only rarely.
        if direct and (not e.get("intransitive") or e.get("transitive")):
            person = bool(frames & {8, 9, 11}) and not (frames & {14, 15})
            if person:
                return f"Would you {w} the stranger if you met them?"
            return f"The curious traveler wondered whether to {w} it."
        if indirect or e.get("intransitive"):
            return f"The travelers began to {w} when the rain stopped." if key != "begin" else "We begin at dawn."
        if e.get("transitive"):
            return f"The curious traveler wondered whether to {w} it."
        # Quotation keeps the sentence grammatical for any verb, including phrasal ones.
        return f'In the story, the guide used the verb "{w}" to describe what happened.'
    if pos == "adjective":
        return [
            f"The traveler thought the old castle seemed {w}.",
            f"Everyone agreed that the place was {w}.",
            f"The letter described the stranger as {w}.",
        ][h % 3]
    if pos == "adverb":
        if key.endswith("ly"):
            return f"The traveler answered {w} and walked away."
        return f'The guide said "{w}" while describing the journey.'
    return f'Listen carefully to how the innkeeper uses "{w}".'


WORDS = {}

if __name__ == "__main__":
    _orig = read_wordnet

    def _wrapped(root):
        result = _orig(root)
        WORDS.update(result[2])
        return result

    read_wordnet = _wrapped
    main()
