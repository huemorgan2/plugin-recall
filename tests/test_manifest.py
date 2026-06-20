"""Manifest contract: luna-plugin.toml is well-formed and matches the package."""

import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "plugin_recall" / "luna-plugin.toml"


def _load():
    with MANIFEST.open("rb") as f:
        return tomllib.load(f)


def test_manifest_identity():
    m = _load()
    assert m["name"] == "plugin-recall"
    assert m["entry"] == "plugin_recall"
    assert m["sdk_version"] == "0"
    assert m["license"] == "MIT"
    # semver-ish
    parts = m["version"].split(".")
    assert len(parts) == 3 and all(p.isdigit() for p in parts)


def test_declares_its_one_tool():
    m = _load()
    assert m["requires"]["tools"] == 1
    tools = m["tools"]
    assert [t["name"] for t in tools] == ["recall_conversation"]
    assert tools[0]["policy"] == "auto_approve"


def test_no_core_imports_in_source():
    for py in (ROOT / "plugin_recall").rglob("*.py"):
        src = py.read_text()
        for line in src.splitlines():
            s = line.strip()
            assert not s.startswith("import luna."), f"{py.name}: {s}"
            assert not s.startswith("from luna."), f"{py.name}: {s}"
            assert not s.startswith("from luna "), f"{py.name}: {s}"
