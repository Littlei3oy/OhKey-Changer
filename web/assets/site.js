/* Oh!Key Tools web site: the bar on top, the footer, the language switch and (once approved) the ad slot.
   One file for every page, so the whole site changes in one place. Pages work without it too. */
(function () {
  // AdSense: put the publisher id here once the site is approved, e.g. "ca-pub-1234567890123456". Empty = no ads.
  var ADSENSE = "";
  var lang = (function () {
    try {
      var q = new URLSearchParams(location.search).get("lang");
      if (q) localStorage.setItem("lang", q);
      var v = q || localStorage.getItem("lang") || navigator.language || "en";
      return v.toLowerCase().indexOf("th") === 0 ? "th" : "en";
    } catch (e) { return "en"; }
  })();
  var T = {
    tools: { en: "Tools", th: "เครื่องมือ" }, about: { en: "About", th: "เกี่ยวกับ" },
    privacy: { en: "Privacy", th: "ความเป็นส่วนตัว" },
    free: { en: "Free tools that run in your browser. Nothing you use here is uploaded.",
            th: "เครื่องมือฟรีที่ทำงานในเบราว์เซอร์ของคุณ ไม่มีการอัปโหลดข้อมูล" },
    get: { en: "Get Oh!Key for Windows (free)", th: "โหลด Oh!Key สำหรับ Windows (ฟรี)" }
  };
  function t(k) { return T[k][lang]; }
  var root = (document.querySelector('meta[name="site-root"]') || {}).content || "/";
  var css = document.createElement("style");
  css.textContent =
    ".okt-bar{display:flex;align-items:center;gap:18px;flex-wrap:wrap;padding:10px 18px;background:#111827;color:#fff;font:14px system-ui,sans-serif}" +
    ".okt-bar a{color:#E5E7EB;text-decoration:none}.okt-bar a:hover{color:#fff;text-decoration:underline}" +
    ".okt-logo{font-weight:700;color:#fff!important;font-size:16px}.okt-sp{flex:1}" +
    ".okt-lang{background:none;border:1px solid #6B7280;color:#fff;border-radius:6px;padding:3px 10px;cursor:pointer}" +
    ".okt-foot{padding:18px;color:#6B7280;font:13px system-ui,sans-serif;text-align:center}.okt-foot a{color:#4B5563}" +
    ".okt-ad{max-width:970px;margin:14px auto;min-height:0;text-align:center}";
  document.head.appendChild(css);
  var bar = document.createElement("div");
  bar.className = "okt-bar";
  bar.innerHTML = '<a class="okt-logo" href="' + root + '">Oh!Key Tools</a>' +
    '<a href="' + root + '">' + t("tools") + '</a><a href="' + root + 'about/">' + t("about") + '</a>' +
    '<a href="' + root + 'privacy/">' + t("privacy") + '</a><span class="okt-sp"></span>' +
    '<button class="okt-lang" title="Language / ภาษา">' + (lang === "th" ? "English" : "ไทย") + "</button>";
  bar.querySelector("button").onclick = function () {
    try { localStorage.setItem("lang", lang === "th" ? "en" : "th"); } catch (e) {}
    var u = new URL(location.href); u.searchParams.delete("lang"); location.href = u.toString();
  };
  document.body.insertBefore(bar, document.body.firstChild);
  var foot = document.createElement("div");
  foot.className = "okt-foot";
  foot.innerHTML = t("free") + ' · <a href="https://github.com/Littlei3oy/OhKey-Changer/releases/latest">' + t("get") + "</a>";
  if (ADSENSE) {
    var ad = document.createElement("div");
    ad.className = "okt-ad";
    ad.innerHTML = '<ins class="adsbygoogle" style="display:block" data-ad-client="' + ADSENSE +
      '" data-ad-format="auto" data-full-width-responsive="true"></ins>';
    document.body.appendChild(ad);
    var s = document.createElement("script");
    s.async = true; s.crossOrigin = "anonymous";
    s.src = "https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=" + ADSENSE;
    document.head.appendChild(s);
    (window.adsbygoogle = window.adsbygoogle || []).push({});
  }
  document.body.appendChild(foot);
  document.querySelectorAll("[data-en]").forEach(function (el) {   // simple pages: data-en / data-th text
    var v = el.getAttribute("data-" + lang); if (v != null) el.innerHTML = v;
  });
})();
