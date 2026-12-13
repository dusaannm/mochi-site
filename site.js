/* Language menu and hint. No cookies, no tracking, no redirects: the only thing kept
   (in localStorage) is the language the visitor chose, or that they closed the hint. */
(function () {
  "use strict";

  function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function write(key, value) { try { localStorage.setItem(key, value); } catch (e) { /* private mode: fine */ } }

  var menu = document.querySelector("details.lang");
  if (!menu) return;
  var button = menu.querySelector("summary");
  var links = Array.prototype.slice.call(menu.querySelectorAll("a[data-lang]"));

  function choose(link) {
    write("mochi-lang", link.getAttribute("data-lang"));
    if (location.hash) link.hash = location.hash; // stay on the same section
  }
  links.forEach(function (link) {
    link.addEventListener("click", function () { choose(link); });
  });

  document.addEventListener("click", function (event) {
    if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  menu.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      button.focus();
    }
  });
  menu.addEventListener("focusout", function (event) {
    if (event.relatedTarget && !menu.contains(event.relatedTarget)) menu.open = false;
  });
  // Coming back with the Back button: start with the menu closed.
  window.addEventListener("pageshow", function () { menu.open = false; });

  /* The hint, on English pages only: the language chosen before, otherwise the browser's. */
  if (menu.getAttribute("data-page-lang") !== "en" || read("mochi-lang-hint") === "closed") return;

  function find(code) {
    return links.filter(function (link) { return link.getAttribute("data-lang") === code; })[0];
  }
  var match = find(read("mochi-lang"));
  var wanted = navigator.languages || [navigator.language || "en"];
  for (var i = 0; !match && i < wanted.length; i++) {
    match = find(String(wanted[i]).toLowerCase().split("-")[0]);
  }
  if (!match || match.getAttribute("data-lang") === "en") return;

  var hint = document.createElement("aside");
  hint.className = "lang-hint";
  hint.setAttribute("aria-label", "Language");
  var text = document.createElement("p");
  text.appendChild(document.createTextNode("This page is available in "));
  var link = match.cloneNode(true);
  link.addEventListener("click", function () { choose(link); });
  text.appendChild(link);
  var close = document.createElement("button");
  close.type = "button";
  close.setAttribute("aria-label", "Close");
  close.textContent = "×";
  close.addEventListener("click", function () {
    write("mochi-lang-hint", "closed");
    hint.remove();
  });
  hint.appendChild(text);
  hint.appendChild(close);
  var header = document.querySelector("header");
  header.parentNode.insertBefore(hint, header.nextSibling);
})();
