import tempfile
import unittest
from pathlib import Path

from omega_f1_sandbox import (
    content_manifest, manifest_digest, validate_pinned_image,
)


class SandboxProvenanceTests(unittest.TestCase):
    def test_digest_pinned_container_image_is_required(self):
        image = "python:3.11-slim@sha256:" + "a" * 64
        self.assertEqual(validate_pinned_image(image), image)
        for mutable in ("python:3.11-slim", "python:3.11-slim:latest", ""):
            with self.assertRaises(ValueError):
                validate_pinned_image(mutable)

    def test_content_manifest_changes_when_file_bytes_change(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "worker.py").write_text("print('one')\n", encoding="utf-8")
            first = content_manifest(root, ["worker.py"])
            first_digest = manifest_digest(first)
            (root / "worker.py").write_text("print('two')\n", encoding="utf-8")
            second = content_manifest(root, ["worker.py"])
            self.assertNotEqual(first["worker.py"], second["worker.py"])
            self.assertNotEqual(first_digest, manifest_digest(second))

    def test_manifest_rejects_paths_outside_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root.parent / "omega-f1-outside-test.txt"
            outside.write_text("not part of repository", encoding="utf-8")
            try:
                with self.assertRaises(ValueError):
                    content_manifest(root, ["../omega-f1-outside-test.txt"])
            finally:
                outside.unlink(missing_ok=True)

    def test_manifest_rejects_empty_file_list(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                content_manifest(directory, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
