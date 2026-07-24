#!/usr/bin/env node
/**
 * Rendered accessibility audit using axe-core via Playwright.
 *
 * Usage:
 *   node axe_audit.mjs <url-or-file> [more urls/files...]
 *
 * Examples:
 *   node axe_audit.mjs https://example.co.il
 *   node axe_audit.mjs ./dist/index.html ./dist/contact.html
 *
 * Results are split into two buckets:
 *   VIOLATIONS — WCAG 2.0/2.1 A+AA rules (the ת"י 5568 legal baseline). These
 *                drive the exit code.
 *   ADVISORY   — WCAG 2.2 and axe "best-practice" rules. Worth fixing, reported
 *                separately, and do NOT affect the exit code.
 *
 * Requirements:
 *   - Node 18+ (uses global fetch and ES modules).
 *   - playwright: npm i playwright  (if installed elsewhere, set NODE_PATH).
 *   - axe-core: "npm i axe-core" is the reliable path; without it the script
 *     falls back to fetching axe from a CDN (needs direct network access).
 *   - A Chromium: playwright's own (npx playwright install chromium), or set
 *     CHROMIUM_PATH to an existing Chrome/Chromium binary.
 *
 * Note: the script audits each page as loaded. Modal dialogs, menus, and form
 * error states need their own run — open them with a small custom Playwright
 * script and call axe there, or verify them via the manual checklist.
 *
 * Exit code: 0 = no violations, 1 = violations found, 2 = setup/load error.
 */

import { pathToFileURL } from "node:url";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

const AXE_CDNS = [
  "https://cdn.jsdelivr.net/npm/axe-core@4/axe.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js",
];
const LEGAL_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];
const ADVISORY_TAGS = ["wcag22a", "wcag22aa", "best-practice"];

async function getAxeSource() {
  try {
    const require = createRequire(import.meta.url);
    return readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
  } catch {}
  for (const url of AXE_CDNS) {
    try {
      const res = await fetch(url);
      if (res.ok) return await res.text();
    } catch {}
  }
  throw new Error("Could not load axe-core (no local package, CDN unreachable). Run: npm i axe-core");
}

function chromiumCandidates() {
  const out = [process.env.CHROMIUM_PATH].filter(Boolean);
  const root = process.env.PLAYWRIGHT_BROWSERS_PATH;
  if (root && existsSync(root)) {
    try {
      for (const d of readdirSync(root)) {
        if (d.startsWith("chromium")) {
          for (const bin of ["chrome-linux/chrome", "chrome-linux/headless_shell",
                             "chrome-headless-shell-linux64/chrome-headless-shell"]) {
            const p = join(root, d, bin);
            if (existsSync(p)) out.push(p);
          }
        }
      }
    } catch {}
  }
  out.push("/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome");
  return out.filter((p) => existsSync(p));
}

function toUrl(target) {
  if (/^https?:\/\//i.test(target)) return target;
  if (existsSync(target)) return pathToFileURL(target).href;
  throw new Error(`Not a URL or existing file: ${target}`);
}

const targets = process.argv.slice(2);
if (targets.length === 0) {
  console.log("Usage: node axe_audit.mjs <url-or-file> [more...]");
  process.exit(2);
}

let chromium;
try {
  ({ chromium } = await import("playwright"));
} catch {
  console.error("Playwright not installed. Run: npm i playwright (or set NODE_PATH to where it is installed).");
  process.exit(2);
}

const axeSource = await getAxeSource();

async function launchBrowser() {
  try {
    const b = await chromium.launch();
    console.log("Browser: playwright default chromium");
    return b;
  } catch (err) {
    for (const executablePath of chromiumCandidates()) {
      try {
        const b = await chromium.launch({ executablePath });
        console.log(`Browser: ${executablePath}`);
        return b;
      } catch {}
    }
    console.error(`Could not launch a browser (${err.message.split("\n")[0]}).`);
    console.error("Fix: npx playwright install chromium — or set CHROMIUM_PATH to an existing Chrome/Chromium binary.");
    process.exit(2);
  }
}

const browser = await launchBrowser();
const context = await browser.newContext({ bypassCSP: true });
let totalViolations = 0;
let totalAdvisory = 0;
let failedPages = 0;

function printRules(rules, prefix) {
  for (const v of rules) {
    console.log(`\n  ${prefix}[${v.impact ?? "n/a"}] ${v.id}: ${v.help}`);
    console.log(`  ${v.helpUrl}`);
    for (const node of v.nodes.slice(0, 5)) {
      console.log(`    -> ${node.target.join(" ")}`);
      if (node.failureSummary) console.log(`       ${node.failureSummary.split("\n").join("\n       ")}`);
    }
    if (v.nodes.length > 5) console.log(`    ... and ${v.nodes.length - 5} more elements`);
  }
}

for (const target of targets) {
  const page = await context.newPage();
  console.log(`\n=== Auditing: ${target}`);
  try {
    const url = toUrl(target);
    await page.goto(url, { waitUntil: "networkidle", timeout: 45000 });
    await page.addScriptTag({ content: axeSource });
    const results = await page.evaluate(
      (tags) => axe.run(document, { runOnly: { type: "tag", values: tags } }),
      [...LEGAL_TAGS, ...ADVISORY_TAGS]
    );
    const isLegal = (v) => v.tags.some((t) => LEGAL_TAGS.includes(t));
    const legal = results.violations.filter(isLegal);
    const advisory = results.violations.filter((v) => !isLegal(v));
    totalViolations += legal.length;
    totalAdvisory += advisory.length;
    console.log(
      `Passed rules: ${results.passes.length} | Violations (WCAG 2.1 AA baseline): ${legal.length} | ` +
      `Advisory (WCAG 2.2 / best practice): ${advisory.length} | Needs review: ${results.incomplete.length}`
    );
    printRules(legal, "");
    printRules(advisory, "ADVISORY ");
    for (const v of results.incomplete) {
      console.log(`  [review] ${v.id}: ${v.help} (${v.nodes.length} element(s)) — verify manually`);
    }
  } catch (err) {
    console.error(`  FAILED TO AUDIT: ${err.message.split("\n")[0]}`);
    failedPages += 1;
  } finally {
    await page.close();
  }
}

await browser.close();
console.log(`\nTotal: ${totalViolations} violation(s), ${totalAdvisory} advisory finding(s) across ${targets.length} page(s)` +
  (failedPages ? `; ${failedPages} page(s) FAILED to load and were NOT audited` : ""));
console.log("Reminder: axe catches only part of WCAG. Run the manual checklist (references/checklist.md) too.");
process.exit(failedPages ? 2 : totalViolations ? 1 : 0);
