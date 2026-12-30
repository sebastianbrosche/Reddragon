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
    const id = env.HOLM_RELAY.idFromName("main");
    const stub = env.HOLM_RELAY.get(id);
    return stub.fetch(request);
  },
};
