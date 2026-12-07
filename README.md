# REA Workbench

**Reverse Engineer Anything with evidence you can trace.**

REA Workbench is an independent, local-first Reverse Engineer Anything toolkit for web and application projects. It scans a project you select, records findings with file and line references, and exports JSON or Markdown for review in [REA Rebuild Studio](https://github.com/dirichiakujuobi-ctrl/rea-rebuild-studio).

> Independent community project. It is not affiliated with or endorsed by the authors of the original REA repository.

![React](https://img.shields.io/badge/React-supported-61DAFB?logo=react&logoColor=111) ![Node.js](https://img.shields.io/badge/Node.js-supported-339933?logo=nodedotjs&logoColor=white) ![JavaScript](https://img.shields.io/badge/JavaScript-supported-F7DF1E?logo=javascript&logoColor=111) ![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![Android](https://img.shields.io/badge/Android-source%20projects-3DDC84?logo=android&logoColor=white) ![License](https://img.shields.io/badge/license-MIT-4c8bf5)

## What it inspects

| Target | Findings in this version | Evidence basis |
| --- | --- | --- |
| React, JavaScript, TypeScript and Node.js | Import candidates, React component candidates, route and API path candidates, framework clues, `package.json` project name and dependencies | Source patterns and manifest contents, with file and line references |
| Python | Imports, classes, functions, declared dependencies, framework clues and common Flask/FastAPI-style route decorator candidates | Python AST syntax and project metadata with file and line references |
| Android source projects | Manifest permissions, components and intent actions; Java/Kotlin type, Android import and intent candidates | Text XML and source patterns with file and line references |
| Android APK | Archive entry inventory; detects whether the manifest is text or binary | ZIP metadata; this version does not decode Android binary XML |
| Live web page | Rendered structure, selected styles, visible labels, loaded resource paths and an optional viewport screenshot | User-clicked Chrome capture; see [browser capture](browser-extension/README.md) |

Every report distinguishes source evidence from runtime facts. Route strings do not prove that a server endpoint is reachable. The analyzer does not execute project code or make network requests.

## Install and run

Requires Python 3.10 or later. The analyzer has no runtime dependencies.

```bash
python -m rea_workbench ./path/to/project --format json --out investigation.json
python -m rea_workbench ./path/to/project --format markdown --out investigation.md
```

Or install the command locally:

```bash
python -m pip install .
rea-workbench ./path/to/project --format json --out investigation.json
```

The CLI skips common generated folders, follows no symlinks, and applies file, byte and evidence limits. It only reads the path you supply. It never runs the target.

## Browser capture

Load the unpacked extension from `browser-extension/` in Chrome. It captures one state from a page already open in your browser and saves `rea-workbench.web-capture/v1` JSON. Use the extension only for pages you own or have permission to inspect.

For a step-by-step capture, source-analysis and evidence-to-build workflow, see the [REA investigation workflow](docs/investigation-workflow.md), including a reusable agent prompt.

## Report format

`rea-workbench.report/v1` contains the target name and detected target types, a per-file-type scan summary, evidence entries and limitations. Each source-based entry has an ID, category, value, evidence basis, relative file path and line when available. Import it into REA Rebuild Studio to search, compare reports and generate a reconstruction brief.

## Safety and limits

- Use only on software you own or are authorized to inspect.
- No admin bypass, credential capture, cookie access, hidden-prompt extraction, source execution or network scanning.
- Static patterns can miss dynamic behavior and can report false candidates. Framework labels are dependency clues, not proof that the code uses a framework at runtime. Verify important findings against the source and a permitted runtime observation.
- Android APK support is inventory-only when the manifest is binary; use an Android source project for manifest and component analysis.
- This is a focused web/Python/Android source workbench, not a claim of feature parity with every reverse-engineering tool or provider.

## GitHub topics

`reverse-engineering` · `static-analysis` · `react` · `nodejs` · `javascript` · `python` · `android` · `evidence` · `developer-tools`

## License

MIT. See [LICENSE](LICENSE).
