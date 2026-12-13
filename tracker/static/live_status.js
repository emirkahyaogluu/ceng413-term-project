const statusUrl = new URL(window.location.href);
statusUrl.searchParams.set("format", "statuses");
const notice = document.getElementById("status-notice");
const cells = document.querySelectorAll("[data-requirement-status]");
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
      const status = statuses[cell.dataset.requirementStatus];
      if (!status) {
        listChanged = true;
      } else if (cell.textContent !== status) {
        cell.textContent = status;
      }
    }
    notice.hidden = !listChanged;
    if (listChanged) notice.textContent = "Gereksinim listesi değişti. Güncel listeyi görmek için sayfayı yenile.";
  } catch {
    notice.textContent = "Sonuçlar güncellenemedi. Bağlantı yeniden denenecek.";
    notice.hidden = false;
  } finally {
    refreshing = false;
  }
}

document.addEventListener("visibilitychange", refreshStatuses);
window.setInterval(refreshStatuses, 5000);
