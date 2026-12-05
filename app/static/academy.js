"use strict";
document.addEventListener("DOMContentLoaded", () => {
  const search = document.getElementById("moduleSearch");
  const filter = document.getElementById("categoryFilter");
  const count = document.getElementById("moduleCount");
  const empty = document.getElementById("emptyModules");
  const cards = Array.from(document.querySelectorAll(".module-card"));
  function applyFilters() {
    const term = search.value.trim().toLowerCase();
    const category = filter.value.toLowerCase();
    let visible = 0;
    cards.forEach(card => {
      const show = (!term || card.dataset.search.includes(term)) &&
                   (!category || card.dataset.category === category);
      card.hidden = !show;
      if (show) visible += 1;
    });
    count.textContent = visible + " modules";
    empty.hidden = visible !== 0;
  }
  search.addEventListener("input", applyFilters);
  filter.addEventListener("change", applyFilters);
});
