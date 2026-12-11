// igamingdeveloper.com edge worker
//  1. apex -> www (canonical host, 301)
//  2. POST /api/lead -> emails the contact-form brief via Resend (needs RESEND_API_KEY + LEAD_TO secrets/vars).
//     Without them it answers 503 and the page falls back to a pre-filled WhatsApp message, so no lead is lost.
//  3. everything else -> static assets

const hits = new Map();
const limited = (ip) => {
  const now = Date.now(), r = (hits.get(ip) || []).filter((t) => now - t < 600000);
  r.push(now); hits.set(ip, r); return r.length > 5;
};
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
const esc = (s) => String(s || "").replace(/[<>&"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" }[c]));

async function lead(request, env) {
  const origin = request.headers.get("Origin") || "";
  if (origin && !/^https:\/\/(www\.)?igamingdeveloper\.com$/.test(origin) && !/\.workers\.dev$/.test(new URL(origin).hostname)) return json({ ok: false }, 403);
  let b; try { b = await request.json(); } catch { return json({ ok: false, error: "bad json" }, 400); }
  if (b.website) return json({ ok: true }); // honeypot
  const name = String(b.name || "").trim().slice(0, 120), email = String(b.email || "").trim().slice(0, 160);
  if (!name || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json({ ok: false, error: "name and valid email required" }, 400);
  const ip = request.headers.get("cf-connecting-ip") || "x";
  if (limited(ip)) return json({ ok: false, error: "too many requests" }, 429);
  if (!env.RESEND_API_KEY || !env.LEAD_TO) return json({ ok: false, fallback: "whatsapp" }, 503);
  const f = (k) => String(b[k] || "N/A").slice(0, 600);
  const rows = [["Name", name], ["Email", email], ["Company", f("company")], ["Building", f("product")], ["Budget", f("budget")], ["Message", f("message")], ["Page", f("page")]];
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({
      from: env.LEAD_FROM || "iGamingDeveloper Leads <onboarding@resend.dev>",
      to: env.LEAD_TO.split(",").map((s) => s.trim()),
      reply_to: email,
      subject: "New project brief — " + name + (b.company ? " (" + String(b.company).slice(0, 60) + ")" : ""),
      text: rows.map(([k, v]) => k + ": " + v).join("\n"),
      html: "<table style='font-family:sans-serif;font-size:14px'>" + rows.map(([k, v]) => "<tr><td style='padding:4px 12px 4px 0;color:#666'>" + k + "</td><td>" + esc(v) + "</td></tr>").join("") + "</table>",
    }),
  });
  if (!res.ok) { console.error("resend", res.status, await res.text()); return json({ ok: false, fallback: "whatsapp" }, 502); }
  return json({ ok: true });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname === "igamingdeveloper.com") {
      url.hostname = "www.igamingdeveloper.com";
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname === "/api/lead") return request.method === "POST" ? lead(request, env) : json({ ok: false }, 405);
    return env.ASSETS.fetch(request);
  },
};
