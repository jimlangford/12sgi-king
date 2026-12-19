/* Readability guard (owner 2026-11-28: "fix color on html text and background to legible").
   The style files set the colours; this catches what they miss. After a page draws, any text too close in shade to
   what is behind it is given a dark or light ink, whichever reads. Readable text, text over photos and painted
   (gradient-filled) text are left alone. A page opts out with <html data-legibility="off">. */
(function () {
  if (window.__legibilityGuard || document.documentElement.getAttribute('data-legibility') === 'off') return;
  window.__legibilityGuard = true;

  var INK = { dark: ['#0b1b2f', '#000000'], light: ['#f2f7ff', '#ffffff'] };
  var LINK = { dark: ['#0a4a8f', '#002f5f'], light: ['#b9dcff', '#e3f1ff'] };

  function parse(value) {
    var s = String(value), m = s.match(/rgba?\(([^)]+)\)/), p;
    if (m) {
      p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number);
      return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1];
    }
    m = s.match(/color\(srgb ([^)]+)\)/);
    if (!m) return null;
    p = m[1].split(/[ \/]+/).filter(Boolean).map(Number);
    return [p[0] * 255, p[1] * 255, p[2] * 255, p.length > 3 ? p[3] : 1];
  }
  function fromHex(h) { return [1, 3, 5].map(function (i) { return parseInt(h.substr(i, 2), 16); }).concat(1); }
  function over(top, bottom) {
    return [0, 1, 2].map(function (i) { return top[i] * top[3] + bottom[i] * (1 - top[3]); }).concat(1);
  }
  function light(c) {
    var f = function (v) { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  }
  function contrast(a, b) { var x = light(a), y = light(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }

  /* The colour behind an element, or null when a picture is there and it cannot be known. */
  function ground(el) {
    var stack = [], n, cs, stops, weight, c, i;
    for (n = el; n; n = n.parentElement) {
      cs = getComputedStyle(n);
      if (cs.backgroundImage.indexOf('url(') >= 0) return null;
      if (cs.backgroundImage.indexOf('gradient') >= 0) {
        stops = (cs.backgroundImage.match(/rgba?\([^)]+\)/g) || []).map(parse);
        weight = stops.reduce(function (s, x) { return s + x[3]; }, 0);
        if (weight > 0) {
          stack.push([0, 1, 2].map(function (k) {
            return stops.reduce(function (s, x) { return s + x[k] * x[3]; }, 0) / weight;
          }).concat(weight / stops.length));
        }
      }
      c = parse(cs.backgroundColor);
      if (c && c[3] > 0) stack.push(c);
      if (stack.some(function (x) { return x[3] >= 0.99; })) break;
    }
    var base = [255, 255, 255, 1];
    for (i = stack.length - 1; i >= 0; i--) base = over(stack[i], base);
    return base;
  }

  function ownWords(el) {
    if (/^(SELECT|INPUT|TEXTAREA)$/.test(el.tagName)) return true;
    for (var n = el.firstChild; n; n = n.nextSibling)
      if (n.nodeType === 3 && /[^\s]/.test(n.nodeValue)) return true;
    return false;
  }

  /* markers dimmed on purpose (a see-through parent) keep their colour */
  function dimmed(el) {
    for (var n = el; n; n = n.parentElement) if (+getComputedStyle(n).opacity < 0.9) return true;
    return false;
  }

  /* a link inside running text must not rely on colour alone to be seen */
  function underline(link) { link.style.setProperty('text-decoration', 'underline', 'important'); }

  function mend(el) {
    if (/^(SCRIPT|STYLE|NOSCRIPT|OPTION|HEAD|META|TITLE)$/.test(el.tagName) || el.ownerSVGElement || !ownWords(el)) return;
    var cs = getComputedStyle(el);
    if ((cs.webkitBackgroundClip || cs.backgroundClip) === 'text') return;
    var ink = parse(cs.color);
    if (!ink || ink[3] < 0.1) return;
    var bg = ground(el);
    if (!bg || dimmed(el)) return;
    var size = parseFloat(cs.fontSize), need = (size >= 24 || (size >= 18.66 && +cs.fontWeight >= 700)) ? 3 : 4.5;
    if (contrast(over(ink, bg), bg) >= need) return;
    var set = el.closest('a') ? LINK : INK;
    var side = contrast(fromHex('#000000'), bg) >= contrast(fromHex('#ffffff'), bg) ? 'dark' : 'light';
    var pick = contrast(fromHex(set[side][0]), bg) >= need ? set[side][0] : set[side][1];
    if (contrast(fromHex(pick), bg) < need) pick = INK[side][1];
    el.style.setProperty('color', pick, 'important');
    for (var c = el.firstElementChild; c; c = c.nextElementSibling) if (c.tagName === 'A') underline(c);
    if (el.tagName === 'A' && el.parentElement && ownWords(el.parentElement)) underline(el);
  }

  function sweep() {
    if (!document.body) return;
    var all = document.body.getElementsByTagName('*');
    mend(document.body);
    for (var i = 0; i < all.length; i++) mend(all[i]);   /* document order: parents before children */
  }

  var waiting = null;
  function soon() { if (!waiting) waiting = setTimeout(function () { waiting = null; sweep(); }, 120); }

  function start() {
    sweep();
    new MutationObserver(soon).observe(document.body, { childList: true, subtree: true,
      attributes: true, attributeFilter: ['class', 'open', 'hidden'] });
    window.addEventListener('load', soon);
    setTimeout(sweep, 700);
    if (window.matchMedia) {
      var theme = window.matchMedia('(prefers-color-scheme: dark)');
      if (theme.addEventListener) theme.addEventListener('change', soon);
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
