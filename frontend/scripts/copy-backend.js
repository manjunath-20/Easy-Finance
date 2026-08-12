// Copies the Python backend into src-tauri/backend so Tauri's bundler can
// include it as a resource. Tauri v1 requires resource paths to live
// inside the src-tauri directory -- it can't reference files elsewhere on
// disk -- so this runs as part of `npm run build:tauri` right before
// `tauri build` picks up the resources.
import { cpSync, rmSync, existsSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const source = join(__dirname, "..", "..", "backend");
const dest = join(__dirname, "..", "src-tauri", "backend");

const EXCLUDE = new Set(["__pycache__", ".pytest_cache", "venv", ".venv", "node_modules"]);
const EXCLUDE_FILES = new Set(["finance.db"]);

if (!existsSync(source)) {
  console.error(`Backend source not found at ${source}`);
  process.exit(1);
}

rmSync(dest, { recursive: true, force: true });
mkdirSync(dest, { recursive: true });

cpSync(source, dest, {
  recursive: true,
  filter: (src) => {
    const base = src.split(/[\\/]/).pop();
    if (EXCLUDE.has(base) || EXCLUDE_FILES.has(base)) return false;
    if (base.endsWith(".pyc")) return false;
    return true;
  },
});

console.log(`Copied backend -> ${dest}`);
