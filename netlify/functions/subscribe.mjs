// Newsletter signup: the website's email forms POST {email, fname, hp} here.
// We add the person to the GateCity Buckhead Mailchimp audience through the API
// (no Mailchimp captcha page), so the browser always lands on /thanks, where the
// Google Ads "Email signup" conversion fires. Bot protection: a hidden honeypot field,
// a minimum time on page before submit, and a check that the email's domain can
// actually receive mail (MX record). No confirmation email (Hazen, Nov 11): new contacts
// are subscribed right away. Existing contacts keep their status. Tagged "Website".
// Every website signup gets the "GCB Weekly" and "Widest Audience" tags (Hazen, Nov 11)
// so sends to those two reach everyone who signed up on the site.
// Needs MAILCHIMP_API_KEY in Netlify.
import { createHash } from "node:crypto";
import { resolveMx } from "node:dns/promises";
const MC_LIST = process.env.MAILCHIMP_LIST_ID || "cdb1521460";
// Offers with their own Mailchimp tag. The daily offer also enrolls them in our own seven-day sender (Supabase prayer7_enroll, edge function send-series); the PDF offer queues one email with the PDF link (prayer7_pdf_enroll).
const SB = "https://egccpqcdpmvkkgdunpuc.supabase.co", SB_KEY = "sb_publishable_THG77diuxLtHQ_BpN2SvVw_Z2w9XHda";
const OFFERS = { "prayer7-daily": "7 Days of Prayer - Daily", "prayer7-pdf": "7 Days of Prayer - PDF" };
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json" } });

export default async (req) => {
  if (req.method !== "POST") return json({ error: "method" }, 405);
  let b; try { b = await req.json(); } catch { return json({ error: "bad request" }, 400); }
  if (b.hp) return json({ ok: true }); // honeypot filled: pretend success, do nothing
  if (typeof b.t === "number" && b.t < 3000) return json({ ok: true }); // submitted under 3s after load: a bot
  const email = String(b.email || "").trim();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email) || email.length > 200) return json({ error: "Please enter a valid email address." }, 400);
  const mx = await resolveMx(email.split("@")[1]).catch(() => []);
  if (!mx.length) return json({ error: "That email address doesn't look right. Please check it and try again." }, 400);
  const key = process.env.MAILCHIMP_API_KEY;
  if (!key) return json({ error: "not configured" }, 503);
  const dc = key.split("-")[1] || "us3";
  const base = `https://${dc}.api.mailchimp.com/3.0/lists/${MC_LIST}/members/${createHash("md5").update(email.toLowerCase()).digest("hex")}`;
  const headers = { Authorization: "Basic " + Buffer.from("gcb:" + key).toString("base64"), "Content-Type": "application/json" };
  const merge = {}; if (b.fname) merge.FNAME = String(b.fname).slice(0, 60);
  const r = await fetch(base, { method: "PUT", headers, body: JSON.stringify({ email_address: email, status_if_new: "subscribed", merge_fields: merge }) });
  if (!r.ok) { const t = await r.json().catch(() => ({})); return json({ error: t.detail || "signup failed" }, 502); }
  const t = await fetch(base + "/tags", { method: "POST", headers, body: JSON.stringify({ tags: ["Website", "GCB Weekly", "Widest Audience", ...(Object.hasOwn(OFFERS, b.offer) ? [OFFERS[b.offer]] : [])].map((name) => ({ name, status: "active" })) }) }).catch(() => null);
  if (b.offer === "prayer7-daily") {
    const e = await fetch(`${SB}/rest/v1/rpc/prayer7_enroll`, { method: "POST", headers: { apikey: SB_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ p_email: email, p_first: merge.FNAME || null }) }).then((x) => (x.ok ? x.json() : null)).catch(() => null);
    if (e !== "ok") return json({ error: "enroll failed" }, 502);
  }
  // Copy of the PDF by email (Hazen, Dec 24, 2026). If this fails they still download it on the next page.
  if (b.offer === "prayer7-pdf") {
    const e = await fetch(`${SB}/rest/v1/rpc/prayer7_pdf_enroll`, { method: "POST", headers: { apikey: SB_KEY, "Content-Type": "application/json" }, body: JSON.stringify({ p_email: email, p_first: merge.FNAME || null }) }).then((x) => (x.ok ? x.json() : null)).catch(() => null);
    if (e !== "ok") console.error("prayer7-pdf enroll failed", e);
  }
  const m = await r.json().catch(() => ({}));
  return json({ ok: true, list: MC_LIST, status: m.status || null, tags: t ? t.status : 0 });
};
export const config = { path: "/api/subscribe" };
