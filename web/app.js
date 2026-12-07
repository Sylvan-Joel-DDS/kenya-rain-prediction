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
    if (view === "feedback") openFeedback();
    if (view === "towns") openTowns();
    window.scrollTo(0, 0);
  }

  // ---- forecast ------------------------------------------------------------------------------
  function showOffline(msg) {
    const n = $("offline");
    n.textContent = msg || "";
    n.hidden = !msg;
  }

  function render(f, stale) {
    state.forecast = f;
    $("town-name").textContent = f.name;
    $("state").hidden = true;
    $("hero").hidden = false;
    $("hero-date").textContent = "Tomorrow · " + niceDate(f.target_date);
    $("chance").textContent = String(pct(f.chance));
    const badge = $("alert");
    badge.textContent = f.alert ? "Rain alert: carry an umbrella" : "No rain alert";
    badge.classList.toggle("calm", !f.alert);
    $("meter-fill").style.width = pct(f.chance) + "%";
    $("meter-mark").style.left = "calc(" + pct(f.alert_level) + "% - 1px)";
    $("alert-level").textContent = "Alert level " + pct(f.alert_level) + "%";
    $("range").textContent = f.model_range
      ? "Model range " + pct(f.model_range[0]) + "% to " + pct(f.model_range[1]) + "% (how much the model's trees disagree)."
      : "";
    $("caveat").textContent = f.caveat;

    const list = $("why-list");
    list.replaceChildren();
    const width = { Strong: 90, Medium: 60, Some: 30 };
    for (const w of f.why || []) {
      const li = el("li");
      li.append(el("span", "", w.label), el("b", "", w.strength));
      const track = el("div", "track"), fill = el("div", "fill");
      fill.style.width = (width[w.strength] || 30) + "%";
      track.append(fill);
      li.append(track);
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
    $("track").hidden = false;
    $("rate-link").hidden = false;
    if (stale) showOffline("You are offline. Showing the forecast saved at " + stale + ". It may be out of date.");
    else showOffline("");
  }

  function fail(message) {
    const s = $("state");
    s.hidden = false;
    s.classList.add("error");
    s.textContent = message;
    $("hero").hidden = true; $("why").hidden = true; $("track").hidden = true; $("rate-link").hidden = true;
  }

  async function loadForecast() {
    const key = state.town;
    const s = $("state");
    s.classList.remove("error");
    s.hidden = false;
    s.textContent = "Loading the forecast…";
    try {
      const f = await api("/api/forecast/" + encodeURIComponent(key));
      store.set("forecast:" + key, JSON.stringify({ f, saved: new Date().toISOString() }));
      render(f, null);
    } catch (e) {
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
        b.addEventListener("click", () => { state.town = t.key; store.set("town", t.key); location.hash = "#/"; loadForecast(); });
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
    $("town-btn").addEventListener("click", () => { location.hash = "#/towns"; });
    window.addEventListener("hashchange", route);
    window.addEventListener("online", loadForecast);
    wireFeedback();
    route();
    loadForecast();
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => { /* optional */ });
  }
  start();
})();
