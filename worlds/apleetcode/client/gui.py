import threading
from typing import TYPE_CHECKING

# kvui has to be imported before anything from kivy.
from kvui import GameManager, ScrollBox  # isort: skip

from kivy.metrics import dp
from kivymd.uix.label import MDLabel

import Utils

from .tracker import ProblemState

if TYPE_CHECKING:
    from .context import APLeetCodeContext

DIFFICULTY_COLORS = {"Easy": "46c6c2", "Medium": "fac31d", "Hard": "f8615c"}


def open_in_browser(url: str) -> None:
    # Utils.open_file also works for URLs and, unlike webbrowser, for the packaged Linux version of Archipelago.
    # It can block until the browser closes, so it gets its own thread.
    threading.Thread(target=Utils.open_file, args=(url,), daemon=True).start()


class APLeetCodeManager(GameManager):
    base_title = "Archipelago APLeetCode Client"
    ctx: "APLeetCodeContext"

    def build(self):
        container = super().build()
        self.problem_box = ScrollBox()
        self.problem_box.layout.spacing = 0
        self.problem_box.layout.padding = dp(12)
        self.shown_lines: list[str] | None = None
        self.add_client_tab("Problems", self.problem_box)
        self.update_problems()
        return container

    def problem_lines(self) -> list[str]:
        tracker = self.ctx.tracker
        if not tracker.problems:
            return ["Connect to a multiworld to see your problems."]
        done = len(tracker.checked & tracker.problems.keys())
        user = self.ctx.leetcode_user or "nobody yet, enter /leetcode <username>"
        lines = [f"[b]{done} of {tracker.goal_count} problems needed for your goal[/b]", f"Watching: {user}"]
        for state, problems in tracker.grouped().items():
            if problems:
                lines += ["", f"[b]{state.value} ({len(problems)})[/b]"]
                lines += [
                    f"[ref={problem.url}][color={DIFFICULTY_COLORS[problem.difficulty]}]{problem.difficulty}[/color]"
                    f"   {problem.id}. {problem.title}[/ref]"
                    for problem in problems
                ]
        return lines

    def update_problems(self) -> None:
        if not hasattr(self, "problem_box"):
            return  # not built yet
        lines = self.problem_lines()
        if lines == self.shown_lines:
            return
        self.shown_lines = lines
        self.problem_box.layout.clear_widgets()
        for line in lines:
            label = MDLabel(text=line, markup=True, size_hint_y=None, height=dp(26))
            label.bind(on_ref_press=lambda _, url: open_in_browser(url))
            self.problem_box.layout.add_widget(label)
