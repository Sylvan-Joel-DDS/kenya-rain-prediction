/* Rain tomorrow: mobile web app. Vanilla JS, no build step. All text is set with textContent. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const TZ = "Africa/Nairobi";
  const state = { town: "nairobi", forecast: null, stars: 0, tag: null, towns: [] };

  // ---- small helpers -------------------------------------------------------------------------
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private mode: ignore */ } },
  };
  const pct = (x) => Math.round(x * 100);

  async function api(path, options) {
    const res = await fetch(path, options);
    let body = null;
    try { body = await res.json(); } catch (e) { /* no body */ }
    if (!res.ok) {
      const err = new Error((body && (body.error || body.detail)) || ("HTTP " + res.status));
      err.status = res.status;
      throw err;
    }
    return body;
  }
  const post = (path, data) => api(path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
  });

  function niceDate(iso) {
    const d = new Date(iso + "T12:00:00+03:00");
    return new Intl.DateTimeFormat("en-KE", { weekday: "long", day: "numeric", month: "long", timeZone: TZ }).format(d);
  }
  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = text;
    return n;
  }

  // ---- routing -------------------------------------------------------------------------------
  function route() {
    const name = (location.hash || "#/").replace(/^#\/?/, "") || "forecast";
    const view = ["feedback", "towns"].includes(name) ? name : "forecast";
    for (const v of ["forecast", "feedback", "towns"]) $("view-" + v).hidden = v !== view;
    for (const a of document.querySelectorAll(".tabbar a")) {
      const on = a.dataset.view === view;
      a.classList.toggle("on", on);
      if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    }
    $("chips").hidden = view !== "forecast";
    if (view === "feedback") openFeedback();
    if (view === "towns") openTowns();
    window.scrollTo(0, 0);
  }

  // ---- town chips ----------------------------------------------------------------------------
  const FALLBACK_TOWNS = [["nairobi", "Nairobi"], ["eldoret", "Eldoret"], ["kisumu", "Kisumu"], ["mombasa", "Mombasa"], ["nakuru", "Nakuru"]];
  function liveTowns() {
    const live = state.towns.filter((t) => t.status === "live").map((t) => [t.key, t.name]);
    return live.length ? live : FALLBACK_TOWNS;
  }
  function paintChips() {
    const wrap = $("chips");
    wrap.replaceChildren();
    for (const [key, name] of liveTowns()) {
      const b = el("button", "chip", name);
      b.type = "button";
      b.setAttribute("aria-pressed", String(key === state.town));
      b.addEventListener("click", () => {
        if (key === state.town) return;
        state.town = key; store.set("town", key);
        paintChips(); loadForecast();
      });
      wrap.append(b);
    }
    const more = el("a", "chip more-chip", "All towns");
    more.href = "#/towns";
    wrap.append(more);
    const sel = wrap.querySelector('[aria-pressed="true"]');
    if (sel) wrap.scrollLeft = sel.offsetLeft - wrap.clientWidth / 2 + sel.offsetWidth / 2;
  }
  async function loadTownList() {
    try { state.towns = (await api("/api/towns")).towns; } catch (e) { /* the fallback list is used */ }
    paintChips();
  }

  // ---- forecast ------------------------------------------------------------------------------
  function showOffline(msg) {
    const n = $("offline");
    n.textContent = msg || "";
    n.hidden = !msg;
  }

  // Presentation only: the alert flag comes from the model's alert level. "mixed" is a softer picture
  // for days below the alert level that still carry a real chance.
  const MIXED_FROM = 0.2;
  const sceneFor = (f) => (f.alert ? "rainy" : f.chance >= MIXED_FROM ? "mixed" : "dry");
  const VERDICT = {
    rainy: "Take an umbrella tomorrow",
    mixed: "Mostly dry, but a shower is possible",
    dry: "Likely dry tomorrow",
  };

  let countTimer = 0;
  function countTo(node, target) {
    cancelAnimationFrame(countTimer);
    const calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (calm) { node.textContent = String(target); return; }
    const t0 = performance.now(), dur = 550;
    const tick = (now) => {
      const k = Math.min(1, (now - t0) / dur);
      node.textContent = String(Math.round(target * (1 - Math.pow(1 - k, 3))));
      if (k < 1) countTimer = requestAnimationFrame(tick);
    };
    countTimer = requestAnimationFrame(tick);
  }

  function render(f, stale, notice) {
    state.forecast = f;
    const kind = sceneFor(f);
    $("scene").className = "scene " + kind;
    $("town-name").textContent = f.name;
    $("state").hidden = true;
    $("hero-date").textContent = "Tomorrow · " + niceDate(f.target_date);
    countTo($("chance"), pct(f.chance));
    $("verdict").textContent = VERDICT[kind];
    const badge = $("alert");
    badge.hidden = false;
    badge.textContent = f.alert ? "Rain alert" : "No rain alert";
    badge.classList.toggle("calm", !f.alert);

    $("alert-level").textContent = "We show a rain alert when the chance is " + pct(f.alert_level) +
      "% or more. It is set low on purpose so we catch most rainy days, at the cost of some false alarms.";
    $("range").textContent = f.model_range
      ? "Model range " + pct(f.model_range[0]) + "% to " + pct(f.model_range[1]) + "% (how much the model's trees disagree)."
      : "";
    $("caveat").textContent = f.caveat;

    const list = $("why-list");
    list.replaceChildren();
    const level = { Strong: 3, Medium: 2, Some: 1 };
    for (const w of f.why || []) {
      const li = el("li");
      li.append(el("span", "", w.label));
      const dots = el("span", "dots");
      dots.setAttribute("role", "img");
      dots.setAttribute("aria-label", w.strength);
      for (let n = 1; n <= 3; n++) dots.append(el("i", n <= (level[w.strength] || 1) ? "on" : ""));
      li.append(dots);
      list.append(li);
    }
    $("why").hidden = !(f.why && f.why.length);

    const t = f.track_record || {};
    $("track-title").textContent = "How reliable is " + f.name + "?";
    if (t.enough_live_data) {
      $("track-text").textContent = "Over the last " + t.live_days + " days we said " + pct(t.live_avg_chance) +
        "% on average, and it rained on " + pct(t.live_rain_rate) + "% of those days.";
    } else if (f.test_pr_auc != null) {
      $("track-text").textContent = "In our 2024 to 2025 test, " + f.name + " scored " + f.test_pr_auc.toFixed(2) +
        " out of 1 (higher is better; 0.5 is guessing). Live tracking starts once enough check-ins come in.";
    } else {
      $("track-text").textContent = "Live tracking starts once enough check-ins come in.";
    }
    $("more-btn").hidden = false;
    if (notice) showOffline(notice);
    else if (stale) showOffline("You are offline. Showing the forecast saved at " + stale + ". It may be out of date.");
    else showOffline("");
  }

  function fail(message) {
    const s = $("state");
    s.hidden = false;
    s.classList.add("error");
    s.textContent = message;
    $("scene").className = "scene error";
    $("chance").textContent = "–";
    $("verdict").textContent = "No forecast right now";
    $("alert").hidden = true;
    $("hero-date").textContent = "";
    $("why").hidden = true; $("more-btn").hidden = true;
  }

  function showLoading() {
    $("scene").className = "scene loading";
    $("chance").textContent = "–";
    $("verdict").textContent = "Loading the forecast…";
    $("alert").hidden = true;
    $("hero-date").textContent = "";
    $("why").hidden = true; $("more-btn").hidden = true;
  }

  async function loadForecast(soft) {
    const key = state.town;
    const s = $("state");
    s.classList.remove("error");
    s.hidden = true;
    if (soft !== true) showLoading();
    try {
      const f = await api("/api/forecast/" + encodeURIComponent(key));
      if (key !== state.town) return;                 // the person switched town meanwhile
      store.set("forecast:" + key, JSON.stringify({ f, saved: new Date().toISOString() }));
      if (f.stale) {                                    // the server kept the last good forecast because the weather source is down
        const at = new Intl.DateTimeFormat("en-KE", { hour: "2-digit", minute: "2-digit", timeZone: TZ }).format(new Date(f.generated_at));
        render(f, null, "The weather source is not answering right now. Showing the forecast from " + at + ".");
      } else {
        render(f, null);
      }
    } catch (e) {
      if (key !== state.town) return;
      const saved = store.get("forecast:" + key);
      if (e.status === undefined && saved) {            // network failure: show the last saved forecast
        try {
          const { f, saved: at } = JSON.parse(saved);
          const when = new Intl.DateTimeFormat("en-KE", { hour: "2-digit", minute: "2-digit", day: "numeric", month: "short", timeZone: TZ }).format(new Date(at));
          render(f, when);
          return;
        } catch (err) { /* fall through to the message */ }
      }
      fail(e.status === 409 ? e.message : e.status === 503
        ? "The weather source is not reachable right now. Please try again later."
        : "Could not load the forecast. Check your connection and try again.");
    }
  }

  // ---- sheet and pull to refresh ---------------------------------------------------------------
  function openSheet() {
    const d = $("sheet");
    if (typeof d.showModal === "function") d.showModal(); else d.setAttribute("open", "");
  }
  function closeSheet() {
    const d = $("sheet");
    if (typeof d.close === "function") d.close(); else d.removeAttribute("open");
  }
  function wireSheet() {
    $("more-btn").addEventListener("click", openSheet);
    $("sheet-close").addEventListener("click", closeSheet);
    $("sheet").addEventListener("click", (ev) => { if (ev.target === $("sheet")) closeSheet(); });
  }

  function wirePull() {
    const ind = $("ptr");
    let y0 = null;
    window.addEventListener("touchstart", (e) => {
      y0 = window.scrollY <= 0 && !$("view-forecast").hidden && e.touches.length === 1 ? e.touches[0].clientY : null;
    }, { passive: true });
    window.addEventListener("touchmove", (e) => {
      if (y0 === null) return;
      const d = e.touches[0].clientY - y0;
      if (d <= 0) return;
      ind.hidden = false;
      ind.style.transform = "translateY(" + (Math.min(d, 90) - 40 + 12) + "px)";
      ind.classList.toggle("ready", d > 70);
    }, { passive: true });
    window.addEventListener("touchend", () => {
      if (y0 === null) return;
      const ready = ind.classList.contains("ready");
      y0 = null;
      ind.classList.remove("ready"); ind.hidden = true; ind.style.transform = "";
      if (ready) loadForecast(true);
    }, { passive: true });
  }

  // ---- towns ---------------------------------------------------------------------------------
  async function openTowns() {
    const live = $("towns-live"), next = $("towns-next");
    try {
      const data = await api("/api/towns");
      state.towns = data.towns;
    } catch (e) { /* keep the previous list */ }
    live.replaceChildren(); next.replaceChildren();
    for (const t of state.towns) {
      const li = el("li");
      if (t.status === "live") {
        const b = el("button", "row"); b.type = "button";
        b.append(el("b", "", t.name), el("span", "pill", "Live"));
        b.addEventListener("click", () => { state.town = t.key; store.set("town", t.key); location.hash = "#/"; paintChips(); loadForecast(); });
        li.append(b); live.append(li);
      } else {
        const d = el("div", "row");
        const left = el("span", "", t.name);
        left.append(el("span", "sub", "Team checks done: " + t.team_checks_done + " of " + t.team_checks_total));
        d.append(left, el("span", "pill " + t.status, t.status === "testing" ? "Testing" : "Collecting data"));
        li.append(d); next.append(li);
      }
    }
  }

  // ---- feedback ------------------------------------------------------------------------------
  const sentKey = (kind, town, date) => "sent:" + kind + ":" + town + ":" + date;

  async function openFeedback() {
    const town = state.town;
    // yesterday's check-in
    const text = $("checkin-text"), buttons = $("checkin-buttons"), thanks = $("checkin-thanks");
    buttons.hidden = true; thanks.hidden = true;
    text.textContent = "Loading…";
    try {
      const c = await api("/api/checkin/" + encodeURIComponent(town));
      if (!c.available) {
        text.textContent = "The check-in appears once we have yesterday's forecast for " + ((state.forecast && state.forecast.name) || "this town") + ".";
      } else if (store.get(sentKey("outcome", town, c.target_date))) {
        text.textContent = "You already told us about " + niceDate(c.target_date) + ". Thank you.";
      } else {
        text.textContent = "We said " + pct(c.chance) + "% chance of rain yesterday. Did it rain (1 mm or more)?";
        buttons.hidden = false;
        buttons.dataset.date = c.target_date;
        for (const b of buttons.querySelectorAll("button")) { b.disabled = false; b.setAttribute("aria-pressed", "false"); }
      }
    } catch (e) { text.textContent = "Could not load the check-in. Please try again later."; }

    // rating (for today's forecast)
    state.stars = 0; state.tag = null;
    paintStars();
    for (const t of document.querySelectorAll(".tag")) t.setAttribute("aria-pressed", "false");
    $("rating-thanks").hidden = true;
    $("rating-send").disabled = true;

    // answered questions
    try {
      const faq = await api("/api/faq");
      for (const old of document.querySelectorAll("#faq details[data-live]")) old.remove();
      for (const item of faq.items) {
        const d = el("details"); d.dataset.live = "1";
        d.append(el("summary", "", item.question), el("p", "", item.answer));
        $("faq").append(d);
      }
    } catch (e) { /* the built-in answers still show */ }
  }

  function paintStars() {
    const wrap = $("stars");
    if (!wrap.children.length) {
      for (let n = 1; n <= 5; n++) {
        const b = el("button", "star"); b.type = "button";
        b.setAttribute("role", "radio"); b.setAttribute("aria-label", n + (n === 1 ? " star" : " stars"));
        b.dataset.n = String(n);
        b.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5l2.9 6.1 6.6.8-4.9 4.6 1.3 6.6L12 17.3 6.1 20.6l1.3-6.6L2.5 9.4l6.6-.8z"/></svg>';
        b.addEventListener("click", () => { state.stars = n; paintStars(); $("rating-send").disabled = false; });
        wrap.append(b);
      }
    }
    for (const b of wrap.children) {
      const on = Number(b.dataset.n) <= state.stars;
      b.classList.toggle("on", on);
      b.setAttribute("aria-checked", String(Number(b.dataset.n) === state.stars));
    }
  }

  function wireFeedback() {
    $("checkin-buttons").addEventListener("click", async (ev) => {
      const b = ev.target.closest("button[data-outcome]");
      if (!b) return;
      const date = $("checkin-buttons").dataset.date;
      for (const x of $("checkin-buttons").querySelectorAll("button")) x.disabled = true;
      b.setAttribute("aria-pressed", "true");
      try {
        await post("/api/feedback/outcome", { town: state.town, target_date: date, outcome: b.dataset.outcome });
        store.set(sentKey("outcome", state.town, date), "1");
        $("checkin-thanks").hidden = false;
      } catch (e) {
        $("checkin-thanks").textContent = e.status === 429 ? "Too many requests. Please wait a minute." : "Could not send. Please try again.";
        $("checkin-thanks").hidden = false;
        for (const x of $("checkin-buttons").querySelectorAll("button")) x.disabled = false;
      }
    });

    $("tags").addEventListener("click", (ev) => {
      const t = ev.target.closest("button[data-tag]");
      if (!t) return;
      state.tag = state.tag === t.dataset.tag ? null : t.dataset.tag;
      for (const x of document.querySelectorAll(".tag")) x.setAttribute("aria-pressed", String(x.dataset.tag === state.tag));
    });

    $("rating-send").addEventListener("click", async () => {
      if (!state.forecast || !state.stars) return;
      const body = { town: state.town, target_date: state.forecast.target_date, stars: state.stars, tag: state.tag };
      $("rating-send").disabled = true;
      try {
        await post("/api/feedback/rating", body);
        $("rating-thanks").textContent = "Thank you for rating.";
        $("rating-thanks").hidden = false;
      } catch (e) {
        $("rating-thanks").textContent = e.status === 429 ? "Too many requests. Please wait a minute." : "Could not send. Please try again.";
        $("rating-thanks").hidden = false;
        $("rating-send").disabled = false;
      }
    });

    $("ask-send").addEventListener("click", async () => {
      const input = $("ask-input");
      const text = input.value.trim();
      if (text.length < 3) { input.focus(); return; }
      $("ask-send").disabled = true;
      try {
        await post("/api/feedback/question", { town: state.town, text });
        input.value = "";
        $("ask-thanks").textContent = "Thanks. We read every question.";
      } catch (e) {
        $("ask-thanks").textContent = e.status === 429 ? "Too many requests. Please wait a minute." : "Could not send. Please try again.";
      }
      $("ask-thanks").hidden = false;
      $("ask-send").disabled = false;
    });

    $("request-town").addEventListener("click", () => {
      location.hash = "#/feedback";
      setTimeout(() => { $("ask-input").value = "Please add my town: "; $("ask-input").focus(); }, 50);
    });
  }

  // ---- start ---------------------------------------------------------------------------------
  function start() {
    const saved = store.get("town");
    if (saved && /^[a-z][a-z0-9_-]{1,30}$/.test(saved)) state.town = saved;
    window.addEventListener("hashchange", route);
    window.addEventListener("online", () => loadForecast(true));
    wireFeedback();
    wireSheet();
    wirePull();
    paintChips();
    route();
    loadForecast();
    loadTownList();
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => { /* optional */ });
  }
  start();
})();
