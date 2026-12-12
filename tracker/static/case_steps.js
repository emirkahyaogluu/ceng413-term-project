const steps = document.querySelector("#steps");
const add = document.querySelector("#add-step");

function numberSteps() {
  const rows = steps.querySelectorAll("fieldset");
  rows.forEach((row, i) => {
    row.querySelector("legend span").textContent = i + 1;
    row.querySelector(".step-remove").hidden = rows.length === 1;
  });
}

add.hidden = false;
numberSteps();
add.addEventListener("click", () => {
  const row = steps.querySelector("fieldset").cloneNode(true);
  row.querySelectorAll("textarea").forEach(field => { field.value = ""; });
  steps.append(row);
  numberSteps();
  row.querySelector("textarea").focus();
});
steps.addEventListener("click", event => {
  if (!event.target.matches(".step-remove") || steps.children.length < 2) return;
  const row = event.target.closest("fieldset");
  const next = row.nextElementSibling || row.previousElementSibling;
  row.remove();
  numberSteps();
  next.querySelector("textarea").focus();
});
