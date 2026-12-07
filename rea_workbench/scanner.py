from __future__ import annotations

import ast
import json
import os
import re
import struct
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit
from xml.etree import ElementTree

MAX_FILES = 6000
MAX_TEXT_BYTES = 1_000_000
MAX_EVIDENCE = 12000
MAX_APK_ENTRIES = 12000
MAX_APK_BYTES = 100_000_000
MAX_APK_MANIFEST_BYTES = 4_000_000
IGNORED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "vendor",
    "build", "dist", "target", "coverage", "__pycache__", ".next", ".expo",
}
TEXT_SUFFIXES = {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".py", ".java", ".kt"}
ANDROID_NAMES = {"androidmanifest.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"}
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
JS_FRAMEWORKS = {
    "react": "React", "next": "Next.js", "vite": "Vite", "vue": "Vue",
    "@angular/core": "Angular", "express": "Express", "fastify": "Fastify",
    "@nestjs/core": "NestJS", "electron": "Electron",
}
PYTHON_FRAMEWORKS = {
    "django": "Django", "flask": "Flask", "fastapi": "FastAPI",
    "starlette": "Starlette", "streamlit": "Streamlit", "pytest": "pytest",
}


def _source(path: str, line: int | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {"path": path}
    if line is not None and line > 0:
        result["line"] = line
    return result


def _line_for(text: str, needle: str) -> int | None:
    offset = text.find(needle)
    return text.count("\n", 0, offset) + 1 if offset >= 0 else None


def _sanitize_endpoint(value: str) -> str:
    """Keep a candidate route while dropping query, fragment and URL credentials."""
    try:
        parts = urlsplit(value)
        if parts.scheme and parts.hostname:
            host = parts.hostname
            try:
                port = parts.port
            except ValueError:
                port = None
            if port:
                host += f":{port}"
            return urlunsplit((parts.scheme, host, parts.path, "", ""))
        return urlunsplit(("", "", parts.path, "", "")) or value.split("?", 1)[0].split("#", 1)[0]
    except ValueError:
        return value.rsplit("@", 1)[-1].split("?", 1)[0].split("#", 1)[0]


class Analyzer:
    def __init__(self, root: Path):
        self.root = root
        self.evidence: list[dict[str, Any]] = []
        self.file_count = 0
        self.bytes_read = 0
        self.ignored_or_oversized = 0
        self.kinds: set[str] = set()
        self.limitations: list[str] = []
        self.file_types: dict[str, int] = {}

    def note_file_type(self, label: str) -> None:
        self.file_types[label] = self.file_types.get(label, 0) + 1

    def add(self, category: str, value: str, source: dict[str, Any], *, target: str = "", confidence: str = "source-syntax") -> None:
        if len(self.evidence) >= MAX_EVIDENCE:
            return
        value = re.sub(r"[\x00-\x1f\x7f]+", " ", str(value))
        value = re.sub(r"\s+", " ", value).strip()
        item: dict[str, Any] = {
            "id": f"E{len(self.evidence) + 1:05d}",
            "category": category,
            "value": value[:500],
            "source": source,
            "basis": confidence,
        }
        if target:
            item["target"] = target
        self.evidence.append(item)

    def relative(self, path: Path) -> str:
        try:
            result = path.relative_to(self.root if self.root.is_dir() else self.root.parent).as_posix()
        except ValueError:
            result = path.name
        return re.sub(r"[\x00-\x1f\x7f]+", " ", result)

    def text(self, path: Path) -> str | None:
        try:
            info = path.stat()
            if path.is_symlink() or info.st_size > MAX_TEXT_BYTES or self.bytes_read + info.st_size > 64_000_000:
                self.ignored_or_oversized += 1
                return None
            content = path.read_text(encoding="utf-8", errors="replace")
            self.bytes_read += info.st_size
            return content
        except OSError:
            self.ignored_or_oversized += 1
            return None

    def scan_python(self, path: Path, text: str) -> None:
        relative = self.relative(path)
        self.kinds.add("python")
        try:
            tree = ast.parse(text, filename=relative)
        except SyntaxError as exc:
            self.add("Python parse note", f"Could not parse this file: {exc.msg}", _source(relative, exc.lineno))
            return
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.add("Python import", alias.name, _source(relative, node.lineno))
            elif isinstance(node, ast.ImportFrom):
                module = node.module or "."
                self.add("Python import", module, _source(relative, node.lineno))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.add("Python function", node.name, _source(relative, node.lineno))
                for decorator in node.decorator_list:
                    call = decorator if isinstance(decorator, ast.Call) else None
                    func = call.func if call else decorator
                    method = func.attr.lower() if isinstance(func, ast.Attribute) else ""
                    if method in HTTP_METHODS | {"route"} and call and call.args and isinstance(call.args[0], ast.Constant) and isinstance(call.args[0].value, str):
                        route_method = method.upper()
                        if method == "route":
                            methods = next((keyword.value for keyword in call.keywords if keyword.arg == "methods"), None)
                            if isinstance(methods, (ast.List, ast.Tuple)):
                                names = [item.value for item in methods.elts if isinstance(item, ast.Constant) and isinstance(item.value, str)]
                                if names:
                                    route_method += " " + "/".join(names)
                        self.add("Python route candidate", f"{route_method} {call.args[0].value}", _source(relative, node.lineno), confidence="decorator syntax")
            elif isinstance(node, ast.ClassDef):
                self.add("Python class", node.name, _source(relative, node.lineno))

    def scan_javascript(self, path: Path, text: str) -> None:
        relative = self.relative(path)
        self.kinds.add("javascript/typescript")
        patterns = [
            ("Module import", re.compile(r"^\s*import\s+(?:type\s+)?(?:[^\n;]*?\s+from\s+)?['\"]([^'\"]+)['\"]", re.M)),
            ("Module import", re.compile(r"\brequire\(\s*['\"]([^'\"]+)['\"]\s*\)")),
            ("React component candidate", re.compile(r"\b(?:function|class|const|let)\s+([A-Z][A-Za-z0-9_$]*)\b")),
            ("Web route candidate", re.compile(r"<(?:Route|Router)\b[^>]*\bpath\s*=\s*['\"]([^'\"]+)['\"]", re.I)),
            ("Web route candidate", re.compile(r"\b(?:app|router|server)\.(get|post|put|patch|delete|use)\s*\(\s*['\"]([^'\"]+)['\"]", re.I)),
            ("API path candidate", re.compile(r"\b(?:fetch|axios\.(?:get|post|put|patch|delete)|request)\s*\(\s*['\"](https?://[^'\"]+|/[^'\"]*)['\"]", re.I)),
            ("API path candidate", re.compile(r"\bbaseURL\s*:\s*['\"]([^'\"]+)['\"]", re.I)),
        ]
        seen: set[tuple[str, str, int]] = set()
        for category, pattern in patterns:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                groups = [part for part in match.groups() if part]
                value = " ".join(groups)
                if category == "API path candidate":
                    value = _sanitize_endpoint(value)
                key = (category, value, line)
                if key in seen:
                    continue
                seen.add(key)
                self.add(category, value, _source(relative, line), confidence="static pattern match")

    def add_framework_clues(self, dependencies: dict[str, Any], path: str, text: str, known: dict[str, str], group: str) -> None:
        for name, label in known.items():
            if name not in dependencies:
                continue
            line = _line_for(text, f'"{name}"') or _line_for(text, name)
            version = dependencies[name]
            suffix = f" · declared {version}" if isinstance(version, str) else ""
            self.add("Framework clue", f"{label}{suffix}", _source(path, line), confidence=f"{group} dependency declaration")

    def scan_python_metadata(self, path: Path, text: str, filename: str) -> None:
        relative = self.relative(path)
        self.kinds.add("python")
        dependencies: dict[str, Any] = {}
        if filename == "requirements.txt":
            for line_number, raw in enumerate(text.splitlines(), 1):
                line = raw.split("#", 1)[0].strip()
                match = re.match(r"^([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*(.*)$", line)
                if match and not line.startswith(("-", ".", "/")):
                    name = re.sub(r"[-_.]+", "-", match.group(1)).lower()
                    dependencies[name] = match.group(2).strip() or "version unspecified"
                    self.add("Python dependency", f"{match.group(1)} {match.group(2).strip()}".strip(), _source(relative, line_number), confidence="requirements declaration")
        else:
            name_match = re.search(r"(?m)^\s*name\s*=\s*['\"]([^'\"]+)['\"]", text)
            if name_match:
                self.add("Python project", name_match.group(1), _source(relative, _line_for(text, name_match.group(0))))
            project_section = re.search(r"(?ms)^\[project\]\s*(.*?)(?=^\[|\Z)", text)
            if project_section:
                dependency_block = re.search(r"(?ms)^\s*dependencies\s*=\s*\[(.*?)^\s*\]", project_section.group(1))
                if dependency_block:
                    for match in re.finditer(r"['\"]([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*(?:[<>=!~].*?)?['\"]", dependency_block.group(1)):
                        package = re.sub(r"[-_.]+", "-", match.group(1)).lower()
                        dependencies[package] = "declared in project metadata"
                        line = text.count("\n", 0, project_section.start(1) + dependency_block.start(1) + match.start()) + 1
                        self.add("Python dependency", match.group(1), _source(relative, line), confidence="project metadata declaration")
        self.add_framework_clues(dependencies, relative, text, PYTHON_FRAMEWORKS, "Python")

    def scan_android_source(self, path: Path, text: str) -> None:
        relative = self.relative(path)
        self.kinds.add("java/kotlin")
        android_imports = re.compile(r"(?m)^\s*import\s+(androidx?\.[\w.]+)")
        for match in android_imports.finditer(text):
            self.kinds.add("android")
            line = text.count("\n", 0, match.start()) + 1
            self.add("Android import", match.group(1), _source(relative, line), confidence="source import")
        patterns = [
            ("JVM type", re.compile(r"\b(?:class|interface|object|enum\s+class|record)\s+([A-Za-z_$][\w$]*)")),
            ("Android type", re.compile(r"\bclass\s+([A-Za-z_$][\w$]*)\s*(?:\([^\n]*?\))?\s*:\s*(?:[\w.]*Activity|[\w.]*Service|[\w.]*Receiver|[\w.]*Provider)\b")),
            ("Android type", re.compile(r"\bclass\s+([A-Za-z_$][\w$]*)\s+extends\s+[\w.]+(?:Activity|Service|Receiver|Provider)\b")),
            ("Intent action candidate", re.compile(r"\b(?:Intent\s*\(|setAction\s*\()\s*['\"]([^'\"]+)['\"]")),
        ]
        for category, pattern in patterns:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                if category == "Android type":
                    self.kinds.add("android")
                self.add(category, match.group(1), _source(relative, line), confidence="static pattern match")

    def scan_package_json(self, path: Path, text: str) -> None:
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            self.add("Package manifest note", "package.json could not be parsed", _source(self.relative(path)))
            return
        if not isinstance(data, dict):
            return
        self.kinds.add("node.js")
        project_name = data.get("name")
        if isinstance(project_name, str):
            self.add("Node project", project_name, _source(self.relative(path), _line_for(text, '"name"')))
        for group in ("dependencies", "devDependencies", "peerDependencies"):
            values = data.get(group, {})
            if isinstance(values, dict):
                for name, version in list(values.items())[:1000]:
                    line = _line_for(text, f'"{name}"')
                    self.add("Node dependency", f"{name}@{version} ({group})", _source(self.relative(path), line))
        all_dependencies = {}
        for group in ("dependencies", "devDependencies", "peerDependencies"):
            values = data.get(group, {})
            if isinstance(values, dict):
                all_dependencies.update(values)
        self.add_framework_clues(all_dependencies, self.relative(path), text, JS_FRAMEWORKS, "Node")

    def scan_android_manifest(self, path: Path, text: str) -> None:
        relative = self.relative(path)
        self.kinds.add("android")
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError:
            self.add("Android manifest note", "Manifest is not text XML. Binary APK manifests are inventoried but not decoded by this version.", _source(relative))
            return
        android = "{http://schemas.android.com/apk/res/android}"
        for element in root.iter():
            tag = element.tag.rsplit("}", 1)[-1]
            if tag == "uses-permission" or tag == "uses-permission-sdk-23":
                name = element.attrib.get(android + "name")
                if name:
                    self.add("Android permission", name, _source(relative, _line_for(text, name)))
            elif tag in {"activity", "activity-alias", "service", "receiver", "provider"}:
                name = element.attrib.get(android + "name")
                if name:
                    exported = element.attrib.get(android + "exported", "unspecified")
                    self.add("Android component", f"{tag} {name} · exported={exported}", _source(relative, _line_for(text, name)))
            elif tag == "action":
                name = element.attrib.get(android + "name")
                if name:
                    self.add("Android intent action", name, _source(relative, _line_for(text, name)))
        package_name = root.attrib.get("package")
        if package_name:
            self.add("Android package", package_name, _source(relative, _line_for(text, package_name)))

    def scan_apk(self, path: Path) -> None:
        self.kinds.add("android/apk")
        relative = self.relative(path)
        try:
            if path.stat().st_size > MAX_APK_BYTES:
                self.add("APK inventory note", "APK exceeds the 100 MB input limit; archive was not opened.", _source(relative))
                return
            with path.open("rb") as stream:
                tail_size = min(path.stat().st_size, 65557)
                stream.seek(-tail_size, os.SEEK_END)
                tail = stream.read(tail_size)
                self.bytes_read += len(tail)
            eocd = tail.rfind(b"PK\x05\x06")
            if eocd >= 0 and eocd + 12 <= len(tail):
                entry_count = struct.unpack_from("<H", tail, eocd + 10)[0]
                if entry_count == 0xFFFF or entry_count > MAX_APK_ENTRIES:
                    self.add("APK inventory note", f"APK entry count exceeds the {MAX_APK_ENTRIES} entry limit; detailed inventory was skipped.", _source(relative))
                    return
            with zipfile.ZipFile(path) as archive:
                entries = archive.infolist()
                for info in entries[:MAX_APK_ENTRIES]:
                    self.add("APK entry", info.filename, _source(relative), confidence="archive inventory")
                if len(entries) > MAX_APK_ENTRIES:
                    self.limitations.append(f"APK inventory stopped after {MAX_APK_ENTRIES} entries.")
                try:
                    manifest = archive.getinfo("AndroidManifest.xml")
                    if manifest.file_size > MAX_APK_MANIFEST_BYTES:
                        self.add("Android manifest note", "Manifest exceeds the 4 MB parsing limit.", _source(relative))
                    else:
                        with archive.open(manifest) as source:
                            content = source.read(MAX_APK_MANIFEST_BYTES + 1)
                        self.bytes_read += len(content)
                        if len(content) > MAX_APK_MANIFEST_BYTES:
                            self.add("Android manifest note", "Manifest decompression exceeded the 4 MB parsing limit.", _source(relative))
                        elif content.lstrip().startswith(b"<"):
                            self.scan_android_manifest(path, content.decode("utf-8", errors="replace"))
                        else:
                            self.add("Android manifest note", "Binary AndroidManifest.xml found. This version inventories the APK but does not decode binary XML.", _source(relative), confidence="archive inventory")
                except KeyError:
                    self.add("Android manifest note", "APK has no AndroidManifest.xml entry.", _source(relative))
        except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
            self.add("APK parse note", f"Could not read this APK archive: {exc}", _source(relative))

    def scan_file(self, path: Path) -> None:
        self.file_count += 1
        name = path.name.lower()
        suffix = path.suffix.lower()
        relative = self.relative(path)
        if name == "package.json":
            self.note_file_type("package.json")
            text = self.text(path)
            if text is not None:
                self.scan_package_json(path, text)
        elif name == "androidmanifest.xml":
            self.note_file_type("Android manifest")
            text = self.text(path)
            if text is not None:
                self.scan_android_manifest(path, text)
        elif suffix == ".py":
            self.note_file_type("Python source")
            text = self.text(path)
            if text is not None:
                self.scan_python(path, text)
        elif suffix in {".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx"}:
            self.note_file_type("JavaScript/TypeScript source")
            text = self.text(path)
            if text is not None:
                self.scan_javascript(path, text)
        elif suffix in {".kt", ".java"}:
            self.note_file_type("Kotlin/Java source")
            text = self.text(path)
            if text is not None:
                self.scan_android_source(path, text)
        elif name in {"pyproject.toml", "requirements.txt"}:
            self.note_file_type("Python project metadata")
            text = self.text(path)
            if text is not None:
                self.scan_python_metadata(path, text, name)
        elif name.startswith("build.gradle") or name.startswith("settings.gradle"):
            self.note_file_type("Android Gradle metadata")
            self.kinds.add("android")

    def paths(self) -> list[Path]:
        if self.root.is_file():
            return [self.root]
        candidates: list[Path] = []
        for current, directories, filenames in os.walk(self.root, followlinks=False):
            current_path = Path(current)
            directories[:] = [name for name in directories if name not in IGNORED_DIRS and not (current_path / name).is_symlink()]
            for filename in filenames:
                candidate = current_path / filename
                if candidate.is_symlink():
                    continue
                lower_name = filename.lower()
                if candidate.suffix.lower() in TEXT_SUFFIXES or lower_name in ANDROID_NAMES | {"package.json", "pyproject.toml", "requirements.txt"}:
                    candidates.append(candidate)
                elif candidate.suffix.lower() == ".apk":
                    candidates.append(candidate)
                if len(candidates) >= MAX_FILES:
                    return candidates
        return candidates

    def run(self) -> dict[str, Any]:
        if self.root.is_file() and self.root.suffix.lower() == ".apk":
            self.note_file_type("Android APK")
            self.scan_apk(self.root)
            self.file_count = 1
        else:
            paths = self.paths()
            if len(paths) >= MAX_FILES:
                self.limitations.append(f"File discovery stopped after {MAX_FILES} candidate files.")
            for path in paths:
                if path.suffix.lower() == ".apk":
                    self.note_file_type("Android APK")
                    self.scan_apk(path)
                    self.file_count += 1
                else:
                    self.scan_file(path)
        if self.ignored_or_oversized:
            self.limitations.append(f"{self.ignored_or_oversized} file(s) were skipped because of size, access or symlink limits.")
        if len(self.evidence) >= MAX_EVIDENCE:
            self.limitations.append(f"Evidence collection stopped at {MAX_EVIDENCE} items.")
        self.limitations.extend([
            "This report is static evidence from files you selected. It does not execute the target or make network requests.",
            "Route and API candidates are source patterns, not proof that endpoints are reachable or active.",
            "The analyzer does not inspect hidden server state, bypass authentication, extract private AI prompts, or establish application behavior at runtime.",
        ])
        return {
            "format": "rea-workbench.report/v1",
            "generatedAt": datetime.now(timezone.utc).isoformat(),
            "target": {"name": self.root.stem if self.root.is_file() else self.root.name, "kind": sorted(self.kinds) or ["unknown"]},
            "summary": {"filesScanned": self.file_count, "bytesRead": self.bytes_read, "evidenceCount": len(self.evidence), "fileTypes": dict(sorted(self.file_types.items()))},
            "evidence": self.evidence,
            "limitations": self.limitations,
        }


def analyze_target(path: Path) -> dict[str, Any]:
    root = path.expanduser().resolve()
    if not root.exists():
        raise ValueError(f"target does not exist: {path}")
    if root.is_dir():
        return Analyzer(root).run()
    if root.is_file():
        return Analyzer(root).run()
    raise ValueError("target must be a regular file or directory")


def render_markdown(report: dict[str, Any]) -> str:
    target = report["target"]
    summary = report["summary"]
    lines = [
        f"# REA Workbench report: {target['name']}",
        "",
        f"- Target types detected: {', '.join(target['kind'])}",
        f"- Files scanned: {summary['filesScanned']}",
        f"- Evidence items: {summary['evidenceCount']}",
        f"- Generated: {report['generatedAt']}",
        "",
        "## Evidence",
    ]
    if not report["evidence"]:
        lines.append("No supported source patterns were found in the selected target.")
    def inline(value: str) -> str:
        return str(value).replace("\\", "\\\\").replace("`", "\\`").replace("\n", " ").replace("\r", " ")
    for item in report["evidence"]:
        location = item["source"]["path"]
        if item["source"].get("line"):
            location += f":{item['source']['line']}"
        lines.append(f"- **{inline(item['category'])}** · `{inline(item['id'])}` — `{inline(item['value'])}` — `{inline(location)}` ({inline(item['basis'])})")
    lines.extend(["", "## Limits"])
    lines.extend(f"- {limitation}" for limitation in report["limitations"])
    return "\n".join(lines)
