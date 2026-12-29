
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.dataset import data_loader


class TestDataLoader(unittest.TestCase):

    def setUp(self):
        env = patch.dict("os.environ", MAPOUT_DATASET="auto")
        env.start()
        self.addCleanup(env.stop)
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        bundle = patch.object(data_loader.v4_bundle, "BUNDLE", Path(self.temp_dir.name) / "v4")
        bundle.start()
        self.addCleanup(bundle.stop)

        self.original_path = Path(self.temp_dir.name) / "original.csv"
        self.basic_path = Path(self.temp_dir.name) / "basic.csv"
        self.enriched_path = Path(self.temp_dir.name) / "enriched.csv"
        self.operational_path = Path(self.temp_dir.name) / "operational.csv"

        self.csv_header = (
            "id,name,city,region,categories,latitude,"
            "longitude,estimated_cost_eur,"
            "visit_duration_min,availability,source\n"
        )

        self.create_dataset(
            self.original_path, "Original Attraction"
        )

        # Isolate all four dataset versions
        for attribute, path in [
            ("DATA_PATH", self.original_path),
            ("BASIC_DATA_PATH", self.basic_path),
            ("ENRICHED_DATA_PATH", self.enriched_path),
            ("OPERATIONAL_DATA_PATH", self.operational_path),
        ]:
            dataset_patch = patch.object(
                data_loader, attribute, path
            )
            dataset_patch.start()
            self.addCleanup(dataset_patch.stop)

    def create_dataset(self, path, name):
        row = (
            f"1,{name},Ohrid,Ohrid,History,"
            "41.1,20.8,0,60,Available,Test\n"
        )

        path.write_text(
            self.csv_header + row,
            encoding="utf-8"
        )

    def test_operational_dataset_selected(self):
        self.create_dataset(
            self.basic_path, "Basic Attraction"
        )

        self.create_dataset(
            self.enriched_path, "Enriched Attraction"
        )

        self.create_dataset(
            self.operational_path, "Operational Attraction"
        )

        self.assertEqual(
            data_loader.get_active_dataset_path(),
            self.operational_path
        )

        records = data_loader.load_attractions()

        self.assertEqual(
            records[0]["name"], "Operational Attraction"
        )

    def test_operational_dataset_fallback(self):
        self.create_dataset(
            self.enriched_path, "Enriched Attraction"
        )

        self.create_dataset(
            self.operational_path, "Operational Attraction"
        )

        self.operational_path.unlink()

        self.assertEqual(
            data_loader.get_active_dataset_path(),
            self.enriched_path
        )

        records = data_loader.load_attractions()

        self.assertEqual(
            records[0]["name"], "Enriched Attraction"
        )

    def test_invalid_operational_dataset(self):
        self.create_dataset(
            self.enriched_path, "Enriched Attraction"
        )

        self.operational_path.write_text(
            "id,name\n1,Invalid Attraction\n",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            data_loader.load_attractions()

    def test_enriched_dataset_selected(self):
        self.create_dataset(
            self.basic_path, "Basic Attraction"
        )

        self.create_dataset(
            self.enriched_path, "Enriched Attraction"
        )

        self.assertEqual(
            data_loader.get_active_dataset_path(),
            self.enriched_path
        )

        records = data_loader.load_attractions()

        self.assertEqual(
            records[0]["name"], "Enriched Attraction"
        )

    def test_basic_dataset_fallback(self):
        self.create_dataset(
            self.basic_path, "Basic Attraction"
        )

        self.assertEqual(
            data_loader.get_active_dataset_path(),
            self.basic_path
        )

        records = data_loader.load_attractions()

        self.assertEqual(
            records[0]["name"], "Basic Attraction"
        )

    def test_original_dataset_fallback(self):
        self.assertEqual(
            data_loader.get_active_dataset_path(),
            self.original_path
        )

        records = data_loader.load_attractions()

        self.assertEqual(
            records[0]["name"], "Original Attraction"
        )

    def test_explicit_dataset_path(self):
        self.create_dataset(
            self.basic_path, "Basic Attraction"
        )

        self.create_dataset(
            self.enriched_path, "Enriched Attraction"
        )

        self.create_dataset(
            self.operational_path, "Operational Attraction"
        )

        records = data_loader.load_attractions(
            self.original_path
        )

        self.assertEqual(
            records[0]["name"], "Original Attraction"
        )

    def test_all_datasets_missing(self):
        self.original_path.unlink()

        with self.assertRaises(FileNotFoundError):
            data_loader.load_attractions()

    def test_invalid_enriched_dataset(self):
        self.enriched_path.write_text(
            "id,name\n1,Invalid Attraction\n",
            encoding="utf-8"
        )

        with self.assertRaises(ValueError):
            data_loader.load_attractions()

    def test_empty_dataset(self):
        self.enriched_path.write_text(
            self.csv_header,
            encoding="utf-8"
        )

        self.assertEqual(
            data_loader.load_attractions(), []
        )

    def test_original_dataset_format_preserved(self):
        records = data_loader.load_attractions()

        self.assertIsInstance(records[0]["id"], str)
        self.assertIsInstance(records[0]["categories"], str)
        self.assertIsInstance(records[0]["latitude"], str)


if __name__ == "__main__":
    unittest.main(verbosity=2)
