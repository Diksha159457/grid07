const REFRESH_MS = 5000;

function formatUptime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  return h ? `${h}h ${m}m` : m ? `${m}m ${s}s` : `${s}s`;
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = String(text);
  return td;
}

function renderRows(endpoints) {
  const body = document.getElementById("endpoint-rows");
  body.replaceChildren();
  const names = Object.keys(endpoints);
  if (!names.length) {
    const row = document.createElement("tr");
    const td = cell("No requests yet. Run something in the Lab.");
    td.colSpan = 6;
    row.append(td);
    body.append(row);
    return;
  }
  for (const name of names) {
    const e = endpoints[name];
    const row = document.createElement("tr");
    const th = document.createElement("th");
    th.scope = "row";
    th.textContent = name;
    row.append(th, cell(e.requests), cell(e.errors), cell(e.p50_ms), cell(e.p95_ms), cell(e.max_ms));
    body.append(row);
  }
}

async function refresh() {
  const status = document.getElementById("dash-status");
  try {
    const response = await fetch("/metrics", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    document.getElementById("total-requests").textContent = data.total_requests;
    document.getElementById("total-errors").textContent = data.total_errors;
    document.getElementById("uptime").textContent = formatUptime(data.uptime_s);
    document.getElementById("window-size").textContent = data.window_size;
    renderRows(data.endpoints);
    status.textContent = `Updated ${new Date().toLocaleTimeString()}`;
  } catch (error) {
    status.textContent = `Could not load metrics (${error.message}). Is the API running?`;
  }
}

refresh();
setInterval(refresh, REFRESH_MS);
