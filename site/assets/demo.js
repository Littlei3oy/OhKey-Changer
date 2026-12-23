/* Home page: the recording of Oh!Key in each language it knows. All are real recordings on Windows (tests/screenshots.py).
   Runs after site.js, which puts the page in the chosen language. Without this file the Thai one simply stays. */
(function () {
  var th = document.documentElement.lang === "th";
  var NEW = th ? "ใหม่ กำลังลองใช้ แก้เมื่อกด Space" : "New, being tried out: fixed when you press Space.";
  var D = [
    { name: "ไทย", lang: "th", file: "ohkey-demo.gif?v=2", typed: "l;ylfu", meant: "สวัสดี", note: th ? "แก้ให้ระหว่างพิมพ์" : "Fixed while you type." },
    { name: "Русский", lang: "ru", file: "ohkey-demo-ru.gif", typed: "ghbdtn", meant: "привет", note: NEW },
    { name: "Українська", lang: "uk", file: "ohkey-demo-uk.gif", typed: "ghbdsn", meant: "привіт", note: NEW },
    { name: "العربية", lang: "ar", file: "ohkey-demo-ar.gif", typed: "lvpfh", meant: "مرحبا", note: NEW },
    { name: "עברית", lang: "he", file: "ohkey-demo-he.gif", typed: "akuo", meant: "שלום", note: NEW }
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
  // the visitor's own language first, when Oh!Key knows it
  var own = (navigator.language || "").slice(0, 2).toLowerCase();
  show(D.filter(function (d) { return !th && d.lang === own; })[0] || D[0]);
})();
