// Walk with Jesus Assessment: hands a finished assessment to Mailchimp so the full results email goes out
// (Dec 20, 2026, built the same way as the Spiritual Gifts results in ../gifts-results).
// The browser saves the submission in Supabase (rpc wwj_assessment_submit, which returns an id), then
// POSTs {id} here. This function reads the row back (nothing the browser sends is trusted), adds or
// updates the person in the GateCity Buckhead audience with their results in merge fields, then applies
// "walk-with-jesus" (stays on the contact) and "wwj-results-send" (the trigger). The trigger starts the
// Mailchimp flow "Walk with Jesus Assessment: Full Results", which sends the email and removes the trigger
// tag, so a retake gets a fresh email. Merge fields:
//   WWJSTRONG / WWJFOCUS = area names (strongest / focus next)
//   WWJPRAY, WWJWORD, WWJSPIRIT, WWJSERVE, WWJGIVE, WWJREACH = stage 1, 2 or 3 (Taking Root, Growing, Bearing Fruit),
//     used by the email's conditional blocks for the encouragement and next steps
//   WWJBAPT = water baptism answer (new, want, child, done); WWJSMIX = serving mix (in, out, both, want, not)
import { createHash } from "node:crypto";

const SB = "https://egccpqcdpmvkkgdunpuc.supabase.co";
const SB_KEY = "sb_publishable_THG77diuxLtHQ_BpN2SvVw_Z2w9XHda";
const MC_LIST = process.env.MAILCHIMP_LIST_ID || "cdb1521460";
const TAG = "walk-with-jesus";
const TRIGGER = "wwj-results-send";
const AREAS = [["prayer", "Prayer", "WWJPRAY"], ["word", "The Word", "WWJWORD"], ["spirit", "Life in the Spirit", "WWJSPIRIT"],
  ["serve", "Serving", "WWJSERVE"], ["give", "Generosity", "WWJGIVE"], ["reach", "Sharing Your Faith", "WWJREACH"]];
const FIELDS = [["WWJSTRONG", "WWJ: strongest area"], ["WWJFOCUS", "WWJ: focus next"],
  ...AREAS.map(([, n, t]) => [t, `WWJ: ${n} stage`]), ["WWJBAPT", "WWJ: water baptism"], ["WWJSMIX", "WWJ: serving mix"]];
const json = (b, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json", "cache-control": "no-store" } });

async function rpc(fn, body) {
  const r = await fetch(`${SB}/rest/v1/rpc/${fn}`, { method: "POST", headers: { apikey: SB_KEY, "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`supabase ${fn} ${r.status}`);
  const t = await r.text(); return t ? JSON.parse(t) : null;
}

let fieldsReady = false;
async function ensureFields(api, headers) {
  if (fieldsReady) return;
  const r = await fetch(`${api}/merge-fields?count=100&fields=merge_fields.tag`, { headers });
  const have = new Set(((await r.json().catch(() => ({}))).merge_fields || []).map((f) => f.tag));
  for (const [tag, name] of FIELDS) {
    if (have.has(tag)) continue;
    await fetch(`${api}/merge-fields`, { method: "POST", headers, body: JSON.stringify({ tag, name, type: "text", public: false, options: { size: 255 } }) });
  }
  fieldsReady = true;
}

const bapt = (a) => /^New to me/i.test(a) ? "new" : /haven't done yet/i.test(a) ? "want" : /as a child/i.test(a) ? "child" : "done";
const smix = (a) => /within my church/i.test(a) ? "in" : /outside the church/i.test(a) ? "out" : /mix of both/i.test(a) ? "both" : /not serving right now/i.test(a) ? "want" : "not";

export default async (req) => {
  if (req.method !== "POST") return json({ error: "method" }, 405);
  let id; try { ({ id } = await req.json()); } catch { return json({ error: "bad request" }, 400); }
  if (!/^[0-9a-f-]{36}$/i.test(id || "")) return json({ error: "bad id" }, 400);
  const v = await rpc("wwj_assessment_get", { p_id: id }).catch(() => null);
  if (!v || !v.scores) return json({ error: "not found" }, 404);
  const sc = v.scores, stage = (k) => Math.max(0, Math.min(2, Number(sc[k]?.stage ?? 0)));
  const avg = (k) => Number(sc[k]?.avg ?? 0);
  const order = AREAS.map((a) => a[0]).sort((a, b) => avg(b) - avg(a));
  const nameOf = (k) => AREAS.find((a) => a[0] === k)[1];
  const key = process.env.MAILCHIMP_API_KEY;
  if (!key) { await rpc("wwj_assessment_mark", { p_id: id, p_status: "failed", p_detail: "MAILCHIMP_API_KEY missing" }).catch(() => {}); return json({ error: "not configured" }, 503); }
  const dc = key.split("-")[1] || "us3";
  const api = `https://${dc}.api.mailchimp.com/3.0/lists/${MC_LIST}`;
  const member = `${api}/members/${createHash("md5").update(v.email.toLowerCase()).digest("hex")}`;
  const headers = { Authorization: "Basic " + Buffer.from("gcb:" + key).toString("base64"), "Content-Type": "application/json" };
  try {
    await ensureFields(api, headers);
    const merge = { FNAME: String(v.first_name).slice(0, 60), WWJSTRONG: nameOf(order[0]), WWJFOCUS: nameOf(order[order.length - 1]),
      WWJBAPT: bapt(String(v.answers?.s0 || "")), WWJSMIX: smix(String(v.answers?.v4 || "")) };
    for (const [k, , tag] of AREAS) merge[tag] = String(stage(k) + 1);
    if (v.last_name) merge.LNAME = String(v.last_name).slice(0, 60);
    const r = await fetch(member, { method: "PUT", headers, body: JSON.stringify({ email_address: v.email, status_if_new: "subscribed", merge_fields: merge }) });
    const m = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(`member ${r.status} ${(m.detail || "").slice(0, 160)}`);
    const t = await fetch(`${member}/tags`, { method: "POST", headers, body: JSON.stringify({ tags: [TAG, TRIGGER, "Website", "GCB Weekly", "Widest Audience"].map((name) => ({ name, status: "active" })) }) });
    if (!t.ok) throw new Error(`tags ${t.status}`);
    await rpc("wwj_assessment_mark", { p_id: id, p_status: "sent", p_detail: `mailchimp ok, member ${m.status}, tags ${TAG} + ${TRIGGER}` }).catch(() => {});
    return json({ ok: true });
  } catch (e) {
    await rpc("wwj_assessment_mark", { p_id: id, p_status: "failed", p_detail: String(e.message || e) }).catch(() => {});
    return json({ error: "mailchimp" }, 502);
  }
};
export const config = { path: "/api/wwj-results" };
