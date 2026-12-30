"""Reads public data from LeetCode. No login or cookie is involved."""

import asyncio
import http.client
import json
import urllib.error
import urllib.request
from typing import Any

from CommonClient import get_ssl_context

from .tracker import Submission

GRAPHQL_URL = "https://leetcode.com/graphql"
HEADERS = {"Content-Type": "application/json", "Referer": "https://leetcode.com/", "User-Agent": "Mozilla/5.0"}
TIMEOUT_SECONDS = 20

# LeetCode never returns more than 20 entries, whatever the limit says.
RECENT_ACCEPTED_QUERY = """
query recentAccepted($username: String!, $limit: Int!) {
  recentAcSubmissionList(username: $username, limit: $limit) { titleSlug timestamp }
}
"""
USER_QUERY = """
query user($username: String!) {
  matchedUser(username: $username) { username }
}
"""


class LeetCodeError(Exception):
    """LeetCode couldn't be reached or sent something unexpected."""


def _query_blocking(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        GRAPHQL_URL, json.dumps({"query": query, "variables": variables}).encode(), HEADERS
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS, context=get_ssl_context()) as response:
            data = json.load(response)["data"]
    except urllib.error.HTTPError as error:
        raise LeetCodeError(f"LeetCode answered with HTTP status {error.code}") from error
    except (OSError, http.client.HTTPException) as error:
        raise LeetCodeError(f"Could not reach LeetCode ({error})") from error
    except (KeyError, TypeError, ValueError) as error:
        raise LeetCodeError("LeetCode sent an unexpected answer") from error
    if not isinstance(data, dict):
        raise LeetCodeError("LeetCode sent an unexpected answer")
    return data


async def _query(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    # The standard library is used, in a thread, because Archipelago doesn't guarantee an async HTTP library.
    return await asyncio.to_thread(_query_blocking, query, variables)


async def user_exists(username: str) -> bool:
    return bool((await _query(USER_QUERY, {"username": username})).get("matchedUser"))


async def recent_accepted(username: str) -> list[Submission]:
    """The user's most recent accepted submissions, at most 20."""
    data = await _query(RECENT_ACCEPTED_QUERY, {"username": username, "limit": 20})
    entries = data.get("recentAcSubmissionList")
    if entries is None:
        raise LeetCodeError("LeetCode did not return a submission list")
    try:
        return [Submission(entry["titleSlug"], int(entry["timestamp"])) for entry in entries]
    except (KeyError, TypeError, ValueError) as error:
        raise LeetCodeError("LeetCode sent an unexpected answer") from error
