import fs from "node:fs";
import path from "node:path";

const filePath = path.resolve("src/lib/i18n.ts");
const src = fs.readFileSync(filePath, "utf-8");

function extractKeys(blockName) {
  const regex = new RegExp(`const ${blockName}[^=]*=\\s*\\{([\\s\\S]*?)\\n\\};`);
  const match = src.match(regex);
  if (!match) throw new Error(`Dictionary ${blockName} not found`);
  const keys = [];
  for (const line of match[1].split("\n")) {
    const m = line.match(/^\s*([a-zA-Z0-9_]+)\s*:/);
    if (m) keys.push(m[1]);
  }
  return new Set(keys);
}

const en = extractKeys("EN_DICT");
const ta = extractKeys("TA_DICT");
const hi = extractKeys("HI_DICT");

const missingTa = [...en].filter((k) => !ta.has(k));
const missingHi = [...en].filter((k) => !hi.has(k));

console.log(`Translation audit -> en: ${en.size} keys, ta: ${ta.size} keys, hi: ${hi.size} keys`);
console.log(`Missing in Tamil (ta): ${missingTa.length}`, missingTa);
console.log(`Missing in Hindi (hi): ${missingHi.length}`, missingHi);

if (missingTa.length > 0 || missingHi.length > 0) {
  process.exit(1);
}
console.log("Translation completeness audit PASSED (100% parity across en, ta, hi).");
