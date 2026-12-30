import json
import pkgutil
from typing import NamedTuple


class Problem(NamedTuple):
    id: int
    """The number LeetCode shows in front of the title. Also used as the location id."""
    slug: str
    title: str
    difficulty: str
    category: str

    @property
    def unlock_name(self) -> str:
        return f"Unlock: {self.title}"


DIFFICULTIES = ("Easy", "Medium", "Hard")


def _load() -> tuple[Problem, ...]:
    data = pkgutil.get_data(__name__, "data/problems.json")
    assert data is not None, "data/problems.json is missing"
    return tuple(Problem(*row) for row in json.loads(data))


PROBLEMS = _load()
CATEGORIES = tuple(sorted({problem.category for problem in PROBLEMS}))

# The client turns a received unlock back into its problem by subtracting this.
UNLOCK_ID_OFFSET = 1_000_000
