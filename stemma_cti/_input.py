"""Strict UTF-8 JSON boundary for the command-line interface."""
import json
import math


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate field")
    return result


def _number(token):
    value = float(token)
    require(math.isfinite(value), "invalid number")
    return value


def decode(line):
    return json.loads(line.decode("utf-8"), object_pairs_hook=_object,
                      parse_float=_number, parse_constant=_number)
