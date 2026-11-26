/* Page wiring for the typing test. */
(() => {
  const { samples, ratings, average } = window.TYPING_CONFIG;
  const $ = (id) => document.getElementById(id);
  const SCORE_KEY = "typing-speed-scores";
  const input = $("input"); // a hidden textarea: it makes phone keyboards work too

  const state = { duration: 60, phase: "ready", target: "", chars: [], typed: "", strokes: 0, misses: 0, startedAt: 0, timer: 0 };

  /* ---------- the passage ---------- */
  function buildPassage() {
    const box = $("text");
    box.textContent = "";
    state.chars = [];
    let word = null;
    for (const ch of state.target) {
      const span = document.createElement("span");
      span.className = "ch";
      span.textContent = ch;
      if (ch === " ") {
        word = null;
        box.appendChild(span);
      } else {
        if (!word) { word = document.createElement("span"); word.className = "word"; box.appendChild(word); }
        word.appendChild(span);
      }
      state.chars.push(span);
    }
    paint(0);
  }

  function paint(i) {
    const el = state.chars[i];
    if (!el) return;
    const n = state.typed.length;
    let cls = "";
    if (i < n) cls = state.typed[i] === state.target[i] ? " ok" : " bad";
    else if (i === n && state.phase !== "done") cls = " cur";
    el.className = "ch" + cls;
  }

  function repaint(from, to) {
    for (let i = Math.max(0, from); i <= Math.min(to, state.chars.length - 1); i++) paint(i);
  }

  function scrollToCurrent() {
    const cur = state.chars[Math.min(state.typed.length, state.chars.length - 1)];
    const line = parseFloat(getComputedStyle($("text")).lineHeight) || 32;
    $("passage").scrollTop = Math.max(0, cur.offsetTop - line);
  }

  /* ---------- stats ---------- */
  function showStats(elapsed) {
    const s = computeStats(state.target, state.typed, elapsed, state.strokes, state.misses);
    $("statTime").textContent = Math.max(0, Math.ceil(state.duration - elapsed));
    $("statWpm").textContent = Math.round(s.wpm);
    $("statAcc").textContent = Math.round(s.accuracy) + "%";
    $("bar").style.width = Math.min(100, (elapsed / state.duration) * 100) + "%";
    return s;
  }

  function tick() {
    const elapsed = (performance.now() - state.startedAt) / 1000;
    if (elapsed >= state.duration) finish(state.duration);
    else showStats(elapsed);
  }

  /* ---------- test flow ---------- */
  function restart() {
    clearInterval(state.timer);
    Object.assign(state, { phase: "ready", typed: "", strokes: 0, misses: 0 });
    state.target = buildText(samples, state.duration);
    buildPassage();
    input.value = "";
    input.readOnly = false;
    $("passage").scrollTop = 0;
    $("results").hidden = true;
    showStats(0);
    $("hint").textContent = "Click the text and start typing. The timer starts on your first key. Press Esc to restart.";
    input.focus({ preventScroll: true });
  }

  function onInput() {
    if (state.phase === "done") return;
    let value = input.value;
    if (value.length > state.target.length) value = input.value = value.slice(0, state.target.length);
    if (state.phase === "ready" && value.length) {
      state.phase = "running";
      state.startedAt = performance.now();
      state.timer = setInterval(tick, 100);
      $("hint").textContent = "";
    }
    const before = state.typed.length;
    for (let i = before; i < value.length; i++) { // count only newly typed characters
      state.strokes++;
      if (value[i] !== state.target[i]) state.misses++;
    }
    state.typed = value;
    repaint(Math.min(before, value.length) - 1, Math.max(before, value.length) + 1);
    scrollToCurrent();
    if (value.length >= state.target.length) finish((performance.now() - state.startedAt) / 1000);
    else showStats((performance.now() - state.startedAt) / 1000);
  }

  function finish(elapsed) {
    clearInterval(state.timer);
    state.phase = "done";
    input.readOnly = true;
    input.blur();
    repaint(state.typed.length, state.typed.length);

    const s = showStats(elapsed);
    const { title, message } = ratingFor(ratings, s.wpm);
    const diff = Math.round(s.wpm - average);
    $("rWpm").textContent = Math.round(s.wpm);
    $("rTitle").textContent = title;
    $("rMessage").textContent = message;
    $("rCompare").textContent = diff >= 0 ? `${diff} WPM above the ${average} WPM average` : `${-diff} WPM below the ${average} WPM average`;
    $("rDetails").textContent = `${Math.round(s.accuracy)}% accuracy · raw speed ${Math.round(s.rawWpm)} WPM · ${s.misses} wrong keystrokes`;
    const rank = s.correct >= 10 ? saveScore(s) : null;
    $("rRank").textContent = rank === 1 ? "New high score!" : rank ? `#${rank} on your high-score list` : "";
    $("results").hidden = false;
    $("hint").textContent = "";
    renderScores();
  }

  /* ---------- high scores (kept in this browser) ---------- */
  function loadScores() {
    try {
      const list = JSON.parse(localStorage.getItem(SCORE_KEY) || "[]");
      return Array.isArray(list) ? list : [];
    } catch (e) { return []; }
  }

  function saveScore(s) {
    const entry = { wpm: Math.round(s.wpm * 10) / 10, accuracy: Math.round(s.accuracy * 10) / 10,
                    seconds: state.duration, date: new Date().toISOString().slice(0, 10) };
    const top = [...loadScores(), entry].sort((a, b) => b.wpm - a.wpm || b.accuracy - a.accuracy).slice(0, 10);
    try { localStorage.setItem(SCORE_KEY, JSON.stringify(top)); } catch (e) {}
    const index = top.indexOf(entry);
    return index === -1 ? null : index + 1;
  }

  function renderScores() {
    const list = $("scores");
    const scores = loadScores().slice(0, 5);
    list.textContent = "";
    if (!scores.length) {
      const item = document.createElement("li");
      item.className = "empty";
      item.textContent = "No scores yet. Finish a test to set one.";
      list.appendChild(item);
      return;
    }
    for (const s of scores) {
      const item = document.createElement("li");
      item.textContent = `${Math.round(s.wpm)} WPM · ${Math.round(s.accuracy)}% · ${s.seconds}s · ${s.date}`;
      list.appendChild(item);
    }
  }

  /* ---------- events ---------- */
  input.addEventListener("input", onInput);
  input.addEventListener("paste", (e) => e.preventDefault()); // no cheating
  input.addEventListener("drop", (e) => e.preventDefault());
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") restart(); });
  $("newText").addEventListener("click", restart);
  $("retry").addEventListener("click", restart);
  $("clearScores").addEventListener("click", () => {
    if (confirm("Delete all saved high scores?")) { try { localStorage.removeItem(SCORE_KEY); } catch (e) {} renderScores(); }
  });
  $("durations").addEventListener("click", (e) => {
    const button = e.target.closest("button[data-seconds]");
    if (!button) return;
    state.duration = Number(button.dataset.seconds);
    $("durations").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    restart();
  });

  state.duration = Number($("durations").querySelector("[aria-pressed=true]").dataset.seconds);
  renderScores();
  restart();
})();
