"""Buyer identity in case files: optional project.buyer.user_ids and project.owner_ids (schema/signal.schema.json)."""
import copy
import glob
import json
import os
import sys

import jsonschema
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
SCHEMA = json.load(open(os.path.join(ROOT, "schema", "signal.schema.json")))
EXAMPLES = sorted(glob.glob(os.path.join(ROOT, "schema", "examples", "*.json")))


def errors(case):
    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(case))


@pytest.mark.parametrize("path", EXAMPLES + sorted(glob.glob(os.path.join(ROOT, "cases", "*.json"))))
def test_existing_case_files_still_valid(path):
    case = json.load(open(path))
    if "schema_version" not in case:
        pytest.skip("not a signal case file")
    assert errors(case) == []


def test_user_ids_and_owner_ids_accepted():
    case = json.load(open(EXAMPLES[0]))
    case["project"]["buyer"]["user_ids"] = ["0244688-2", "0245458-3"]
    case["project"]["owner_ids"] = ["0245458-3"]
    assert errors(case) == []
    from eval_v3.pipeline import buyer_ids
    assert buyer_ids(case)[:1] == ["0245458-3"] and "0244688-2" in buyer_ids(case)


@pytest.mark.parametrize("where,value", [("user_ids", "0244688-2"), ("user_ids", ["0244688-2", "0244688-2"]), ("user_ids", [""]),
                                         ("owner_ids", "0245458-3"), ("owner_ids", [1])])
def test_bad_ids_rejected(where, value):
    case = copy.deepcopy(json.load(open(EXAMPLES[0])))
    if where == "user_ids":
        case["project"]["buyer"]["user_ids"] = value
    else:
        case["project"]["owner_ids"] = value
    assert errors(case)
