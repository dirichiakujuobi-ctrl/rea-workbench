(() => {
  function safeUrl(value) {
    try {
      const url = new URL(value, location.href);
      if (!/^https?:$/.test(url.protocol)) return null;
      return `${url.origin}${url.pathname}`;
    } catch {
      return null;
    }
  }

  function visible(element) {
    const style = getComputedStyle(element);
    return style.display !== "none" && style.visibility !== "hidden" && style.opacity !== "0" && element.getAttribute("aria-hidden") !== "true" && element.getClientRects().length > 0;
  }

  function shortText(value, limit = 180) {
    return String(value || "").replace(/\s+/g, " ").trim().slice(0, limit);
  }

  window.reaWorkbenchCapture = function capturePage(options) {
    const allVisibleElements = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT);
    let cursor = walker.nextNode();
    let inspectedElements = 0;
    while (cursor && inspectedElements < 12000) {
      inspectedElements++;
      if (visible(cursor)) allVisibleElements.push(cursor);
      if (allVisibleElements.length > 2200) {
        cursor = walker.nextNode();
        break;
      }
      cursor = walker.nextNode();
    }
    const scanTruncated = Boolean(cursor);
    const elements = allVisibleElements.slice(0, 2200);
    const elementIds = new Map(elements.map((element, index) => [element, index]));
    const labels = element => {
      if (!options.includeLabels) return undefined;
      const aria = element.getAttribute("aria-label");
      const title = element.getAttribute("title");
      const associated = element.labels ? Array.from(element.labels).map(label => label.innerText).join(" ") : "";
      const text = associated || (element.matches("h1,h2,h3,h4,h5,h6,a,button,label,[role=button]") ? element.innerText : "");
      return shortText(aria || title || text) || undefined;
    };
    const nodes = elements.map((element, index) => {
      const style = getComputedStyle(element);
      const box = element.getBoundingClientRect();
      let parent = element.parentElement;
      let parentIndex = elementIds.get(parent);
      while (parentIndex === undefined && parent) {
        parent = parent.parentElement;
        parentIndex = parent ? elementIds.get(parent) : undefined;
      }
      const record = {
        index,
        parent: Number.isInteger(parentIndex) ? parentIndex : null,
        tag: element.tagName.toLowerCase(),
        id: element.id || undefined,
        classes: Array.from(element.classList).slice(0, 8),
        role: element.getAttribute("role") || undefined,
        ariaLabel: options.includeLabels ? (element.getAttribute("aria-label") || undefined) : undefined,
        label: labels(element),
        bounds: {x: Math.round(box.x), y: Math.round(box.y), width: Math.round(box.width), height: Math.round(box.height)},
        style: {
          display: style.display,
          position: style.position,
          layout: style.display === "flex" || style.display === "inline-flex" || style.display === "grid" || style.display === "inline-grid" ? style.display : undefined,
          color: style.color,
          background: style.backgroundColor,
          font: style.fontFamily.split(",")[0].replace(/["']/g, ""),
          fontSize: style.fontSize,
          fontWeight: style.fontWeight,
          borderRadius: style.borderRadius
        }
      };
      const testId = element.getAttribute("data-testid") || element.getAttribute("data-test-id");
      if (testId) record.testId = testId.slice(0, 100);
      if (element.matches("input,select,textarea")) {
        record.control = {
          type: element.type || element.tagName.toLowerCase(),
          name: element.getAttribute("name") || undefined,
          required: Boolean(element.required),
          autocomplete: element.getAttribute("autocomplete") || undefined
        };
      }
      if (element.tagName === "IMG") {
        record.image = {src: safeUrl(element.currentSrc || element.src), alt: options.includeLabels ? shortText(element.alt, 120) : undefined};
      }
      if (element.tagName === "A" && element.href) record.link = {url: safeUrl(element.href), label: labels(element)};
      return record;
    });

    const resources = performance.getEntriesByType("resource").slice(0, 1200).map(entry => ({
      url: safeUrl(entry.name),
      type: entry.initiatorType || "other",
      durationMs: Math.round(entry.duration),
      transferBytes: entry.transferSize || undefined
    })).filter(entry => entry.url);
    const stylesheets = Array.from(document.querySelectorAll('link[rel~="stylesheet"]')).map(link => safeUrl(link.href)).filter(Boolean);
    const scripts = Array.from(document.scripts).map(script => safeUrl(script.src)).filter(Boolean);
    const headings = Array.from(document.querySelectorAll("h1,h2,h3,h4,h5,h6")).filter(visible).map(node => ({level: Number(node.tagName[1]), text: shortText(node.innerText)})).filter(item => item.text);
    const controls = Array.from(document.querySelectorAll("button,input,select,textarea,[role=button]")).filter(visible).map(node => ({
      tag: node.tagName.toLowerCase(),
      type: node.type || undefined,
      label: labels(node),
      required: Boolean(node.required)
    }));

    return {
      format: "rea-workbench.web-capture/v1",
      capturedAt: new Date().toISOString(),
      page: {
        url: safeUrl(location.href),
        title: shortText(document.title, 240),
        description: shortText(document.querySelector('meta[name="description"]')?.content, 300) || undefined,
        language: document.documentElement.lang || undefined,
        viewport: {width: innerWidth, height: innerHeight, devicePixelRatio},
        document: {width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight}
      },
      headings: options.includeLabels ? headings : [],
      controls: options.includeLabels ? controls : [],
      stylesheets: Array.from(new Set(stylesheets)),
      scripts: Array.from(new Set(scripts)),
      resources,
      nodes,
      coverage: {
        visibleElementsObserved: nodes.length,
        visibleElementsOmitted: scanTruncated ? null : Math.max(0, allVisibleElements.length - nodes.length),
        elementScanLimitReached: scanTruncated
      },
      limitations: [
        "This is one rendered page state, not a full crawl or source-code dump.",
        "URLs have query strings and fragments removed to avoid retaining tokens.",
        "Form values, cookies, browser storage, hidden elements and request/response bodies are not collected.",
        "Resource timing is browser performance metadata and may be incomplete; it is not a network traffic capture.",
        ...(scanTruncated ? ["DOM inspection stopped at its safety limit; additional visible elements may be missing."] : [])
      ]
    };
  };
})();
