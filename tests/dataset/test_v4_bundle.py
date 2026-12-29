import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.dataset import data_loader as loader, v4_bundle as bundle


class BundleTests(unittest.TestCase):
    def test_incomplete_install_is_not_silent(self):
        with TemporaryDirectory() as folder, patch.object(bundle, "BUNDLE", Path(folder)), patch.dict(
            os.environ, MAPOUT_DATASET="auto"
        ):
            with self.assertRaises(ValueError):
                loader.get_active_dataset_path()

    def test_v3_override(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, MAPOUT_DATASET="v3"):
            path = Path(folder) / "v3.csv"
            path.touch()
            with patch.object(loader, "OPERATIONAL_DATA_PATH", path):
                self.assertEqual(loader.get_active_dataset_path(), path)

    @unittest.skipUnless(bundle.BUNDLE.exists(), "Local V4 bundle required")
    def test_default_without_preview_sources(self):
        with patch.dict(os.environ, MAPOUT_DATASET="auto"):
            path = loader.get_active_dataset_path()
            self.assertEqual(path, bundle.BUNDLE / bundle.NAME)
            self.assertEqual(len(loader.load_attractions()), 2515)
            self.assertEqual(bundle.install(), path)
