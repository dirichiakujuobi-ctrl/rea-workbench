# PageSpec

PageSpec turns notes from an authorized website teardown into a concrete front-end reconstruction brief. It is a guided planner for developers who want to reproduce a site they own or have written permission to recreate, then make deliberate improvements.

## The gap it fills

REA provides broad reverse-engineering and analysis tooling. REA Prompts provides reusable prompt and skill packs. PageSpec takes the site-reconstruction path through a structured intake: scope, page inventory, visible layout, interactions, responsive behavior, assets, unknowns, implementation choices, and requested upgrades. It then produces a focused prompt and build checklist.

PageSpec does not fetch a URL, crawl pages, inspect hidden endpoints, bypass authentication, recover private prompts, or infer server-side behavior. The developer supplies observations from pages they are authorized to inspect.

## Features

- A four-step guided teardown and reconstruction planner.
- A required authorization checkbox before generating the build brief.
- Page and route inventory, visible component notes, interaction states, responsive details, and implementation choices.
- Explicit unknowns so the build prompt does not invent hidden behavior.
- A tailored prompt and validation checklist for a coding agent.
- Copy to clipboard, download Markdown, and export/import a portable JSON brief.
- Local browser autosave. No backend, external scripts, analytics, or automatic website requests.

## Run it

Open index.html in a modern browser. There is no installation or build step.

The starter data is fictional. To use PageSpec on a real website, confirm you own it or have written permission to reproduce it. Record only behavior and content you can legitimately access. Use original or licensed assets and review your brief before sharing it.

## License

MIT. See LICENSE.
