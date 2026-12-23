/* Home page: the recording of Oh!Key in each language it knows. All are real recordings on Windows (tests/screenshots.py).
   Runs after site.js, which puts the page in the chosen language. Without this file the Thai one simply stays. */
(function () {
  var lang = document.documentElement.lang, th = lang === "th", dict = (window.OKT_I18N || {})[lang] || {};
  function say(en, thai) { return th ? thai : dict[en] || en; }
  var NEW = say("New, being tried out: fixed when you press Space.", "ใหม่ กำลังลองใช้ แก้เมื่อกด Space");
  var D = [
    { name: "ไทย", lang: "th", file: "ohkey-demo.gif?v=3", typed: "l;ylfu", meant: "สวัสดี", note: say("Fixed while you type.", "แก้ให้ระหว่างพิมพ์") },
    { name: "Русский", lang: "ru", file: "ohkey-demo-ru.gif?v=2", typed: "ghbdtn", meant: "привет", note: NEW },
    { name: "Українська", lang: "uk", file: "ohkey-demo-uk.gif?v=2", typed: "ghbdsn", meant: "привіт", note: NEW },
    { name: "العربية", lang: "ar", file: "ohkey-demo-ar.gif?v=2", typed: "lvpfh", meant: "مرحبا", note: NEW },
    { name: "עברית", lang: "he", file: "ohkey-demo-he.gif?v=2", typed: "akuo", meant: "שלום", note: NEW }
  ];
  var pick = document.getElementById("demo-pick"), img = document.getElementById("demo-img");
  if (!pick || !img) return;
  function show(d) {
    var root = "assets/";
    if (img.getAttribute("src") !== root + d.file) img.src = root + d.file;
    img.alt = d.typed + " \u2192 " + d.meant;
    document.getElementById("demo-typed").textContent = d.typed;
    var m = document.getElementById("demo-meant");
    m.textContent = d.meant;
    m.lang = d.lang;
    document.getElementById("demo-note").textContent = d.note;
    [].forEach.call(pick.children, function (b, i) { b.setAttribute("aria-pressed", D[i] === d ? "true" : "false"); });
  }
  D.forEach(function (d) {
    var b = document.createElement("button");
    b.type = "button";
    b.textContent = d.name;
    b.lang = d.lang;
    b.onclick = function () { show(d); };
    pick.appendChild(b);
  });
  // Chinese, Japanese, Korean and Vietnamese are not typed with a second keyboard: say so instead of showing nothing
  if (dict.IME) {
    var no = document.createElement("small");
    no.textContent = dict.IME;
    pick.parentNode.appendChild(no);
  }
  // the page's language first, then the visitor's own, when Oh!Key knows it
  var own = (navigator.language || "").slice(0, 2).toLowerCase();
  function find(c) { return D.filter(function (d) { return d.lang === c; })[0]; }
  show(find(lang) || (lang === "en" && find(own)) || D[0]);
})();
