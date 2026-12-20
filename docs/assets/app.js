(function () {
  var body = document.body;
  var base = body.getAttribute("data-base") || "";
  var papers = Array.prototype.slice.call(document.querySelectorAll(".paper"));

  // Plain-text search index, captured before KaTeX adds its markup.
  papers.forEach(function (p) { p._text = p.textContent.toLowerCase(); });

  // ---- titles-only toggle (remembered on this phone) ----
  var KEY = "arxiv-daily-compact";
  var btn = document.getElementById("toggle");
  function setCompact(on) {
    body.classList.toggle("compact", on);
    if (btn) btn.textContent = on ? "Show abstracts" : "Titles only";
    try { localStorage.setItem(KEY, on ? "1" : "0"); } catch (e) {}
  }
  var saved = false;
  try { saved = localStorage.getItem(KEY) === "1"; } catch (e) {}
  if (btn) {
    setCompact(saved);
    btn.addEventListener("click", function () { setCompact(!body.classList.contains("compact")); });
  }
  document.addEventListener("click", function (e) {
    var t = e.target.closest && e.target.closest(".paper .title");
    if (t && body.classList.contains("compact")) t.closest(".paper").classList.toggle("open");
  });

  // ---- filter ----
  var q = document.getElementById("q");
  var empty = document.getElementById("empty");
  if (q) {
    q.addEventListener("input", function () {
      var terms = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
      var shown = 0;
      papers.forEach(function (p) {
        var ok = terms.every(function (t) { return p._text.indexOf(t) !== -1; });
        p.hidden = !ok;
        if (ok) shown++;
      });
      document.querySelectorAll("section.group").forEach(function (s) {
        s.hidden = !s.querySelector(".paper:not([hidden])");
      });
      if (empty) empty.hidden = shown !== 0;
    });
  }

  // ---- typeset LaTeX ----
  function typeset() {
    if (!window.renderMathInElement) return;
    var main = document.querySelector("main");
    if (!main) return;
    window.renderMathInElement(main, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "\\[", right: "\\]", display: true },
        { left: "$", right: "$", display: false },
        { left: "\\(", right: "\\)", display: false }
      ],
      throwOnError: false,
      macros: {
        "\\sun": "\\odot",
        "\\Msun": "M_\\odot", "\\msun": "M_\\odot", "\\Msol": "M_\\odot", "\\Mo": "M_\\odot",
        "\\Lsun": "L_\\odot", "\\Rsun": "R_\\odot",
        "\\kms": "\\mathrm{km\\,s^{-1}}",
        "\\micron": "\\mu\\mathrm{m}",
        "\\arcsec": "{}^{\\prime\\prime}", "\\arcmin": "{}^{\\prime}"
      }
    });
  }
  typeset();

  // ---- offline reading ----
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register(base + "sw.js").catch(function () {});
  }
})();
