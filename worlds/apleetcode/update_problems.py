"""Developer tool: refreshes data/problems.json from LeetCode's public problem list.

Run it directly (`python worlds/apleetcode/update_problems.py`). It needs no login and is never run by the game.
"""

import json
import pathlib
import time
import urllib.request

PAGE_SIZE = 100
QUERY = """
query problems($skip: Int, $limit: Int, $filters: QuestionListFilterInput) {
  page: questionList(categorySlug: "", skip: $skip, limit: $limit, filters: $filters) {
    total: totalNum
    questions: data { questionFrontendId title titleSlug difficulty isPaidOnly categoryTitle }
  }
}
"""


def fetch() -> list[dict]:
    questions: list[dict] = []
    while True:
        body = {"query": QUERY, "variables": {"skip": len(questions), "limit": PAGE_SIZE, "filters": {}}}
        request = urllib.request.Request(
            "https://leetcode.com/graphql",
            json.dumps(body).encode(),
            {"Content-Type": "application/json", "Referer": "https://leetcode.com/", "User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            page = json.load(response)["data"]["page"]
        questions += page["questions"]
        if not page["questions"] or len(questions) >= page["total"]:
            return questions
        time.sleep(0.5)


def convert(questions: list[dict]) -> list[list]:
    """One compact [id, slug, title, difficulty, category] row per free problem."""
    rows = []
    for question in questions:
        if question["isPaidOnly"]:
            continue
        # Titles become item and location names, so drop stray whitespace and characters that are hard to type.
        title = " ".join(question["title"].replace("\u2011", "-").replace("\u00d7", "x").split())
        category = "Pandas" if question["categoryTitle"] == "pandas" else question["categoryTitle"]
        rows.append([
            int(question["questionFrontendId"]), question["titleSlug"], title, question["difficulty"], category,
        ])
    rows.sort()
    if len({row[2].casefold() for row in rows}) != len(rows):
        raise ValueError("Problem titles are not unique")
    return rows


def write(rows: list[list]) -> None:
    path = pathlib.Path(__file__).parent / "data" / "problems.json"
    lines = ",\n".join(json.dumps(row) for row in rows)
    path.write_text(f"[\n{lines}\n]\n", encoding="utf-8")
    print(f"Wrote {len(rows)} problems to {path}")


if __name__ == "__main__":
    write(convert(fetch()))
