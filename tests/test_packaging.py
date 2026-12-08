"""Pin measured releases and check the unbenchmarked portable policy archive."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
MEASURED = {
    "intent-sift-skill.zip": "1f37d0d657a18bffeb0ba8e581f88e9456eeff79d5ef6c38f34c3ee8854457f5",
    "intent-sift-plugin.zip": "7b53c5d1bc0c7c4c9594ec05e1240d6a42078457fcaa6b31bd1d6e9a4084302c",
    "intent-sift-marketplace.zip": "26d005ede03383b9b13b9cd2cb542184ee057f65f1e45540934281ecd80cbb4e",
}


class PackagingTests(unittest.TestCase):
    def test_measured_hashes_and_portable_archive(self):
        spec = importlib.util.spec_from_file_location("release_builder", ROOT / "packaging/build.py")
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        source_read = builder.read

        def without_landing_readme(relative):
            self.assertNotEqual(relative, "README.md", "archives must use the frozen README")
            return source_read(relative)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            # A future landing README edit must not affect either measured package.
            with patch.object(builder, "read", side_effect=without_landing_readme):
                manifest = builder.build(output)
            self.assertEqual(json.loads((output / "build-manifest.json").read_text()), manifest)
            self.assertEqual(set(manifest["archives"]), set(MEASURED) | {"intent-sift-agents-md.zip"})
            for name, expected in MEASURED.items():
                with self.subTest(archive=name):
                    self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), expected)
                    self.assertEqual(manifest["archives"][name]["sha256"], expected)
            frozen = (ROOT / "packaging/plugin-readme.md").read_bytes()
            for name, member in (("intent-sift-plugin.zip", "README.md"),
                                 ("intent-sift-marketplace.zip", "plugins/intent-sift/README.md")):
                with zipfile.ZipFile(output / name) as archive:
                    self.assertEqual(archive.read(member), frozen)
            name = "intent-sift-agents-md.zip"
            expected_sources = {
                "AGENTS.md": "integrations/agents-md/AGENTS.md",
                "README.md": "integrations/agents-md/README.md",
                "LICENSE": "LICENSE",
            }
            self.assertEqual(manifest["archives"][name]["files"], sorted(expected_sources))
            self.assertEqual(manifest["archives"][name]["sha256"],
                             hashlib.sha256((output / name).read_bytes()).hexdigest())
            with zipfile.ZipFile(output / name) as archive:
                self.assertEqual(sorted(archive.namelist()), sorted(expected_sources))
                for member, source in expected_sources.items():
                    self.assertEqual(archive.read(member), (ROOT / source).read_bytes())


if __name__ == "__main__":
    unittest.main()
