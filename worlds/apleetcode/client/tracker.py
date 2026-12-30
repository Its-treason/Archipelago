"""Game state and rules of the client. Knows nothing about networking or the UI, so it can be tested on its own."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, NamedTuple

from ..problems import UNLOCK_ID_OFFSET


class Submission(NamedTuple):
    slug: str
    timestamp: int


class TrackedProblem(NamedTuple):
    id: int
    slug: str
    title: str
    difficulty: str

    @property
    def url(self) -> str:
        return f"https://leetcode.com/problems/{self.slug}/"


class ProblemState(Enum):
    OPEN = "Open"
    HELD = "Solved, waiting for unlock"
    LOCKED = "Locked"
    DONE = "Done"


@dataclass
class Tracker:
    problems: dict[int, TrackedProblem] = field(default_factory=dict)
    goal_count: int = 0
    start_time: int | None = None
    """When this slot was first connected to. Older submissions don't count. None until the server has told us."""
    solved: set[int] = field(default_factory=set)
    """Problems with an accepted submission since start_time, whether or not they are unlocked."""
    unlocked: set[int] = field(default_factory=set)
    checked: set[int] = field(default_factory=set)
    """Locations the server considers checked."""

    @classmethod
    def from_slot_data(cls, slot_data: Mapping[str, Any]) -> "Tracker":
        problems = [TrackedProblem(*entry) for entry in slot_data["problems"]]
        return cls({problem.id: problem for problem in problems}, slot_data["goal_count"])

    def set_received_items(self, item_ids: Iterable[int]) -> None:
        self.unlocked = {item_id - UNLOCK_ID_OFFSET for item_id in item_ids} & self.problems.keys()

    def find_new_solves(self, submissions: Iterable[Submission]) -> dict[int, int]:
        """Returns {problem id: timestamp} for accepted submissions that count and aren't recorded yet."""
        if self.start_time is None:
            return {}
        ids_by_slug = {problem.slug: problem.id for problem in self.problems.values()}
        return {
            ids_by_slug[submission.slug]: submission.timestamp
            for submission in submissions
            if submission.slug in ids_by_slug
            and submission.timestamp >= self.start_time
            and ids_by_slug[submission.slug] not in self.solved
        }

    @property
    def sendable(self) -> set[int]:
        """Locations that should be checked now."""
        return (self.solved & self.unlocked) - self.checked

    @property
    def goal_reached(self) -> bool:
        return bool(self.problems) and len(self.checked & self.problems.keys()) >= self.goal_count

    def state_of(self, problem_id: int) -> ProblemState:
        if problem_id in self.checked:
            return ProblemState.DONE
        if problem_id in self.unlocked:
            return ProblemState.OPEN
        if problem_id in self.solved:
            return ProblemState.HELD
        return ProblemState.LOCKED

    def grouped(self) -> dict[ProblemState, list[TrackedProblem]]:
        groups: dict[ProblemState, list[TrackedProblem]] = {state: [] for state in ProblemState}
        for problem in sorted(self.problems.values()):
            groups[self.state_of(problem.id)].append(problem)
        return groups
