(function () {
  "use strict";
  var KEY = "pagespec.brief.v1";
  var date = new Date().toISOString().slice(0, 10);
  var blank = {
    projectName: "Website rebuild",
    referenceName: "",
    goal: "",
    scopePages: "",
    authorized: false,
    pages: "",
    components: "",
    interactions: "",
    responsive: "",
    evidence: "",
    framework: "HTML, CSS, and JavaScript",
    device: "Responsive desktop and mobile",
    tokens: "",
    assets: "",
    unknowns: "",
    upgrades: ""
  };
  var sample = {
    projectName: "Harbor House donation flow",
    referenceName: "Fictional nonprofit site",
    goal: "Rebuild our own donation flow with clearer recurring-gift choices and better mobile accessibility.",
    scopePages: "Home, /give, /give/confirmation",
    authorized: true,
    pages: "/give — header, impact statement, gift amount cards, one-time/monthly toggle, donor details form, privacy note, footer.\n/give/confirmation — thank-you message and next steps.",
    components: "Deep navy header; pale background; compact progress label; amount cards in a 3-column grid; highlighted monthly-gift option; form labels above inputs; high-contrast primary button.",
    interactions: "Select monthly gift → frequency label changes.\nChoose an amount → selected card receives a border and checkmark.\nSubmit with missing required fields → validation appears beside the field.",
    responsive: "At mobile width the amount cards stack to two columns; nav condenses to a menu button; form fields remain full width.",
    evidence: "Screenshots at 1440px and 390px; a screen recording of amount selection; sample copy written by our team.",
    framework: "React",
    device: "Responsive desktop and mobile",
    tokens: "Estimated from our own design system: navy #10253F, mint #C6F1D7, 8px spacing scale, 10px card radius. Validate from our source tokens before implementation.",
    assets: "Use our logo and approved impact photos from the team's asset folder. Do not reuse assets from other organizations.",
    unknowns: "Payment-provider behavior is not part of this front-end brief. Ask the product owner before connecting a payment API.",
    upgrades: "Add a keyboard-visible focus state to every gift card; clarify recurring-gift frequency before the user submits; announce validation errors to screen readers."
  };
  var data = load();
  var active = "scope";
  var timer;
  var toastTimer;
  var ids = Object.keys(blank);
  var el = function (id) { return document.getElementById(id); };
  function clone(x) { return JSON.parse(JSON.stringify(x)); }
  function load() {
    try {
      var saved = localStorage.getItem(KEY);
      if (saved) return Object.assign(clone(blank), JSON.parse(saved));
    } catch (err) { /* Start with a clean draft if stored data is unreadable. */ }
    return clone(blank);
  }
  function esc(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[c];
    });
  }
  function val(id) { return String(data[id] || "").trim(); }
  function showToast(message) {
    var node = el("toast");
    node.textContent = message;
    node.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { node.classList.remove("show"); }, 2100);
  }
  function save() {
    ids.forEach(function (id) {
      var control = el(id);
      if (control) data[id] = control.type === "checkbox" ? control.checked : control.value;
    });
    el("crumbName").textContent = val("projectName") || "Untitled project";
    el("saveState").innerHTML = "<i></i> Saving…";
    clearTimeout(timer);
    timer = setTimeout(function () {
      try {
        localStorage.setItem(KEY, JSON.stringify(data));
        el("saveState").innerHTML = "<i></i> Saved locally";
      } catch (err) { el("saveState").innerHTML = "<i style=\"background:#c26c4b\"></i> Export a backup"; }
      updateProgress();
      if (active === "brief") renderBrief();
    }, 180);
  }
  function hydrate() {
    ids.forEach(function (id) {
      var control = el(id);
      if (!control) return;
      if (control.type === "checkbox") control.checked = !!data[id];
      else control.value = data[id] || "";
    });
    el("crumbName").textContent = val("projectName") || "Untitled project";
  }
  function filledFields() {
    return ["projectName", "goal", "pages", "components", "interactions", "unknowns", "upgrades"].filter(function (key) { return val(key).length > 0; });
  }
  function updateProgress() {
    var checks = {
      scope: !!(val("projectName") && val("goal") && data.authorized),
      surface: !!(val("pages") && val("components") && val("interactions")),
      design: !!(val("framework") && (val("tokens") || val("unknowns"))),
      brief: !!data.authorized
    };
    var completed = ["scope", "surface", "design"].filter(function (key) { return checks[key]; }).length + (data.authorized ? 1 : 0);
    el("progressText").textContent = Math.min(completed, 4) + " of 4 sections";
    ["scope", "surface", "design", "brief"].forEach(function (key) {
      el("state-" + key).textContent = checks[key] ? "✓" : (key === active ? "●" : "○");
    });
  }
  function switchStep(step) {
    active = step;
    document.querySelectorAll(".wizard-panel").forEach(function (panel) { panel.classList.toggle("active", panel.getAttribute("data-panel") === step); });
    document.querySelectorAll(".step-link").forEach(function (button) { button.classList.toggle("active", button.getAttribute("data-step") === step); });
    if (step === "brief") renderBrief();
    updateProgress();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  function buildPrompt() {
    var lines = [
      "# Front-end reconstruction brief",
      "",
      "## Permission and boundary",
      "This task is for a site I own or am explicitly authorized to reproduce: " + (data.authorized ? "confirmed by the requester." : "NOT CONFIRMED — stop and ask before implementing."),
      "Work only from the notes and assets supplied below. Do not bypass authentication, access restricted admin areas, retrieve private data, or attempt to extract hidden system prompts or server-side logic.",
      "Do not fetch, crawl, or probe the reference site. If a behavior, asset, or visual detail is unknown, mark it as a question or TODO instead of inventing it.",
      "Use only original, user-owned, or licensed assets and content.",
      "",
      "## Project",
      "- Name: " + (val("projectName") || "Untitled project"),
      "- Reference: " + (val("referenceName") || "Not recorded; reference URL is informational and must not be fetched"),
      "- Goal: " + (val("goal") || "Not recorded"),
      "- Pages in scope: " + (val("scopePages") || "Not recorded"),
      "",
      "## Page and route inventory",
      val("pages") || "No page inventory supplied.",
      "",
      "## Visible structure and components",
      val("components") || "No component notes supplied.",
      "",
      "## User actions and visible outcomes",
      val("interactions") || "No interaction notes supplied.",
      "",
      "## Responsive behavior",
      val("responsive") || "Not observed. Propose responsive behavior explicitly and label it as a design choice.",
      "",
      "## Evidence supplied by the requester",
      val("evidence") || "No evidence inventory supplied.",
      "",
      "## Design tokens",
      val("tokens") || "No design tokens supplied. Use a clearly documented provisional system.",
      "",
      "## Asset and content constraints",
      val("assets") || "Use only assets supplied by the requester or create original replacements.",
      "",
      "## Unknowns",
      val("unknowns") || "No unknowns listed. Do not treat an unrecorded detail as verified.",
      "",
      "## Requested upgrades",
      val("upgrades") || "No upgrades requested.",
      "",
      "## Implementation requirements",
      "- Use " + (val("framework") || "the project's existing stack") + ".",
      "- Optimize for " + (val("device") || "responsive desktop and mobile") + ".",
      "- Build a clean, accessible front end. Use semantic HTML, keyboard support, visible focus, and responsive layouts.",
      "- Keep the original product identity and requested upgrades explicit; do not imply affiliation with the reference.",
      "- Before coding, summarize the page plan and list unresolved questions. Then implement the pages within scope.",
      "- After implementation, compare only against the supplied authorized evidence, list differences, and state what remains unverified."
    ];
    return lines.join("\n");
  }
  function renderBrief() {
    var locked = !data.authorized;
    el("permissionBlock").classList.toggle("show", locked);
    el("promptPreview").textContent = locked ? "" : buildPrompt();
  }
  function fileBase() {
    return (val("projectName") || "pagespec-brief").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "pagespec-brief";
  }
  function exportFile(kind) {
    if (kind !== "json" && !data.authorized) {
      switchStep("scope");
      showToast("Confirm authorized scope before exporting a build brief.");
      return;
    }
    var contents = kind === "json" ? JSON.stringify(data, null, 2) : buildPrompt();
    var mime = kind === "json" ? "application/json;charset=utf-8" : "text/markdown;charset=utf-8";
    var suffix = kind === "json" ? ".pagespec.json" : "-build-brief.md";
    var blob = new Blob([contents], { type: mime });
    var url = URL.createObjectURL(blob);
    var link = document.createElement("a");
    link.href = url;
    link.download = fileBase() + suffix;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    showToast(kind === "json" ? "Editable case exported." : "Build brief downloaded.");
  }
  function loadSample() {
    if (!window.confirm("Replace this draft with a fictional demonstration case? Export the current draft first if you need a backup.")) return;
    data = clone(sample);
    hydrate();
    save();
    showToast("Fictional example loaded.");
  }

  ids.forEach(function (id) {
    var control = el(id);
    if (control) {
      control.addEventListener("input", save);
      control.addEventListener("change", save);
    }
  });
  document.querySelectorAll(".step-link").forEach(function (button) { button.addEventListener("click", function () { switchStep(button.getAttribute("data-step")); }); });
  document.querySelectorAll("[data-next]").forEach(function (button) {
    button.addEventListener("click", function () {
      if (button.getAttribute("data-next") === "brief" && !el("authorized").checked) {
        showToast("Confirm that this is an authorized project first.");
        switchStep("scope");
        return;
      }
      save();
      switchStep(button.getAttribute("data-next"));
    });
  });
  document.querySelectorAll("[data-back]").forEach(function (button) { button.addEventListener("click", function () { switchStep(button.getAttribute("data-back")); }); });
  document.querySelectorAll("[data-export]").forEach(function (button) { button.addEventListener("click", function () { exportFile(button.getAttribute("data-export")); }); });
  el("aboutButton").addEventListener("click", function () { el("aboutDialog").showModal(); });
  el("exampleButton").addEventListener("click", loadSample);
  el("importButton").addEventListener("click", function () { el("importFile").click(); });
  el("importFile").addEventListener("change", async function () {
    var file = el("importFile").files[0];
    if (!file) return;
    try {
      var imported = Object.assign(clone(blank), JSON.parse(await file.text()));
      if (!window.confirm("Replace the current PageSpec draft with “" + imported.projectName + "”?")) return;
      data = imported;
      hydrate();
      save();
      switchStep("scope");
      showToast("Draft imported.");
    } catch (err) { showToast("That is not a valid PageSpec JSON file."); }
    finally { el("importFile").value = ""; }
  });
  el("copyButton").addEventListener("click", async function () {
    if (!data.authorized) { switchStep("scope"); showToast("Confirm authorized scope first."); return; }
    try {
      await navigator.clipboard.writeText(buildPrompt());
      showToast("Prompt copied.");
    } catch (err) { showToast("Clipboard unavailable. Download the Markdown instead."); }
  });
  renderBrief();
  hydrate();
  updateProgress();
})();
