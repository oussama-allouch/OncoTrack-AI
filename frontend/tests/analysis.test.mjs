import assert from "node:assert/strict";
import { test } from "node:test";
import { parseRoute } from "../src/navigation.ts";
import {
  displayNumber,
  highlight,
  sourceSelection,
  targetLinks,
  hasDuplicateLinks,
  chartSegments,
} from "../src/analysis.ts";

test("benchmark navigation opens a dataset-wide page without patient context", () => {
  assert.deepEqual(parseRoute("#benchmark"), { page: "benchmark" });
});

test("analysis and RECIST links validate context IDs before loading protected data", () => {
  assert.deepEqual(parseRoute("#analysis/11/22/33"), {
    page: "analysis",
    patientId: 11,
    examinationId: 22,
    documentId: 33,
  });
  assert.equal(parseRoute("#recist/11").patientId, 11);
  assert.deepEqual(parseRoute("#recist/11/2"), { page: "recist" });
  assert.deepEqual(parseRoute("#analysis/1/2/0"), { page: "analysis" });
  assert.deepEqual(parseRoute("#analysis/2147483648"), { page: "analysis" });
});
test("source selection and server offsets round trip across astral characters and markup", () => {
  const page = { page: null, text: "\u{1F50E} \u00e9cho <b>12 mm</b>" };
  const source = { pages: [page] };
  const start = page.text.indexOf("12");
  const span = sourceSelection(page, start, start + 5);
  assert.equal(span.start, start - 1);
  const parts = highlight(source, span);
  assert.equal(parts.before + parts.quote + parts.after, page.text);
  assert.equal(parts.quote, "12 mm");
});
test("missing pages, mismatched text, invalid bounds and empty spans remain unhighlighted", () => {
  const page = { page: 2, text: "42 mm" };
  const span = sourceSelection(page, 0, 5);
  assert.equal(sourceSelection(page, 0, 0), null);
  assert.equal(sourceSelection(page, -1, 3), null);
  for (const patch of [
    { page: 1 },
    { text: "24 mm" },
    { start: -1 },
    { end: 18 },
    { end: 0 },
  ]) {
    assert.equal(highlight({ pages: [page] }, { ...span, ...patch }), null);
  }
});
test("association proposals abstain on ambiguous, missing, or incompatible observations", () => {
  const baseline = {
    track_id: "T001",
    lesion: { lesion_id: "L1", organ: "lung" },
  };
  const match = {
    ...baseline,
    status: "matched",
    lesion: { lesion_id: "L3", organ: "lung" },
  };
  const timeline = {
    timeline: [
      [baseline],
      [match],
      [],
      [{ ...match, status: "ambiguous", track_id: null }],
      [{ ...match, lesion: { ...match.lesion, organ: "liver" } }],
    ].map((observations) => ({ observations })),
  };
  assert.deepEqual(targetLinks(timeline, baseline), [
    "L1",
    "L3",
    null,
    null,
    null,
  ]);
});
test("one measurement cannot be counted twice on a visit, empty links can coexist", () => {
  assert.equal(
    hasDuplicateLinks({ L1: ["L1", "A", null], L2: ["L2", "A", null] }),
    true,
  );
  assert.equal(
    hasDuplicateLinks({ L1: ["L1", "A", null], L2: ["L2", null, "A"] }),
    false,
  );
});
test("a missing point interrupts a line, confirmed zero stays visible", () => {
  assert.deepEqual(chartSegments([null, 13, 0, null, NaN, 7]), [
    [
      { index: 1, value: 13 },
      { index: 2, value: 0 },
    ],
    [{ index: 5, value: 7 }],
  ]);
  assert.deepEqual(chartSegments([null, null]), []);
  assert.equal(displayNumber(null), "\u2014");
  assert.equal(displayNumber(0), "0 mm");
  assert.equal(displayNumber("0.0001"), "0,0001 mm");
});
