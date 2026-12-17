// Runs automatically after every successful Netlify deploy (event-triggered function).
// Tells Bing (and other IndexNow engines) about every page in the sitemap, so updates
// are crawled within hours instead of days. Key file: /7c2f9dfbe69c0b79efc41c6c65fc3697.txt at the site root.
const KEY = "7c2f9dfbe69c0b79efc41c6c65fc3697";
const HOST = "gatecitybuckhead.com";

export const handler = async () => {
  try {
    const xml = await (await fetch(`https://${HOST}/sitemap.xml`)).text();
    const urlList = [...xml.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]).slice(0, 10000);
    const res = await fetch("https://api.indexnow.org/indexnow", {
      method: "POST",
      headers: { "Content-Type": "application/json; charset=utf-8" },
      body: JSON.stringify({ host: HOST, key: KEY, keyLocation: `https://${HOST}/${KEY}.txt`, urlList }),
    });
    console.log("IndexNow", res.status, urlList.length, "URLs");
  } catch (e) {
    console.log("IndexNow failed", e.message);
  }
  return { statusCode: 200, body: "ok" };
};
