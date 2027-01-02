"""The page the coach reads the 20 drawn summaries on (`v1-e32-t70` ac5): one local file, no request.

Each position shows what a debater would see (its name, the fixed line, the labelled summary) and, beside
it, the numbered inputs with those each sentence cites. The coach marks each one, and the page keeps the
marks in the browser, so closing it loses none. It says when the model can no longer pass and lets the coach
finish. Save writes a CSV. The page never says which model wrote the summaries.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from debate_core.arguments.landscape.position_summaries import PositionInputs
from debate_core.arguments.landscape.render import SUMMARY_LEAD
from debate_core.arguments.landscape.summary_test_draw import PASS_MARK, TEST_SIZE
from debate_core.domain.landscape_summaries import PositionSummaryAnswer

__all__ = ["MARKS_COLUMNS", "MARKS_FILE_NAME", "PageItem", "summary_test_page"]

MARKS_FILE_NAME: Final = "position-summary-marks.csv"
MARKS_COLUMNS: Final = ("position_id", "verdict", "invented", "names_someone", "note")


@dataclass(frozen=True, slots=True)
class PageItem:
    event: str
    held: PositionInputs = field(repr=False)
    answer: PositionSummaryAnswer = field(repr=False)


def summary_test_page(items: Sequence[PageItem]) -> str:
    """The whole page, its style, script and texts inside it."""
    listed = [
        {
            "id": one.held.position_id,
            "event": one.event,
            "kind": one.held.kind.value,
            "label": one.held.label,
            "description": one.held.description,
            "sentences": [
                {"text": said.text, "supports": list(said.supports)} for said in one.answer.sentences
            ],
            "inputs": [
                {"id": name, "is": text.is_a, "text": text.text} for name, text in one.held.by_id().items()
            ],
        }
        for one in items
    ]
    texts = json.dumps(listed, ensure_ascii=False, sort_keys=True)
    data = {
        "items": listed,
        "key": f"position-summary-marks:{hashlib.sha256(texts.encode()).hexdigest()[:16]}",
        "summaryLabel": SUMMARY_LEAD.strip().strip("*"),
        "size": TEST_SIZE,
        "mayMiss": TEST_SIZE - PASS_MARK,
        "file": MARKS_FILE_NAME,
        "columns": list(MARKS_COLUMNS),
    }
    # `<` is written as an escape, so no text can close the script element that holds it.
    return _PAGE.replace("@DATA@", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


_PAGE: Final = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
  content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Position summaries: the coach's reading</title>
<style>
:root { color-scheme: light dark; }
body { font: 17px/1.5 system-ui, sans-serif; max-width: 46rem; margin: 0 auto; padding: 1rem 1rem 6rem; }
h1 { font-size: 1.3rem; } h2 { font-size: 1.2rem; margin: 0 0 .25rem; }
.about { opacity: .75; margin: 0 0 1rem; }
.summary { border-left: 4px solid #2a6fdb; padding: .25rem 0 .25rem .75rem; }
li { margin: .3rem 0; } li.cited { font-weight: 600; } .what { opacity: .75; font-weight: 400; }
fieldset { border: 1px solid #8888; border-radius: 6px; margin: 1rem 0; }
label { display: inline-block; margin: .25rem 1rem .25rem 0; padding: .25rem 0; }
textarea { width: 100%; box-sizing: border-box; font: inherit; }
button { font: inherit; padding: .5rem .9rem; margin: .25rem .5rem .25rem 0; }
#lost, #storage { background: #ffe9b3; color: #222; padding: .6rem .8rem; border-radius: 6px; }
[hidden] { display: none; }
</style>
</head>
<body>
<h1>Position summaries</h1>
<p id="progress" role="status"></p>
<p id="storage" hidden>This browser is not keeping your marks. Save the file before you close the page.</p>
<p id="lost" role="status" hidden></p>
<main id="item"></main>
<p><button id="back">Back</button><button id="next">Next</button><button id="save">Save marks</button></p>
<script type="application/json" id="data">@DATA@</script>
<script>
"use strict";
const data = JSON.parse(document.getElementById("data").textContent);
const byId = (id) => document.getElementById(id);
let marks = {};
let at = 0;
let kept = true;
try { marks = JSON.parse(localStorage.getItem(data.key) || "{}"); } catch (error) { kept = false; }
const keep = () => {
  try { localStorage.setItem(data.key, JSON.stringify(marks)); } catch (error) { kept = false; }
};
const add = (parent, tag, text, name) => {
  const made = document.createElement(tag);
  if (text) made.textContent = text;
  if (name) made.className = name;
  parent.append(made);
  return made;
};
const isRight = (mark) => mark.verdict === "right" && !mark.invented && !mark.names_someone;
const status = () => {
  const read = data.items.map((one) => marks[one.id]).filter((mark) => mark && mark.verdict);
  const boxes = data.items.map((one) => marks[one.id] || {});
  const missed = read.filter((mark) => !isRight(mark)).length;
  const invented = boxes.some((mark) => mark.invented);
  const names = boxes.some((mark) => mark.names_someone);
  const total = data.items.length;
  byId("progress").textContent =
    `Summary ${at + 1} of ${total}. ${read.length} marked, ${total - read.length} to go.`;
  let why = "";
  if (invented) why = "one says something no input says";
  else if (names) why = "one names a person, school or team";
  else if (missed > data.mayMiss) why = `${missed} are not right, and at most ${data.mayMiss} may miss`;
  byId("lost").hidden = !why;
  byId("lost").textContent = !why ? "" : `The model can no longer pass: ${why}. ` +
    "You can stop here, or finish so we learn more. Save either way.";
  byId("storage").hidden = kept;
};
const show = () => {
  const one = data.items[at];
  const mark = marks[one.id] || (marks[one.id] = {});
  const main = byId("item");
  main.textContent = "";
  add(main, "h2", one.label);
  add(main, "p", `${one.event}, ${one.kind}`, "about");
  if (one.description) add(main, "p", `What it argues: ${one.description}`);
  const summary = add(main, "p", "", "summary");
  add(summary, "strong", data.summaryLabel);
  one.sentences.forEach((said) => {
    summary.append(` ${said.text} `);
    add(summary, "span", `(${said.supports.join(", ")})`, "what");
  });
  add(main, "h3", "What the model was given");
  const cited = new Set(one.sentences.flatMap((said) => said.supports));
  const list = add(main, "ul");
  one.inputs.forEach((input) => {
    const row = add(list, "li", "", cited.has(input.id) ? "cited" : "");
    add(row, "span", `${input.id}, ${input.is}${cited.has(input.id) ? ", cited" : ""}: `, "what");
    row.append(input.text);
  });
  const field = add(main, "fieldset");
  add(field, "legend", "Does the summary say truly what these teams argue?");
  [["right", "Right"], ["wrong", "Wrong"], ["unclear", "Unclear"]].forEach(([value, text]) => {
    const label = add(field, "label");
    const input = add(label, "input");
    input.type = "radio"; input.name = "verdict"; input.value = value;
    input.checked = mark.verdict === value;
    input.addEventListener("change", () => { mark.verdict = value; keep(); status(); });
    label.append(` ${text}`);
  });
  [["invented", "It says something no input says"],
   ["names_someone", "It names a person, school or team"]].forEach(([name, text]) => {
    const label = add(add(field, "div"), "label");
    const input = add(label, "input");
    input.type = "checkbox"; input.id = name; input.checked = Boolean(mark[name]);
    input.addEventListener("change", () => { mark[name] = input.checked; keep(); status(); });
    label.append(` ${text}`);
  });
  const label = add(field, "label", "Note, without a name of a person, school or team");
  const note = add(label, "textarea");
  note.rows = 2; note.value = mark.note || "";
  note.addEventListener("input", () => { mark.note = note.value; keep(); status(); });
  byId("back").disabled = at === 0;
  byId("next").disabled = at === data.items.length - 1;
  status();
};
const csv = () => {
  const cell = (value) => `"${String(value).replaceAll('"', '""')}"`;
  const rows = data.items.filter((one) => marks[one.id] && marks[one.id].verdict).map((one) => {
    const mark = marks[one.id];
    return [one.id, mark.verdict, mark.invented ? "yes" : "no", mark.names_someone ? "yes" : "no",
      (mark.note || "").replace(/\\s+/g, " ")];
  });
  return [data.columns, ...rows].map((row) => row.map(cell).join(",")).join("\\n") + "\\n";
};
byId("back").addEventListener("click", () => { at -= 1; show(); scrollTo(0, 0); });
byId("next").addEventListener("click", () => { at += 1; show(); scrollTo(0, 0); });
byId("save").addEventListener("click", () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv()], { type: "text/csv" }));
  link.download = data.file;
  link.click();
});
const first = data.items.findIndex((one) => !(marks[one.id] && marks[one.id].verdict));
at = first === -1 ? 0 : first;
keep();
show();
</script>
</body>
</html>
"""
