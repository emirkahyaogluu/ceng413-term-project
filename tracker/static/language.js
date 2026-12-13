(() => {
  const picker = document.querySelector(".languages");
  const link = picker.querySelector("a");
  function preserveAnchor() {
    link.hash = window.location.hash;
  }
  preserveAnchor();
  window.addEventListener("hashchange", preserveAnchor);
  let dirty = Boolean(document.querySelector("form .error"));
  document.addEventListener("input", event => {
    if (event.target.form?.method === "post") dirty = true;
  });
  document.addEventListener("click", event => {
    if (event.target.closest("#add-step, .step-remove")) dirty = true;
  });
  link.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (dirty && !window.confirm(picker.dataset.warning)) event.preventDefault();
  });
})();
