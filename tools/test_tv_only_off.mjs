// TV 에만 보이는 휴강 — node --test tools/test_tv_only_off.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const src = /const TV_ONLY_OFF = \{[\s\S]*?\n\};\r?\nfunction tvOnlyOff[\s\S]*?\n\}/.exec(html.replace(/\r\n/g, "\n"))[0];
const { TV_ONLY_OFF, tvOnlyOff } = new Function(src + "\nreturn { TV_ONLY_OFF, tvOnlyOff };")();
const day = (ids) => ({ temps: [{ name: "직보" }], items: ids.map((id) => ({ c: { id }, s: { start: 600, end: 780 }, room: "본관2", off: false })) });

test("적힌 날 · 적힌 반만 휴강, 나머지 칸과 원래 자료는 그대로", () => {
  const ids = TV_ONLY_OFF["2027-01-17"], A = day([...ids, "other"]), before = JSON.stringify(A);
  const B = tvOnlyOff("2027-01-17", A, TV_ONLY_OFF);
  assert.deepEqual(B.items.map((x) => x.off), [true, true, true, false]);
  assert.deepEqual(B.items.map((x) => ({ ...x, off: false })), A.items);
  assert.equal(B.temps, A.temps);
  assert.equal(JSON.stringify(A), before);
});
test("다른 날은 손대지 않는다", () => {
  const A = day(TV_ONLY_OFF["2027-01-17"]);
  for (const d of ["2027-01-10", "2027-01-16", "2027-01-24", "2026-01-17", "constructor", ""]) assert.equal(tvOnlyOff(d, A, TV_ONLY_OFF), A, d);
});
test("표에는 날짜와 반 번호만 — 이름 · 까닭이 공개 파일에 실리지 않게", () => {
  for (const [d, ids] of Object.entries(TV_ONLY_OFF)) {
    assert.match(d, /^20\d\d-\d\d-\d\d$/);
    for (const id of ids) assert.match(id, /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/);
  }
});
test("그리는 자리 한 곳에서만 쓴다", () => {
  assert.equal(html.split("tvOnlyOff(").length - 1, 2);
  assert.match(html, /A = tvOnlyOff\(d, XO\.assignForDate\(d\), TV_ONLY_OFF\)/);
});
