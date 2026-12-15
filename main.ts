// Top-10 word frequency sprint (entry: main.ts).
// Input: lowercase words (a-z) separated by whitespace.
// Output: up to 10 lines "<word> <count>", count descending,
// ties broken by word ascending. Fewer than 10 distinct words
// means every word is printed. Counting uses one regex pass
// plus a Map, so big inputs stay linear before the final sort.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";

function solve(text) {
  const counts = new Map();
  const words = text.match(/[a-z]+/g);
  if (words !== null) {
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      counts.set(w, (counts.get(w) ?? 0) + 1);
    }
  }
  if (counts.size === 0) return "";
  const entries = [...counts.entries()];
  entries.sort((a, b) =>
    b[1] - a[1] || (a[0] < b[0] ? -1 : 1),
  );
  const n = entries.length < 10 ? entries.length : 10;
  const lines = new Array(n);
  for (let i = 0; i < n; i++) lines[i] = entries[i][0] + " " + entries[i][1];
  return lines.join("\n") + "\n";
}

if (existsSync("/input")) {
  mkdirSync("/output", { recursive: true });
  for (const name of readdirSync("/input")) {
    if (!name.endsWith(".in")) continue;
    const id = name.slice(0, -3);
    const text = readFileSync("/input/" + name, "utf8");
    writeFileSync("/output/" + id + ".out", solve(text));
  }
} else {
  process.stdout.write(solve(readFileSync(0, "utf8")));
}
