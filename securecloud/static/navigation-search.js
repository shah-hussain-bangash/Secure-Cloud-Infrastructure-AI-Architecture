/* Filter local navigation destinations only; never query the API or inspect records. */
"use strict";
(() => {
  const panel = document.getElementById("navigation-search-panel");
  const nav = document.getElementById("workspace-navigation");
  const input = document.getElementById("navigation-search");
  const clear = document.getElementById("navigation-search-clear");
  const status = document.getElementById("navigation-search-status");
  const groups = Array.from(nav.querySelectorAll(".nav-group"));
  const links = groups.flatMap(group => Array.from(group.querySelectorAll("a")));
  const normalize = value => value.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const entries = links.map(link => ({
    link,
    searchable: normalize([link.textContent, link.getAttribute("href"), link.dataset.search || ""].join(" "))
  }));
  function filter() {
    const query = input.value.trim();
    const normalized = normalize(query);
    const terms = normalized ? normalized.split(" ") : [];
    let visible = 0;
    entries.forEach(({link, searchable}) => {
      // Punctuation-only queries are explicitly empty matches, not a hidden reset.
      const matches = !query || (terms.length > 0 && terms.every(term => searchable.includes(term)));
      link.hidden = !matches;
      if (matches) visible++;
    });
    groups.forEach(group => {
      group.hidden = !Array.from(group.querySelectorAll("a")).some(link => !link.hidden);
    });
    clear.disabled = !input.value;
    status.textContent = visible ? (query ? visible + " of " + links.length + " modules" : links.length + " modules") : "No matching modules. Clear or change the search.";
    return visible;
  }
  function reset() {
    input.value = "";
    filter();
    input.focus();
  }
  input.addEventListener("input", filter);
  clear.addEventListener("click", reset);
  input.addEventListener("keydown", event => {
    if (event.key === "Escape" && input.value) {
      // First Escape clears search; another Escape may close the compact menu.
      event.preventDefault();
      event.stopPropagation();
      reset();
    } else if (event.key === "Enter" && input.value.trim() && filter() === 1) {
      event.preventDefault();
      links.find(link => !link.hidden).click();
    }
  });
  filter();
  panel.hidden = false;
})();
