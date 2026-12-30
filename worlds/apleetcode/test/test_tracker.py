import unittest

from ..client.tracker import ProblemState, Submission, Tracker
from ..problems import UNLOCK_ID_OFFSET


class TestTracker(unittest.TestCase):
    def setUp(self) -> None:
        self.tracker = Tracker.from_slot_data({
            "goal_count": 2,
            "problems": [[1, "two-sum", "Two Sum", "Easy"], [2, "add-two-numbers", "Add Two Numbers", "Medium"],
                         [4, "median", "Median", "Hard"]],
        })
        self.tracker.start_time = 1000
        self.tracker.set_received_items([UNLOCK_ID_OFFSET + 1, 2_000_000, UNLOCK_ID_OFFSET + 999])

    def test_only_unlocks_of_own_problems_count(self) -> None:
        self.assertEqual(self.tracker.unlocked, {1})

    def test_old_and_foreign_submissions_are_ignored(self) -> None:
        submissions = [Submission("two-sum", 999), Submission("not-in-game", 2000)]
        self.assertEqual(self.tracker.find_new_solves(submissions), {})

    def test_new_submissions_count_once(self) -> None:
        submissions = [Submission("two-sum", 1000), Submission("two-sum", 900)]
        self.assertEqual(self.tracker.find_new_solves(submissions), {1: 1000})
        self.tracker.solved = {1}
        self.assertEqual(self.tracker.find_new_solves(submissions), {})

    def test_nothing_counts_before_start_time_is_known(self) -> None:
        self.tracker.start_time = None
        self.assertEqual(self.tracker.find_new_solves([Submission("two-sum", 5000)]), {})

    def test_locked_solve_is_held_until_unlocked(self) -> None:
        self.tracker.solved = {2}
        self.assertEqual(self.tracker.sendable, set())
        self.assertEqual(self.tracker.state_of(2), ProblemState.HELD)
        self.tracker.set_received_items([UNLOCK_ID_OFFSET + 1, UNLOCK_ID_OFFSET + 2])
        self.assertEqual(self.tracker.sendable, {2})
        self.tracker.checked = {2}
        self.assertEqual(self.tracker.sendable, set())
        self.assertEqual(self.tracker.state_of(2), ProblemState.DONE)

    def test_goal(self) -> None:
        self.assertFalse(Tracker().goal_reached)
        self.tracker.checked = {1}
        self.assertFalse(self.tracker.goal_reached)
        self.tracker.checked = {1, 4}
        self.assertTrue(self.tracker.goal_reached)
