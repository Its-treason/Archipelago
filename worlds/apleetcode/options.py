from dataclasses import dataclass

from Options import OptionGroup, OptionSet, PerGameCommonOptions, Range, StartInventoryPool

from .problems import CATEGORIES


class TotalProblems(Range):
    """How many LeetCode problems are in your game. Each one is a location."""

    display_name = "Total Problems"
    range_start = 10
    range_end = 200
    default = 50


class StartingProblems(Range):
    """How many problems are unlocked from the start. All others need their "Unlock" item.
    With as many starting problems as total problems, everything is open from the start."""

    display_name = "Starting Problems"
    range_start = 1
    range_end = 50
    default = 5


class GoalPercentage(Range):
    """The percentage of your problems you have to solve to finish the game."""

    display_name = "Goal Percentage"
    range_start = 1
    range_end = 100
    default = 60


class EasyWeight(Range):
    """How often easy problems are picked, relative to the other difficulties. 0 excludes them."""

    display_name = "Easy Weight"
    range_start = 0
    range_end = 100
    default = 40


class MediumWeight(Range):
    """How often medium problems are picked, relative to the other difficulties. 0 excludes them."""

    display_name = "Medium Weight"
    range_start = 0
    range_end = 100
    default = 40


class HardWeight(Range):
    """How often hard problems are picked, relative to the other difficulties. 0 excludes them."""

    display_name = "Hard Weight"
    range_start = 0
    range_end = 100
    default = 20


class ProblemCategories(OptionSet):
    """Which LeetCode categories problems are picked from.
    Algorithms problems can be solved in any of LeetCode's general-purpose languages. The other categories only accept
    some languages, for example SQL for Database."""

    display_name = "Problem Categories"
    valid_keys = CATEGORIES
    default = frozenset({"Algorithms"})


@dataclass
class APLeetCodeOptions(PerGameCommonOptions):
    start_inventory_from_pool: StartInventoryPool
    total_problems: TotalProblems
    starting_problems: StartingProblems
    goal_percentage: GoalPercentage
    easy_weight: EasyWeight
    medium_weight: MediumWeight
    hard_weight: HardWeight
    problem_categories: ProblemCategories


OPTION_GROUPS = [
    OptionGroup("Problem Selection", [EasyWeight, MediumWeight, HardWeight, ProblemCategories]),
]
