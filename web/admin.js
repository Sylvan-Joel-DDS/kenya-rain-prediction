/* Team console: reads /api/admin/*. The token stays in this tab's sessionStorage only. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  let token = "";
  try { token = sessionStorage.getItem("admin-token") || ""; } catch (e) { /* ignore */ }

  async function call(path, options) {
    const res = await fetch(path, { ...(options || {}), headers: { "X-Admin-Token": token, "Content-Type": "application/json" } });
    const body = await res.json().catch(() => null);
    if (!res.ok) { const err = new Error((body && body.error) || ("HTTP " + res.status)); err.status = res.status; throw err; }
    return body;
  }
  const pts = (x) => (x == null ? "n/a" : (x * 100).toFixed(1) + " pts");

  function kpi(label, value) {
    const d = el("div", "kpi"); d.append(el("small", "", label), el("b", "", String(value))); return d;
  }

  async function load() {
    const s = await call("/api/admin/summary");
    const k = $("kpis"); k.replaceChildren(
      kpi("Forecasts logged", s.totals.forecasts), kpi("Outcome reports", s.totals.reports), kpi("Ratings", s.totals.ratings));
    const body = $("towns").querySelector("tbody"); body.replaceChildren();
    for (const t of s.towns) {
      const tr = el("tr");
      const h = t.honesty;
      for (const text of [t.name, t.status, t.reports, t.avg_rating == null ? "n/a" : t.avg_rating + " / 5", h.days, pts(h.gap),
        t.gates_passed + " of " + t.gates_total + " passed"]) tr.append(el("td", "", String(text)));
      body.append(tr);
    }
    const q = await call("/api/admin/questions?status=new");
    const list = $("inbox"); list.replaceChildren();
    if (!q.items.length) list.append(el("li", "", "No new questions."));
    for (const item of q.items) {
      const li = el("li");
      li.append(el("span", "", (item.town ? item.town + ": " : "") + item.text));
      const row = el("div", "ask-row");
      const input = el("input"); input.type = "text"; input.maxLength = 1000; input.setAttribute("aria-label", "Answer");
      const send = el("button", "primary", "Answer"); send.type = "button";
      send.addEventListener("click", async () => {
        if (!input.value.trim()) return;
        send.disabled = true;
        try { await call("/api/admin/questions/" + item.id + "/answer", { method: "POST", body: JSON.stringify({ answer: input.value }) }); await load(); }
        catch (e) { send.disabled = false; $("msg").textContent = "Could not save the answer: " + e.message; }
      });
      row.append(input, send); li.append(row); list.append(li);
    }
  }

  async function open() {
    token = $("token").value || token;
    $("msg").textContent = "";
    try {
      await load();
      try { sessionStorage.setItem("admin-token", token); } catch (e) { /* ignore */ }
      $("login").hidden = true; $("console").hidden = false;
    } catch (e) {
      $("msg").textContent = e.status === 401 ? "That token was not accepted." : e.status === 404 ? "The console is switched off (no ADMIN_TOKEN is set)." : "Could not load: " + e.message;
    }
  }
  $("go").addEventListener("click", open);
  $("token").addEventListener("keydown", (ev) => { if (ev.key === "Enter") open(); });
  if (token) open();
})();
