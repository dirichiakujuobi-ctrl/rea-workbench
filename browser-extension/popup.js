const captureButton = document.querySelector("#capture");
const statusLine = document.querySelector("#status");

function setStatus(message, kind = "") {
  statusLine.textContent = message;
  statusLine.className = kind;
}

captureButton.addEventListener("click", async () => {
  captureButton.disabled = true;
  setStatus("Reading the current visible page…");
  try {
    const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
    if (!tab?.id || !/^https?:/.test(tab.url || "")) throw new Error("Open a normal website tab first. Chrome internal pages and the new tab page cannot be captured.");
    await chrome.scripting.executeScript({target: {tabId: tab.id}, files: ["capture.js"]});
    const [result] = await chrome.scripting.executeScript({
      target: {tabId: tab.id},
      func: options => window.reaWorkbenchCapture(options),
      args: [{includeLabels: document.querySelector("#labels").checked}]
    });
    if (!result?.result) throw new Error("The page did not return a capture.");
    const capture = result.result;
    if (document.querySelector("#screenshot").checked) {
      capture.viewportScreenshot = await chrome.tabs.captureVisibleTab(tab.windowId, {format: "png"});
    }
    const blob = new Blob([JSON.stringify(capture, null, 2)], {type: "application/json"});
    const objectUrl = URL.createObjectURL(blob);
    const host = new URL(tab.url).hostname.replace(/[^a-z0-9.-]/gi, "_");
    const stamp = new Date().toISOString().replace(/[:.]/g, "-");
    await chrome.downloads.download({url: objectUrl, filename: `REA-Workbench/${host}-${stamp}.rea-web-capture.json`, saveAs: true});
    setStatus(`Capture ready: ${capture.nodes.length} rendered layout elements, ${capture.resources.length} observed resources.`, "success");
    setTimeout(() => URL.revokeObjectURL(objectUrl), 60000);
  } catch (error) {
    setStatus(error.message || "Capture failed. Reload the page and open REA Capture again.", "error");
  } finally {
    captureButton.disabled = false;
  }
});
