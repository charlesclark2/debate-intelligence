// The Cut a card pages' own script (v1-e42-t04), loaded after app.js on those pages, and on a search page that
// asks for a review (v1-e42-t32), so no other page grows by it. app.js sends their forms, as it sends every POST, and does Copy card.
//
// A running cut's page names its status path in [data-tub-cut-status]. The script asks it every three
// seconds, shows what the cut is doing, and loads the page again when it is over, so the card itself is
// written by the app alone. A form with data-tub-confirm asks that question before it is sent. The cut
// form's hidden token makes a double click one cut; a form the browser kept from before (Back, after a
// cut) would hold a token already used, so the page is loaded again. The coach's form has a hidden choice of
// one more cut past the coach's own limits, which a refusal by one of them shows (v1-e42-t18).
"use strict";

(() => {
  const STATUS_EVERY = 3000;

  async function follow(line) {
    const path = line.getAttribute("data-tub-cut-status") || "";
    if (!path.startsWith("/") || path.startsWith("//")) {
      return;
    }
    let said = "The site did not answer. Your cut carries on. Trying again…";
    try {
      const response = await fetch(path, { credentials: "same-origin", cache: "no-store", redirect: "error" });
      const answer = await response.json();
      if (answer.final === true || response.status === 404) {
        window.location.reload();
        return;
      }
      if (typeof answer.message === "string") {
        said = answer.message;
      }
    } catch (error) {
      // Said above, and asked again.
    }
    if (line.textContent !== said) {
      line.textContent = said;
    }
    setTimeout(() => follow(line), STATUS_EVERY);
  }

  const running = document.querySelector("[data-tub-cut-status]");
  if (running) {
    setTimeout(() => follow(running), STATUS_EVERY);
  }

  window.addEventListener("pageshow", (event) => {
    if (event.persisted && document.querySelector("[data-tub-cut-form]")) {
      window.location.reload();
    }
  });

  // The form for a cite's missing parts (v1-e42-t27). A refusal has a sentence for each part it is about. Each
  // one goes to that part's own place, which its fields name in aria-describedby, and the first of those fields
  // is focused, so the sentence is read out with it. Nothing typed is touched.
  document.addEventListener("tub-refused", (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.hasAttribute("data-tub-cite-form")) {
      return;
    }
    const problems = event.detail && typeof event.detail.problems === "object" ? event.detail.problems : null;
    let first = null;
    for (const place of form.querySelectorAll("[data-tub-cite-problem]")) {
      const said = problems ? problems[place.getAttribute("data-tub-cite-problem")] : null;
      place.textContent = typeof said === "string" ? said : "";
      for (const field of form.querySelectorAll(`[aria-describedby~="${place.id}"]`)) {
        if (place.textContent) {
          field.setAttribute("aria-invalid", "true");
          first = first || field;
        } else {
          field.removeAttribute("aria-invalid");
        }
      }
    }
    if (first) {
      const message = form.querySelector("[data-tub-message]");
      if (message) {
        message.textContent = "";
      }
      first.focus();
      event.preventDefault();
    }
  });

  // The coach's own limit (v1-e42-t18). A refusal with `past_limit` is one the coach may choose to go past: its
  // words and the box to tick, which the coach's form has hidden, are shown and focused. Nothing typed is touched.
  document.addEventListener("tub-refused", (event) => {
    const form = event.target;
    const said = event.detail ? event.detail.past_limit : null;
    const place = form instanceof HTMLFormElement ? form.querySelector("[data-tub-past-limit]") : null;
    const box = place ? place.querySelector("input") : null;
    if (!box || typeof said !== "string") {
      return;
    }
    place.querySelector("p").textContent = said;
    place.hidden = false;
    box.disabled = false;
    box.checked = false;
    const message = form.querySelector("[data-tub-message]");
    if (message) {
      message.textContent = "";
    }
    box.focus();
    event.preventDefault();
  });

  // The box that asks a debater to review the site (v1-e42-t32). app.js sends both of its forms. A review that
  // was kept puts the thank-you in the box's place. "Not now" and Escape close the box at once, whatever the
  // answer: the server asked only once. Escape is left alone in a field outside the box, where it has a meaning
  // of its own, and while a review is on its way. Nothing here moves the focus.
  //
  // The forms go out as plain ones, which work without this script. The field for words is off until this turns
  // them into POSTs, so that no words are ever in an address.
  const review = document.querySelector("[data-tub-review]");
  if (review) {
    const notNow = review.querySelector("[data-tub-review-not-now]");
    const answer = review.querySelector("[data-tub-review-send]");
    const send = answer.querySelector("button");
    const words = review.querySelector("[data-tub-review-words]");
    answer.method = "post";
    notNow.method = "post";
    words.hidden = false;
    words.querySelector("textarea").disabled = false;
    notNow.addEventListener("submit", () => {
      review.hidden = true;
    });
    review.addEventListener("tub-refused", (event) => {
      if (event.detail.sent === true) {
        review.hidden = true;
        document.querySelector("[data-tub-review-done]").textContent = event.detail.message;
        event.preventDefault();
      }
    });
    document.addEventListener("keydown", (event) => {
      const field = event.target instanceof Element ? event.target.closest("input, select, textarea") : null;
      if (
        event.key === "Escape" &&
        !event.isComposing &&
        !event.defaultPrevented &&
        !event.repeat &&
        !review.hidden &&
        !send.disabled &&
        (!field || review.contains(field))
      ) {
        notNow.requestSubmit();
      }
    });
  }

  // On the way down, so a "no" is heard before app.js would send the form.
  document.addEventListener(
    "submit",
    (event) => {
      const form = event.target instanceof HTMLFormElement ? event.target : null;
      const question = form ? form.getAttribute("data-tub-confirm") : null;
      if (question && !window.confirm(question)) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    },
    true,
  );
})();
