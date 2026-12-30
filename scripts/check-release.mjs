// Checks before a release: one version everywhere, changelog entry, generated files up to date.
import { execSync } from "node:child_process";
import { readFileSync } from "node:fs";

const read = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const version = JSON.parse(read("package.json")).version;
const found = {
  "manifest.json": JSON.parse(read("custom_components/plant_manager/manifest.json")).version,
  "src/pm-plant-card.js": read("src/pm-plant-card.js").match(/VERSION = "([^"]+)"/)?.[1],
  "CHANGELOG.md": read("CHANGELOG.md").match(/^## \[(\d[^\]]*)\]/m)?.[1],
};
const problems = Object.entries(found)
  .filter(([, v]) => v !== version)
  .map(([file, v]) => `${file}: ${v ?? "no version"} (expected ${version})`);

const generated = ["custom_components/plant_manager/www/plant-card.js",
  ...Object.keys(JSON.parse(read("languages.json"))).map((l) => `custom_components/plant_manager/translations/${l}.json`)];
const snapshot = () => generated.map((f) => { try { return read(f); } catch { return ""; } });
const before = snapshot();
execSync("node scripts/build.mjs", { cwd: new URL("..", import.meta.url), stdio: "ignore" });
snapshot().forEach((text, i) => { if (text !== before[i]) problems.push(`${generated[i]}: was not up to date, rebuilt now`); });
JSON.parse(read("hacs.json"));

if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log(`Release ${version}: all versions match, generated files are up to date.`);
