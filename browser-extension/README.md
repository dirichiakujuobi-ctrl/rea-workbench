# REA Workbench browser capture

This Chrome extension captures one rendered page state for an investigation you are authorized to conduct. It is the web observation companion to the REA Workbench CLI.

## Capture contents

- Page title, sanitized URL, language, viewport and document dimensions.
- A bounded inventory of rendered layout elements, selected computed styles, classes, roles, accessible labels and test IDs.
- Optional visible headings and control labels.
- Stylesheet, script, image, link and browser resource timing paths, with query strings and fragments removed.
- An optional screenshot of the current viewport.
- Explicit limitations and coverage notes.

It does not crawl, click, authenticate, collect typed values, inspect source files, read cookies or browser storage, or transmit data. It does not capture request or response bodies. Resource timing is not a traffic capture. The rendered-element inventory can include content below the viewport; the screenshot shows the current viewport only.

## Install locally

1. In Chrome, open `chrome://extensions` and enable **Developer mode**.
2. Choose **Load unpacked** and select this folder.
3. Open a page you may inspect, click **REA Capture**, choose options, and save the JSON report.

Chrome asks for `activeTab`, `scripting`, and `downloads` because the extension reads the current tab after you click it, injects its local page reader, and saves the file you request. No host-wide permission is requested.

## Report

Format: `rea-workbench.web-capture/v1`. Import the JSON into [REA Rebuild Studio](https://github.com/dirichiakujuobi-ctrl/rea-rebuild-studio). Review screenshots and paths before sharing; URL queries are removed, but page paths and visible information can still identify a person or account.
