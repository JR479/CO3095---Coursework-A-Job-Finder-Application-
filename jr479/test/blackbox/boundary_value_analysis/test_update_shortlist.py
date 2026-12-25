"""US19: black-box robust boundary value analysis.

Priority is an integer from 1 to 5, and notes may contain 0 to 200
characters. Each case varies one input around its boundary while keeping
the other inputs at valid nominal values. Negative note lengths cannot
be represented by a string and are therefore not applicable.
"""
import unittest

from jobfinder.applications import update_shortlist


class TestUpdateShortlistBoundaryValueAnalysis(unittest.TestCase):

    def setUp(self):
        """Create independent data for every test."""
        self.shortlist = []
        self.vacancies = [
            {"id": "V1", "title": "Data Analyst",
             "organisation": "Example Ltd", "status": "published"}
        ]
        self.applied_ids = []

    def update(self, priority=3, notes_length=100):
        """Call US19 with a valid vacancy and nominal inputs."""
        notes = "x" * notes_length
        return update_shortlist(
            self.shortlist, "add", "V1", priority, notes,
            self.vacancies, self.applied_ids
        )

    def assert_accepted(self, priority=3, notes_length=100):
        """Verify that valid values are saved without adjustment."""
        message = self.update(priority, notes_length)
        self.assertEqual(message, "Shortlist updated (add V1)")
        self.assertEqual(len(self.shortlist), 1)
        self.assertEqual(self.shortlist[0]["vacancy_id"], "V1")
        self.assertEqual(self.shortlist[0]["priority"], priority)
        self.assertEqual(self.shortlist[0]["notes"], "x" * notes_length)
        self.assertFalse(self.shortlist[0]["archived"])

    def assert_rejected(self, message, priority=3, notes_length=100):
        """Verify rejection and confirm no entry was added."""
        self.assertEqual(self.update(priority, notes_length), message)
        self.assertEqual(self.shortlist, [])

    # Nominal baseline: priority 3 and notes length 100.
    def test_BVA01_nominal_values(self):
        self.assert_accepted()

    # Priority: minimum - 1.
    def test_BVA02_priority_below_minimum(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5", priority=0
        )

    # Priority: minimum.
    def test_BVA03_priority_minimum(self):
        self.assert_accepted(priority=1)

    # Priority: minimum + 1.
    def test_BVA04_priority_above_minimum(self):
        self.assert_accepted(priority=2)

    # Priority: maximum - 1.
    def test_BVA05_priority_below_maximum(self):
        self.assert_accepted(priority=4)

    # Priority: maximum.
    def test_BVA06_priority_maximum(self):
        self.assert_accepted(priority=5)

    # Priority: maximum + 1.
    def test_BVA07_priority_above_maximum(self):
        self.assert_rejected(
            "Error: the priority must be from 1 (highest) to 5", priority=6
        )

    # Notes: minimum length.
    def test_BVA08_notes_minimum(self):
        self.assert_accepted(notes_length=0)

    # Notes: minimum length + 1.
    def test_BVA09_notes_above_minimum(self):
        self.assert_accepted(notes_length=1)

    # Notes: maximum length - 1.
    def test_BVA10_notes_below_maximum(self):
        self.assert_accepted(notes_length=199)

    # Notes: maximum length.
    def test_BVA11_notes_maximum(self):
        self.assert_accepted(notes_length=200)

    # Notes: maximum length + 1.
    def test_BVA12_notes_above_maximum(self):
        self.assert_rejected(
            "Error: the notes are longer than 200 characters", notes_length=201
        )


if __name__ == "__main__":
    unittest.main()
