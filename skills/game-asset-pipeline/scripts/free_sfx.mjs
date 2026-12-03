#!/usr/bin/env node
/*
 * Search and download free sound effects from several sites at once, keeping only sounds that are free for
 * commercial use with NO credit required:
 *   px  Pixabay      (Pixabay Content License)          AI-generated items are flagged
 *   fs  Freesound    (CC0 only: the search is filtered, and each download re-checks the sound's page)
 *   mk  Mixkit       (Mixkit Sound Effects Free License; the paid Envato items mixed into its pages are dropped)
 *   kn  Kenney       (CC0 packs: listed and downloaded as a zip, then unpacked)
 * Using several sites keeps a game from sounding like every other game made from one library.
 *
 *   node free_sfx.mjs search <outDir> "egg crack" "shell snap" ...      (all sites)
 *   node free_sfx.mjs search <outDir> --sites fs,mk "egg crack" ...     (some sites)
 *   node free_sfx.mjs search <outDir> --pages 3 --skip game/AUDIO.md "egg crack" ...
 *       Saves <outDir>/_results/<site>-<query>.json and prints the results per site: id, length, title, author.
 *       --pages N   reads N result pages per site (default 1; page 1 alone keeps landing on the same popular sounds)
 *       --skip F    drops sounds a file already names (repeatable; a file or a folder of .md/.json): links to their
 *                   pages as AUDIO.md records them, "site:id", or this tool's own <name>-source.json files.
 *                   So a game never picks the same sound twice.
 *   node free_sfx.mjs get <outDir> crack1=fs:336613 crack2=mk:121 pop=px:241729 ...
 *       Downloads each id (it must appear in a saved search) to <outDir>/<name>.<ext> plus <name>-source.json
 *       (site, licence, title, author, page URL, SHA-256) for AUDIO.md.
 *   node free_sfx.mjs kenney <outDir>                  lists Kenney's audio packs
 *   node free_sfx.mjs kenney <outDir> impact-sounds    downloads and unpacks a pack into <outDir>/kenney-<pack>/
 *
 * Needs Google Chrome installed and Playwright (`npm i -g playwright` or any cached playwright-core; set
 * PLAYWRIGHT_PATH to its folder if it is not found). Runs headless with a normal Chrome user-agent, pauses between
 * requests, solves no CAPTCHA and guesses no URLs beyond what the pages link to. Freesound gives its 128 kb/s preview
 * without an account (originals need a login); that is plenty for game SFX after processing.
 * If a site shows a verification page, skip that site and pick its sounds by hand.
 */
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { homedir } from "node:os";
import { join } from "node:path";

const PAUSE = 2000;
const SITES = ["px", "fs", "mk"];
const LICENCE = {
  px: "Pixabay Content License (free commercial use, no attribution)",
  fs: "CC0 1.0 (public domain)",
  mk: "Mixkit Sound Effects Free License (free commercial use, no attribution)",
  kn: "CC0 1.0 (public domain)",
};

function loadPlaywright() {
  const require = createRequire(import.meta.url);
  const tries = [process.env.PLAYWRIGHT_PATH, "playwright", "playwright-core"].filter(Boolean);
  const npx = join(homedir(), ".npm/_npx");
  if (existsSync(npx)) {
    for (const d of readdirSync(npx)) {
      for (const name of ["playwright", "playwright-core"]) tries.push(join(npx, d, "node_modules", name));
    }
  }
  for (const t of tries) {
    try { return require(t); } catch { /* try the next location */ }
  }
  throw new Error("Playwright not found: npm i -g playwright, or set PLAYWRIGHT_PATH to a playwright(-core) folder.");
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const slug = (q) => q.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

async function openBrowser() {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const context = await browser.newContext({
    acceptDownloads: true,
    userAgent: `Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${browser.version()} Safari/537.36`,
    locale: "en-US",
    viewport: { width: 1440, height: 900 },
  });
  return { browser, page: await context.newPage() };
}

async function goto(page, url) {
  const res = await page.goto(url, { waitUntil: "domcontentloaded", timeout: 45000 });
  await sleep(1200);
  if (/just a moment|one moment|verify|captcha/i.test(await page.title())) {
    throw new Error(`verification page at ${url}: skip this site, pick by hand`);
  }
  return res;
}

// ---- Searches: each returns [{ id, title, author, secs, page, src, ai? }]

async function searchPixabay(page, q, n = 1) {
  await goto(page, `https://pixabay.com/sound-effects/search/${encodeURIComponent(q)}/${n > 1 ? `?pagi=${n}` : ""}`);
  await page.waitForFunction(() => window.__BOOTSTRAP__?.page?.results, null, { timeout: 30000 });
  const rows = await page.evaluate(() => window.__BOOTSTRAP__.page.results);
  return rows.map((r) => ({
    id: String(r.id), title: r.name || r.title || "", author: r.user?.username || r.username || "?",
    secs: r.duration != null ? Number(r.duration) : null, page: `https://pixabay.com/sound-effects/${r.id}/`,
    src: r.sources?.src || null, ai: !!r.isAiGenerated,
  }));
}

async function searchFreesound(page, q, n = 1) {
  const f = encodeURIComponent('license:"Creative Commons 0"');
  await goto(page, `https://freesound.org/search/?q=${encodeURIComponent(q)}&f=${f}${n > 1 ? `&page=${n}` : ""}`);
  return page.evaluate(() => [...document.querySelectorAll(".bw-search__result [data-sound-id][data-mp3]")].map((e) => ({
    id: e.dataset.soundId, title: e.dataset.title || "", author: e.dataset.username || "?",
    secs: e.dataset.duration ? Number(e.dataset.duration) : null,
    page: `https://freesound.org/people/${e.dataset.username}/sounds/${e.dataset.soundId}/`,
    src: (e.dataset.mp3 || "").replace(/-lq\.mp3$/, "-hq.mp3"),
  })));
}

async function searchMixkit(page, q, n = 1) {
  // Mixkit is small: a phrase page (/discover/<words>/) often has no free match, so its one-word tag pages
  // (/free-sound-effects/<word>/) are tried too, and the results merged
  const words = slug(q).split("-").filter((w) => w.length > 2);
  const urls = [`https://mixkit.co/free-sound-effects/discover/${slug(q)}/`, `https://mixkit.co/free-sound-effects/${slug(q)}/`,
    ...(words.length > 1 ? words.map((w) => `https://mixkit.co/free-sound-effects/${w}/`) : [])];
  const seen = new Map();
  for (const base of urls) {
    const url = n > 1 ? `${base}?page=${n}` : base;
    const res = await goto(page, url);
    if (!res || res.status() >= 400) continue;
    const rows = await page.evaluate(() => [...document.querySelectorAll('[data-audio-player-item-type-value="sfx"]')].map((e) => {
      const card = e.closest(".item-grid-card");
      const len = card?.innerText.match(/\b(\d+):(\d\d)\b/);
      return {
        id: e.getAttribute("data-audio-player-item-id-value"),
        title: card?.querySelector(".item-grid-card__title")?.innerText.trim() || "", author: "Mixkit",
        secs: len ? Number(len[1]) * 60 + Number(len[2]) : null, page: location.href,
        src: e.getAttribute("data-audio-player-preview-url-value"),
      };
    }));
    for (const r of rows) if (!seen.has(r.id)) seen.set(r.id, r);
    await sleep(PAUSE / 2);
  }
  return [...seen.values()];
}

const SEARCH = { px: searchPixabay, fs: searchFreesound, mk: searchMixkit };
const NAME = { px: "Pixabay", fs: "Freesound (CC0)", mk: "Mixkit", kn: "Kenney" };

// Every sound a file already names, as "site:id": page links (as AUDIO.md records them), "px:123" tokens, and this
// tool's own <name>-source.json files
function skipSet(paths) {
  const keys = new Set();
  const texts = [];
  for (const p of paths) {
    if (!existsSync(p)) { console.log(`warn: --skip ${p} not found`); continue; }
    if (statSync(p).isDirectory()) {
      for (const f of readdirSync(p)) if (/\.(md|json|txt)$/.test(f)) texts.push(readFileSync(join(p, f), "utf8"));
    } else texts.push(readFileSync(p, "utf8"));
  }
  const PATTERNS = [
    ["px", /pixabay\.com\/sound-effects\/(?:[a-z0-9-]*-)?(\d+)/gi],
    ["fs", /freesound\.org\/(?:people\/[^/\s]+\/)?sounds\/(\d+)/gi],
    ["fs", /cdn\.freesound\.org\/previews\/\d+\/(\d+)_/gi],
    ["mk", /mixkit\.co\/active_storage\/sfx\/(\d+)/gi],
  ];
  for (const t of texts) {
    for (const [site, re] of PATTERNS) for (const m of t.matchAll(re)) keys.add(`${site}:${m[1]}`);
    for (const m of t.matchAll(/\b(px|fs|mk):(\d+)\b/g)) keys.add(`${m[1]}:${m[2]}`);
  }
  return keys;
}

async function search(outDir, args) {
  let sites = SITES, pages = 1;
  const queries = [], skips = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--sites") sites = args[++i].split(",").map((s) => s.trim()).filter((s) => SEARCH[s]);
    else if (args[i] === "--pages") pages = Math.max(1, Math.min(10, Number(args[++i]) || 1));
    else if (args[i] === "--skip") skips.push(args[++i]);
    else queries.push(args[i]);
  }
  const skip = skipSet(skips);
  if (skips.length) console.log(`skipping ${skip.size} sounds already used`);
  const dir = join(outDir, "_results");
  mkdirSync(dir, { recursive: true });
  const opened = await openBrowser();
  const browser = opened.browser;
  let page = opened.page;
  try {
    for (const q of queries) {
      for (const site of sites) {
        const rows = [], ids = new Set();
        let skipped = 0, err = null;
        for (let n = 1; n <= pages; n++) {
          let got;
          try { got = await SEARCH[site](page, q, n); } catch (e) { err = e; break; }
          const fresh = got.filter((r) => !ids.has(r.id));
          if (!fresh.length) break;   // past the last page (some sites repeat it)
          for (const r of fresh) {
            ids.add(r.id);
            if (skip.has(`${site}:${r.id}`)) skipped++; else rows.push(r);
          }
          if (n < pages) await sleep(PAUSE);
        }
        if (err) {
          // A failed load can leave the tab mid-navigation, which breaks every later search: start a fresh tab
          await page.close().catch(() => {});
          page = await browser.contexts()[0].newPage();
          if (!rows.length) { console.log(`\n# ${NAME[site]}: "${q}" failed: ${err.message.split("\n")[0]}`); continue; }
        }
        writeFileSync(join(dir, `${site}-${slug(q)}.json`), JSON.stringify({ site, query: q, results: rows }, null, 2));
        console.log(`\n# ${NAME[site]}: "${q}" (${rows.length}${skipped ? `, ${skipped} already used left out` : ""})`);
        for (const r of rows.slice(0, 12 * pages)) {
          const len = r.secs != null ? `${r.secs.toFixed(1)}s` : "  ?";
          console.log(`${`${site}:${r.id}`.padEnd(11)} ${len.padStart(6)}  ${r.title}  - ${r.author}${r.ai ? "  [AI - avoid]" : ""}`);
        }
        await sleep(PAUSE);
      }
    }
  } finally {
    await browser.close();
  }
}

function savedResults(outDir) {
  const dir = join(outDir, "_results");
  const byKey = new Map();
  if (!existsSync(dir)) return byKey;
  for (const f of readdirSync(dir)) {
    if (!f.endsWith(".json")) continue;
    const { site, results } = JSON.parse(readFileSync(join(dir, f), "utf8"));
    for (const r of results) byKey.set(`${site}:${r.id}`, { site, ...r });
  }
  return byKey;
}

// Fetch inside the page, so the request carries the browser's session as a click would
async function fetchInPage(page, url) {
  return page.evaluate(async (u) => {
    const res = await fetch(u);
    if (!res.ok) return { status: res.status };
    const buf = new Uint8Array(await res.arrayBuffer());
    let bin = "";
    for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
    return { status: res.status, type: res.headers.get("content-type") || "", data: btoa(bin) };
  }, url);
}

// Freesound: the search filter is trusted only after the sound's own page says CC0
async function freesoundIsCC0(page, item) {
  await goto(page, item.page);
  return page.evaluate(() => !!document.querySelector('a[href*="creativecommons.org/publicdomain/zero"]')
    || /Creative Commons 0|CC0/i.test(document.querySelector('[class*="license"], .bw-sound-page__license')?.innerText || ""));
}

const HOME = { px: "https://pixabay.com/sound-effects/", fs: "https://freesound.org/", mk: "https://mixkit.co/free-sound-effects/" };

async function get(outDir, pairs) {
  const byKey = savedResults(outDir);
  const wanted = pairs.map((p) => {
    const [name, key] = p.split("=");
    const item = byKey.get(key);
    if (!name || !item) throw new Error(`${p}: use name=site:id with an id from a saved search (run search first).`);
    return { name, key, item };
  });
  const { browser, page } = await openBrowser();
  try {
    let at = "";
    for (const { name, key, item } of wanted) {
      const ext = item.src?.split("?")[0].split(".").pop() || "mp3";
      const path = join(outDir, `${name}.${ext}`);
      if (existsSync(path)) { console.log(`skip ${name}: exists`); continue; }
      if (!item.src) { console.log(`skip ${name}: ${key} has no audio link`); continue; }
      if (item.ai) console.log(`warn ${name}: ${key} is marked AI-generated`);
      if (item.site === "fs" && !(await freesoundIsCC0(page, item))) { console.log(`skip ${name}: ${key} is not CC0 on its page`); continue; }
      if (at !== item.site) { await goto(page, HOME[item.site]); at = item.site; }
      const r = await fetchInPage(page, item.src);
      if (r.status !== 200 || !/^audio\/|octet-stream/.test(r.type)) { console.log(`fail ${name}: HTTP ${r.status} ${r.type || ""}`); continue; }
      const bytes = Buffer.from(r.data, "base64");
      writeFileSync(path, bytes);
      writeFileSync(join(outDir, `${name}-source.json`), JSON.stringify({
        name, site: NAME[item.site], licence: LICENCE[item.site], id: item.id, title: item.title, author: item.author,
        page: item.page, file: item.src, isAiGenerated: !!item.ai, bytes: bytes.length,
        sha256: createHash("sha256").update(bytes).digest("hex"),
      }, null, 2));
      console.log(`ok ${name}: ${bytes.length} bytes from ${key} (${LICENCE[item.site]})`);
      await sleep(PAUSE);
    }
  } finally {
    await browser.close();
  }
}

async function kenney(outDir, packs) {
  mkdirSync(outDir, { recursive: true });
  const { browser, page } = await openBrowser();
  try {
    if (!packs.length) {
      await goto(page, "https://kenney.nl/assets/category:Audio");
      const list = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href*="/assets/"]')]
        .map((a) => a.href).filter((h) => !/category:|tag:|series:/.test(h) && /kenney\.nl\/assets\/[a-z0-9-]+$/.test(h)))]);
      console.log("Kenney audio packs (CC0):");
      for (const h of list) console.log(`  ${h.split("/").pop()}`);
      return;
    }
    for (const pack of packs) {
      await goto(page, `https://kenney.nl/assets/${pack}`);
      const cc0 = await page.evaluate(() => /CC0/.test(document.body.innerText));
      if (!cc0) { console.log(`skip ${pack}: its page does not say CC0`); continue; }
      // The Download button opens a donation note; "Continue without donating" starts the zip
      await page.click('a[href="#inline-download"]');
      await page.waitForSelector("#donate-text", { state: "visible", timeout: 10000 });
      const [dl] = await Promise.all([page.waitForEvent("download", { timeout: 60000 }), page.click("#donate-text")]);
      const zip = join(outDir, `kenney-${pack}.zip`);
      await dl.saveAs(zip);
      const dir = join(outDir, `kenney-${pack}`);
      mkdirSync(dir, { recursive: true });
      execFileSync("unzip", ["-oq", zip, "-d", dir]);
      const bytes = readFileSync(zip);
      writeFileSync(join(dir, "source.json"), JSON.stringify({
        site: "Kenney", licence: LICENCE.kn, pack, page: `https://kenney.nl/assets/${pack}`, bytes: bytes.length,
        sha256: createHash("sha256").update(bytes).digest("hex"),
      }, null, 2));
      const files = execFileSync("find", [dir, "-type", "f", "(", "-name", "*.ogg", "-o", "-name", "*.wav", "-o", "-name", "*.mp3", ")"]).toString().trim().split("\n").filter(Boolean);
      console.log(`ok ${pack}: ${files.length} sounds in ${dir}`);
      await sleep(PAUSE);
    }
  } finally {
    await browser.close();
  }
}

const [cmd, outDir, ...rest] = process.argv.slice(2);
const ok = (cmd === "search" || cmd === "get") ? outDir && rest.length : cmd === "kenney" && outDir;
if (!ok) {
  console.log([
    "Usage:",
    '  node free_sfx.mjs search <outDir> [--sites px,fs,mk] [--pages N] [--skip AUDIO.md] "query" ...',
    "  node free_sfx.mjs get <outDir> name=site:id ...",
    "  node free_sfx.mjs kenney <outDir> [pack ...]",
  ].join("\n"));
  process.exit(1);
}
const run = cmd === "search" ? search(outDir, rest) : cmd === "get" ? get(outDir, rest) : kenney(outDir, rest);
run.catch((e) => { console.error(e.message); process.exit(1); });
