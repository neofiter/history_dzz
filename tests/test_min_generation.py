import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS_DIR))
from Thematic_MIN_BIG_Archive_Builder import generate_min_from_big  # noqa: E402


def make_test_jpeg(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1200, 600), (40, 100, 160)).save(path, format="JPEG")


class MinGenerationPathTests(unittest.TestCase):
    def run_generation(self, big_folder: Path, output_root: Path, state=None):
        if state is None:
            state = {"generated_min": {}, "archives": {}}
        logs = []
        progress = []
        return generate_min_from_big(
            big_folder,
            output_root,
            output_root / "thematic_archive_builder.log",
            state,
            lambda current, total: progress.append((current, total)),
            logs.append,
        ), logs, progress

    def test_output_parent_of_big_does_not_hide_source_images(self):
        # Typical layout: Project/ BIG/collection/photo.jpg and output in Project/.
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "Project"
            big = project / "BIG"
            make_test_jpeg(big / "collection" / "photo_1234567890.jpg")

            generated, logs, progress = self.run_generation(big, project)
            folder, manifest, done, errors = generated

            self.assertEqual(done, 1)
            self.assertEqual(errors, 0)
            self.assertTrue((folder / "min_0001_00000000_1234567890.jpg").exists())
            self.assertTrue(manifest.exists())
            self.assertEqual(progress, [(1, 1)])

            with Image.open(folder / "min_0001_00000000_1234567890.jpg") as image:
                self.assertEqual(image.size, (800, 400))

    def test_output_inside_big_is_excluded_from_source_scan(self):
        with tempfile.TemporaryDirectory() as temp:
            big = Path(temp) / "BIG"
            output = big / "results"
            make_test_jpeg(big / "collection" / "photo_1234567890.jpg")

            state = {"generated_min": {}, "archives": {}}
            first, logs, progress = self.run_generation(big, output, state)
            folder, manifest, done, errors = first

            self.assertEqual(done, 1)
            self.assertEqual(errors, 0)
            self.assertTrue(manifest.exists())
            self.assertEqual(len(progress), 1)

            # Resume must not treat MIN_generated or the manifest as BIG input.
            second, _logs, _progress = self.run_generation(big, output, state)
            _folder2, _manifest2, done2, errors2 = second
            self.assertEqual(done2, 1)
            self.assertEqual(errors2, 0)

    def test_same_folder_cannot_be_source_and_output(self):
        with tempfile.TemporaryDirectory() as temp:
            big = Path(temp) / "BIG"
            make_test_jpeg(big / "photo_1234567890.jpg")
            with self.assertRaisesRegex(RuntimeError, "не должна совпадать"):
                self.run_generation(big, big)


if __name__ == "__main__":
    unittest.main()
