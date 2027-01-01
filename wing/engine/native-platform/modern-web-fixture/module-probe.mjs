import { moduleValue, syntaxCheck, asyncCheck } from "./module-values.mjs";

const record = window.wingModernProbe.record;
const check = async (id, operation) => {
  try {
    record(id, await operation(), "Observed in this browser");
  } catch (error) {
    record(id, false, String(error));
  }
};

check("module", () => moduleValue === "WING_MODERN_WEB_MODULE_V1");
check("syntax", syntaxCheck);
check("async", asyncCheck);
check("custom", () => {
  class WingModernElement extends HTMLElement {
    constructor() {
      super();
      const root = this.attachShadow({ mode: "open" });
      root.textContent = moduleValue;
    }
  }
  customElements.define("wing-modern-check", WingModernElement);
  const element = document.createElement("wing-modern-check");
  return element instanceof WingModernElement && element.shadowRoot.textContent === moduleValue;
});
