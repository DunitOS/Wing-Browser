// Classic baseline runner so a failed module parse still gets reported.
(function () {
  "use strict";
  var ids = ["grid", "flex", "variable", "canvas", "custom", "fetch",
    "module", "syntax", "async"];
  var states = Object.create(null);
  var summary = document.getElementById("summary");
  var inputStatus = document.getElementById("input-status");
  var clicked = false;
  var keyed = false;
  var completed = false;

  function update() {
    var pending = ids.filter(function (name) { return !states[name]; }).length;
    var failures = ids.filter(function (name) { return states[name] === "fail"; }).length;
    var passed = ids.length - pending - failures;
    summary.textContent = passed + "/" + ids.length + " automatic checks passed; " +
      failures + " failed; " + pending + " pending.";
    if (pending === 0) {
      completed = true;
      summary.setAttribute("data-status", failures ? "fail" : "pass");
      document.title = failures ? "WING_MODERN_WEB_AUTO_FAIL" :
        (keyed ? "WING_MODERN_WEB_INPUT_PASS" : "WING_MODERN_WEB_AUTO_PASS");
    }
  }
  function record(name, ok, detail) {
    if (ids.indexOf(name) === -1 || states[name]) return;
    var status = ok ? "pass" : "fail";
    states[name] = status;
    var row = document.getElementById("result-" + name);
    row.setAttribute("data-status", status);
    row.getElementsByTagName("td")[0].textContent =
      (ok ? "PASS" : "FAIL") + " — " + detail;
    update();
  }
  function check(name, run) {
    try { record(name, run(), "Observed in this browser"); }
    catch (error) { record(name, false, String(error)); }
  }
  // The module reports independent outcomes through this same result table.
  window.wingModernProbe = { record: record };
  document.getElementById("ua").textContent = navigator.userAgent;
  document.getElementById("optional").textContent =
    "WebAssembly: " + typeof window.WebAssembly +
    " | WebGLRenderingContext: " + typeof window.WebGLRenderingContext +
    " | MediaSource: " + typeof window.MediaSource;

  function closeTo(actual, expected) {
    return Math.abs(actual - expected) < 0.1;
  }
  function layout(name, display) {
    var parent = document.getElementById(name);
    var first = parent.children[0].getBoundingClientRect();
    var second = parent.children[1].getBoundingClientRect();
    return getComputedStyle(parent).display === display &&
      closeTo(first.width, 64) && closeTo(second.width, 96) &&
      closeTo(second.left - first.left, 76) && closeTo(first.top, second.top);
  }
  check("grid", function () { return layout("grid", "grid"); });
  check("flex", function () { return layout("flex", "flex"); });
  check("variable", function () {
    return getComputedStyle(document.getElementById("variable")).backgroundColor
      .replace(/\s/g, "") === "rgb(63,209,147)";
  });
  check("canvas", function () {
    var canvas = document.getElementById("canvas");
    var ctx = canvas.getContext("2d");
    ctx.fillStyle = "#6ea8fe";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#3fd193";
    ctx.fillRect(76, 0, 96, canvas.height);
    var pixel = ctx.getImageData(77, 1, 1, 1).data;
    return pixel[0] === 63 && pixel[1] === 209 && pixel[2] === 147 && pixel[3] === 255;
  });

  // Keep the Fetch result independent of module parsing.
  try {
    window.fetch("./resource.txt", { cache: "no-store" }).then(function (response) {
      return response.text().then(function (body) {
        record("fetch", response.status === 200 && body === "WING_MODERN_WEB_RESOURCE_V1\n",
          "Checked the actual same-origin response");
      });
    }).catch(function (error) {
      record("fetch", false, String(error));
    });
  } catch (error) {
    record("fetch", false, String(error));
  }

  // If the engine cannot parse/execute the module, this baseline timer
  // reports missing outcomes rather than a false pass.
  window.setTimeout(function () {
    if (!completed) ids.forEach(function (name) {
      record(name, false, "No result before the 30-second deadline");
    });
  }, 30000);

  document.getElementById("input-probe").addEventListener("click", function (event) {
    if (!event.isTrusted) return;
    clicked = true;
    keyed = false;
    inputStatus.removeAttribute("data-status");
    inputStatus.textContent = "Trusted click received; press A.";
    update();
  });
  window.addEventListener("keydown", function (event) {
    if (!event.isTrusted || !clicked || String(event.key).toLowerCase() !== "a") return;
    keyed = true;
    inputStatus.setAttribute("data-status", "pass");
    inputStatus.textContent = "PASS — Trusted click and keyboard A received.";
    update();
  });
  inputStatus.textContent = "Waiting for a trusted click and keyboard A.";
  update();
}());
