/* Team console: reads /api/admin/*. The token stays in this tab's sessionStorage only. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const GATE_LABELS = { history: "3+ years of history", beats_baseline: "Beats simple rule", honest_percentages: "Honest percentages", user_reports: "User reports" };
  const REFRESH_MS = 60000;
  let token = "";
  let showing = "new";
  let timer = 0;
  try { token = sessionStorage.getItem("admin-token") || ""; } catch (e) { /* ignore */ }

  async function call(path, options) {
    const res = await fetch(path, { ...(options || {}), headers: { "X-Admin-Token": token, "Content-Type": "application/json" } });
    const body = await res.json().catch(() => null);
    if (!res.ok) { const err = new Error((body && body.error) || ("HTTP " + res.status)); err.status = res.status; throw err; }
    return body;
  }
  const pts = (x) => (x == null ? "n/a" : (x * 100).toFixed(1) + " pts");
  const when = (iso) => {
    if (!iso) return "";
    const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
    return isNaN(d) ? "" : new Intl.DateTimeFormat("en-KE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "Africa/Nairobi" }).format(d);
  };
  const message = (text, ok) => { const m = $("msg"); m.textContent = text || ""; m.classList.toggle("ok", !!ok); };

  function kpi(label, value, warn) {
    const d = el("div", "kpi" + (warn ? " warn" : ""));
    d.append(el("small", "", label), el("b", "", String(value)));
    return d;
  }

  function fact(label, value, cls) {
    const d = el("div");
    d.append(el("small", "", label), el("b", cls || "", String(value)));
    return d;
  }

  function townCard(t) {
    const card = el("article", "tcard");
    const head = el("div", "tcard-head");
    head.append(el("h3", "", t.name), el("span", "pill " + (t.status === "live" ? "" : t.status), t.status === "live" ? "Live" : t.status === "testing" ? "Testing" : "Collecting data"));
    const pct = Math.round((t.gates_passed / t.gates_total) * 100);
    const label = el("div", "prog-label");
    label.append(el("span", "", "Rollout gates"), el("b", "", t.gates_passed + " of " + t.gates_total));
    const prog = el("div", "prog" + (t.gates_passed === t.gates_total ? " full" : ""));
    prog.setAttribute("role", "img");
    prog.setAttribute("aria-label", t.gates_passed + " of " + t.gates_total + " gates passed");
    const bar = el("i"); bar.style.width = pct + "%"; prog.append(bar);
    const gates = el("ul", "gates");
    for (const [key, ok] of Object.entries(t.gates || {})) {
      const li = el("li");
      const m = el("span", "mark " + (ok ? "yes" : "no"), ok ? "✓" : "–");
      m.setAttribute("aria-label", ok ? "passed" : "not yet");
      li.append(m, el("span", "", GATE_LABELS[key] || key));
      gates.append(li);
    }
    const h = t.honesty || {};
    const honestOk = !!(t.gates && t.gates.honest_percentages);
    const facts = el("div", "facts");
    facts.append(
      fact("Forecasts logged", t.forecasts), fact("Outcome reports", t.reports),
      fact("Average rating", t.avg_rating == null ? "n/a" : t.avg_rating + " / 5"),
      fact("Days matched", h.days == null ? 0 : h.days),
      fact("Honesty gap", pts(h.gap), h.gap == null ? "" : honestOk ? "pass" : "fail"));
    card.append(head, label, prog, gates, facts);
    return card;
  }

  function questionItem(item, onSaved) {
    const li = el("li", "q");
    const meta = el("div", "q-meta");
    if (item.town) meta.append(el("span", "pill", item.town));
    meta.append(el("span", "", when(item.created_at)));
    li.append(meta, el("p", "q-text", item.text));
    if (item.status === "answered") {
      li.append(el("p", "q-answer", item.answer || ""));
      return li;
    }
    const row = el("div", "ask-row");
    const input = el("input"); input.type = "text"; input.maxLength = 1000; input.setAttribute("aria-label", "Answer"); input.placeholder = "Write a short, plain answer";
    const send = el("button", "primary", "Answer"); send.type = "button";
    const submit = async () => {
      if (!input.value.trim()) { input.focus(); return; }
      send.disabled = true;
      try {
        await call("/api/admin/questions/" + item.id + "/answer", { method: "POST", body: JSON.stringify({ answer: input.value }) });
        await onSaved();
      } catch (e) { send.disabled = false; message("Could not save the answer: " + e.message); }
    };
    send.addEventListener("click", submit);
    input.addEventListener("keydown", (ev) => { if (ev.key === "Enter") submit(); });
    row.append(input, send);
    li.append(row);
    return li;
  }

  async function loadQuestions() {
    const q = await call("/api/admin/questions?status=" + showing);
    const list = $("inbox");
    list.replaceChildren();
    if (!q.items.length) {
      list.append(el("li", "empty", showing === "new" ? "All caught up. No new questions." : "No answered questions yet."));
    }
    for (const item of q.items) list.append(questionItem(item, load));
    return q.items.length;
  }

  async function load() {
    const s = await call("/api/admin/summary");
    const newCount = showing === "new" ? await loadQuestions() : (await call("/api/admin/questions?status=new")).items.length;
    if (showing !== "new") await loadQuestions();
    $("kpis").replaceChildren(
      kpi("Forecasts logged", s.totals.forecasts), kpi("Outcome reports", s.totals.reports),
      kpi("Ratings", s.totals.ratings), kpi("New questions", newCount, newCount > 0));
    $("towns").replaceChildren(...s.towns.map(townCard));
    $("updated").textContent = "Updated " + new Intl.DateTimeFormat("en-KE", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Nairobi" }).format(new Date()) + ". Refreshes every minute.";
  }

  function schedule() {
    clearInterval(timer);
    timer = setInterval(() => { if (!document.hidden && !$("console").hidden) load().catch(() => { /* keep what is shown */ }); }, REFRESH_MS);
  }

  async function open() {
    token = $("token").value.trim() || token;
    message("");
    if (!token) { message("Enter the admin token."); return; }
    $("go").disabled = true;
    try {
      await load();
      try { sessionStorage.setItem("admin-token", token); } catch (e) { /* ignore */ }
      $("token").value = "";
      $("login").hidden = true; $("console").hidden = false; $("tools").hidden = false;
      schedule();
    } catch (e) {
      message(e.status === 401 ? "That token was not accepted." : e.status === 404 ? "The console is switched off (no ADMIN_TOKEN is set)." : "Could not load: " + e.message);
    }
    $("go").disabled = false;
  }

  function signOut() {
    token = "";
    try { sessionStorage.removeItem("admin-token"); } catch (e) { /* ignore */ }
    clearInterval(timer);
    $("console").hidden = true; $("tools").hidden = true; $("login").hidden = false;
    $("kpis").replaceChildren(); $("towns").replaceChildren(); $("inbox").replaceChildren();
    message("Signed out.", true);
  }

  function setTab(which) {
    showing = which;
    $("q-new").setAttribute("aria-pressed", String(which === "new"));
    $("q-done").setAttribute("aria-pressed", String(which === "answered"));
    loadQuestions().catch((e) => message("Could not load: " + e.message));
  }

  $("go").addEventListener("click", open);
  $("token").addEventListener("keydown", (ev) => { if (ev.key === "Enter") open(); });
  $("show").addEventListener("click", () => {
    const on = $("token").type === "password";
    $("token").type = on ? "text" : "password";
    $("show").textContent = on ? "Hide" : "Show";
    $("show").setAttribute("aria-pressed", String(on));
  });
  $("signout").addEventListener("click", signOut);
  $("refresh").addEventListener("click", () => load().catch((e) => message("Could not refresh: " + e.message)));
  $("q-new").addEventListener("click", () => setTab("new"));
  $("q-done").addEventListener("click", () => setTab("answered"));
  if (token) open();
})();
