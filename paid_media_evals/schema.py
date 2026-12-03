"""Input parsing and validation shared by the suite and answer loader."""

import json
import re
from math import isfinite

SCHEMA_VERSION = 1
ID_PATTERN = re.compile(r"[a-z][a-z0-9_-]*")


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _parse_float(value):
    number = float(value)
    if not isfinite(number):
        raise ValueError(f"non-finite JSON number {value!r}")
    return number


def _reject_constant(value):
    raise ValueError(f"invalid JSON constant {value!r}")


def read_json(source):
    try:
        return json.loads(
            source.read_text(encoding="utf-8-sig"),
            object_pairs_hook=_unique_keys,
            parse_float=_parse_float,
            parse_constant=_reject_constant,
        )
    except (ValueError, RecursionError) as error:
        raise ValueError(f"{source}: {error}") from error


def require(condition, where, message):
    if not condition:
        raise ValueError(f"{where}: {message}")


def fields(value, where, required, optional=()):
    require(isinstance(value, dict), where, "expected an object")
    missing = sorted(set(required) - value.keys())
    extra = sorted(value.keys() - set(required) - set(optional))
    require(not missing, where, f"missing fields {missing}")
    require(not extra, where, f"unknown fields {extra}")


def is_id(value):
    return isinstance(value, str) and ID_PATTERN.fullmatch(value) is not None


def id_list(value, where):
    require(isinstance(value, list) and all(map(is_id, value)), where, "expected an array of IDs")
    require(len(value) == len(set(value)), where, "duplicate IDs")


def nonempty_text(value):
    return isinstance(value, str) and bool(value.strip())


def label_map(value, where):
    require(isinstance(value, dict) and value, where, "expected a nonempty object")
    for key, label in value.items():
        require(is_id(key) and nonempty_text(label), where, f"invalid ID or description for {key!r}")


def check_version(value, where):
    require(type(value) is int and value == SCHEMA_VERSION, where, "expected schema_version 1")


def is_number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def is_scalar(value):
    return value is None or isinstance(value, (str, bool)) or is_number(value)
