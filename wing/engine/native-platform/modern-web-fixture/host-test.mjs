import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";
import { moduleValue, syntaxCheck, asyncCheck } from "./module-values.mjs";

const read = (file) => readFileSync(new URL(file, import.meta.url), "utf8");
const source = read("probe.js");
const names = ["grid", "flex", "variable", "canvas", "custom", "fetch",
  "module", "syntax", "async"];

// These are runner unit tests with explicitly simulated inputs, never DOM,
// CSS rendering, WebKit, native guest or peer-wire evidence.
function simulatedRunner({ fetchBody = read("resource.txt"), badLayout = false } = {}) {
  const elements = new Map();
  const events = {};
  const element = () => ({
    textContent: "",
    attributes: {},
    setAttribute(name, value) { this.attributes[name] = value; },
    removeAttribute(name) { delete this.attributes[name]; },
    getElementsByTagName() { return [this.cell]; },
    addEventListener(name, callback) { events[name] = callback; }
  });
  for (const id of ["summary", "input-status", "ua", "optional", "input-probe", "variable",
    ...names.map(name => "result-" + name)]) {
    const node = element();
    node.cell = element();
    elements.set(id, node);
  }
  for (const id of ["grid", "flex"]) {
    elements.set(id, {
      display: id, children: [
        { getBoundingClientRect() { return { left: 0, top: 0, width: badLayout ? 32 : 64 }; } },
        { getBoundingClientRect() { return { left: 76, top: 0, width: 96 }; } }
      ]
    });
  }
  elements.set("canvas", {
    width: 172, height: 32, getContext() {
      return { fillRect() {}, getImageData() { return { data: [63, 209, 147, 255] }; } };
    }
  });
  const document = { title: "WING_MODERN_WEB_PENDING", getElementById: id => elements.get(id) };
  let deadline;
  const window = {
    fetch: async (url) => {
      assert.equal(url, "./resource.txt");
      return { status: 200, text: async () => fetchBody };
    },
    setTimeout(callback, ms) { assert.equal(ms, 30000); deadline = callback; },
    addEventListener(name, callback) { events[name] = callback; }
  };
  vm.runInNewContext(source, {
    document, window, navigator: { userAgent: "simulated test UA (not a browser)" },
    getComputedStyle: node => ({ display: node.display, backgroundColor: "rgb(63, 209, 147)" })
  });
  return {
    document, window, elements, events, expire: () => deadline(),
    completeModule() {
      for (const name of ["module", "syntax", "async", "custom"]) {
        window.wingModernProbe.record(name, true, "simulated module result");
      }
    }
  };
}
const settle = () => new Promise(resolve => setImmediate(resolve));

test("fixture assets, required row list and actual pure module checks", async () => {
  const html = read("index.html");
  assert.deepEqual([...html.matchAll(/id="result-([a-z]+)"/g)].map(match => match[1]), names);
  for (const match of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
    assert.ok(read(match[1]).length > 0);
  }
  assert.equal(read("resource.txt"), "WING_MODERN_WEB_RESOURCE_V1\n");
  assert.equal(moduleValue, "WING_MODERN_WEB_MODULE_V1");
  assert.equal(syntaxCheck(), true);
  assert.equal(await asyncCheck(), true);
  assert.ok(read("module-probe.mjs").includes('from "./module-values.mjs"'));
});

test("a pass marker needs every observed result and trusted click followed by trusted A", async () => {
  const runner = simulatedRunner();
  await settle();
  assert.equal(runner.document.title, "WING_MODERN_WEB_PENDING");
  runner.completeModule();
  assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_PASS");
  assert.equal(runner.elements.get("ua").textContent, "simulated test UA (not a browser)");
  runner.events.click({ isTrusted: false });
  runner.events.keydown({ isTrusted: true, key: "a" });
  assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_PASS");
  runner.events.click({ isTrusted: true });
  runner.events.keydown({ isTrusted: false, key: "a" });
  runner.events.keydown({ isTrusted: true, key: "b" });
  assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_PASS");
  runner.events.keydown({ isTrusted: true, key: "A" });
  assert.equal(runner.document.title, "WING_MODERN_WEB_INPUT_PASS");
});

test("the classic runner reports missing module outcomes after the deadline", async () => {
  const runner = simulatedRunner();
  await settle();
  runner.expire();
  assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_FAIL");
  assert.match(runner.elements.get("result-module").cell.textContent, /30-second deadline/);
  runner.completeModule();
  assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_FAIL");
});

test("wrong response bytes or wrong geometry prevent any pass marker", async () => {
  for (const options of [{ fetchBody: "unexpected" }, { badLayout: true }]) {
    const runner = simulatedRunner(options);
    await settle();
    runner.completeModule();
    runner.events.click({ isTrusted: true });
    runner.events.keydown({ isTrusted: true, key: "a" });
    assert.equal(runner.document.title, "WING_MODERN_WEB_AUTO_FAIL");
  }
});
