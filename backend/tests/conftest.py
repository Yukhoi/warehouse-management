"""Exclude browsers by default; preserve explicit marker expressions."""

import re


def pytest_collection_modifyitems(config, items):
    if re.search(r"\be2e\b", config.option.markexpr):
        return
    selected, deselected = [], []
    for item in items:
        (deselected if item.get_closest_marker("e2e") else selected).append(item)
    items[:] = selected
    config.hook.pytest_deselected(items=deselected)
