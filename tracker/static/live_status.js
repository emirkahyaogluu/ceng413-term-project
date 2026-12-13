const statusUrl = new URL(window.location.href);
statusUrl.searchParams.set("format", "statuses");
const notice = document.getElementById("status-notice");
const cells = document.querySelectorAll("[data-requirement-status]");
const colors = { "Doğrulandı": "passed", "Başarısız": "failed", "Test bekliyor": "not_run" };
// Keep the status payload independent of the displayed language.
for (const state of Object.values(colors)) {
  if (notice.dataset[state]) colors[notice.dataset[state]] = state;
}
for (const cell of cells) cell.dataset.state = colors[cell.textContent];
let refreshing = false;

async function refreshStatuses() {
  if (document.hidden || refreshing) return;
  refreshing = true;
  try {
    const response = await fetch(statusUrl, {
      cache: "no-store",
      signal: AbortSignal.timeout(10000),
    });
    if (!response.ok) throw new Error("Status request failed");
    const { statuses } = await response.json();
    let listChanged = Object.keys(statuses).length !== cells.length;
    for (const cell of cells) {
      const state = colors[statuses[cell.dataset.requirementStatus]];
      const status = state && (notice.dataset[state] || statuses[cell.dataset.requirementStatus]);
      if (!status) {
        listChanged = true;
      } else if (cell.textContent !== status) {
        cell.textContent = status;
        cell.dataset.state = state;
      }
    }
    notice.hidden = !listChanged;
    if (listChanged) notice.textContent = notice.dataset.changed;
  } catch {
    notice.textContent = notice.dataset.failure;
    notice.hidden = false;
  } finally {
    refreshing = false;
  }
}

document.addEventListener("visibilitychange", refreshStatuses);
window.setInterval(refreshStatuses, 5000);
