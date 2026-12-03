/* elotus_chrome.js — the slim ElementLotus strip for Konane, Weiqi, SAGE Mahjong and SAGE.
   Two jobs, both display-only:
   1. Tonight's pō chip — the SAME computation as the lobby (synodic 29.530588853 d, epoch 2000-01-06T18:14Z),
      so every page breathes with the same moon.
   2. Table context — a page opened with ?match=CODE (the lobby's "Open the game" link) shows
      "Table CODE · vs <opponent>" in the strip. It only READS the table through the existing games API
      (GET /me, GET /match?id=); it never joins, creates, or reports anything, so it cannot touch scoring,
      rates, or the points-reporting contract. All dynamic text enters the DOM through textContent.
   Markup contract (see konane.html): <header class="el-strip" data-game="konane"> with #el-po and #el-match. */
(function () {
  "use strict";
  var strip = document.querySelector(".el-strip");
  if (!strip) return;

  // ---- tonight's pō (Hawaiian moon night 1–30) ------------------------------------------------------
  var SYN = 29.530588853, EPOCH = Date.UTC(2000, 0, 6, 18, 14);
  var FACES = ["🌑","🌒","🌒","🌓","🌓","🌔","🌔","🌔","🌕","🌕","🌕","🌕","🌕","🌕","🌕","🌕","🌖","🌖","🌖","🌗","🌗","🌗","🌘","🌘","🌘","🌑","🌑","🌑","🌑","🌑"];
  function tonight(now) {
    var age = ((now - EPOCH) / 86400000) % SYN;
    if (age < 0) age += SYN;
    var po = Math.min(30, Math.max(1, Math.ceil(age / SYN * 30)));
    var ana = po <= 10 ? "Hoʻonui" : (po <= 20 ? "Poepoe" : "ʻEmi");
    return { po: po, ana: ana, face: FACES[po - 1] || "🌙" };
  }
  var chip = document.getElementById("el-po");
  if (chip) {
    var m = tonight(Date.now());
    chip.textContent = m.face + " Pō " + m.po;
    chip.title = "Tonight · Pō " + m.po + " · " + m.ana;
  }
  window.ElotusMoon = { tonight: tonight };   // exposed so the page checks can compare it with the lobby

  // ---- table context: ?match=CODE --------------------------------------------------------------------
  var el = document.getElementById("el-match");
  var params;
  try { params = new URLSearchParams(location.search); } catch (e) { return; }
  var code = (params.get("match") || "").toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 8);
  if (!el || code.length < 3) return;
  var game = strip.getAttribute("data-game") || "";
  function show(text) {
    el.textContent = text;
    el.hidden = false;
    document.body.classList.add("el-has-match");
  }
  show("Table " + code);

  // 6-char codes from the server alphabet are real tables; anything else (a test link) just shows the code.
  if (!/^[A-HJKMNPQRSTUVWXYZ2-9]{6}$/.test(code) || !/^(konane|weiqi|mahjong|sage)$/.test(game)) return;
  var last = null;
  try { last = JSON.parse(localStorage.getItem("elotus.lastMatch") || "null"); } catch (e) { last = null; }
  if (!last || last.code !== code || last.game !== game || !last.id) return;   // not this browser's table: stay with the code only

  var API = "/games/api";
  if (location.hostname !== "12sgi.com" && location.hostname !== "www.12sgi.com") API = "https://12sgi.com/games/api";
  var token = null;
  try { token = sessionStorage.getItem("tribegame.session"); } catch (e) { token = null; }
  if (!token) {
    try { var g = localStorage.getItem("elotus.guest"); if (g) token = "fb:" + g; } catch (e) { token = null; }
  }
  if (!token) return;
  var headers = { Authorization: "Bearer " + token };
  function jget(path) {
    var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    var to = ctrl ? setTimeout(function () { ctrl.abort(); }, 6000) : null;
    return fetch(API + "/" + game + "/" + path, { headers: headers, signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { if (to) clearTimeout(to); return r.json(); });
  }
  function nice(id) {
    var s = String(id || "").replace(/^(fb|ig|fbsig|igsession):/i, "");
    if (/^web-/i.test(s)) return "Guest " + s.slice(-4);
    return s.length > 16 ? s.slice(0, 15) + "…" : (s || "a friend");
  }
  Promise.all([jget("me"), jget("match?id=" + encodeURIComponent(last.id))]).then(function (r) {
    var who = r[0] && r[0].who, mt = r[1];
    if (!mt || mt.ok !== true) return;
    var others = (mt.players || []).filter(function (p) { return p !== who; });
    show("Table " + code + " · " + (others.length ? "vs " + nice(others[0]) : "waiting for a friend"));
  }).catch(function () { /* the code alone is still shown */ });
})();
