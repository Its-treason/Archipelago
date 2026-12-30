from worlds.LauncherComponents import Component, Type, components, launch


def run_client(*args: str) -> None:
    from .client.launch import launch_client

    launch(launch_client, name="APLeetCode Client", args=args)


components.append(
    Component(
        "APLeetCode Client",
        func=run_client,
        game_name="APLeetCode",
        component_type=Type.CLIENT,
        supports_uri=True,
        description="Watches your LeetCode submissions and sends checks for solved problems.",
    )
)
