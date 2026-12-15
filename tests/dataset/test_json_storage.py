import unittest
import tempfile

from pathlib import Path
from unittest.mock import patch

from src.dataset.json_storage import (
    save_json_atomic,
    load_json
)

from scripts import enrich_opentripmap


class TestJsonStorage(unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.output = self.root / "details.json"
        self.checkpoint = self.root / "checkpoint.jsonl"

    def tearDown(self):
        self.directory.cleanup()

    def test_save_and_load(self):
        data = [{"xid": "X1", "name": "Ohrid"}]

        save_json_atomic(self.output, data)

        self.assertEqual(load_json(self.output), data)

    def test_replace_existing_file(self):
        save_json_atomic(self.output, {"version": 1})
        save_json_atomic(self.output, {"version": 2})

        self.assertEqual(
            load_json(self.output),
            {"version": 2}
        )

    def test_failed_save_preserves_original(self):
        original = {"version": 1}

        save_json_atomic(self.output, original)

        with self.assertRaises(TypeError):
            save_json_atomic(self.output, {"invalid": object()})

        self.assertEqual(load_json(self.output), original)
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_recover_without_checkpoint(self):
        records = [{"xid": "X1"}, {"xid": "X2"}]

        save_json_atomic(self.output, records)

        with patch.multiple(
            enrich_opentripmap,
            OUTPUT_FILE=self.output,
            CHECKPOINT_FILE=self.checkpoint
        ):
            completed = enrich_opentripmap.load_progress()

        self.assertEqual(len(completed), 2)

    def test_merge_dataset_and_checkpoint(self):
        save_json_atomic(
            self.output,
            [{"xid": "X1", "version": 1}]
        )

        self.checkpoint.write_text(
            '{"xid": "X1", "version": 2}\n'
            '{"xid": "X2", "version": 1}\n',
            encoding="utf-8"
        )

        with patch.multiple(
            enrich_opentripmap,
            OUTPUT_FILE=self.output,
            CHECKPOINT_FILE=self.checkpoint
        ):
            completed = enrich_opentripmap.load_progress()

        self.assertEqual(len(completed), 2)
        self.assertEqual(completed["X1"]["version"], 2)

    def test_no_previous_data(self):
        with patch.multiple(
            enrich_opentripmap,
            OUTPUT_FILE=self.output,
            CHECKPOINT_FILE=self.checkpoint
        ):
            completed = enrich_opentripmap.load_progress()

        self.assertEqual(completed, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)