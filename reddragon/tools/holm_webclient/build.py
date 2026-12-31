import json, re, os

# Rebuild from the existing Worker, preserving the relay implementation.
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cf_worker_holm.js")).read() if os.path.exists(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "cf_worker_holm.js")) else None
here = os.path.dirname(os.path.abspath(__file__))
candidates = [
    os.path.join(here, "..", "cf_worker_holm.js"),
    os.path.join(here, "worker.js"),
]
source = next(p for p in candidates if os.path.isfile(p))
src = open(source).read()
css = open(os.path.join(here, "calm.css")).read()
js = open(os.path.join(here, "calm.js")).read()

def replace_constant(text, name, value):
    pattern = r"^const " + name + r" = .*;$"
    result, count = re.subn(pattern, lambda m: "const " + name + " = " + json.dumps(value) + ";", text, count=1, flags=re.M)
    if count != 1:
        raise SystemExit("Missing constant: " + name)
    return result

import hashlib
version = "20261231-" + hashlib.sha256((css + js).encode()).hexdigest()[:10]
src = replace_constant(src, "HOLM_CALM_VERSION", version)
src = replace_constant(src, "HOLM_CALM_CSS", css)
src = replace_constant(src, "HOLM_CALM_JS", js)
dest = source
open(dest, "w").write(src)
print("built", dest, len(src), version)
