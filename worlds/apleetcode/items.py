from BaseClasses import Item, ItemClassification

from .problems import PROBLEMS, UNLOCK_ID_OFFSET


class APLeetCodeItem(Item):
    game = "APLeetCode"


UNLOCK_NAME_TO_ID = {problem.unlock_name: UNLOCK_ID_OFFSET + problem.id for problem in PROBLEMS}

FILLER_NAME_TO_ID = {
    name: item_id
    for item_id, name in enumerate(
        (
            "Rubber Duck",
            "Cup of Coffee",
            "Green Checkmark",
            "Off-by-One Error",
            "Missing Semicolon",
            "Motivational Commit Message",
            "Unread Compiler Warning",
        ),
        start=2_000_000,
    )
}

ITEM_NAME_TO_ID = {**UNLOCK_NAME_TO_ID, **FILLER_NAME_TO_ID}


def make_item(name: str, player: int) -> APLeetCodeItem:
    classification = ItemClassification.progression if name in UNLOCK_NAME_TO_ID else ItemClassification.filler
    return APLeetCodeItem(name, classification, ITEM_NAME_TO_ID[name], player)
