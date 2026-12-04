/* Ana Luiza Souza Tavares | site behaviour (no dependencies) */
(function () {
  "use strict";

  /* ------------------------------------------------------------------
     EDIT HERE: external project links.
     When Aperiodic Brain moves to its permanent domain, change only
     the "aperiodic" URL below | every button and footer link updates.
     ------------------------------------------------------------------ */
  var LINKS = {
    difase: "https://analuizaxt.github.io/difase/#/",
    aperiodic: "https://aperiodicbrain.figma.site/#/"
  };
  document.querySelectorAll("[data-link]").forEach(function (a) {
    var url = LINKS[a.getAttribute("data-link")];
    if (url) a.href = url;
  });

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var SVGNS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent) {
    var n = document.createElementNS(SVGNS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  var yr = document.querySelector(".js-year");
  if (yr) yr.textContent = new Date().getFullYear();

  /* ---------------- opening stage */
  var stage = document.querySelector(".stage");
  var heroImg = stage.querySelector(".stage__img");
  var started = false;
  function startStage() { if (started) return; started = true; requestAnimationFrame(function () { stage.classList.add("is-in"); }); }
  if (heroImg.complete) startStage(); else { heroImg.addEventListener("load", startStage); heroImg.addEventListener("error", startStage); }
  setTimeout(startStage, 1500);

  /* ---------------- scroll: progress rail, nav state */
  var rail = document.querySelector(".rail__mark");
  var nav = document.getElementById("nav");
  function onScroll() {
    var max = document.documentElement.scrollHeight - innerHeight;
    var p = max > 0 ? scrollY / max : 0;
    rail.style.transform = "translateY(" + (p * (innerHeight - 200)) + "px)";
    nav.classList.toggle("is-scrolled", scrollY > 40);
    nav.classList.toggle("is-past", scrollY > stage.offsetHeight * 0.6);
  }
  addEventListener("scroll", onScroll, { passive: true });
  addEventListener("resize", onScroll);
  onScroll();

  /* active tab */
  var tabs = {};
  document.querySelectorAll(".nav__tabs a").forEach(function (a) { tabs[a.getAttribute("href").slice(1)] = a; });
  var spy = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (!e.isIntersecting) return;
      Object.keys(tabs).forEach(function (k) { tabs[k].classList.toggle("is-active", k === e.target.id); });
      var t = tabs[e.target.id];
      if (t && t.parentNode.scrollWidth > t.parentNode.clientWidth) {
        t.parentNode.scrollTo({ left: t.offsetLeft - 20, behavior: reduce ? "auto" : "smooth" });
      }
    });
  }, { rootMargin: "-45% 0px -50% 0px" });
  ["about", "difase", "aperiodic", "publications", "record"].forEach(function (id) {
    var s = document.getElementById(id); if (s) spy.observe(s);
  });

  /* reveal */
  var revealTargets = document.querySelectorAll(".display:not(.stage__title), .argument__body, .process__stage, .process__meta, .cinema__inner > *, .role li, .part, .panel, .ledger .row, .closing__inner > *");
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); } });
  }, { rootMargin: "0px 0px -8% 0px" });
  revealTargets.forEach(function (n) { n.classList.add("reveal"); io.observe(n); });

  /* ==================================================================
     DIFASE | exploded technical study (isometric layers)
     ================================================================== */
  var svg = document.getElementById("exploded");
  var W = 300, D = 220;
  function P(x, y, z) { return [(x - y) * 0.866, (x + y) * 0.5 - z]; }
  function pts(arr) { return arr.map(function (p) { return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" "); }
  function quad(x0, y0, x1, y1, z) { return [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)]; }
  function rng(seed) { return function () { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }; }
  var R = rng(42);
  var stroke = { fill: "none", stroke: "#fffde0", "stroke-width": 1 };

  var layers = [];
  var names = [
    "x | EEG window | 23 channels",
    "q(xₜ | x₀) / forward noise",
    "εθ | denoising network",
    "state | baseline / pre-ictal",
    "S(x) | score over τ"
  ];
  for (var i = 0; i < 5; i++) {
    var g = el("g", { "class": "layer", "data-layer": i }, svg);
    var inner = el("g", {}, g);
    var ox = i * 46, oy = -i * 46, oz = i * 118;
    function T(x, y, z) { return P(x + ox, y + oy, (z || 0) + oz); }
    // laminated plate: outline + offset copy below + vertical edges
    var top = [T(0, 0), T(W, 0), T(W, D), T(0, D)];
    var bot = [T(0, 0, -7), T(W, 0, -7), T(W, D, -7), T(0, D, -7)];
    el("polygon", Object.assign({ points: pts(top), fill: "rgba(24,24,24,.82)", stroke: "#fffde0", "stroke-width": 1 }), inner);
    el("polyline", Object.assign({ points: pts([bot[3], bot[2], bot[1]]), "stroke-opacity": .45 }, stroke), inner);
    [1, 2, 3].forEach(function (k) { el("line", Object.assign({ x1: top[k][0], y1: top[k][1], x2: bot[k][0], y2: bot[k][1], "stroke-opacity": .45 }, stroke), inner); });
    // hatching along the near edge
    for (var h = 12; h < W; h += 12) {
      var a = T(h, D), b = T(h - 6, D, -7);
      el("line", Object.assign({ x1: a[0], y1: a[1], x2: b[0], y2: b[1], "stroke-opacity": .25 }, stroke), inner);
    }
    if (i === 0) { // EEG traces
      for (var c = 0; c < 7; c++) {
        var yb = 26 + c * 28, line = [];
        for (var x = 14; x <= W - 14; x += 4) line.push(T(x, yb + (R() - .5) * 14 + Math.sin(x / 9 + c) * 4));
        el("polyline", Object.assign({ points: pts(line), "stroke-opacity": .9 }, stroke), inner);
      }
    } else if (i === 1) { // noise field
      for (var n = 0; n < 150; n++) { var q = T(10 + R() * (W - 20), 10 + R() * (D - 20)); el("circle", Object.assign({ cx: q[0], cy: q[1], r: 1.1 }, stroke), inner); }
      [0.3, 0.55].forEach(function (f) { el("polygon", Object.assign({ points: pts([T(W * f, 0, 0), T(W * f + 40, 0), T(W * f + 40, D), T(W * f, D)]), "stroke-opacity": .3 }, stroke), inner); });
    } else if (i === 2) { // U-Net blocks
      var hs = [170, 130, 90, 56, 90, 130, 170], bw = 26, gap = 13;
      hs.forEach(function (hh, k) {
        var x0 = 18 + k * (bw + gap), y0 = (D - hh) / 2;
        el("polygon", Object.assign({ points: pts([T(x0, y0), T(x0 + bw, y0), T(x0 + bw, y0 + hh), T(x0, y0 + hh)]) }, stroke), inner);
        el("polygon", Object.assign({ points: pts([T(x0, y0, 16), T(x0 + bw, y0, 16), T(x0 + bw, y0 + hh, 16), T(x0, y0 + hh, 16)]), "stroke-opacity": .55 }, stroke), inner);
      });
      [[0, 6], [1, 5], [2, 4]].forEach(function (s) {
        var a = T(18 + s[0] * 39 + 13, 14 - s[0] * 4, 16), b = T(18 + s[1] * 39 + 13, 14 - s[0] * 4, 16);
        el("path", Object.assign({ d: "M" + a + " Q" + ((a[0] + b[0]) / 2) + "," + (Math.min(a[1], b[1]) - 26) + " " + b, "stroke-dasharray": "2 4", "stroke-opacity": .7 }, stroke), inner);
      });
    } else if (i === 3) { // two conditioning states
      [[85, "baseline"], [215, "pre-ictal"]].forEach(function (s) {
        var ring = [];
        for (var t = 0; t <= 40; t++) { var th = t / 40 * Math.PI * 2; ring.push(T(s[0] + Math.cos(th) * 52, D / 2 + Math.sin(th) * 52)); }
        el("polyline", Object.assign({ points: pts(ring) }, stroke), inner);
        var ring2 = ring.map(function (p) { return [p[0], p[1] - 10]; });
        el("polyline", Object.assign({ points: pts(ring2), "stroke-opacity": .45 }, stroke), inner);
        var cc = T(s[0], D / 2);
        el("circle", Object.assign({ cx: cc[0], cy: cc[1], r: 3 }, stroke), inner);
      });
      var l1 = T(137, D / 2), l2 = T(163, D / 2);
      el("line", Object.assign({ x1: l1[0], y1: l1[1], x2: l2[0], y2: l2[1], "stroke-dasharray": "2 3" }, stroke), inner);
    } else { // score over tau
      el("polyline", Object.assign({ points: pts([T(20, 20), T(20, D - 20), T(W - 20, D - 20)]), "stroke-opacity": .7 }, stroke), inner);
      var curve = [];
      for (var x = 20; x <= W - 40; x += 5) { var u = (x - 20) / (W - 60); curve.push(T(x, D - 30 - 140 * Math.pow(u, 3) - (R() - .5) * 10)); }
      el("polyline", Object.assign({ points: pts(curve) }, stroke), inner);
      var on1 = T(W - 40, 16), on2 = T(W - 40, D - 16);
      el("line", Object.assign({ x1: on1[0], y1: on1[1], x2: on2[0], y2: on2[1], "stroke-dasharray": "3 4" }, stroke), inner);
    }
    // annotation, kept upright, with leader
    var anchor = T(W, 0), lab = [anchor[0] + 26, anchor[1] - 6];
    el("line", Object.assign({ x1: anchor[0] + 4, y1: anchor[1], x2: lab[0] - 4, y2: lab[1] + 3, "stroke-opacity": .6 }, stroke), g);
    var tx = el("text", { x: lab[0], y: lab[1] + 6, "class": "anno" }, g);
    tx.textContent = "0" + (i + 1) + "  " + names[i];
    layers.push(g);
  }
  // fit viewBox to drawing
  var bb = svg.getBBox();
  var padB = 12;
  svg.setAttribute("viewBox", [bb.x - padB, bb.y - padB, bb.width + padB * 2, bb.height + padB * 2].join(" "));
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  svg.style.aspectRatio = (bb.width + padB * 2) + " / " + (bb.height + padB * 2);

  var steps = [
    { verb: "Learn", status: "Stage 1 | current", hot: 2,
      text: "A conditional diffusion model, adapted from Vetter, Macke & Gao (2024), learns pθ(x | state) from short multichannel EEG windows of patients with epilepsy (CHB-MIT). First, it must generate statistically plausible EEG." },
    { verb: "Weigh", status: "Stage 2 | next", hot: 3,
      text: "For each new window, a generative score compares how well each learned distribution explains it: S(x) = log pθ(x | pre-ictal) − log pθ(x | baseline). The difference must generalize to seizures unseen during training." },
    { verb: "Follow", status: "Stage 3 | future interest", hot: 4,
      text: "If the evidence holds, the score is tracked over τ, the time remaining until seizure onset, to see whether it changes gradually, abruptly, or not at all." }
  ];
  var stepBtns = document.querySelectorAll(".process__dots button");
  var verbEl = document.querySelector(".js-step-verb");
  function setStep(k) {
    var s = steps[k];
    stepBtns.forEach(function (b, j) { b.setAttribute("aria-selected", j === k ? "true" : "false"); b.tabIndex = j === k ? 0 : -1; });
    document.querySelector(".js-step-num").textContent = "0" + (k + 1);
    document.querySelector(".js-step-status").textContent = s.status;
    document.querySelector(".js-step-text").textContent = s.text;
    verbEl.classList.add("is-swap");
    setTimeout(function () { verbEl.textContent = s.verb; verbEl.classList.remove("is-swap"); }, reduce ? 0 : 180);
    layers.forEach(function (g, j) {
      var hot = j === s.hot;
      g.classList.toggle("is-hot", hot);
      g.style.transform = hot ? "translate(10px,-14px)" : "none";
      g.style.opacity = hot || j < s.hot ? 1 : .55;
    });
  }
  stepBtns.forEach(function (b, j) {
    b.addEventListener("click", function () { setStep(j); stopAuto(); });
    b.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown" || e.key === "ArrowRight") { e.preventDefault(); var n = (j + 1) % 3; stepBtns[n].focus(); setStep(n); stopAuto(); }
      if (e.key === "ArrowUp" || e.key === "ArrowLeft") { e.preventDefault(); var p = (j + 2) % 3; stepBtns[p].focus(); setStep(p); stopAuto(); }
    });
  });
  setStep(0);
  // auto-advance while the chapter is on screen (stops after interaction)
  var auto = null, cur = 0;
  function stopAuto() { if (auto) clearInterval(auto); auto = null; autoOff = true; }
  var autoOff = reduce;
  new IntersectionObserver(function (en) {
    en.forEach(function (e) {
      if (autoOff) return;
      if (e.isIntersecting && !auto) auto = setInterval(function () { cur = (cur + 1) % 3; setStep(cur); }, 4200);
      if (!e.isIntersecting && auto) { clearInterval(auto); auto = null; }
    });
  }, { threshold: .5 }).observe(document.querySelector(".process__stage"));

  /* ==================================================================
     Aperiodic Brain | interactive 1/f plot
     ================================================================== */
  var plot = document.querySelector(".cinema__plot");
  var curveEl = plot.querySelector(".js-apcurve"), fitEl = plot.querySelector(".js-apfit"), chiEl = plot.querySelector(".js-apchi");
  var state = { chi: 1.6, pk: 1.0 };
  function drawAp() {
    var X0 = 30, X1 = 410, Y0 = 18, Y1 = 186, d = "", f = "";
    var vals = [], fits = [];
    for (var k = 0; k <= 120; k++) {
      var lf = k / 120 * 2;
      var ap = -state.chi * lf;
      var v = ap + 0.9 * Math.exp(-Math.pow((lf - state.pk) / 0.07, 2));
      vals.push(v); fits.push(ap);
    }
    var lo = -2 * 2.4, hi = 1.0;
    function mapY(v) { return Y0 + (hi - v) / (hi - lo) * (Y1 - Y0); }
    for (var j = 0; j <= 120; j++) {
      var x = X0 + 8 + j / 120 * (X1 - X0 - 16);
      d += (j ? "L" : "M") + x.toFixed(1) + "," + mapY(vals[j]).toFixed(1);
      f += (j ? "L" : "M") + x.toFixed(1) + "," + mapY(fits[j]).toFixed(1);
    }
    curveEl.setAttribute("d", d); fitEl.setAttribute("d", f);
    chiEl.textContent = "χ = " + state.chi.toFixed(2) + "   peak " + Math.pow(10, state.pk).toFixed(0) + " Hz";
  }
  function onMove(e) {
    var r = plot.getBoundingClientRect();
    var px = Math.min(Math.max((e.clientX - r.left) / r.width, 0), 1);
    var py = Math.min(Math.max((e.clientY - r.top) / r.height, 0), 1);
    state.pk = 0.3 + px * 1.5;
    state.chi = 0.8 + py * 1.6;
    drawAp();
  }
  plot.addEventListener("pointermove", onMove);
  plot.addEventListener("pointerdown", onMove);
  drawAp();

})();
