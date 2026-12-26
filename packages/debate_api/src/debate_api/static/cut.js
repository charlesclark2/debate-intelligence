// The Cut a card pages' own script (v1-e42-t04), loaded after app.js on those pages alone, so no other
// page grows by it. app.js sends their forms, as it sends every POST, and does Copy card.
//
// A running cut's page names its status path in [data-tub-cut-status]. The script asks it every three
// seconds, shows what the cut is doing, and loads the page again when it is over, so the card itself is
// written by the app alone. A form with data-tub-confirm asks that question before it is sent. The cut
// form's hidden token makes a double click one cut; a form the browser kept from before (Back, after a
// cut) would hold a token already used, so the page is loaded again.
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
