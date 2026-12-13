// Only replace the results. Leave the sprint picker and the user's focus intact.
const auto = document.querySelector("#board-auto");
const refresh = document.querySelector("#board-refresh");
const boardNotice = document.querySelector("#board-notice");
const board = document.querySelector("#board-data");
let loading = false;

async function updateBoard(manual = false) {
  if (loading || (!manual && (!auto.checked || document.hidden))) return;
  loading = true;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 12000);
  try {
    const response = await fetch(refresh.href, {cache: "no-store", signal: controller.signal});
    if (!response.ok) throw new Error();
    const html = new DOMParser().parseFromString(await response.text(), "text/html");
    const next = html.querySelector("#board-data");
    if (!next || next.dataset.sprint !== board.dataset.sprint) throw new Error();
    // Another tab switched languages. Refresh the entire read-only board together.
    if (html.documentElement.lang !== document.documentElement.lang) {
      window.location.reload();
      return;
    }
    if (!manual && (!auto.checked || document.hidden || board.contains(document.activeElement))) return;
    if (next.innerHTML !== board.innerHTML) board.replaceChildren(...next.childNodes);
    boardNotice.textContent = manual ? boardNotice.dataset.success : "";
  } catch {
    boardNotice.textContent = boardNotice.dataset.failure;
  } finally {
    clearTimeout(timeout);
    loading = false;
  }
}

document.querySelector("#auto-label").hidden = false;
refresh.addEventListener("click", event => {
  if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  updateBoard(true);
});
setInterval(() => updateBoard(), 5000);
document.addEventListener("visibilitychange", () => updateBoard());
window.addEventListener("pageshow", event => {
  if (event.persisted) updateBoard();
});
