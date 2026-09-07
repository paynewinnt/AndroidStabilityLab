import { copyFile, mkdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const assets = [
  ["node_modules/htmx.org/dist/htmx.min.js", "assets/web/static/vendor/htmx.min.js"],
  ["node_modules/lucide/dist/umd/lucide.min.js", "assets/web/static/vendor/lucide.min.js"],
  ["node_modules/basecoat-css/dist/js/basecoat.min.js", "assets/web/static/vendor/basecoat.min.js"]
];

for (const [source, destination] of assets) {
  const output = resolve(root, destination);
  await mkdir(dirname(output), { recursive: true });
  await copyFile(resolve(root, source), output);
}
