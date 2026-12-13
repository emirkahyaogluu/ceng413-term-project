(() => {
  const drawer = document.getElementById("sidebar");
  const content = document.getElementById("workspace");
  const shade = document.getElementById("shade");
  const toggle = document.getElementById("toggle-nav");
  const close = document.getElementById("close-nav");
  const mobile = matchMedia("(max-width: 900px)");
  function showMenu(open) {
    drawer.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    const overlay = mobile.matches && open;
    content.inert = overlay;
    shade.hidden = !overlay;
    document.body.classList.toggle("drawer-open", overlay);
    if (overlay) close.focus();
  }
  toggle.hidden = false;
  showMenu(!mobile.matches);
  mobile.addEventListener("change", () => showMenu(!mobile.matches));
  toggle.addEventListener("click", () => showMenu(drawer.hidden));
  function dismiss() {
    showMenu(false);
    toggle.focus();
  }
  close.addEventListener("click", dismiss);
  shade.addEventListener("click", dismiss);
  drawer.addEventListener("click", e => {
    if (mobile.matches && e.target.closest("a")) dismiss();
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && !shade.hidden) dismiss();
  });

  const date = document.querySelector(".topbar time");
  date.append(new Intl.DateTimeFormat(document.documentElement.lang === "en" ? "en-GB" : "tr-TR", {
    day: "numeric", month: "long", year: "numeric", timeZone: "Europe/Istanbul"
  }).format(new Date()));
  date.hidden = false;

  const grid = document.getElementById("projects");
  if (!grid) return;
  const filter = document.getElementById("filter");
  const controls = document.getElementById("project-tools");
  controls.hidden = false;
  function search() {
    const query = filter.value.trim().toLocaleLowerCase(document.documentElement.lang);
    let visible = 0;
    for (const card of grid.children) {
      card.hidden = !card.querySelector("h2").textContent.toLocaleLowerCase(document.documentElement.lang).includes(query);
      if (!card.hidden) visible++;
    }
    document.getElementById("no-match").hidden = visible > 0;
  }
  filter.addEventListener("input", search);
  search();
  for (const button of controls.querySelectorAll("button")) {
    button.addEventListener("click", () => {
      grid.classList.toggle("list", button.dataset.view === "list");
      for (const option of controls.querySelectorAll("button")) {
        option.setAttribute("aria-pressed", String(option === button));
      }
    });
  }
})();
