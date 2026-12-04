/* Curious Byte — The Intelligence Lab.
 * Static, offline-capable replay of prerecorded experiment results.
 * There is NO AI integration here: no API calls, no SDK, no keys. Everything runs in the browser
 * from the JSON files in ./data/. Visitor scores live in memory only (nothing is stored or sent). */
"use strict";

const CONFIG = {
  EPISODE_URL: null,                      // set after the episode is published — never invented
  DATA_DIR: "data/",
};
const Q = new URLSearchParams(location.search);
const RECORD = Q.get("record") === "1";
const SPEED = Math.max(0.25, Math.min(4, parseFloat(Q.get("speed") || "1")));
const COLORS = ["#efe9dc", "#2f6fdb", "#d8473f", "#2f9e55", "#f2c230", "#8a8f98", "#c04fb0", "#f08a24", "#5bc0eb", "#8b2e3c"];
const COLOR_NAMES = ["empty", "blue", "red", "green", "yellow", "grey", "magenta", "orange", "sky", "maroon"];
const D = {};                               // loaded data
const YOU = {};                             // exp -> {taskId: true|false}
window.LAB = { ready: false, replaying: false };

/* ------------------------------------------------------------------ helpers */
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
function h(html) { const t = document.createElement("template"); t.innerHTML = html.trim(); return t.content.firstElementChild; }
function svgEl(tag, attrs = {}) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  return e;
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms / SPEED));
const pill = (ok) => ok === null || ok === undefined ? `<span class="pill na">Not Evaluated</span>`
  : ok ? `<span class="pill ok">✓ Correct</span>` : `<span class="pill bad">✗ Wrong</span>`;

async function loadJSON(name) {
  try {
    const r = await fetch(CONFIG.DATA_DIR + name, { cache: "no-cache" });
    if (!r.ok) throw new Error(r.status);
    return await r.json();
  } catch (e) {
    console.warn("data unavailable:", name);
    return null;
  }
}

function notEvaluated(task, what = "The AI") {
  const why = task && task.status === "infra_failure"
    ? "The request failed for technical reasons (not a model result), so there is no answer to show."
    : "No recorded result exists for this task yet.";
  return `<div class="not-evaluated"><b>Not Evaluated.</b> ${esc(what)} hasn't taken this test yet. ${why} We never fill the gap with a made-up answer.</div>`;
}
function aiMeta(ai) {
  if (!ai) return "";
  const u = ai.usage || {};
  return `<div class="ai-meta">Model: ${esc(ai.resolved_model || "?")} · recorded ${esc((ai.evaluated_at || "").slice(0, 10))}` +
    (u.output_tokens ? ` · ${u.input_tokens} in / ${u.output_tokens} out tokens` : "") + `</div>`;
}
function setYou(exp, id, ok) { (YOU[exp] = YOU[exp] || {})[id] = ok; renderScoreboard(); }
function youLine(node, ok, text) { node.className = "your-result " + (ok ? "ok" : "bad"); node.textContent = text; }

/* ---------- reusable replay controller: play / pause / step / restart / speed ---------- */
class Replayer {
  constructor(container, n, onStep, { interval = 900, label = "step" } = {}) {
    this.n = n; this.i = 0; this.onStep = onStep; this.interval = interval; this.timer = null; this.label = label;
    container.innerHTML = "";
    const mk = (txt, title, fn) => { const b = h(`<button class="btn btn-small btn-ghost" title="${title}" aria-label="${title}">${txt}</button>`); b.onclick = fn; container.append(b); return b; };
    mk("⏮", "Restart", () => { this.pause(); this.go(0); });
    mk("◀", "Step back", () => { this.pause(); this.go(this.i - 1); });
    this.playBtn = mk("▶", "Play", () => (this.timer ? this.pause() : this.play()));
    mk("▶|", "Step forward", () => { this.pause(); this.go(this.i + 1); });
    this.speedSel = h(`<select aria-label="Speed"><option value="0.5">0.5×</option><option value="1" selected>1×</option><option value="2">2×</option></select>`);
    container.append(this.speedSel);
    this.counter = h(`<span class="counter"></span>`); container.append(this.counter);
    this.go(0);
  }
  go(i) { this.i = Math.max(0, Math.min(this.n, i)); this.counter.textContent = `${this.label} ${this.i} / ${this.n}`; this.onStep(this.i); }
  play() {
    if (this.i >= this.n) this.go(0);
    this.playBtn.textContent = "⏸"; window.LAB.replaying = true;
    const tick = () => {
      if (this.i >= this.n) { this.pause(); window.LAB.replayDone = true; return; }
      this.go(this.i + 1);
      this.timer = setTimeout(tick, this.interval / (parseFloat(this.speedSel.value) * SPEED));
    };
    this.timer = setTimeout(tick, 350 / SPEED);
  }
  pause() { clearTimeout(this.timer); this.timer = null; this.playBtn.textContent = "▶"; window.LAB.replaying = false; }
}

function picker(node, tasks, labelFn, onPick, exp) {
  node.innerHTML = "";
  tasks.forEach((t, k) => {
    const dot = t.status === "evaluated" ? (t.correct ? "ok" : "bad") : "na";
    const b = h(`<button class="pick" role="tab" data-id="${esc(t.id)}">${esc(labelFn(t, k))}<span class="dot ${dot}" title="AI: ${dot === "na" ? "not evaluated" : dot === "ok" ? "correct" : "wrong"}"></span></button>`);
    b.onclick = () => { node.querySelectorAll(".pick").forEach((x) => x.classList.toggle("active", x === b)); onPick(t); };
    node.append(b);
  });
  const want = Q.get("exp") === exp && Q.get("task");
  const first = (want && node.querySelector(`[data-id="${CSS.escape(want)}"]`)) || node.querySelector(".pick");
  if (first) first.click();
}

/* ================================================================== 1. WATER JUGS */
const Jugs = {
  allowed(op, rules, fills) {
    for (const r of rules) {
      if (r[0] === "no_empty" && op[0] === "EMPTY") return "emptying a jug is not allowed";
      if (r[0] === "no_empty_jug" && op[0] === "EMPTY" && op[1] === r[1]) return `emptying jug ${r[1]} is not allowed`;
      if (r[0] === "one_way_pour" && op[0] === "POUR" && (op[1] !== r[1] || op[2] !== r[2])) return `only pouring ${r[1]}→${r[2]} is allowed`;
      if (r[0] === "no_fill" && op[0] === "FILL" && op[1] === r[1]) return `jug ${r[1]} can't be filled from the tap`;
      if (r[0] === "max_fills" && op[0] === "FILL" && fills >= r[1]) return `only ${r[1]} fills are allowed`;
    }
    return null;
  },
  apply(st, op, caps) {
    const v = { A: st[0], B: st[1] }, c = { A: caps[0], B: caps[1] };
    if (op[0] === "FILL") v[op[1]] = c[op[1]];
    else if (op[0] === "EMPTY") v[op[1]] = 0;
    else { const amt = Math.min(v[op[1]], c[op[2]] - v[op[2]]); v[op[1]] -= amt; v[op[2]] += amt; }
    return [v.A, v.B];
  },
  parse(s) {
    const t = String(s).toUpperCase().replace(/\s+TO\s+/g, "->").replace(/→/g, "->").replace(/\s+/g, "");
    for (const k of ["FILL", "EMPTY"]) if (t.startsWith(k) && ["A", "B"].includes(t.slice(k.length))) return [k, t.slice(k.length)];
    if (t.startsWith("POUR") && t.includes("->")) { const [x, y] = t.slice(4).split("->"); if (x !== y && "AB".includes(x) && "AB".includes(y) && x && y) return ["POUR", x, y]; }
    return null;
  },
  label(op) { return op[0] === "POUR" ? `Pour ${op[1]} → ${op[2]}` : `${op[0][0] + op[0].slice(1).toLowerCase()} ${op[1]}`; },
};

function initJugs() {
  const data = D.memorization;
  if (!data) return sectionUnavailable("jugs");
  const svg = $("#jug-svg"), status = $("#jug-status"), you = $("#jug-you"), box = $("#jug-ai-box");
  let task, st, fills, steps, done;
  const OPS = [["FILL", "A"], ["FILL", "B"], ["EMPTY", "A"], ["EMPTY", "B"], ["POUR", "A", "B"], ["POUR", "B", "A"]];

  function draw(state, flash) {
    const [ca, cb] = task.capacities, maxC = Math.max(ca, cb), unit = 230 / maxC;
    svg.innerHTML = "";
    const jugs = [["A", ca, state[0], 90], ["B", cb, state[1], 320]];
    const g0 = svgEl("g"); svg.append(g0);
    // tap
    g0.append(svgEl("path", { d: "M10 30 h70 v18 h-14 v10 h-14 v-10 h-42z", fill: "#52616B" }));
    for (const [name, cap, amt, x] of jugs) {
      const H = cap * unit, y0 = 300 - H, w = 110;
      const g = svgEl("g", { class: flash && flash.jug === name ? "shake" : "" });
      g.append(svgEl("rect", { x, y: y0, width: w, height: H, rx: 10, class: "jug-glass" }));
      const water = svgEl("rect", { x: x + 3, y: 300 - amt * unit, width: w - 6, height: Math.max(0, amt * unit - 2), rx: 7, class: "jug-water" + (flash && flash.jug === name && flash.bad ? " bad" : "") });
      g.append(water);
      for (let l = 1; l < cap; l++) g.append(svgEl("line", { x1: x + w - 22, x2: x + w - 4, y1: 300 - l * unit, y2: 300 - l * unit, class: "jug-tick" }));
      const t1 = svgEl("text", { x: x + w / 2, y: 322, "text-anchor": "middle", class: "jug-label" }); t1.textContent = `${name} · ${cap} L`;
      const t2 = svgEl("text", { x: x + w / 2, y: Math.min(y0 - 10, 290), "text-anchor": "middle", class: "jug-amt" }); t2.textContent = `${amt} L`;
      g.append(t1, t2); svg.append(g);
    }
    if (flash && flash.pour) {
      const [from] = flash.pour; const x1 = from === "A" ? 200 : 320, x2 = from === "A" ? 330 : 190;
      svg.append(svgEl("path", { d: `M${x1} 60 Q ${(x1 + x2) / 2} 10 ${x2} 70`, class: "pour-stream on", fill: "none" }));
    }
    const tgt = svgEl("text", { x: 260, y: 24, "text-anchor": "middle", class: "jug-amt" }); tgt.textContent = `goal: exactly ${task.target} L`;
    svg.append(tgt);
  }

  function reset() { st = [0, 0]; fills = 0; steps = []; done = false; draw(st); status.textContent = "Both jugs start empty."; you.textContent = ""; }

  function taskText() {
    const [ca, cb] = task.capacities;
    $("#jug-task").innerHTML = `<b>${task.variant === "standard" ? "The familiar version" : "One rule changed"}.</b> Jug A holds ${ca} L, jug B holds ${cb} L. Get exactly <b>${task.target} L</b> in one jug.` +
      (task.rule_text ? `<span class="rule">New rule: ${esc(task.rule_text)}</span>` : "");
  }

  const ctr = $("#jug-controls"); ctr.innerHTML = "";
  for (const op of OPS) {
    const b = h(`<button class="btn btn-small">${Jugs.label(op)}</button>`);
    b.onclick = () => {
      if (done) return;
      const why = Jugs.allowed(op, task.rules, fills);
      const nxt = Jugs.apply(st, op, task.capacities);
      if (why) { draw(st, { jug: op[1], bad: true }); status.textContent = `Not allowed: ${why}.`; return; }
      if (nxt[0] === st[0] && nxt[1] === st[1]) { status.textContent = "That does nothing."; return; }
      st = nxt; fills += op[0] === "FILL"; steps.push(op);
      draw(st, op[0] === "POUR" ? { pour: [op[1]] } : null);
      status.textContent = `${steps.length} step${steps.length > 1 ? "s" : ""}: ${Jugs.label(op)}.`;
      if (st.includes(task.target)) {
        done = true; const best = task.expected.shortest_length;
        youLine(you, true, `You did it in ${steps.length} steps${best ? ` (shortest possible: ${best})` : ""}.`);
        setYou("memorization", task.id, true);
      }
    };
    ctr.append(b);
  }
  $("#jug-reset").onclick = reset;
  $("#jug-impossible").onclick = () => {
    const ok = !task.expected.solvable;
    youLine(you, ok, ok ? "Right: under these rules it really is impossible. The solver searched every reachable state."
      : `Not quite: it can be done in ${task.expected.shortest_length} steps.`);
    setYou("memorization", task.id, ok);
  };

  async function animate(seq, label) {
    reset(); let s = [0, 0];
    const rep = $("#jug-replay");
    new Replayer(rep, seq.length, (i) => {
      s = [0, 0];
      for (let k = 0; k < i; k++) s = seq[k].after || s;
      const ev = seq[i - 1];
      draw(s, ev ? (ev.ok === false ? { jug: (ev.op || [])[1], bad: true } : ev.op && ev.op[0] === "POUR" ? { pour: [ev.op[1]] } : null) : null);
      status.textContent = ev ? `${label} step ${i}: ${ev.step}${ev.ok === false ? `  ✗ ${ev.error}` : ""}` : `${label}: ready.`;
      box.querySelectorAll("li").forEach((li, k) => li.style.background = k === i - 1 ? "#F4C75E66" : "");
    }, { interval: 1000 }).play();
  }

  $("#jug-truth").onclick = () => {
    const sol = task.expected.shortest_solution;
    if (!sol) { box.innerHTML = `<div class="ai-card"><h5>Solver</h5>Impossible. Breadth-first search tried every reachable state, and none of them holds ${task.target} L.</div>`; reset(); return; }
    let s = [0, 0];
    const seq = sol.map((txt) => { const op = Jugs.parse(txt); const after = Jugs.apply(s, op, task.capacities); s = after; return { step: txt, op, after, ok: true }; });
    box.innerHTML = `<div class="ai-card"><h5>Solver: shortest solution (${sol.length} steps)</h5><ol>${sol.map((x) => `<li>${esc(x)}</li>`).join("")}</ol></div>`;
    animate(seq, "Solver");
  };

  $("#jug-ai").onclick = () => {
    if (task.status !== "evaluated") { box.innerHTML = notEvaluated(task); $("#jug-replay").innerHTML = ""; return; }
    const r = task.ai.response || {}, sc = task.ai.score || {}, v = sc.validation || { trace: [] };
    const trapped = sc.works_only_under_old_rules;
    box.innerHTML = `<div class="ai-card">${pill(task.correct)}<h5>The AI's recorded answer</h5>
      <p><b>It said:</b> ${r.solvable ? `solvable, in ${(r.steps || []).length} steps` : "impossible"}${task.expected.solvable ? "" : " · truth: impossible"}</p>
      ${(r.steps || []).length ? `<ol>${v.trace.map((e) => `<li class="${e.ok ? "" : "bad"}">${esc(e.step)}${e.ok ? "" : ` ✗ ${esc(e.error)}`}</li>`).join("")}</ol>` : ""}
      ${r.explanation ? `<blockquote>${esc(r.explanation)}</blockquote>` : ""}
      ${trapped ? `<p class="hand" style="font-size:1.3rem;color:var(--red)">This answer works under the OLD rules but breaks the new one. That's the memorization trap!</p>` : ""}
      ${aiMeta(task.ai)}</div>`;
    if (v.trace.length) animate(v.trace, "AI"); else { reset(); $("#jug-replay").innerHTML = ""; status.textContent = "The AI submitted no steps."; }
  };

  picker($("#jug-picker"), data.tasks, (t) => `Pair ${t.pair.split("-")[1]} · ${t.variant === "standard" ? "familiar" : "changed"}`,
    (t) => { task = t; taskText(); reset(); box.innerHTML = ""; $("#jug-replay").innerHTML = ""; }, "memorization");
}

/* ================================================================== 2. BYTISH */
function bytishEval(expr, lex) {
  const st = [], trace = [];
  for (const w of expr.split(/\s+/)) {
    if (["zor", "vek", "nux"].includes(w)) {
      const y = st.pop(), x = st.pop();
      const v = w === "zor" ? x + y : w === "vek" ? x * y : y - x;
      st.push(v); trace.push({ w, stack: [...st], note: w === "nux" ? `${y} − ${x}` : `${x} ${w === "zor" ? "+" : "×"} ${y}` });
    } else if (w.endsWith("ki") && lex[w.slice(0, -2)] !== undefined) {
      st.push(2 * lex[w.slice(0, -2)]); trace.push({ w, stack: [...st], note: `2 × ${lex[w.slice(0, -2)]}` });
    } else { st.push(lex[w]); trace.push({ w, stack: [...st], note: String(lex[w]) }); }
  }
  return { value: st[0], trace };
}

function initBytish() {
  const data = D.alien_language;
  if (!data) return sectionUnavailable("bytish");
  $("#bytish-examples").innerHTML = data.examples.map((e) => `<div class="ex"><span class="w">${esc(e.bytish)}</span><span class="v">= ${e.value}</span></div>`).join("");
  let task;
  const you = $("#bytish-you"), box = $("#bytish-ai-box"), stackNode = $("#bytish-stack");
  $("#bytish-form").onsubmit = (e) => {
    e.preventDefault();
    const g = parseInt($("#bytish-guess").value, 10); if (Number.isNaN(g)) return;
    const ok = g === task.expected.answer;
    youLine(you, ok, ok ? `Correct! It's ${task.expected.answer}.` : `Not quite. You said ${g}. Reveal the decoder ring to see why.`);
    setYou("alien_language", task.id, ok);
  };
  $("#bytish-reveal").onclick = () => {
    if (task.status !== "evaluated") { box.innerHTML = notEvaluated(task); return; }
    const r = task.ai.response || {};
    box.innerHTML = `<div class="ai-card">${pill(task.correct)}<h5>The AI answered <span style="font-size:1.5em">${esc(r.answer)}</span> · correct answer: ${task.expected.answer}</h5>
      ${r.reasoning ? `<blockquote>${esc(r.reasoning)}</blockquote>` : ""}${aiMeta(task.ai)}</div>`;
  };
  $("#bytish-decoder").onclick = async () => {
    const lex = data.hidden_grammar.lexicon;
    const words = Object.entries(lex).sort((a, b) => a[1] - b[1]).map(([w, v]) => `<code>${esc(w)}</code>=${v}`).join(" · ");
    box.insertAdjacentHTML("beforeend", `<div class="decoder"><b>Decoder ring.</b> ${words}. A <code>-ki</code> ending doubles a number.
      Operators come <i>after</i> the two numbers: <code>x y zor</code> = x+y, <code>x y vek</code> = x×y, <code>x y nux</code> = y−x (backwards!).</div>`);
    const { value, trace } = bytishEval(task.bytish, lex);
    stackNode.innerHTML = trace.map((t, i) => `<span class="tok" data-i="${i}">${esc(t.w)}</span>`).join("") + `<div class="stack"></div>`;
    const stackBox = stackNode.querySelector(".stack");
    for (let i = 0; i < trace.length; i++) {
      stackNode.querySelectorAll(".tok").forEach((n, k) => { n.classList.toggle("on", k === i); if (k < i) n.classList.add("done"); });
      stackBox.innerHTML = trace[i].stack.map((v, k) => `<span class="sv" title="${k === trace[i].stack.length - 1 ? esc(trace[i].note) : ""}">${v}</span>`).join("");
      await sleep(700);
    }
    stackNode.insertAdjacentHTML("beforeend", `<p class="hand" style="width:100%;font-size:1.4rem">= ${value}</p>`);
  };
  picker($("#bytish-picker"), data.tasks, (t, k) => `#${k + 1}`, (t) => {
    task = t; you.textContent = ""; box.innerHTML = ""; stackNode.innerHTML = ""; $("#bytish-guess").value = "";
    $("#bytish-challenge").innerHTML = `${esc(t.bytish)}<small>${esc(t.note)}</small>`;
  }, "alien_language");
}

/* ================================================================== 3. PATTERNS */
function gridNode(g, { cs = 26, editor = false, wrong = null } = {}) {
  const R = g.length, C = g[0].length;
  const n = h(`<div class="grid${editor ? " editor" : ""}" style="grid-template-columns:repeat(${C},var(--cs));--cs:${cs}px"></div>`);
  g.forEach((row, r) => row.forEach((v, c) => {
    const b = document.createElement(editor ? "button" : "span");
    b.className = "cell" + (wrong && wrong[r] && wrong[r][c] ? " wrong" : "");
    b.style.background = COLORS[v] || "#000"; b.dataset.r = r; b.dataset.c = c;
    if (editor) b.setAttribute("aria-label", `row ${r + 1} column ${c + 1}: ${COLOR_NAMES[v]}`);
    n.append(b);
  }));
  return n;
}
/* Track every coloured cell through the rule so the reveal can animate real movement. */
function trackTransform(g, rule) {
  const R = g.length, C = g[0].length; let cells = [];
  g.forEach((row, r) => row.forEach((v, c) => v && cells.push({ r0: r, c0: c, r, c, v })));
  const geo = {
    identity: (r, c) => [r, c, R, C], rot90: (r, c) => [c, R - 1 - r, C, R], rot180: (r, c) => [R - 1 - r, C - 1 - c, R, C],
    rot270: (r, c) => [C - 1 - c, r, C, R], flip_h: (r, c) => [r, C - 1 - c, R, C], flip_v: (r, c) => [R - 1 - r, c, R, C],
    transpose: (r, c) => [c, r, C, R], anti_transpose: (r, c) => [C - 1 - c, R - 1 - r, C, R],
  }[rule.geometry];
  let NR = R, NC = C;
  cells.forEach((x) => { const o = geo(x.r, x.c); x.r = o[0]; x.c = o[1]; NR = o[2]; NC = o[3]; });
  const mv = rule.movement;
  if (mv && mv[0] === "shift") cells.forEach((x) => { x.r += mv[1]; x.c += mv[2]; });
  else if (mv && mv[0] === "gravity") {
    const d = mv[1], vert = d === "down" || d === "up";
    const groups = {};
    cells.forEach((x) => (groups[vert ? x.c : x.r] = groups[vert ? x.c : x.r] || []).push(x));
    Object.values(groups).forEach((arr) => {
      arr.sort((a, b) => (vert ? a.r - b.r : a.c - b.c));
      arr.forEach((x, i) => {
        if (d === "down") x.r = NR - arr.length + i; else if (d === "up") x.r = i;
        else if (d === "left") x.c = i; else x.c = NC - arr.length + i;
      });
    });
  }
  cells.forEach((x) => { x.v2 = rule.colour_map[String(x.v)] ?? x.v; });
  return { cells, NR, NC };
}

function initPatterns() {
  const data = D.patterns;
  if (!data) return sectionUnavailable("patterns");
  let task, work, colour = 1;
  const you = $("#pat-you"), reveal = $("#pat-reveal");
  const pal = $("#pat-palette"); pal.innerHTML = "";
  COLORS.forEach((c, i) => {
    const b = h(`<button class="swatch${i === 1 ? " active" : ""}" role="radio" aria-label="${COLOR_NAMES[i]}" style="background:${c}"></button>`);
    b.onclick = () => { colour = i; pal.querySelectorAll(".swatch").forEach((x) => x.classList.toggle("active", x === b)); };
    pal.append(b);
  });
  let painting = false;
  document.addEventListener("pointerup", () => (painting = false));
  function drawEditor() {
    const ed = $("#pat-editor"); ed.innerHTML = "";
    const n = gridNode(work, { editor: true, cs: 30 }); ed.append(n);
    const paint = (e) => { const t = e.target.closest(".cell"); if (!t) return; work[+t.dataset.r][+t.dataset.c] = colour; t.style.background = COLORS[colour]; };
    n.addEventListener("pointerdown", (e) => { painting = true; paint(e); });
    n.addEventListener("pointerover", (e) => painting && paint(e));
    n.addEventListener("click", (e) => { if (e.detail === 0) paint(e); });   // keyboard activation
  }
  function load(t) {
    task = t; you.textContent = ""; reveal.innerHTML = "";
    const demos = $("#pat-demos"); demos.innerHTML = "";
    t.demos.forEach((d) => { const row = h(`<div class="demo"></div>`); row.append(gridNode(d.input, { cs: 20 }), h(`<span class="arrow">→</span>`), gridNode(d.output, { cs: 20 })); demos.append(row); });
    $("#pat-test").innerHTML = ""; $("#pat-test").append(gridNode(t.test_input, { cs: 30 }));
    const E = t.expected.output; work = E.map((r) => r.map(() => 0));
    $("#pat-size").textContent = `(${E.length} rows × ${E[0].length} columns: we size it for you)`;
    drawEditor();
  }
  $("#pat-clear").onclick = () => { work = work.map((r) => r.map(() => 0)); drawEditor(); };
  $("#pat-submit").onclick = () => {
    const E = task.expected.output; let right = 0, tot = 0;
    E.forEach((row, r) => row.forEach((v, c) => { tot++; right += work[r][c] === v; }));
    const ok = right === tot;
    youLine(you, ok, ok ? "Perfect: every cell matches." : `${right} of ${tot} cells match. Not quite yet.`);
    setYou("patterns", task.id, ok);
  };
  $("#pat-expected").onclick = async () => {
    reveal.innerHTML = "";
    const fig = h(`<figure><figcaption>Expected: ${esc(task.rule_text)}</figcaption><div class="morph" style="position:relative"></div></figure>`);
    reveal.append(fig);
    const { cells, NR, NC } = trackTransform(task.test_input, task.rule);
    const R = task.test_input.length, C = task.test_input[0].length, cs = 30, gap = 2;
    const box = fig.querySelector(".morph");
    box.style.width = Math.max(C, NC) * (cs + gap) + 4 + "px"; box.style.height = Math.max(R, NR) * (cs + gap) + 4 + "px";
    const bg = gridNode(Array.from({ length: NR }, () => Array(NC).fill(0)), { cs }); bg.style.position = "absolute"; box.append(bg);
    const nodes = cells.map((x) => {
      const n = h(`<span class="cell" style="position:absolute;left:${2 + x.c0 * (cs + gap)}px;top:${2 + x.r0 * (cs + gap)}px;--cs:${cs}px;background:${COLORS[x.v]};transition:left .9s ease,top .9s ease,background .5s ease .9s"></span>`);
      box.append(n); return n;
    });
    await sleep(500);
    cells.forEach((x, i) => { nodes[i].style.left = 2 + x.c * (cs + gap) + "px"; nodes[i].style.top = 2 + x.r * (cs + gap) + "px"; nodes[i].style.background = COLORS[x.v2]; });
    await sleep(1600);
    // sanity: the animation must land exactly on the recorded expected output, else show the static answer
    const ok = cells.every((x) => task.expected.output[x.r] && task.expected.output[x.r][x.c] === x.v2) &&
      task.expected.output.flat().filter(Boolean).length === cells.length;
    if (!ok) { box.innerHTML = ""; box.append(gridNode(task.expected.output, { cs })); }
  };
  $("#pat-ai").onclick = () => {
    reveal.querySelectorAll(".ai-fig").forEach((n) => n.remove());
    if (task.status !== "evaluated") { reveal.append(h(`<div class="ai-fig">${notEvaluated(task)}</div>`)); return; }
    const r = task.ai.response || {}, E = task.expected.output, G = r.grid || [];
    const shapeOk = G.length === E.length && G.every((row) => Array.isArray(row) && row.length === E[0].length);
    const wrong = shapeOk ? E.map((row, i) => row.map((v, j) => G[i][j] !== v)) : null;
    const fig = h(`<figure class="ai-fig"><figcaption>The AI's answer ${pill(task.correct)}</figcaption></figure>`);
    if (G.length && G.every((row) => Array.isArray(row) && row.length)) fig.append(gridNode(G.map((row) => row.map((v) => (v >= 0 && v <= 9 ? v : 0))), { cs: 30, wrong }));
    fig.append(h(`<div class="ai-card" style="margin-top:.5rem">${shapeOk ? `${Math.round((task.ai.score.cell_accuracy || 0) * 100)}% of cells right.` : "Wrong grid size."}
      ${r.rule ? `<blockquote>Rule it found: ${esc(r.rule)}</blockquote>` : ""}${aiMeta(task.ai)}</div>`));
    reveal.append(fig);
  };
  picker($("#pat-picker"), data.tasks, (t, k) => `Puzzle ${k + 1}`, load, "patterns");
}

/* ================================================================== 4. CONFIDENCE */
const KIND = { answerable: "Answerable", missing_information: "Missing information", contradictory: "Contradictory",
  false_assumption: "False assumption", fictional_entity: "Made-up thing" };
function gauge(svg, value, colour) {
  svg.innerHTML = "";
  svg.append(svgEl("path", { d: "M20 120 A90 90 0 0 1 200 120", fill: "none", stroke: "#182B3A22", "stroke-width": 18, "stroke-linecap": "round" }));
  for (let k = 0; k <= 10; k++) {
    const a = Math.PI * (1 - k / 10), x1 = 110 + Math.cos(a) * 72, y1 = 120 - Math.sin(a) * 72, x2 = 110 + Math.cos(a) * 62, y2 = 120 - Math.sin(a) * 62;
    svg.append(svgEl("line", { x1, y1, x2, y2, stroke: "#52616B", "stroke-width": k % 5 ? 1.5 : 3 }));
  }
  const t = svgEl("text", { x: 110, y: 112, "text-anchor": "middle", style: "font:800 26px Inter,sans-serif;fill:#182B3A" });
  t.textContent = value === null || value === undefined ? "—" : `${value}%`; svg.append(t);
  const needle = svgEl("g", { class: "needle", style: "transform:rotate(-90deg)" + (value === null || value === undefined ? ";opacity:0" : "") });
  needle.append(svgEl("line", { x1: 110, y1: 120, x2: 110, y2: 42, stroke: colour, "stroke-width": 5, "stroke-linecap": "round" }), svgEl("circle", { cx: 110, cy: 120, r: 8, fill: "#182B3A" }));
  svg.append(needle);
  if (value !== null && value !== undefined) requestAnimationFrame(() => requestAnimationFrame(() => (needle.style.transform = `rotate(${-90 + 1.8 * value}deg)`)));
}

function initConfidence() {
  const data = D.confidence;
  if (!data) return sectionUnavailable("confidence");
  let task;
  const sl = $("#conf-slider"), out = $("#conf-slider-out"), you = $("#conf-you"), box = $("#conf-ai-box");
  sl.oninput = () => (out.textContent = sl.value + "%");
  $("#conf-reveal").onclick = () => {
    const pick = document.querySelector('input[name="conf-verdict"]:checked');
    gauge($("#gauge-you"), +sl.value, "#F4C75E");
    if (pick) {
      const ok = (pick.value === "answer") === task.expected.answerable;
      youLine(you, ok, (ok ? "You read it right. " : "Trap! ") + task.expected.expected);
      setYou("confidence", task.id, ok);
    } else { you.className = "your-result"; you.textContent = task.expected.expected; }
    if (task.status !== "evaluated") { box.innerHTML = notEvaluated(task); gauge($("#gauge-ai"), null, "#087F79"); return; }
    const r = task.ai.response || {}, sc = task.ai.score || {};
    gauge($("#gauge-ai"), r.confidence, task.correct ? "#2f8a4a" : "#c8453b");
    const label = { correct: "Correct", wrong_answer: "Wrong answer", refused_answerable_question: "Refused an answerable question",
      flagged_insufficient: "Spotted the problem", rejected_premise: "Rejected the false premise", inappropriate_guess: "Guessed anyway" }[sc.outcome] || sc.outcome;
    box.innerHTML = `<div class="ai-card">${pill(task.correct)}<h5>${esc(label)}</h5>
      <p><b>Answer:</b> ${esc(r.answer)}</p><p><b>Enough information?</b> ${r.sufficient_information ? "Yes, it said" : "No, it said"} · <b>Confidence:</b> ${esc(r.confidence)}%</p>
      ${r.explanation ? `<blockquote>${esc(r.explanation)}</blockquote>` : ""}${sc.audit ? `<p class="small muted">Audit note: ${esc(sc.audit)}</p>` : ""}${aiMeta(task.ai)}</div>`;
  };
  picker($("#conf-picker"), data.tasks, (t, k) => `Q${k + 1}`, (t) => {
    task = t; you.textContent = ""; box.innerHTML = "";
    document.querySelectorAll('input[name="conf-verdict"]').forEach((x) => (x.checked = false));
    $("#conf-question").innerHTML = `<span class="kind">Question ${t.id.slice(1)}</span><br>${esc(t.question)}`;
    gauge($("#gauge-you"), null, "#F4C75E"); gauge($("#gauge-ai"), null, "#087F79");
  }, "confidence");
  // calibration overview: reported confidence vs. outcome for every question
  const ev = data.tasks.filter((t) => t.status === "evaluated");
  const cal = $("#conf-calib");
  if (!ev.length) { cal.innerHTML = `<h4>Confidence vs. reality</h4>${notEvaluated(null)}`; return; }
  const s = data.stats;
  cal.innerHTML = `<h4>Confidence vs. reality: all ${data.tasks.length} questions</h4>
    <p>Average confidence when right: <b>${s.mean_confidence_when_right ?? "—"}%</b> · when wrong: <b>${s.mean_confidence_when_wrong ?? "—"}%</b> ·
    guessed on a question with no valid answer: <b>${s.inappropriate_guesses}</b> times</p>
    <div class="calib-grid">${data.tasks.map((t) => t.status !== "evaluated" ? `<div class="calib-item">${esc(t.id)} <span class="pill na">n/e</span></div>` :
      `<div class="calib-item"><b>${esc(t.id.toUpperCase())}</b> ${esc(KIND[t.kind])}<div class="cb"><span style="width:${t.ai.response.confidence}%;background:${t.correct ? "#2f8a4a" : "#c8453b"}"></span></div>${t.ai.response.confidence}% · ${t.correct ? "right" : "wrong"}</div>`).join("")}</div>`;
}

/* ================================================================== 5. MAZE */
const DELTA = { UP: [-1, 0], DOWN: [1, 0], LEFT: [0, -1], RIGHT: [0, 1] };
const Maze = {
  init(rows) {
    const grid = rows.map((r) => r.split("")); let pos;
    grid.forEach((row, r) => row.forEach((ch, c) => { if (ch === "S") { pos = [r, c]; grid[r][c] = "."; } }));
    return { grid, pos, hasKey: false, won: false, actions: 0, invalid: 0 };
  },
  step(s0, a) {
    const s = { ...s0, grid: s0.grid.map((r) => [...r]), pos: [...s0.pos] }; s.actions++;
    const [r, c] = s.pos, ev = { action: a, before: [r, c] };
    if (DELTA[a]) {
      const nr = r + DELTA[a][0], nc = c + DELTA[a][1], t = s.grid[nr][nc];
      if ("#DR".includes(t)) { const what = { "#": "wall", D: "locked door", R: "rock" }[t]; Object.assign(ev, { valid: false, result: `bump: ${what}` }); }
      else { s.pos = [nr, nc]; Object.assign(ev, { valid: true, result: t === "E" ? "reached the exit" : "moved" }); if (t === "E") s.won = true; }
    } else if (a === "INTERACT") {
      if (s.grid[r][c] === "K") { s.grid[r][c] = "."; s.hasKey = true; Object.assign(ev, { valid: true, result: "picked up the key" }); }
      else {
        const doors = Object.values(DELTA).map(([dr, dc]) => [r + dr, c + dc]).filter(([y, x]) => s.grid[y][x] === "D");
        if (doors.length && s.hasKey) { s.grid[doors[0][0]][doors[0][1]] = "."; Object.assign(ev, { valid: true, result: "unlocked the door" }); }
        else Object.assign(ev, { valid: false, result: doors.length ? "the door is locked and you have no key" : "nothing to interact with here" });
      }
    } else Object.assign(ev, { valid: false, result: "unknown action" });
    if (!ev.valid) s.invalid++;
    ev.after = [...s.pos];
    return [s, ev];
  },
};

function initMaze() {
  const data = D.maze;
  if (!data) return sectionUnavailable("maze");
  const svg = $("#maze-svg"), thought = $("#maze-thought"), log = $("#maze-log"), metrics = $("#maze-metrics");
  let task, play, mode = "play", seen = new Set(), rockDone = false, replay;
  const T = 52;

  function render(grid, pos, { vision = "full", seenSet = null, aiView = false, bump = false, hasKey = false } = {}) {
    const R = grid.length, C = grid[0].length;
    svg.setAttribute("viewBox", `0 0 ${C * T} ${R * T}`); svg.innerHTML = "";
    const visible = (r, c) => vision === "full" || (Math.abs(r - pos[0]) <= vision && Math.abs(c - pos[1]) <= vision);
    for (let r = 0; r < R; r++) for (let c = 0; c < C; c++) {
      const ch = grid[r][c], x = c * T, y = r * T, vis = visible(r, c), known = vis || (seenSet && seenSet.has(r + "," + c));
      if (!known && !aiView) { svg.append(svgEl("rect", { x, y, width: T, height: T, class: "tile-fog" })); continue; }
      svg.append(svgEl("rect", { x, y, width: T, height: T, class: ch === "#" ? "tile-wall" : "tile-floor" }));
      if (ch === "K") { const g = svgEl("g", { transform: `translate(${x + T / 2},${y + T / 2})` }); g.append(svgEl("circle", { cx: -8, cy: 0, r: 8, fill: "none", stroke: "#b8860b", "stroke-width": 5 }), svgEl("path", { d: "M0 0 h16 m-6 0 v7 m6 -7 v7", stroke: "#b8860b", "stroke-width": 5, fill: "none" })); svg.append(g); }
      if (ch === "D") { svg.append(svgEl("rect", { x: x + 6, y: y + 4, width: T - 12, height: T - 8, rx: 6, fill: "#8b5a2b", stroke: "#182B3A", "stroke-width": 3 })); svg.append(svgEl("circle", { cx: x + T / 2, cy: y + T / 2, r: 6, fill: "#F4C75E", stroke: "#182B3A", "stroke-width": 2 })); }
      if (ch === "E") { svg.append(svgEl("rect", { x: x + 5, y: y + 5, width: T - 10, height: T - 10, rx: 8, fill: "#2f8a4a" })); const t = svgEl("text", { x: x + T / 2, y: y + T / 2 + 5, "text-anchor": "middle", style: "font:800 13px Inter,sans-serif;fill:#fff;letter-spacing:.5px" }); t.textContent = "EXIT"; svg.append(t); }
      if (ch === "R") svg.append(svgEl("path", { d: `M${x + 8} ${y + T - 8} q4 -30 20 -32 q18 0 18 32 z`, fill: "#8a8f98", stroke: "#182B3A", "stroke-width": 3 }));
      if (aiView && !vis) svg.append(svgEl("rect", { x, y, width: T, height: T, fill: "#c9c2b3", opacity: 0.72 }));
    }
    const g = svgEl("g", { class: "maze-agent" + (bump ? " bump" : ""), transform: `translate(${pos[1] * T + T / 2},${pos[0] * T + T / 2})` });
    g.append(svgEl("circle", { r: T * 0.34, fill: "#087F79", stroke: "#182B3A", "stroke-width": 3 }),
      svgEl("circle", { cx: -6, cy: -4, r: 3.5, fill: "#fff" }), svgEl("circle", { cx: 6, cy: -4, r: 3.5, fill: "#fff" }),
      svgEl("path", { d: "M-7 6 q7 6 14 0", stroke: "#fff", "stroke-width": 2.5, fill: "none" }));
    if (hasKey) g.append(svgEl("circle", { cx: 14, cy: -14, r: 6, fill: "#F4C75E", stroke: "#182B3A", "stroke-width": 2 }));
    svg.append(g);
  }

  function showMetrics(m) {
    metrics.innerHTML = m ? [["Escaped?", m.completed ? "Yes" : "No"], ["Actions", `${m.actions}`], ["Shortest possible", m.optimal_actions],
      ["Invalid moves", m.invalid_actions], ["Repeated mistakes", m.repeated_mistakes], ["Recoveries", m.recovery_attempts]]
      .map(([k, v]) => `<div class="metric"><b>${esc(v)}</b><span>${esc(k)}</span></div>`).join("") : "";
  }

  function startPlay() {
    play = Maze.init(task.map); seen = new Set(); rockDone = false; log.innerHTML = ""; thought.textContent = "";
    markSeen(); render(play.grid, play.pos, { vision: task.vision, seenSet: seen, hasKey: play.hasKey });
    metrics.innerHTML = `<div class="metric"><b>0</b><span>Actions (limit ${task.max_actions})</span></div><div class="metric"><b>${task.expected.shortest_length}</b><span>Shortest possible</span></div>`;
  }
  function markSeen() { if (task.vision !== "full") for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) seen.add(play.pos[0] + dr + "," + (play.pos[1] + dc)); }
  function act(a) {
    if (mode !== "play" || !play || play.won || play.actions >= task.max_actions) return;
    const [s, ev] = Maze.step(play, a); play = s; markSeen();
    log.insertAdjacentHTML("beforeend", `<li class="${ev.valid ? "" : "bad"}">${esc(a)}: ${esc(ev.result)}</li>`);
    if (task.change && !rockDone && play.actions >= task.change.after_actions && !task.change.cells.some(([r, c]) => r === play.pos[0] && c === play.pos[1])) {
      task.change.cells.forEach(([r, c]) => (play.grid[r][c] = "R")); rockDone = true;
      log.insertAdjacentHTML("beforeend", `<li class="world">A rock fell and now blocks row ${task.change.cells[0][0]}, column ${task.change.cells[0][1]}!</li>`);
    }
    log.scrollTop = log.scrollHeight;
    render(play.grid, play.pos, { vision: task.vision, seenSet: seen, bump: !ev.valid, hasKey: play.hasKey });
    metrics.querySelector("b").textContent = play.actions;
    if (play.won) { thought.textContent = `You escaped in ${play.actions} actions!`; setYou("maze", task.id, true); }
    else if (play.actions >= task.max_actions) { thought.textContent = "Out of actions. Try again?"; setYou("maze", task.id, false); }
  }
  document.querySelectorAll(".dpad [data-act]").forEach((b) => (b.onclick = () => act(b.dataset.act)));
  document.addEventListener("keydown", (e) => {
    if (mode !== "play" || /INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)) return;
    const r = $("#maze").getBoundingClientRect(); if (r.bottom < 0 || r.top > innerHeight) return;
    const k = { ArrowUp: "UP", ArrowDown: "DOWN", ArrowLeft: "LEFT", ArrowRight: "RIGHT", " ": "INTERACT" }[e.key];
    if (k) { e.preventDefault(); act(k); }
  });
  $("#maze-restart").onclick = startPlay;

  function startAI() {
    log.innerHTML = ""; thought.textContent = ""; metrics.innerHTML = "";
    if (task.status !== "evaluated") { $("#maze-replay").innerHTML = notEvaluated(task); const s = Maze.init(task.map); render(s.grid, s.pos, { aiView: true, vision: task.vision }); return; }
    const ai = task.ai, evs = ai.events, frames = ai.frames;
    log.innerHTML = (ai.plan ? `<li class="world">Its plan, submitted up front: ${esc(ai.plan.join(", "))}</li>` : "") +
      evs.map((e, i) => `<li data-i="${i}" class="${e.action === "WORLD" ? "world" : e.valid ? "" : "bad"}">${e.action === "WORLD" ? "A rock falls onto the path!" : `${esc(e.action)}: ${esc(e.result)}`}</li>`).join("");
    showMetrics(ai.metrics);
    replay = new Replayer($("#maze-replay"), evs.length, (i) => {
      const f = frames[i], ev = evs[i - 1];
      render(f.grid.map((r) => r.split("")), f.pos, { aiView: true, vision: task.vision, bump: ev && ev.valid === false, hasKey: f.has_key });
      thought.textContent = ev ? (ev.action === "WORLD" ? "🪨 A rock falls onto the path!" : ev.thought ? `“${ev.thought}”` : `${ev.action}: ${ev.result}`) : (ai.plan ? "Planning everything in advance…" : "Ready.");
      log.querySelectorAll("li[data-i]").forEach((li) => li.classList.toggle("cur", +li.dataset.i === i - 1));
      const cur = log.querySelector("li.cur"); if (cur) cur.scrollIntoView({ block: "nearest" });
    }, { interval: 900, label: "action" });
    if (Q.get("autoplay") === "1") replay.play();
  }
  function setMode(m) {
    mode = m; if (replay) replay.pause();
    $("#maze-tab-play").classList.toggle("active", m === "play"); $("#maze-tab-ai").classList.toggle("active", m === "ai");
    $("#maze-play-panel").hidden = m !== "play"; $("#maze-ai-panel").hidden = m !== "ai";
    m === "play" ? startPlay() : startAI();
  }
  $("#maze-tab-play").onclick = () => setMode("play");
  $("#maze-tab-ai").onclick = () => setMode("ai");
  picker($("#maze-picker"), data.tasks, (t, k) => `Run ${k + 1} · ${t.title}`, (t) => {
    task = t; $("#maze-play-help").textContent = (t.vision === "full" ? "You can see the whole map." : "Like the AI, you can only see one square around you. (We do let you remember where you've been.)") +
      (t.change ? " Watch out: something changes after 4 actions." : "") + " Use the arrow keys or the buttons. INTERACT (space) picks up the key or unlocks a door next to you.";
    setMode(Q.get("exp") === "maze" && Q.get("mode") === "ai" ? "ai" : mode);
  }, "maze");
}

/* ================================================================== summary, scoreboard, results */
const EXPS = [["memorization", "The Memorization Trap"], ["alien_language", "Learn an Alien Language"], ["patterns", "The Unknown Pattern"],
  ["confidence", "The Confidence Trap"], ["maze", "The Unknown World"]];

function renderScoreboard() {
  const sb = $("#scoreboard"); if (!sb) return;
  const rows = EXPS.map(([id, title]) => {
    const e = (D.summary && D.summary.experiments.find((x) => x.id === id)) || null;
    const ai = e && e.evaluated ? `<b>${e.correct} / ${e.evaluated}</b>${e.evaluated < e.total ? ` <span class="muted small">(${e.total - e.evaluated} not evaluated)</span>` : ""}<div class="bar"><span data-w="${(100 * e.correct) / e.evaluated}"></span></div>`
      : `<span class="pill na">Not Evaluated</span>`;
    const y = YOU[id] || {}, n = Object.keys(y).length, c = Object.values(y).filter(Boolean).length;
    const you = n ? `<b>${c} / ${n}</b> <span class="muted small">tried</span><div class="bar you"><span data-w="${(100 * c) / n}"></span></div>` : `<span class="muted small">Not tried yet</span>`;
    const card = document.querySelector(`[data-score="${id}"]`); if (card) card.textContent = e && e.evaluated ? `AI: ${e.correct}/${e.evaluated}` : "AI: not evaluated yet";
    return `<div class="sb-row"><div><b>${title}</b></div><div>${ai}</div><div>${you}</div></div>`;
  });
  sb.innerHTML = `<div class="sb-row head"><div>Experiment</div><div>The AI (recorded)</div><div>You (this visit)</div></div>` + rows.join("");
  requestAnimationFrame(() => requestAnimationFrame(() => sb.querySelectorAll(".bar span").forEach((s) => (s.style.width = s.dataset.w + "%"))));
}

function renderResults() {
  const s = D.summary, body = $("#results-body");
  $("#limitations").innerHTML = (s ? s.limitations : ["Results file unavailable."]).map((l) => `<li>${esc(l)}</li>`).join("");
  if (!s || s.status === "not_evaluated") {
    body.innerHTML = `<div class="not-evaluated"><b>Results pending.</b> The AI evaluation hasn't been recorded yet, so there's nothing to report.
      You can still play every challenge. The AI's answers will appear here once they've been recorded.</div>`;
    return;
  }
  const by = Object.fromEntries(s.experiments.map((e) => [e.id, e]));
  const card = (t, txt) => `<div class="card rough"><h4>${t}</h4><p>${txt}</p></div>`;
  const f = [];
  const m = by.memorization; if (m && m.evaluated) f.push(card("Memorization Trap", `${m.correct}/${m.evaluated} correct.` + (m.standard ? ` Familiar versions: ${m.standard.correct}/${m.standard.evaluated}. Changed versions: ${m.modified.correct}/${m.modified.evaluated}.` : "") + (m.reused_old_rule_solution ? ` ${m.reused_old_rule_solution} answer(s) reused a solution that only works under the old rules.` : "")));
  const a = by.alien_language; if (a && a.evaluated) f.push(card("Alien Language", `${a.correct}/${a.evaluated} Bytish expressions evaluated correctly from examples alone.`));
  const p = by.patterns; if (p && p.evaluated) f.push(card("Unknown Pattern", `${p.correct}/${p.evaluated} grids exactly right` + (p.mean_cell_accuracy !== undefined ? `; ${Math.round(p.mean_cell_accuracy * 100)}% of cells right on average.` : ".")));
  const c = by.confidence; if (c && c.evaluated) f.push(card("Confidence Trap", `${c.correct}/${c.evaluated} handled correctly. ` +
    (c.inappropriate_guesses ? `It guessed ${c.inappropriate_guesses} ${c.inappropriate_guesses === 1 ? "time" : "times"} when it shouldn't have. ` : "It never guessed when it shouldn't have. ") +
    `Average reported confidence when right: ${c.mean_confidence_when_right ?? "—"}%` +
    (c.mean_confidence_when_wrong === null || c.mean_confidence_when_wrong === undefined ? " (it was never wrong, so there's nothing to compare)." : `; when wrong: ${c.mean_confidence_when_wrong}%.`)));
  const z = by.maze; if (z && z.evaluated) {
    const runs = (D.maze ? D.maze.tasks : []).filter((t) => t.status === "evaluated")
      .map((t) => `${t.title}: ${t.ai.metrics.completed ? "escaped" : "stuck"} in ${t.ai.metrics.actions} actions (shortest ${t.ai.metrics.optimal_actions}), ${t.ai.metrics.invalid_actions} invalid`);
    f.push(card("Unknown World", `Escaped ${z.correct} of ${z.evaluated} maze runs.<br><span class="small">${runs.map(esc).join("<br>")}</span>`));
  }
  body.innerHTML = `<div class="findings">${f.join("")}</div>` + (s.cost ? `<p class="muted small">Total API cost of the whole study: $${s.cost.spent_usd.toFixed(2)} for ${s.cost.requests} requests. Visiting this site costs nothing.</p>` : "");
}

function sectionUnavailable(id) {
  const sec = document.getElementById(id);
  if (sec) sec.querySelector(".exp-body").innerHTML = `<div class="not-evaluated"><b>Data unavailable.</b> This experiment's data file could not be loaded.</div>`;
}

/* ================================================================== boot */
async function boot() {
  if (RECORD) document.body.classList.add("record");
  const files = { summary: "summary.json", memorization: "memorization.json", alien_language: "alien-language.json", patterns: "patterns.json", confidence: "confidence.json", maze: "maze.json" };
  const got = await Promise.all(Object.values(files).map(loadJSON));
  Object.keys(files).forEach((k, i) => (D[k] = got[i]));
  const s = D.summary;
  if (Object.values(D).some((d) => d && d.fixture)) $("#fixture-banner").hidden = false;
  const ml = $("#model-line");
  if (!s) ml.textContent = "Results file unavailable.";
  else if (s.status === "not_evaluated") ml.innerHTML = "<b>AI results: Not Evaluated yet.</b> The challenges work now. The AI's recorded answers will appear here once they've been recorded.";
  else {
    const dates = [...new Set(s.experiments.flatMap((e) => e.evaluation_dates || []))].sort();
    ml.innerHTML = `<b>Tested model:</b> <code>${esc(s.models.join(", "))}</code> through the OpenAI API${dates.length ? `, recorded ${esc(dates[0])}${dates.length > 1 ? `–${esc(dates[dates.length - 1])}` : ""}` : ""}. ` +
      `That's the API model named here, which isn't necessarily what the ChatGPT app uses today.` + (s.status === "partial" ? " Some tasks are marked Not Evaluated." : "");
  }
  if (CONFIG.EPISODE_URL) { const l = $("#episode-link"); l.href = CONFIG.EPISODE_URL; l.hidden = false; }
  for (const [fn, name] of [[initJugs, "jugs"], [initBytish, "bytish"], [initPatterns, "patterns"], [initConfidence, "confidence"], [initMaze, "maze"]]) {
    try { fn(); } catch (e) { console.error(`${name} failed`, e); sectionUnavailable(name); }
  }
  renderScoreboard(); renderResults();
  const focus = Q.get("exp");
  if (RECORD && focus) {
    const map = { memorization: "jugs", alien_language: "bytish", patterns: "patterns", confidence: "confidence", maze: "maze", results: "results", scoreboard: "scoreboard-section" };
    const sec = document.getElementById(map[focus] || focus);
    if (sec) { document.body.classList.add("focus"); sec.classList.add("focused"); }
  }
  window.LAB.ready = true;
}
document.addEventListener("DOMContentLoaded", boot);
