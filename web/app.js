const DEFAULT_ITEMS = [
  { ticker: "BMRI.JK", support_low: 3670, support_high: 3670, status: "ACTIVE" },
  { ticker: "BBNI.JK", support_low: 3190, support_high: 3240, status: "ACTIVE" },
  { ticker: "BBRI.JK", support_low: 2930, support_high: 2930, status: "ACTIVE" },
  { ticker: "MDKA.JK", support_low: 1750, support_high: 1870, status: "ACTIVE" },
  { ticker: "ADRO.JK", support_low: 2310, support_high: 2320, status: "ACTIVE" },
  { ticker: "INCO.JK", support_low: 3350, support_high: 3460, status: "SECONDARY" },
  { ticker: "BRMS.JK", support_low: 220, support_high: 234, status: "PAUSED" }
];

const STORAGE_KEY = "rales_idx_watchlist";

function loadItems() {
  const saved = localStorage.getItem(STORAGE_KEY);
  return saved ? JSON.parse(saved) : DEFAULT_ITEMS;
}

function saveItems(items) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
}

function render() {
  const tbody = document.getElementById("watchlist-body");
  tbody.innerHTML = "";
  for (const item of loadItems()) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${item.ticker}</strong></td>
      <td>${Number(item.support_low).toLocaleString("id-ID")}</td>
      <td>${Number(item.support_high).toLocaleString("id-ID")}</td>
      <td><span class="badge ${item.status}">${item.status}</span></td>
    `;
    tbody.appendChild(tr);
  }
}

document.getElementById("add-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const ticker = document.getElementById("ticker").value.trim().toUpperCase();
  const low = Number(document.getElementById("low").value);
  const high = Number(document.getElementById("high").value);
  const status = document.getElementById("status").value;

  const items = loadItems();
  items.push({ ticker, support_low: low, support_high: high, status });
  saveItems(items);
  e.target.reset();
  render();
});

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}

render();
