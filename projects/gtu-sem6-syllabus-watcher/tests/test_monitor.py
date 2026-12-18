import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from monitor import check_page, academic_year_pattern


CONFIG = {
    "source_url": "https://example.test/syllabus",
    "branch_code": "07",
    "branch_name": "Computer Engineering",
    "semester": 6,
    "target_academic_year": "2027-28",
    "check_interval_hours": 24,
    "minimum_subject_rows": 2,
}


class MonitorTests(unittest.TestCase):
    def test_finds_target_year_and_subject_table(self):
        html = """
        <h2>Effective From: 2027-28</h2>
        <table>
          <tr><th>Code</th><th>Subject</th></tr>
          <tr><td>CS601</td><td>Data Science</td></tr>
          <tr><td>CS602</td><td>Networks</td></tr>
        </table>
        """
        result = check_page(CONFIG, html)
        self.assertEqual(result["status"], "UPDATED")
        self.assertEqual(len(result["subjects"]), 2)

    def test_year_match_is_exact(self):
        pattern = academic_year_pattern("2027-28")
        self.assertIsNotNone(pattern.search("Effective From: 2027-28"))
        self.assertIsNone(pattern.search("Effective From: 2027-280"))

    def test_year_without_table_is_unknown(self):
        result = check_page(CONFIG, "<h2>Effective From: 2027-28</h2><p>Coming soon</p>")
        self.assertEqual(result["status"], "UNKNOWN")

    def test_missing_year_is_waiting(self):
        result = check_page(CONFIG, "<h2>Effective From: 2026-27</h2>")
        self.assertEqual(result["status"], "WAITING")


if __name__ == "__main__":
    unittest.main()
