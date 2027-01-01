"""The page the coach sorts the drawn cards on (`v1-e32-t76`): one local file, no request.

It is written before any model is asked, so it holds no model's answer. Each card shows what the model is
sent, no more: the argument's name and description, which side runs it, the tag, the headings over it and the
tags beside it. The coach picks the part it plays, and a second when both are right. The browser keeps the
picks, and Save writes a CSV.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Final

from debate_core.arguments.landscape.card_role_inputs import RUN_BY, AskedCard, allowed_roles
from debate_core.arguments.landscape.role_test_draw import CANT_TELL
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import Position, PositionKind
from debate_core.domain.landscape_card_roles import CardRole

__all__ = ["PICKS_COLUMNS", "PageCard", "picks_file_name", "role_test_page"]

PICKS_COLUMNS: Final = ("id", "role", "second")

_ROLE_NAMES: Final = {
    CardRole.UNIQUENESS: "Uniqueness",
    CardRole.LINK: "Link",
    CardRole.INTERNAL_LINK: "Internal link",
    CardRole.IMPACT: "Impact",
    CardRole.INHERENCY: "Inherency",
    CardRole.SOLVENCY: "Solvency",
    CardRole.FRAMEWORK: "Framework",
}
_BY_SIDE: Final = {
    PositionKind.DA: {
        CardRole.ANSWER: "Answer: the affirmative's argument against this DA",
        CardRole.REPLY: "Reply: the negative defends its DA",
    },
    PositionKind.ADVANTAGE: {
        CardRole.ANSWER: "Answer: the negative's argument against this advantage",
        CardRole.REPLY: "Reply: the affirmative defends its advantage",
    },
}
"""The PM's words for the two choices, by the side that runs the argument (ruling 14 of 2027-01-01)."""


@dataclass(frozen=True, slots=True)
class PageCard:
    id: str
    event: Event
    position: Position = field(repr=False)
    asked: AskedCard = field(repr=False)


def picks_file_name(page: int) -> str:
    return f"card-role-picks-page-{page}.csv"


def _choices(kind: PositionKind) -> list[dict[str, str]]:
    roles = [one for one in allowed_roles(kind) if one is not CardRole.UNCLEAR]
    names = _ROLE_NAMES | _BY_SIDE[kind]
    return [{"role": one.value, "name": names[one]} for one in roles]


def role_test_page(page: int, cards: Sequence[PageCard], definitions: Mapping[str, str]) -> str:
    """Page `page`, its style, script and texts inside it. `definitions` are the prompt's own."""
    listed = [
        {
            "id": one.id,
            "event": one.event.value,
            "label": one.position.label,
            "kind": one.position.kind.value,
            "runBy": RUN_BY[one.position.kind],
            "description": one.position.description,
            "tag": one.asked.tag,
            "headings": list(one.asked.headings),
            "before": one.asked.before,
            "after": one.asked.after,
        }
        for one in cards
    ]
    digest = hashlib.sha256(json.dumps(listed, sort_keys=True).encode()).hexdigest()
    data = {
        "cards": listed,
        "choices": {kind.value: _choices(kind) for kind in _BY_SIDE},
        "definitions": [[role, text] for role, text in definitions.items() if role != CardRole.UNCLEAR],
        "cantTell": CANT_TELL,
        "key": f"card-role-picks:{page}:{digest[:16]}",
        "file": picks_file_name(page),
        "columns": list(PICKS_COLUMNS),
    }
    # `<` is written as an escape, so no text can close the script element that holds it.
    held = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return _PAGE.replace("@PAGE@", str(page)).replace("@DATA@", held)


_PAGE: Final = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
  content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Which part does each card play? Page @PAGE@</title>
<style>
:root { color-scheme: light dark; }
body { font: 17px/1.5 system-ui, sans-serif; max-width: 46rem; margin: 0 auto; padding: 1rem 1rem 6rem; }
h1 { font-size: 1.3rem; } h2 { font-size: 1.2rem; margin: 0 0 .25rem; }
.about { opacity: .75; margin: 0 0 1rem; }
.tag { border-left: 4px solid #2a6fdb; padding: .25rem 0 .25rem .75rem;
  font-size: 1.15rem; font-weight: 600; }
.beside { opacity: .75; margin: .4rem 0; }
fieldset { border: 1px solid #8888; border-radius: 6px; margin: 1rem 0; }
label { display: block; margin: .15rem 0; padding: .2rem 0; }
button { font: inherit; padding: .5rem .9rem; margin: .25rem .5rem .25rem 0; }
#storage { background: #ffe9b3; color: #222; padding: .6rem .8rem; border-radius: 6px; }
[hidden] { display: none; }
</style>
</head>
<body>
<h1>Which part does each card play? Page @PAGE@</h1>
<p id="progress" role="status"></p>
<p id="storage" hidden>This browser is not keeping your picks. Save the file before you close the page.</p>
<details><summary>What each part means</summary><dl id="definitions"></dl></details>
<main id="card"></main>
<p><button id="back">Back</button><button id="next">Next</button><button id="save">Save picks</button></p>
<script type="application/json" id="data">@DATA@</script>
<script>
"use strict";
const data = JSON.parse(document.getElementById("data").textContent);
const byId = (id) => document.getElementById(id);
let picks = {};
let at = 0;
let kept = true;
try { picks = JSON.parse(localStorage.getItem(data.key) || "{}"); } catch (error) { kept = false; }
const keep = () => {
  try { localStorage.setItem(data.key, JSON.stringify(picks)); } catch (error) { kept = false; }
};
const add = (parent, tag, text, name) => {
  const made = document.createElement(tag);
  if (text) made.textContent = text;
  if (name) made.className = name;
  parent.append(made);
  return made;
};
const status = () => {
  const total = data.cards.length;
  const done = data.cards.filter((one) => (picks[one.id] || []).length).length;
  byId("progress").textContent = `Card ${at + 1} of ${total}. ${done} sorted, ${total - done} to go.` +
    (done === total ? " All done: press Save picks." : "");
  byId("storage").hidden = kept;
};
const choose = (id, role, on) => {
  let mine = (picks[id] || []).filter((one) => one !== role);
  if (on) mine = role === data.cantTell ? [role] : [...mine.filter((one) => one !== data.cantTell), role];
  picks[id] = mine;
  keep();
};
const show = () => {
  const one = data.cards[at];
  const main = byId("card");
  main.textContent = "";
  add(main, "h2", one.label);
  add(main, "p", `${one.event}. ${one.runBy}`, "about");
  if (one.description) add(main, "p", `What it argues: ${one.description}`);
  if (one.headings.length) add(main, "p", `Headings over the card: ${one.headings.join(" > ")}`, "beside");
  if (one.before) add(main, "p", `The card before: ${one.before}`, "beside");
  add(main, "p", one.tag, "tag");
  if (one.after) add(main, "p", `The card after: ${one.after}`, "beside");
  const field = add(main, "fieldset");
  add(field, "legend", "Which part does this card play? Pick one, or two if both are right.");
  const boxes = [];
  const settle = () => {
    const mine = picks[one.id] || [];
    boxes.forEach((box) => {
      box.checked = mine.includes(box.value);
      const full = mine.length === 2 && !mine.includes(data.cantTell);
      box.disabled = full && !box.checked && box.value !== data.cantTell;
    });
    status();
  };
  [...data.choices[one.kind], { role: data.cantTell, name: "Can't tell" }].forEach((choice) => {
    const label = add(field, "label");
    const box = add(label, "input");
    box.type = "checkbox"; box.value = choice.role;
    box.addEventListener("change", () => { choose(one.id, choice.role, box.checked); settle(); });
    label.append(` ${choice.name}`);
    boxes.push(box);
  });
  byId("back").disabled = at === 0;
  byId("next").disabled = at === data.cards.length - 1;
  settle();
};
const csv = () => {
  const rows = data.cards.filter((one) => (picks[one.id] || []).length)
    .map((one) => [one.id, picks[one.id][0], picks[one.id][1] || ""]);
  return [data.columns, ...rows].map((row) => row.join(",")).join("\\n") + "\\n";
};
byId("back").addEventListener("click", () => { at -= 1; show(); scrollTo(0, 0); });
byId("next").addEventListener("click", () => { at += 1; show(); scrollTo(0, 0); });
byId("save").addEventListener("click", () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv()], { type: "text/csv" }));
  link.download = data.file;
  link.click();
});
data.definitions.forEach(([role, text]) => {
  add(byId("definitions"), "dt", role.replace("_", " "));
  add(byId("definitions"), "dd", text);
});
const first = data.cards.findIndex((one) => !(picks[one.id] || []).length);
at = first === -1 ? 0 : first;
show();
</script>
</body>
</html>
"""
