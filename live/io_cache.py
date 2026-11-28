"""Offline I/O: replay a saved case from evidence JSON + snapshots + a saved buying-route result."""
from __future__ import annotations

import datetime as dt
import json


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cached_finder(records: list[dict], made_as_of: dt.date):
    """In a backtest only pages that existed on made_as_of can be 'found'."""
    def finder(project, buyer, url):
        srcs = [{"url": r["evidence"]["url"], "title": r["evidence"]["title"], "published_at": r["evidence"]["published_at"]}
                for r in records if dt.date.fromisoformat(r["evidence"]["published_at"]) <= made_as_of]
        return buyer, srcs
    return finder


def cached_reader(records: list[dict]):
    by_url = {r["evidence"]["url"]: r for r in records}
    return lambda source, project, buyer: by_url[source["url"]]


def cached_router(route: dict):
    return lambda buyer, as_of: route
