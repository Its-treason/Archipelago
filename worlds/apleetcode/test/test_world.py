from Options import OptionError
from test.bases import WorldTestBase

from ..items import UNLOCK_NAME_TO_ID


class APLeetCodeTestBase(WorldTestBase):
    game = "APLeetCode"


class TestDefault(APLeetCodeTestBase):
    def test_pool(self) -> None:
        unlocks = {item.name for item in self.multiworld.itempool if item.name in UNLOCK_NAME_TO_ID}
        self.assertEqual(len(self.multiworld.itempool), 50)
        self.assertEqual(len(unlocks), 45)
        self.assertEqual(len({problem.id for problem in self.world.problems}), 50)

    def test_each_problem_needs_its_own_unlock(self) -> None:
        starting = set(self.world.starting_problems)
        for problem in self.world.problems:
            self.assertEqual(self.can_reach_location(problem.title), problem in starting)
        locked = next(problem for problem in self.world.problems if problem not in starting)
        self.collect_by_name(locked.unlock_name)
        self.assertTrue(self.can_reach_location(locked.title))

    def test_goal_needs_enough_unlocks(self) -> None:
        self.assertEqual(self.world.goal_count, 30)
        unlocks = [item for item in self.multiworld.itempool if item.name in UNLOCK_NAME_TO_ID]
        self.collect(unlocks[:24])
        self.assertBeatable(False)
        self.collect(unlocks[24])
        self.assertBeatable(True)

    def test_slot_data(self) -> None:
        slot_data = self.world.fill_slot_data()
        self.assertEqual(slot_data["goal_count"], 30)
        self.assertEqual({entry[0] for entry in slot_data["problems"]},
                         {location.address for location in self.multiworld.get_locations(self.player)})


class TestUnrelatedStartInventory(APLeetCodeTestBase):
    options = {"total_problems": 10, "starting_problems": 1, "goal_percentage": 11, "problem_categories": {"Database"},
               "start_inventory": {"Unlock: Two Sum": 1}}

    def test_goal_ignores_unlocks_of_other_problems(self) -> None:
        self.assertEqual(self.world.goal_count, 2)
        self.assertBeatable(False)


class TestMoreStartingThanTotal(APLeetCodeTestBase):
    options = {"total_problems": 10, "starting_problems": 50, "goal_percentage": 100}

    def test_everything_open(self) -> None:
        self.assertEqual(len(self.multiworld.itempool), 10)
        self.assertBeatable(True)


class TestHardest(APLeetCodeTestBase):
    options = {"total_problems": 200, "starting_problems": 1, "goal_percentage": 100,
               "easy_weight": 0, "medium_weight": 0, "hard_weight": 1}

    def test_only_hard(self) -> None:
        self.assertEqual({problem.difficulty for problem in self.world.problems}, {"Hard"})


class TestSmallPoolIsExhaustedCleanly(APLeetCodeTestBase):
    options = {"total_problems": 15, "problem_categories": {"Pandas"}}

    def test_all_used(self) -> None:
        self.assertEqual(len(self.world.problems), 15)


class TestImpossibleOptions(APLeetCodeTestBase):
    auto_construct = False

    def test_no_weights(self) -> None:
        self.options = {"easy_weight": 0, "medium_weight": 0, "hard_weight": 0}
        self.assertRaises(OptionError, self.world_setup)

    def test_too_few_problems(self) -> None:
        self.options = {"problem_categories": {"Shell"}}
        self.assertRaises(OptionError, self.world_setup)
