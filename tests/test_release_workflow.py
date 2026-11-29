"""Single tag-triggered release workflow, no per-version publish files."""
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import importlib.util
_spec = importlib.util.spec_from_file_location("release_notes", ROOT / "scripts" / "release_notes.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
extract = _mod.extract


class ReleaseWorkflow(unittest.TestCase):
    def test_single_release_workflow_on_version_tags(self):
        workflow = ROOT / ".github" / "workflows" / "release.yml"
        self.assertTrue(workflow.is_file())
        text = workflow.read_text(encoding="utf-8")
        self.assertIn("tags:", text)
        self.assertRegex(text, r'version["\']?\)?\s*!=')
        self.assertIn("scripts/release_notes.py", text)
        self.assertIn("scripts/build_release_zip.py", text)
        self.assertIn("maison3d.zip", text)
        self.assertIn("gh release create", text)
        self.assertIn("tests/headless/test_motion_reduced.mjs", text)
        self.assertFalse(list((ROOT / ".github" / "workflows").glob("publish-*.yml")))

    def test_changelog_section_is_extracted(self):
        title, body = extract("v2.12.0", ROOT / "CHANGELOG.md")
        self.assertTrue(title.startswith("Maison 3D v2.12.0"))
        self.assertIn("capteurs de diagnostic", body.lower())
        with self.assertRaises(ValueError):
            extract("v0.0.0", ROOT / "CHANGELOG.md", ROOT / "missing-notes")

    def test_release_zip_has_integration_files_at_root(self):
        """maison3d.zip must be HACS-shaped: files at the archive root, no .pyc."""
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "build_release_zip", ROOT / "scripts" / "build_release_zip.py"
        )
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        src = ROOT / "custom_components" / "maison3d"
        version = json.loads((src / "manifest.json").read_text(encoding="utf-8"))["version"]
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "maison3d.zip"
            self.assertEqual(builder.main(["--src", str(src), "--output", str(output), "--expect-version", version]), 0)
            with zipfile.ZipFile(output) as zf:
                names = zf.namelist()
            self.assertIn("manifest.json", names)
            self.assertIn("__init__.py", names)
            self.assertIn("www/index.html", names)
            self.assertTrue(any(name.startswith("translations/") for name in names))
            self.assertFalse(any(name.startswith("custom_components/") for name in names))
            self.assertFalse(any(name.endswith((".pyc", ".pyo")) or "__pycache__" in name for name in names))
            with zipfile.ZipFile(output) as zf:
                self.assertEqual(json.loads(zf.read("manifest.json"))["version"], version)

    def test_contributing_documents_the_procedure(self):
        text = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        self.assertIn("git tag vX.Y.Z", text)
        self.assertIn("CHANGELOG.md", text)
        self.assertIn("maison3d.zip", text)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("CONTRIBUTING.md", readme)
        self.assertNotIn("— v2.3.6", readme)
        self.assertNotIn("— v2.3.5", readme)


if __name__ == "__main__":
    unittest.main()
