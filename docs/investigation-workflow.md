# REA investigation workflow

Use this workflow to turn an authorized website, app, or source project into an evidence-backed implementation brief.

## 1. Set a clear scope

Record the page or project you are allowed to inspect, the user-visible task you want to understand, and the states that matter. For a website, examples include the landing page, a navigation menu after opening it, and a form before any personal data is entered. Keep authentication and private account areas out of scope unless you own them and have a specific reason to inspect them.

## 2. Capture observable states

Open the page normally in Chrome. Use the REA Capture extension to save each relevant page state. Navigate or click the interface yourself, then capture again. The extension records visible structure, labels, selected computed styles, links, resource paths, and an optional viewport screenshot. It does not collect form values, cookies, browser storage, hidden elements, or request and response bodies.

Give each exported capture a useful filename, such as `home-desktop.json` or `pricing-menu-open.json`. Different captures represent different observations; a capture is not a crawl and does not reveal server-side logic.

## 3. Analyze source that you may inspect

Run the CLI on a local source tree you own or are authorized to review:

```bash
python -m rea_workbench ./project --format json --out project-evidence.json
```

For a readable report, use `--format markdown`. The analyzer records source paths and line numbers for candidates. Treat route names, imports, framework dependencies, permissions, and intent declarations as clues to verify—not proof that a feature runs in production.

## 4. Compare and prepare the handoff

Open REA Rebuild Studio locally and import the JSON captures and reports. Search findings by label, category, source path, or value. Compare two captures to see additions and removals in the recorded page inventory. Use screenshots as visual reference; a pixel difference shows where pixels changed but does not explain why.

Generate a brief only after reviewing its evidence and limitations. Preserve evidence IDs and paths when turning findings into implementation tasks. Mark each statement as **observed**, **inferred**, or **unknown** so a developer can tell what still needs checking.

## Agent prompt

```text
Help me understand and rebuild the user-visible interface in the evidence files I provide. The target is within my authorization and the requested scope is: [describe pages and interactions].

Use only the supplied captures and source-analysis reports. Do not claim access to hidden server state or infer private prompts, credentials, or behavior that is not in the evidence. Do not try to bypass authentication or access controls.

For every important finding, cite its evidence ID and source path when present. Separate observed facts from inferences and unknowns. First produce:
1. A page and state inventory.
2. A component and interaction outline.
3. A visual system summary based on recorded styles and screenshots.
4. An asset and route candidate list, with evidence references.
5. An implementation plan ordered by user-visible value.
6. A short list of questions that require a permitted live check.

Do not invent missing behavior. If evidence is insufficient, say what additional page state or source file would answer the question.
```

## Evidence labels

- **Observed:** directly present in a capture or source reference.
- **Inferred:** a plausible explanation based on one or more observations; cite them and state confidence.
- **Unknown:** not established by the supplied evidence.

The tool is intentionally local-first. It does not execute the analyzed project, crawl a site, make network requests, extract hidden data, or bypass access controls.
