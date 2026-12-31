import json
src=open('/workspace/reddragon/tools/cf_worker_holm.js').read()
css=open('calm.css').read(); js=open('calm.js').read()
helpers = '''
// HOLM calm client assets (work mode, panic key, font size, unread tab count).
// Served by this Worker and injected into the webclient HTML page.
const HOLM_CALM_VERSION = "20261231-calm3";
const HOLM_CALM_CSS = %s;
const HOLM_CALM_JS = %s;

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
    '<script src="/_holm/calm.js?v=' + HOLM_CALM_VERSION + '"><\/script>\\n</head>';
  return html.replace("</head>", tag);
}

''' % (json.dumps(css), json.dumps(js))
src = src.replace("export class HolmRelay {", helpers + "export class HolmRelay {", 1)
old='''export default {
  async fetch(request, env) {
    const id = env.HOLM_RELAY.idFromName("main");
    const stub = env.HOLM_RELAY.get(id);
    return stub.fetch(request);
  },
};'''
assert old in src
new='''export default {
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
};'''
src=src.replace(old,new,1)
open('worker.js','w').write(src)
print('built', len(src))
