from collections.abc import Mapping
from typing import Any, ClassVar

from BaseClasses import Location, Region, Tutorial
from Options import OptionError
from worlds.AutoWorld import WebWorld, World

from .items import FILLER_NAME_TO_ID, ITEM_NAME_TO_ID, UNLOCK_NAME_TO_ID, APLeetCodeItem, make_item
from .options import OPTION_GROUPS, APLeetCodeOptions
from .problems import DIFFICULTIES, PROBLEMS, Problem


class APLeetCodeLocation(Location):
    game = "APLeetCode"


class APLeetCodeWebWorld(WebWorld):
    theme = "partyTime"
    option_groups = OPTION_GROUPS
    tutorials = [
        Tutorial(
            "Multiworld Setup Guide",
            "A guide to playing APLeetCode in Archipelago.",
            "English",
            "setup_en.md",
            "setup/en",
            ["Timon"],
        )
    ]


class APLeetCodeWorld(World):
    """
    Solve LeetCode problems in any language you like. Every problem you solve sends an item, and
    new problems open up as their unlocks arrive.
    """

    game = "APLeetCode"
    web = APLeetCodeWebWorld()
    options_dataclass = APLeetCodeOptions
    options: APLeetCodeOptions
    item_name_to_id: ClassVar[dict[str, int]] = ITEM_NAME_TO_ID
    location_name_to_id: ClassVar[dict[str, int]] = {problem.title: problem.id for problem in PROBLEMS}
    item_name_groups = {"Problem Unlocks": set(UNLOCK_NAME_TO_ID)}

    problems: list[Problem]
    """The problems in this slot's game."""
    starting_problems: list[Problem]
    """The subset of problems that is unlocked from the start."""

    @property
    def goal_count(self) -> int:
        """How many problems have to be solved, rounded up so that 100% means all and 1% means at least one."""
        return -(-len(self.problems) * self.options.goal_percentage.value // 100)

    def generate_early(self) -> None:
        self.problems = self._pick_problems()
        starting_count = min(self.options.starting_problems.value, len(self.problems))
        self.starting_problems = self.random.sample(self.problems, starting_count)
        for problem in self.starting_problems:
            self.multiworld.push_precollected(self.create_item(problem.unlock_name))

    def _pick_problems(self) -> list[Problem]:
        total = self.options.total_problems.value
        weights = dict(zip(DIFFICULTIES, (
            self.options.easy_weight.value,
            self.options.medium_weight.value,
            self.options.hard_weight.value,
        )))
        pools: dict[str, list[Problem]] = {difficulty: [] for difficulty, weight in weights.items() if weight}
        for problem in PROBLEMS:
            if problem.difficulty in pools and problem.category in self.options.problem_categories.value:
                pools[problem.difficulty].append(problem)

        available = sum(map(len, pools.values()))
        if available < total:
            raise OptionError(
                f"{self.player_name} (APLeetCode) asks for {total} problems, but the chosen difficulty weights and "
                f"problem categories only allow {available}."
            )

        for pool in pools.values():
            self.random.shuffle(pool)
        picked: list[Problem] = []
        while len(picked) < total:
            open_difficulties = [difficulty for difficulty, pool in pools.items() if pool]
            difficulty = self.random.choices(open_difficulties, [weights[key] for key in open_difficulties])[0]
            picked.append(pools[difficulty].pop())
        return picked

    def create_regions(self) -> None:
        region = Region(self.origin_region_name, self.player, self.multiworld)
        region.add_locations({problem.title: problem.id for problem in self.problems}, APLeetCodeLocation)
        self.multiworld.regions.append(region)

    def set_rules(self) -> None:
        for problem in self.problems:
            self.get_location(problem.title).access_rule = (
                lambda state, unlock=problem.unlock_name: state.has(unlock, self.player)
            )
        # A problem can be solved exactly when it is unlocked, so enough unlocks means enough solvable problems.
        # Only this slot's problems count: a start inventory can contain unlocks for problems that aren't in the game.
        unlocks = [problem.unlock_name for problem in self.problems]
        goal_count = self.goal_count
        self.multiworld.completion_condition[self.player] = (
            lambda state: state.has_from_list_unique(unlocks, self.player, goal_count)
        )

    def create_items(self) -> None:
        starting = set(self.starting_problems)
        pool = [self.create_item(problem.unlock_name) for problem in self.problems if problem not in starting]
        pool += [self.create_filler() for _ in range(len(self.problems) - len(pool))]
        self.multiworld.itempool += pool

    def create_item(self, name: str) -> APLeetCodeItem:
        return make_item(name, self.player)

    def get_filler_item_name(self) -> str:
        return self.random.choice(tuple(FILLER_NAME_TO_ID))

    def fill_slot_data(self) -> Mapping[str, Any]:
        return {
            "goal_count": self.goal_count,
            # Sent along so that a client with a newer or older problem list still shows the right problems.
            "problems": [[problem.id, problem.slug, problem.title, problem.difficulty] for problem in self.problems],
        }
