"""Regression cases for interrupted regional downloads."""

from unittest.mock import patch
import unittest
from pathlib import Path
import tempfile
import requests
import germany


class DownloadTests(unittest.TestCase):
    def test_retry(self):
        with (
            patch("germany.time.sleep"),
            patch(
                "germany.fetch", side_effect=[requests.ConnectionError(), None]
            ) as fn,
        ):
            germany.download(
                "https://download.geofabrik.de/index-v1.json", Path("index"), 1000
            )
            self.assertEqual(fn.call_count, 2)

    def test_fallback(self):
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(germany, "CACHE", Path(td)),
            patch("germany.shutil.which", return_value="osmium"),
            patch("germany.time.sleep"),
            patch(
                "germany.fetch",
                side_effect=[requests.ConnectionError()] * 3
                + [RuntimeError("mirror requested")],
            ) as fn,
        ):
            with self.assertRaisesRegex(RuntimeError, "mirror requested"):
                germany.region_for(
                    {"points": [[13.009, 52.30337], [13.0488, 52.30118]], "margin": 500}
                )
            self.assertEqual(fn.call_args.args[0], germany.MIRROR)


if __name__ == "__main__":
    unittest.main()
