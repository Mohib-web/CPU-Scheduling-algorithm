/* SCHED/LAB — control-room console (vanilla JS, no build step) */
(() => {
  "use strict";

  // ---------------------------------------------------------------- config
  const ALGOS = [
    { key: "fcfs", short: "FCFS", name: "First Come First Serve", mode: "NON-PREEMPT",
      desc: "Processes run in order of arrival. Simple, but short jobs can wait behind long ones (convoy effect).",
      points: ["Sorted by arrival time; ties keep input order", "CPU idles until the next process arrives", "No starvation"] },
    { key: "sjf", short: "SJF", name: "Shortest Job First (SRTF)", mode: "PREEMPT",
      desc: "At every time unit, the arrived process with the least remaining burst time runs.",
      points: ["Optimal average waiting time", "Ties go to the earlier arrival", "Long jobs may starve"] },
    { key: "priority", short: "PRIO", name: "Priority Scheduling", mode: "PREEMPT",
      desc: "The arrived process with the highest priority runs. A higher number means higher priority.",
      points: ["Re-evaluated every time unit", "Ties go to the process that arrived first", "Low-priority jobs may starve"] },
    { key: "rr", short: "RR", name: "Round Robin", mode: "QUANTUM",
      desc: "Each process runs for at most one time quantum, then returns to the back of the ready queue.",
      points: ["Arrivals during a slice queue before the preempted process", "Fair, good response time", "Quantum size drives overhead"] },
    { key: "hrrn", short: "HRRN", name: "Highest Response Ratio Next", mode: "NON-PREEMPT",
      desc: "Picks the process with the highest (waiting + burst) / burst. Waiting jobs age into priority.",
      points: ["Balances short jobs and fairness", "Ratios logged at every decision", "No starvation"] },
  ];
  const ALGO = Object.fromEntries(ALGOS.map(a => [a.key, a]));

  const PALETTE = [
    "#7dd3fc", "#86efac", "#fca5a5", "#c4b5fd", "#fdba74", "#f9a8d4", "#5eead4",
    "#fde047", "#a5b4fc", "#d9f99d", "#fda4af", "#67e8f9", "#bef264", "#e9d5ff",
    "#99f6e4", "#fed7aa", "#bae6fd", "#fbcfe8", "#bbf7d0", "#ddd6fe",
  ];
  const color = pid => PALETTE[(pid - 1) % PALETTE.length];

  const SAMPLE = [
    { arrival: 0, burst: 3, priority: 2 },
    { arrival: 2, burst: 6, priority: 4 },
    { arrival: 4, burst: 4, priority: 1 },
    { arrival: 6, burst: 5, priority: 5 },
    { arrival: 8, burst: 2, priority: 3 },
  ];

  // ---------------------------------------------------------------- state
  const store = {
    get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* unavailable */ } },
  };
  const state = {
    algo: store.get("sl.algo") || "fcfs",
    processes: store.get("sl.procs") || SAMPLE.map(p => ({ ...p })),
    quantum: store.get("sl.quantum") || 2,
    result: null,
    compare: null,
    metric: "avg_waiting",
    view: "simulator",
  };
  const save = () => { store.set("sl.algo", state.algo); store.set("sl.procs", state.processes); store.set("sl.quantum", state.quantum); };

  // ---------------------------------------------------------------- dom utils
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const el = (tag, attrs = {}, html = "") => {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === "class") n.className = v;
      else if (k === "style") n.style.cssText = v;
      else n.setAttribute(k, v);
    }
    if (html) n.innerHTML = html;
    return n;
  };
  const fmt = v => (Number.isInteger(v) ? String(v) : Number(v).toFixed(2));
  const avg = v => Number(v).toFixed(2);

  const tip = el("div", { class: "tip" });
  document.body.appendChild(tip);
  const showTip = (e, html) => {
    tip.innerHTML = html;
    tip.style.left = `${Math.min(e.clientX + 12, innerWidth - 180)}px`;
    tip.style.top = `${e.clientY + 14}px`;
    tip.classList.add("show");
  };
  const hideTip = () => tip.classList.remove("show");

  // ---------------------------------------------------------------- theme + clock
  const theme = store.get("sl.theme") || "dark";
  document.documentElement.dataset.theme = theme;
  $("#themeBtn").onclick = () => {
    const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = t;
    store.set("sl.theme", t);
  };
  const tick = () => { $("#clock").textContent = new Date().toLocaleTimeString([], { hour12: false }); };
  tick(); setInterval(tick, 1000);

  // ---------------------------------------------------------------- views
  function setView(v) {
    state.view = v;
    $$(".tab").forEach(b => b.classList.toggle("active", b.dataset.view === v));
    $$(".view").forEach(s => s.classList.toggle("active", s.id === `view-${v}`));
    if (v === "compare") runCompare();
  }
  $$(".tab").forEach(b => (b.onclick = () => setView(b.dataset.view)));

  // ---------------------------------------------------------------- algorithm list
  function renderAlgos() {
    const wrap = $("#algoTabs");
    wrap.innerHTML = "";
    ALGOS.forEach((a, i) => {
      const b = el("button", { class: "algo-row" + (a.key === state.algo ? " active" : "") },
        `<span class="num">0${i + 1}</span><span class="nm">${a.short}<em>${a.name.replace(" (SRTF)", "")}</em></span><span class="md">${a.mode}</span>`);
      b.onclick = () => selectAlgo(a.key);
      wrap.appendChild(b);
    });
  }
  function selectAlgo(key) {
    state.algo = key;
    save();
    renderAlgos();
    $("#algoDesc").textContent = ALGO[key].desc;
    $("#ptable").classList.toggle("show-priority", key === "priority");
    $("#quantumWrap").classList.toggle("show", key === "rr");
    runSimulation();
  }

  // ---------------------------------------------------------------- workload editor
  function renderProcesses() {
    const body = $("#pbody");
    body.innerHTML = "";
    state.processes.forEach((p, i) => {
      const pid = i + 1;
      const tr = el("tr");
      tr.innerHTML = `
        <td class="pid"><i style="background:${color(pid)}"></i>P${pid}</td>
        <td><input type="number" min="0" max="500" data-i="${i}" data-f="arrival" value="${p.arrival}" aria-label="P${pid} arrival"></td>
        <td><input type="number" min="1" max="500" data-i="${i}" data-f="burst" value="${p.burst}" aria-label="P${pid} burst"></td>
        <td class="col-priority"><input type="number" min="-999" max="999" data-i="${i}" data-f="priority" value="${p.priority}" aria-label="P${pid} priority"></td>
        <td><button class="row-del" data-del="${i}" title="Remove P${pid}" aria-label="Remove P${pid}">✕</button></td>`;
      body.appendChild(tr);
    });
  }

  const validField = (f, v) => {
    if (!Number.isInteger(v)) return false;
    if (f === "arrival") return v >= 0 && v <= 500;
    if (f === "burst") return v >= 1 && v <= 500;
    return v >= -999 && v <= 999;
  };

  let debounce;
  const later = (ms = 400) => { clearTimeout(debounce); debounce = setTimeout(runSimulation, ms); };

  $("#pbody").addEventListener("input", e => {
    const t = e.target;
    if (!t.dataset.f) return;
    const v = t.value === "" ? NaN : Number(t.value);
    state.processes[+t.dataset.i][t.dataset.f] = v;
    t.classList.toggle("invalid", !validField(t.dataset.f, v));
    save(); later();
  });
  $("#pbody").addEventListener("click", e => {
    const b = e.target.closest("[data-del]");
    if (!b) return;
    if (state.processes.length <= 1) return toast("MIN 1 PROCESS");
    state.processes.splice(+b.dataset.del, 1);
    save(); renderProcesses(); runSimulation();
  });

  $("#addBtn").onclick = () => {
    if (state.processes.length >= 20) return toast("MAX 20 PROCESSES");
    const last = state.processes[state.processes.length - 1];
    state.processes.push({ arrival: last && Number.isInteger(last.arrival) ? last.arrival + 1 : 0, burst: 3, priority: 1 });
    save(); renderProcesses(); runSimulation();
    const first = $("#pbody tr:last-child input");
    first && first.focus();
  };
  $("#sampleBtn").onclick = () => { state.processes = SAMPLE.map(p => ({ ...p })); save(); renderProcesses(); runSimulation(); toast("SAMPLE LOADED"); };
  $("#randomBtn").onclick = () => {
    const n = 4 + Math.floor(Math.random() * 4);
    const r = (a, b) => a + Math.floor(Math.random() * (b - a + 1));
    state.processes = Array.from({ length: n }, () => ({ arrival: r(0, 12), burst: r(1, 9), priority: r(1, 9) }));
    save(); renderProcesses(); runSimulation(); toast(`${n} RANDOM PROCESSES`);
  };
  $("#clearBtn").onclick = () => { state.processes = [{ arrival: 0, burst: 1, priority: 1 }]; save(); renderProcesses(); runSimulation(); };

  const qInput = $("#quantum");
  qInput.value = state.quantum;
  $$(".stepper button").forEach(b => (b.onclick = () => {
    qInput.value = Math.min(100, Math.max(1, (Number(qInput.value) || 1) + Number(b.dataset.step)));
    qInput.dispatchEvent(new Event("input"));
  }));
  qInput.addEventListener("input", () => { state.quantum = Number(qInput.value); save(); later(300); });

  $("#runBtn").onclick = () => runSimulation(true);
  document.addEventListener("keydown", e => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); setView("simulator"); runSimulation(true); }
  });

  // ---------------------------------------------------------------- api
  const payload = () => ({
    processes: state.processes.map(p => ({ arrival: p.arrival, burst: p.burst, priority: Number.isInteger(p.priority) ? p.priority : 0 })),
    quantum: state.quantum,
  });
  function clientErrors() {
    for (const [i, p] of state.processes.entries()) {
      if (!validField("arrival", p.arrival)) return `P${i + 1} arrival must be an integer 0–500`;
      if (!validField("burst", p.burst)) return `P${i + 1} burst must be an integer 1–500`;
      if (state.algo === "priority" && !validField("priority", p.priority)) return `P${i + 1} priority must be an integer`;
    }
    if (state.algo === "rr" && !(Number.isInteger(state.quantum) && state.quantum >= 1 && state.quantum <= 100))
      return "quantum must be an integer 1–100";
    return null;
  }
  async function api(path, body) {
    const res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const d = data.detail;
      throw new Error(Array.isArray(d) ? d.map(x => x.msg).join("; ") : d || `request failed (${res.status})`);
    }
    return data;
  }
  const showError = msg => { const b = $("#errorBox"); b.hidden = !msg; b.textContent = msg || ""; };

  async function runSimulation(manual = false) {
    const err = clientErrors();
    if (err) return showError(err);
    showError(null);
    const btn = $("#runBtn");
    btn.disabled = true;
    try {
      state.result = await api(`/api/schedule/${state.algo}`, payload());
      renderResult();
      if (manual) toast(`${ALGO[state.algo].short} EXECUTED`);
    } catch (e) {
      showError(e.message);
    } finally {
      btn.disabled = false;
    }
  }

  // ---------------------------------------------------------------- render: KPIs
  function setKpi(id, value, unit) {
    const o = $(id);
    const html = `${value}${unit ? `<span class="u">${unit}</span>` : ""}`;
    if (o.innerHTML !== html) {
      o.innerHTML = html;
      o.classList.remove("flash"); void o.offsetWidth; o.classList.add("flash");
    }
  }
  function renderResult() {
    const r = state.result;
    if (!r) return;
    setKpi("#k-tat", avg(r.avg_turnaround), "u");
    setKpi("#k-wt", avg(r.avg_waiting), "u");
    setKpi("#k-rt", avg(r.avg_response), "u");
    setKpi("#k-cpu", fmt(r.cpu_utilization), "%");
    setKpi("#k-thr", fmt(r.throughput), "");
    setKpi("#k-mk", r.makespan, "u");
    $("#k-cs").textContent = `ctx switches ${r.context_switches}`;
    const on = Math.round(r.cpu_utilization / 5);
    $("#k-cpu-bar").innerHTML = Array.from({ length: 20 }, (_, i) => `<i class="${i < on ? "on" : ""}"></i>`).join("");

    renderLanes(r);
    renderTable(r);
    renderDecisions(r);
  }

  // ---------------------------------------------------------------- render: swimlane gantt
  function renderLanes(r) {
    const T = r.makespan;
    const pct = t => `${(t / T) * 100}%`;
    const g = $("#gantt");
    g.innerHTML = "";
    g.style.minWidth = `${64 + T * 26}px`;
    const gridBg = T <= 120 ? `background-size: calc(100% / ${T}) 100%;` : "background-image:none;";

    // CPU lane (all execution blocks)
    const cpu = el("div", { class: "lane cpu" }, `<div class="lane-lbl">CPU</div>`);
    const cpuTrk = el("div", { class: "lane-trk" }, `<div class="grid-lines" style="${gridBg}"></div>`);
    r.gantt.forEach((s, i) => {
      const b = el("div", {
        class: "run" + (s.pid ? "" : " idle"),
        style: `left:${pct(s.start)};width:${pct(s.end - s.start)};${s.pid ? `background:${color(s.pid)};` : ""}animation-delay:${i * 30}ms`,
      }, (s.end - s.start) * 26 >= 24 ? s.label : "");
      b.onmousemove = e => showTip(e, `<b>${s.label}</b> &nbsp;t=${s.start}→${s.end}<br>${s.end - s.start} unit${s.end - s.start === 1 ? "" : "s"}`);
      b.onmouseleave = hideTip;
      cpuTrk.appendChild(b);
    });
    cpu.appendChild(cpuTrk);
    g.appendChild(cpu);

    // one lane per process: arrival marker, waiting span, run blocks
    r.rows.forEach(p => {
      const lane = el("div", { class: "lane" }, `<div class="lane-lbl" style="--c:${color(p.pid)}">P${p.pid}</div>`);
      const trk = el("div", { class: "lane-trk" }, `<div class="grid-lines" style="${gridBg}"></div>`);
      const wait = el("div", { class: "wait", style: `left:${pct(p.arrival)};width:${pct(p.completion - p.arrival)}` });
      wait.onmousemove = e => showTip(e, `<b>P${p.pid}</b> in system<br>arrive ${p.arrival} · done ${p.completion}<br>waited ${p.waiting} · tat ${p.turnaround}`);
      wait.onmouseleave = hideTip;
      trk.appendChild(wait);
      trk.appendChild(el("div", { class: "arr", style: `left:${pct(p.arrival)}`, title: `arrives at ${p.arrival}` }));
      r.gantt.filter(s => s.pid === p.pid).forEach((s, i) => {
        const b = el("div", {
          class: "run",
          style: `left:${pct(s.start)};width:${pct(s.end - s.start)};background:${color(p.pid)};animation-delay:${120 + i * 40}ms`,
        }, (s.end - s.start) * 26 >= 30 ? `${s.end - s.start}` : "");
        b.onmousemove = e => showTip(e, `<b>P${p.pid}</b> running<br>t=${s.start}→${s.end}`);
        b.onmouseleave = hideTip;
        trk.appendChild(b);
      });
      lane.appendChild(trk);
      g.appendChild(lane);
    });

    // time axis
    const step = T <= 30 ? 1 : T <= 80 ? 5 : T <= 200 ? 10 : 25;
    const axis = el("div", { class: "axis" }, `<div></div>`);
    const at = el("div", { class: "axis-trk" });
    const ticks = [];
    for (let t = 0; t <= T; t += step) ticks.push(t);
    if (ticks[ticks.length - 1] !== T) {
      if (T - ticks[ticks.length - 1] < step / 2) ticks.pop();
      ticks.push(T);
    }
    ticks.forEach(t => {
      const cls = [t % (step * 5) === 0 || t === T ? "major" : "", t === 0 ? "start" : "", t === T ? "end" : ""].join(" ").trim();
      at.appendChild(el("span", { class: cls, style: `left:${pct(t)}` }, String(t)));
    });
    axis.appendChild(at);
    g.appendChild(axis);

    g.appendChild(el("div", { class: "lane-key" },
      `<span><i class="k-run"></i>RUNNING</span><span><i class="k-wait"></i>IN SYSTEM / WAITING</span><span><i class="k-arr"></i>ARRIVAL</span>`));

    $("#ganttSub").textContent =
      `${r.algorithm.toLowerCase()} · ${r.gantt.filter(s => s.pid).length} blocks · ${r.idle_time} idle` +
      (r.key === "rr" ? ` · q=${state.quantum}` : "");

    $("#sequence").innerHTML = `<span class="lbl">SEQ</span>` +
      r.sequence.map(s => `<span class="s" style="--c:${color(Number(s.slice(1)))}">${s}</span>`).join("");
  }

  // ---------------------------------------------------------------- render: table
  function renderTable(r) {
    const pri = r.key === "priority";
    const t = $("#rtable");
    t.querySelector("thead").innerHTML = `<tr><th>PID</th><th>ARRIVAL</th><th>BURST</th>${pri ? "<th>PRIO</th>" : ""}
      <th>START</th><th>COMPLETE</th><th>TURNAROUND</th><th>WAITING</th><th>RESPONSE</th></tr>`;
    t.querySelector("tbody").innerHTML = r.rows.map(p => `<tr>
      <td class="p"><i style="background:${color(p.pid)}"></i>P${p.pid}</td>
      <td>${p.arrival}</td><td>${p.burst}</td>${pri ? `<td>${p.priority}</td>` : ""}
      <td>${p.start}</td><td>${p.completion}</td><td>${p.turnaround}</td><td>${p.waiting}</td><td>${p.response}</td></tr>`).join("");
    let foot = t.querySelector("tfoot");
    if (!foot) { foot = el("tfoot"); t.appendChild(foot); }
    foot.innerHTML = `<tr><td>AVG</td><td></td><td></td>${pri ? "<td></td>" : ""}<td></td><td></td>
      <td>${avg(r.avg_turnaround)}</td><td>${avg(r.avg_waiting)}</td><td>${avg(r.avg_response)}</td></tr>`;
    $("#csvBtn").disabled = false;
  }

  function renderDecisions(r) {
    const card = $("#decisionsCard");
    card.hidden = r.key !== "hrrn" || !r.decisions.length;
    if (card.hidden) return;
    $("#decisions").innerHTML = r.decisions.map((d, i) => `
      <div class="log-entry">
        <div class="t"><span>#${String(i + 1).padStart(2, "0")} · T=${d.time}</span><b>→ P${d.chosen}</b></div>
        ${d.ratios.map(x => `<div class="r ${x.pid === d.chosen ? "win" : ""}">
          <span>P${x.pid}</span><span>(${x.waiting}+${x.burst})/${x.burst}</span><span>${x.ratio.toFixed(2)}</span></div>`).join("")}
      </div>`).join("");
  }

  $("#csvBtn").onclick = () => {
    const r = state.result;
    if (!r) return;
    const pri = r.key === "priority";
    const head = ["Process", "Arrival", "Burst", ...(pri ? ["Priority"] : []), "Start", "Completion", "Turnaround", "Waiting", "Response"];
    const lines = [head.join(",")].concat(r.rows.map(p =>
      [`P${p.pid}`, p.arrival, p.burst, ...(pri ? [p.priority] : []), p.start, p.completion, p.turnaround, p.waiting, p.response].join(",")));
    lines.push("", `Average Turnaround,${r.avg_turnaround}`, `Average Waiting,${r.avg_waiting}`,
      `Average Response,${r.avg_response}`, `Sequence,${r.sequence.join(" -> ")}`);
    const a = el("a", { href: URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/csv" })), download: `${r.key}-schedule.csv` });
    document.body.appendChild(a); a.click(); a.remove();
  };

  // ---------------------------------------------------------------- compare
  async function runCompare() {
    const err = clientErrors();
    if (err) { $("#cmpBars").innerHTML = `<div class="err">${err}</div>`; return; }
    try {
      state.compare = (await api("/api/compare", payload())).results;
      $("#cmpSub").textContent = `${state.processes.length} processes · rr q=${state.quantum}`;
      renderCompare();
    } catch (e) {
      $("#cmpBars").innerHTML = `<div class="err">${e.message}</div>`;
    }
  }
  $("#cmpBtn").onclick = runCompare;
  $$("#cmpMetricTabs button").forEach(c => (c.onclick = () => {
    state.metric = c.dataset.metric;
    $$("#cmpMetricTabs button").forEach(x => x.classList.toggle("active", x === c));
    renderCompare();
  }));

  function renderCompare() {
    const rs = state.compare;
    if (!rs) return;
    const m = state.metric;
    const max = Math.max(...rs.map(r => r[m]), 1e-9);
    const tie = rs.every(r => r[m] === rs[0][m]);
    const best = tie ? NaN : Math.min(...rs.map(r => r[m]));
    const show = v => (m.startsWith("avg") ? avg(v) : fmt(v));

    const wrap = $("#cmpBars");
    wrap.innerHTML = `<div class="cols">${rs.map(r => `
        <div class="colw ${r[m] === best ? "best" : ""}">
          <div class="v">${show(r[m])}</div>
          <div class="bar" data-h="${Math.max((r[m] / max) * 82, 1)}"></div>
        </div>`).join("")}</div>
      <div class="col-lbls">${rs.map(r => `<div>${r.short}<small>${r.algorithm.replace(" (SRTF)", "")}</small></div>`).join("")}</div>`;
    requestAnimationFrame(() => $$("#cmpBars .bar").forEach(b => (b.style.height = `${b.dataset.h}%`)));

    const cols = [
      ["avg_waiting", "AVG WAIT", "min"], ["avg_turnaround", "AVG TAT", "min"], ["avg_response", "AVG RESP", "min"],
      ["makespan", "MAKESPAN", "min"], ["cpu_utilization", "CPU %", "max"], ["throughput", "THROUGHPUT", "max"],
      ["context_switches", "CTX SW", "min"],
    ];
    const bestOf = Object.fromEntries(cols.map(([k, , dir]) => [k,
      rs.every(r => r[k] === rs[0][k]) ? NaN : (dir === "min" ? Math.min : Math.max)(...rs.map(r => r[k]))]));
    $("#cmpTable").innerHTML = `<thead><tr><th>POLICY</th>${cols.map(c => `<th>${c[1]}</th>`).join("")}</tr></thead>
      <tbody>${rs.map(r => `<tr><td class="p">${r.short}</td>
        ${cols.map(([k]) => `<td class="${r[k] === bestOf[k] ? "best" : ""}">${k.startsWith("avg") ? avg(r[k]) : fmt(r[k])}</td>`).join("")}</tr>`).join("")}</tbody>`;
  }

  // ---------------------------------------------------------------- reference
  $("#guideGrid").innerHTML = `<thead><tr><th>ID</th><th>POLICY</th><th>MODE</th><th>HOW IT DECIDES</th><th>NOTES</th></tr></thead>
    <tbody>${ALGOS.map(a => `<tr><td>${a.short}</td><td>${a.name}</td><td>${a.mode}</td><td>${a.desc}</td>
      <td><ul>${a.points.map(p => `<li>${p}</li>`).join("")}</ul></td></tr>`).join("")}</tbody>`;

  // ---------------------------------------------------------------- toast + health
  let toastTimer;
  function toast(msg) {
    const t = $("#toast");
    t.textContent = `▸ ${msg}`;
    t.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => t.classList.remove("show"), 1800);
  }

  fetch("/api/health").then(r => (r.ok ? r.json() : Promise.reject()))
    .then(() => { $("#led").className = "led ok"; $("#apiStatus").textContent = "API ONLINE"; })
    .catch(() => { $("#led").className = "led bad"; $("#apiStatus").textContent = "API OFFLINE"; });

  // ---------------------------------------------------------------- init
  if (!ALGO[state.algo]) state.algo = "fcfs";
  renderProcesses();
  selectAlgo(state.algo);
})();
