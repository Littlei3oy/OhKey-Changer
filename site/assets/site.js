/* Oh!Key Tools web site: the bar on top, the footer, the language switch and (once approved) the ad slot.
   One file for every page, so the whole site changes in one place. Pages work without it too. */
(function () {
  // AdSense: put the publisher id here once the site is approved, e.g. "ca-pub-1234567890123456". Empty = no ads.
  var ADSENSE = "";

  // the languages of the home page. A page that is only in English and Thai shows English for the others
  var LANGS = [["en", "English"], ["th", "ไทย"], ["ru", "Русский"], ["uk", "Українська"], ["ar", "العربية"], ["he", "עברית"],
    ["zh", "简体中文"], ["ja", "日本語"], ["ko", "한국어"], ["vi", "Tiếng Việt"]];
  var lang = (function () {
    try {
      var q = new URLSearchParams(location.search).get("lang");
      if (q) localStorage.setItem("lang", q);
      var v = (q || localStorage.getItem("lang") || navigator.language || "en").toLowerCase().slice(0, 2);
      return LANGS.some(function (l) { return l[0] === v; }) ? v : "en";
    } catch (e) { return "en"; }
  })();
  var DICT = (window.OKT_I18N || {})[lang] || {};
  var whole = !!document.querySelector('meta[name="all-languages"]');    // this page has all its texts in DICT

  try {
    document.documentElement.lang = whole || lang === "th" ? lang : "en";
    if (whole && (lang === "ar" || lang === "he")) document.documentElement.dir = "rtl";
  } catch (e) {}

  var T = {
    tools: { en: "Tools", th: "เครื่องมือ" },
    about: { en: "About", th: "เกี่ยวกับ" },
    privacy: { en: "Privacy", th: "ความเป็นส่วนตัว" },
    free: {
      en: "Free tools that run in your browser. Nothing you use here is uploaded.",
      th: "เครื่องมือฟรีที่ทำงานในเบราว์เซอร์ของคุณ ไม่มีการอัปโหลดข้อมูล"
    },
    dl: { en: "Download Oh!Key (Windows, free)", th: "ดาวน์โหลด Oh!Key (Windows ฟรี)" },
    dlShort: { en: "Download", th: "ดาวน์โหลด" },
    get: {
      en: "Get Oh!Key for Windows (free)",
      th: "โหลด Oh!Key สำหรับ Windows (ฟรี)"
    }
  };
  function t(k) { return T[k][lang] || DICT[T[k].en] || T[k].en; }

  var root = (document.querySelector('meta[name="site-root"]') || {}).content || "./";
  if (root && root.slice(-1) !== "/") root += "/";

  // Add favicon automatically if missing
  if (!document.querySelector('link[rel="icon"]')) {
    var fav = document.createElement("link");
    fav.rel = "icon";
    fav.type = "image/png";
    fav.href = root + "assets/icon.png";
    document.head.appendChild(fav);
  }

  var path = location.pathname.toLowerCase();
  var isAbout = path.indexOf("/about") !== -1;
  var isPrivacy = path.indexOf("/privacy") !== -1;
  var isTools = !isAbout && !isPrivacy;

  var css = document.createElement("style");
  css.textContent =
    "body{min-height:100vh;display:flex;flex-direction:column}body>*{flex-shrink:0;width:100%}" +
    "body>header.okt-header{display:block;padding:0;gap:0;max-width:none;margin:0}" +
    ".okt-header{position:sticky;top:0;z-index:50;background:rgba(15,23,42,0.94);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);border-bottom:1px solid rgba(255,255,255,0.08);color:#fff;font-family:'Plus Jakarta Sans','IBM Plex Sans Thai',system-ui,sans-serif}" +
    ".okt-bar{max-width:1040px;margin:0 auto;display:flex;align-items:center;gap:8px;flex-wrap:wrap;padding:10px 20px;font-size:14.5px}" +
    ".okt-logo{display:inline-flex;align-items:center;gap:10px;font-weight:800;font-size:17px;letter-spacing:-0.01em;color:#fff!important;text-decoration:none;margin-right:10px;padding:4px 6px;border-radius:8px}" +
    ".okt-logo img{width:28px;height:28px;border-radius:7px;display:block;box-shadow:0 2px 6px rgba(0,0,0,0.35)}" +
    ".okt-nav{display:flex;flex-wrap:wrap;align-items:center;gap:4px}.okt-nav a{white-space:nowrap}" +
    ".okt-nav a{color:#CBD5E1;text-decoration:none;font-weight:600;padding:6px 12px;border-radius:8px;transition:background .15s,color .15s}" +
    ".okt-nav a:hover{color:#fff;background:rgba(255,255,255,0.08)}" +
    ".okt-nav a.okt-active{color:#fff;background:rgba(31,199,180,0.2);box-shadow:inset 0 0 0 1px rgba(31,199,180,0.45)}" +
    ".okt-sp{flex:1}" +
    ".okt-lang{display:inline-flex;align-items:center;gap:6px;background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.22);color:#fff;border-radius:8px;padding:5px 12px;font:600 13px/1.2 'Plus Jakarta Sans','IBM Plex Sans Thai',system-ui,sans-serif;cursor:pointer;transition:background .15s,border-color .15s}" +
    ".okt-dl{display:inline-flex;align-items:center;gap:6px;background:#F97316;color:#fff;border-radius:8px;padding:6px 12px;font:700 13px/1.2 'Plus Jakarta Sans','IBM Plex Sans Thai',system-ui,sans-serif;text-decoration:none;margin-right:8px;white-space:nowrap}" +
    ".okt-dl:hover{background:#EA580C}.okt-dl:focus-visible{outline:2px solid #fff;outline-offset:2px}.okt-dl-short{display:none}" +
    "@media(max-width:640px){.okt-dl-long{display:none}.okt-dl-short{display:inline}}" +
    ".okt-lang select{appearance:none;-webkit-appearance:none;background:none;border:0;color:inherit;font:inherit;cursor:pointer;padding:0 2px;outline:none}.okt-lang select option{color:#0F172A;background:#fff}.okt-lang:focus-within{outline:2px solid #F97316;outline-offset:2px}" +
    ".okt-lang:hover{background:rgba(249,115,22,0.22);border-color:#F97316}" +
    ".okt-lang:focus-visible,.okt-bar a:focus-visible{outline:2px solid #F97316;outline-offset:2px}" +
    ".okt-ad{max-width:1000px;margin:20px auto 6px;padding:0 20px;min-height:0;text-align:center}" +
    ".okt-foot{margin-top:auto;border-top:1px solid rgba(148,163,184,0.25);background:rgba(255,255,255,0.6);color:#475569;font:13.5px/1.6 'Plus Jakarta Sans','IBM Plex Sans Thai',system-ui,sans-serif;padding:22px 20px}" +
    ".okt-foot-in{max-width:1040px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}" +
    ".okt-foot-links{display:flex;align-items:center;gap:14px;flex-wrap:wrap}" +
    ".okt-foot a{color:#0F766E;font-weight:600;text-decoration:none}" +
    ".okt-foot a:hover{text-decoration:underline;color:#7C3AED}" +
    "@media(max-width:600px){.okt-bar{padding:10px 14px}.okt-foot-in{flex-direction:column;text-align:center}}";
  document.head.appendChild(css);

  var header = document.createElement("header");
  header.className = "okt-header";
  header.innerHTML =
    '<div class="okt-bar">' +
      '<a class="okt-logo" href="' + root + '">' +
        '<img src="' + root + 'assets/icon.png" alt="" width="28" height="28">' +
        '<span>Oh!Key Tools</span>' +
      '</a>' +
      '<nav class="okt-nav" aria-label="Primary">' +
        '<a href="' + root + '"' + (isTools ? ' class="okt-active"' : '') + '>' + t("tools") + '</a>' +
        '<a href="' + root + 'about/"' + (isAbout ? ' class="okt-active"' : '') + '>' + t("about") + '</a>' +
        '<a href="' + root + 'privacy/"' + (isPrivacy ? ' class="okt-active"' : '') + '>' + t("privacy") + '</a>' +
      '</nav>' +
      '<span class="okt-sp"></span>' +
      '<a class="okt-dl" href="https://github.com/Littlei3oy/OhKey-Changer/releases" target="_blank" rel="noopener">' +
        '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></svg>' +
        '<span class="okt-dl-long">' + t("dl") + '</span><span class="okt-dl-short">' + t("dlShort") + '</span>' +
      '</a>' +
      '<label class="okt-lang"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>' +
        '<select aria-label="Language">' + LANGS.map(function (l) {
          return '<option value="' + l[0] + '" lang="' + l[0] + '"' + (l[0] === lang ? " selected" : "") + '>' + l[1] + '</option>';
        }).join("") + '</select></label>' +
    '</div>';

  header.querySelector("select").onchange = function () {
    try { localStorage.setItem("lang", this.value); } catch (e) {}
    var u = new URL(location.href);
    u.searchParams.delete("lang");
    location.href = u.toString();
  };
  document.body.insertBefore(header, document.body.firstChild);

  if (ADSENSE) {
    var ad = document.createElement("div");
    ad.className = "okt-ad";
    ad.innerHTML = '<ins class="adsbygoogle" style="display:block" data-ad-client="' + ADSENSE +
      '" data-ad-format="auto" data-full-width-responsive="true"></ins>';
    document.body.appendChild(ad);
    var s = document.createElement("script");
    s.async = true;
    s.crossOrigin = "anonymous";
    s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + ADSENSE;
    document.head.appendChild(s);
    (window.adsbygoogle = window.adsbygoogle || []).push({});
  }

  var foot = document.createElement("footer");
  foot.className = "okt-foot";
  foot.innerHTML =
    '<div class="okt-foot-in">' +
      '<span>' + t("free") + '</span>' +
      '<div class="okt-foot-links">' +
        '<a href="' + root + 'about/">' + t("about") + '</a>' +
        '<span>·</span>' +
        '<a href="' + root + 'privacy/">' + t("privacy") + '</a>' +
        '<span>·</span>' +
        '<a href="https://github.com/Littlei3oy/OhKey-Changer/releases" target="_blank" rel="noopener">' + t("get") + '</a>' +
        '<span>·</span>' +
        '<a href="https://github.com/Littlei3oy/OhKey-Changer" target="_blank" rel="noopener">GitHub</a>' +
      '</div>' +
    '</div>';
  document.body.appendChild(foot);

  document.querySelectorAll("[data-en]").forEach(function (el) {
    var en = el.getAttribute("data-en"), v = el.getAttribute("data-" + lang) || DICT[en] || en;      // our own texts only
    if (v != null) el.innerHTML = v;
  });
})();