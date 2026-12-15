// Nested JSON flattener to dotted CSV (entry: main.ts).
// Input: a JSON array of objects. Nested objects flatten with
// dot-separated keys, arrays stay as compact JSON strings,
// null and missing values become empty cells. Column names are
// sorted for the header, row order is preserved, and cells are
// quoted per RFC 4180. Empty objects keep their column with an
// empty cell; empty arrays render as "[]".
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";

function flatten(value, prefix, out) {
  if (value !== null && typeof value === "object" && !Array.isArray(value)) {
    const keys = Object.keys(value);
    if (keys.length === 0) {
      if (prefix !== "") out.set(prefix, "");
      return;
    }
    for (const key of keys) {
      flatten(value[key], prefix === "" ? key : prefix + "." + key, out);
    }
    return;
  }
  let cell;
  if (value === null || value === undefined) cell = "";
  else if (Array.isArray(value)) cell = JSON.stringify(value);
  else cell = String(value);
  out.set(prefix, cell);
}

function escapeCell(cell) {
  if (/[",\r\n]/.test(cell)) return '"' + cell.replace(/"/g, '""') + '"';
  return cell;
}

function solve(text) {
  const trimmed = text.trim();
  if (trimmed === "") return "";
  const data = JSON.parse(trimmed);
  const rows = Array.isArray(data) ? data : [data];
  const flatRows = [];
  const columnSet = new Set();
  for (const row of rows) {
    const flat = new Map();
    if (row !== null && typeof row === "object" && !Array.isArray(row)) {
      flatten(row, "", flat);
    } else if (row !== null && row !== undefined) {
      flatten(row, "value", flat);
    }
    for (const key of flat.keys()) columnSet.add(key);
    flatRows.push(flat);
  }
  const columns = [...columnSet].sort();
  const lines = [columns.map(escapeCell).join(",")];
  for (const flat of flatRows) {
    lines.push(columns.map((c) => escapeCell(flat.get(c) ?? "")).join(","));
  }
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
