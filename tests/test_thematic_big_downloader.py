import csv
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from io import BytesIO

from PIL import Image

from tools.thematic_big_downloader import download_catalogs


class BigDownloaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        image_bytes = BytesIO()
        Image.new("RGB", (37, 19), (30, 120, 210)).save(image_bytes, format="JPEG")
        cls.payload = image_bytes.getvalue()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(BigDownloaderTests.payload)))
                self.end_headers()
                self.wfile.write(BigDownloaderTests.payload)

            def log_message(self, fmt, *args):
                pass

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/sample.jpg"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_downloads_and_resumes_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            catalog = root / "catalog.csv"
            with catalog.open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=["collection_id", "source_order", "image_id", "big_source_url"],
                    delimiter=";"
                )
                writer.writeheader()
                writer.writerow({
                    "collection_id": "test_collection",
                    "source_order": "1",
                    "image_id": "1234567890",
                    "big_source_url": self.url,
                })

            first = download_catalogs([catalog], root / "out", workers=2, retries=1)
            self.assertEqual(first["total"], 1)
            self.assertEqual(first["summary"].get("DOWNLOADED"), 1)

            target = root / "out" / "BIG" / "test_collection" / "BIG_0001_00000000_1234567890.jpg"
            self.assertTrue(target.exists())
            with Image.open(target) as im:
                self.assertEqual(im.format, "JPEG")
                self.assertEqual(im.size, (37, 19))
            original_hash = target.read_bytes()

            second = download_catalogs([catalog], root / "out", workers=2, retries=1)
            self.assertEqual(second["summary"].get("SKIPPED_EXISTING_VALID_JPEG"), 1)
            self.assertEqual(target.read_bytes(), original_hash)

            report = root / "out" / "catalog_BIG_download_report.csv"
            self.assertTrue(report.exists())
            rows = list(csv.DictReader(report.open("r", encoding="utf-8-sig", newline=""), delimiter=";"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["big_download_status"], "SKIPPED_EXISTING_VALID_JPEG")


if __name__ == "__main__":
    unittest.main()
