import unittest

from unittest.mock import patch

from evaluation.recommendation.compare_recommenders import (
    calculate_candidate_checksum,
    has_uncommitted_changes,
    get_git_commit
)


class TestExperimentReproducibility(unittest.TestCase):

    def setUp(self):

        self.candidates = [
            {"id": "1"},
            {"id": "2"},
            {"id": "3"}
        ]

    def test_identical_candidates(self):

        second = [
            {"id": "1"},
            {"id": "2"},
            {"id": "3"}
        ]

        self.assertEqual(
            calculate_candidate_checksum(self.candidates),
            calculate_candidate_checksum(second)
        )

    def test_different_candidates(self):

        different = [
            {"id": "1"},
            {"id": "2"},
            {"id": "4"}
        ]

        self.assertNotEqual(
            calculate_candidate_checksum(self.candidates),
            calculate_candidate_checksum(different)
        )

    def test_candidate_order(self):

        reordered = list(reversed(self.candidates))

        self.assertNotEqual(
            calculate_candidate_checksum(self.candidates),
            calculate_candidate_checksum(reordered)
        )

    def test_removed_candidate(self):

        reduced = self.candidates[:2]

        self.assertNotEqual(
            calculate_candidate_checksum(self.candidates),
            calculate_candidate_checksum(reduced)
        )

    def test_checksum_format(self):

        checksum = calculate_candidate_checksum(
            self.candidates
        )

        self.assertRegex(
            checksum,
            r"^[a-f0-9]{64}$"
        )

    def test_empty_candidates(self):

        first = calculate_candidate_checksum([])
        second = calculate_candidate_checksum([])

        self.assertEqual(first, second)

        self.assertNotEqual(
            first,
            calculate_candidate_checksum(self.candidates)
        )

    def test_git_commit_format(self):

        commit = get_git_commit()

        self.assertRegex(
            commit,
            r"^[a-f0-9]{40}$"
        )

    @patch("subprocess.check_output")
    def test_clean_repository(self, mock_output):

        mock_output.return_value = ""

        self.assertFalse(
            has_uncommitted_changes()
        )

    @patch("subprocess.check_output")
    def test_modified_repository(self, mock_output):

        mock_output.return_value = (
            " M evaluation/recommendation/"
            "compare_recommenders.py\n"
        )

        self.assertTrue(
            has_uncommitted_changes()
        )

    @patch("subprocess.check_output")
    def test_staged_changes(self, mock_output):

        mock_output.return_value = (
            "A  tests/recommendation/"
            "test_example.py\n"
        )

        self.assertTrue(
            has_uncommitted_changes()
        )


if __name__ == "__main__":
    unittest.main()