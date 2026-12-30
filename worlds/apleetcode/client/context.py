import asyncio
import time
from typing import TYPE_CHECKING, Any

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, gui_enabled, logger, server_loop
from NetUtils import ClientStatus

from . import leetcode
from .tracker import ProblemState, Tracker

if TYPE_CHECKING:
    import argparse

    import kvui

POLL_SECONDS = 15
MAX_POLL_SECONDS = 300
PROFILE_SETTING_NOTE = (
    "'Recent AC Problems and Submission Details' must be enabled in your LeetCode profile settings "
    "(https://leetcode.com/settings/profile/)."
)


class APLeetCodeCommandProcessor(ClientCommandProcessor):
    ctx: "APLeetCodeContext"

    def _cmd_leetcode(self, username: str = "") -> bool:
        """Set the LeetCode username to watch, or show the current one."""
        if username:
            Utils.async_start(self.ctx.change_leetcode_user(username), name="Change LeetCode user")
        elif self.ctx.leetcode_user:
            self.output(f"Watching LeetCode user {self.ctx.leetcode_user}.")
        else:
            self.output("No LeetCode username set. Use /leetcode <username>.")
        return True

    def _cmd_problems(self) -> bool:
        """List the problems you can solve right now."""
        problems = self.ctx.tracker.grouped()[ProblemState.OPEN]
        for problem in problems:
            self.output(f"{problem.title} ({problem.difficulty}): {problem.url}")
        self.output(f"{len(problems)} open problems.")
        return True

    def _cmd_refresh(self) -> bool:
        """Look for new LeetCode submissions right away."""
        self.ctx.poll_now.set()
        return True


class APLeetCodeContext(CommonContext):
    game = "APLeetCode"
    items_handling = 0b111
    command_processor = APLeetCodeCommandProcessor

    def __init__(self, server_address: str | None = None, password: str | None = None) -> None:
        super().__init__(server_address, password)
        self.tracker = Tracker()
        self.poll_now = asyncio.Event()
        self.leetcode_user: str = Utils.persistent_load().get("apleetcode", {}).get("username", "")
        self.warned_no_submissions = False

    # Archipelago connection

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def reset_server_state(self) -> None:
        super().reset_server_state()
        # The next connection may be to another multiworld. Everything here is restored from the server on connecting.
        self.finished_game = False
        self.tracker = Tracker()
        self.refresh_ui()

    @property
    def start_key(self) -> str:
        return f"apleetcode_{self.team}_{self.slot}_start"

    @property
    def solved_key(self) -> str:
        return f"apleetcode_{self.team}_{self.slot}_solved"

    def on_package(self, cmd: str, args: dict[str, Any]) -> None:
        if cmd == "Connected":
            self.tracker = Tracker.from_slot_data(args["slot_data"])
            # "default" keeps an existing value, so only the very first connection sets the start time.
            Utils.async_start(self.send_msgs([
                {"cmd": "Set", "key": key, "default": default, "want_reply": True,
                 "operations": [{"operation": "default", "value": None}]}
                for key, default in ((self.start_key, int(time.time())), (self.solved_key, {}))
            ]), name="Load APLeetCode progress")
            if not self.leetcode_user:
                logger.info("Enter /leetcode <username> to start watching your LeetCode submissions.")
                logger.info(f"Note: {PROFILE_SETTING_NOTE}")
        elif cmd == "SetReply" and args["key"] == self.start_key:
            self.tracker.start_time = args["value"]
            self.poll_now.set()
        elif cmd == "SetReply" and args["key"] == self.solved_key:
            self.tracker.solved = {int(problem_id) for problem_id in args["value"]}
        elif cmd not in ("ReceivedItems", "RoomUpdate"):
            return
        self.update_progress()

    def update_progress(self) -> None:
        """Brings the tracker in line with the server, then sends whatever is due."""
        self.tracker.checked = set(self.checked_locations)
        self.tracker.set_received_items(item.item for item in self.items_received)
        if sendable := self.tracker.sendable:
            Utils.async_start(self.check_locations(sendable), name="Send APLeetCode checks")
        if self.tracker.goal_reached and not self.finished_game:
            self.finished_game = True
            Utils.async_start(
                self.send_msgs([{"cmd": "StatusUpdate", "status": ClientStatus.CLIENT_GOAL}]), name="Send goal"
            )
        self.refresh_ui()

    # LeetCode

    async def change_leetcode_user(self, username: str) -> None:
        try:
            if not await leetcode.user_exists(username):
                logger.error(f"There is no LeetCode user called {username}.")
                return
        except leetcode.LeetCodeError as error:
            logger.error(f"{error}. The username was not changed, please try again.")
            return
        self.leetcode_user = username
        self.warned_no_submissions = False
        Utils.persistent_store("apleetcode", "username", username)
        logger.info(f"Watching LeetCode user {username}.")
        self.refresh_ui()
        self.poll_now.set()

    async def poll_leetcode(self) -> None:
        tracker = self.tracker
        submissions = await leetcode.recent_accepted(self.leetcode_user)
        if tracker is not self.tracker:
            return  # connected to something else in the meantime
        if not submissions and not self.warned_no_submissions:
            self.warned_no_submissions = True
            logger.warning(
                f"No accepted submissions are visible for {self.leetcode_user}. If you have solved problems before: "
                f"{PROFILE_SETTING_NOTE}"
            )
        new_solves = tracker.find_new_solves(submissions)
        if not new_solves:
            return
        for problem_id in new_solves:
            note = "" if problem_id in tracker.unlocked else " It is still locked, the check is sent once you unlock it."
            logger.info(f"LeetCode accepted your solution for {tracker.problems[problem_id].title}.{note}")
        # The server's reply updates the tracker. If it never arrives, the next poll finds the same solves again.
        await self.send_msgs([{
            "cmd": "Set", "key": self.solved_key, "default": {}, "want_reply": True,
            "operations": [{
                "operation": "update", "value": {str(key): timestamp for key, timestamp in new_solves.items()},
            }],
        }])

    async def poll_loop(self) -> None:
        delay = POLL_SECONDS
        while not self.exit_event.is_set():
            try:
                await asyncio.wait_for(self.poll_now.wait(), delay)
            except asyncio.TimeoutError:
                pass
            self.poll_now.clear()
            if not self.leetcode_user or self.tracker.start_time is None:
                continue
            try:
                await self.poll_leetcode()
            except leetcode.LeetCodeError as error:
                if delay == POLL_SECONDS:  # only the first failure in a row, to not flood the log
                    logger.warning(f"{error}. Trying again, less often until it works.")
                delay = min(delay * 2, MAX_POLL_SECONDS)
            except Exception:
                logger.exception("Checking LeetCode failed unexpectedly.")
                delay = MAX_POLL_SECONDS
            else:
                if delay != POLL_SECONDS:
                    logger.info("LeetCode is reachable again.")
                delay = POLL_SECONDS

    # UI

    def make_gui(self) -> "type[kvui.GameManager]":
        from .gui import APLeetCodeManager

        return APLeetCodeManager

    def refresh_ui(self) -> None:
        if self.ui:
            self.ui.update_problems()


async def main(args: "argparse.Namespace") -> None:
    ctx = APLeetCodeContext(args.connect, args.password)
    ctx.auth = args.name
    ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
    poll_task = asyncio.create_task(ctx.poll_loop(), name="LeetCode poll")
    if gui_enabled:
        ctx.run_gui()
    ctx.run_cli()

    await ctx.exit_event.wait()
    poll_task.cancel()
    await ctx.shutdown()
