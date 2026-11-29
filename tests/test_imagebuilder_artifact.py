import importlib.util
import os
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "collections/gocallag/template_builder/plugins/module_utils/artifact.py"
)

spec = importlib.util.spec_from_file_location("imagebuilder_artifact_utils", MODULE_PATH)
artifact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(artifact)


class ImagebuilderArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.library_dir = os.path.join(self.temp_dir.name, "library")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_resolve_missing_artifact(self):
        result = artifact.load_artifact(
            self.library_dir, "debian-13", "profile", "hardened"
        )
        self.assertFalse(result["exists"])
        self.assertEqual(result["phase"], "hardened")

    def test_resolve_latest_generation_and_metadata(self):
        for generation in ("0001", "0003"):
            root = artifact.phase_root(
                self.library_dir, "debian-13", "profile", "patched"
            )
            generation_root = os.path.join(root, generation)
            os.makedirs(generation_root)
            Path(generation_root, "image.qcow2").write_bytes(b"image")
            Path(generation_root, "metadata.yml").write_text(
                "artifact_version: 1\n"
                "profile_hash: profile\n"
                "id: debian-13\n"
                "phase: patched\n"
                "generation: %s\n"
                "parent:\n"
                "  phase: base\n"
                "  generation: '0001'\n" % generation,
                encoding="utf-8",
            )

        result = artifact.load_artifact(
            self.library_dir, "debian-13", "profile", "patched"
        )
        self.assertTrue(result["exists"])
        self.assertEqual(result["generation"], "0003")
        self.assertEqual(result["metadata"]["parent"]["generation"], "0001")

    def test_store_creates_generation_and_metadata(self):
        source = os.path.join(self.temp_dir.name, "source.qcow2")
        Path(source).write_bytes(b"source")

        bin_dir = os.path.join(self.temp_dir.name, "bin")
        os.makedirs(bin_dir)
        fake_qemu = os.path.join(bin_dir, "qemu-img")
        Path(fake_qemu).write_text(
            "#!/bin/sh\ncp \"$6\" \"$7\"\n",
            encoding="utf-8",
        )
        os.chmod(fake_qemu, 0o755)

        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = bin_dir + os.pathsep + old_path
        try:
            result = artifact.store_artifact(
                self.library_dir,
                "debian-13",
                "profile",
                "base",
                source,
                None,
            )
        finally:
            os.environ["PATH"] = old_path

        self.assertTrue(result["exists"])
        self.assertEqual(result["generation"], "0001")
        self.assertEqual(Path(result["path"]).read_bytes(), b"source")
        self.assertEqual(result["metadata"]["parent"], None)

    def test_resolve_first_existing_candidate(self):
        base_root = artifact.phase_root(
            self.library_dir, "debian-13", "profile", "base"
        )
        base_generation = os.path.join(base_root, "0001")
        os.makedirs(base_generation)
        Path(base_generation, "image.qcow2").write_bytes(b"base")
        Path(base_generation, "metadata.yml").write_text(
            "phase: base\ngeneration: '0001'\n",
            encoding="utf-8",
        )

        result = artifact.resolve_artifact(
            self.library_dir,
            "debian-13",
            "profile",
            ["hardened", "patched", "base"],
        )

        self.assertTrue(result["exists"])
        self.assertEqual(result["phase"], "base")
        self.assertEqual(result["generation"], "0001")

    def test_restore_copies_artifact(self):
        root = artifact.phase_root(
            self.library_dir, "debian-13", "profile", "base"
        )
        generation_root = os.path.join(root, "0001")
        os.makedirs(generation_root)
        source = os.path.join(generation_root, "image.qcow2")
        Path(source).write_bytes(b"base-image")

        resolved = artifact.load_artifact(
            self.library_dir, "debian-13", "profile", "base"
        )
        destination = os.path.join(self.temp_dir.name, "working.qcow2")
        artifact.restore_artifact(resolved, destination)

        self.assertEqual(Path(destination).read_bytes(), b"base-image")


if __name__ == "__main__":
    unittest.main()
