# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
The ICU module is found under the name PyICU installs it as (#515)
"""

import importlib
import sys
import types

import pytest

from parsedatetime.pdt_locales import icu as icu_module


@pytest.fixture
def reload_icu():
    """Reload pdt_locales.icu with chosen modules in place, then restore it."""
    saved = {name: sys.modules.get(name) for name in ("icu", "PyICU")}

    def reload(**modules):
        for name in saved:
            sys.modules.pop(name, None)
        for name, module in modules.items():
            # None in sys.modules makes the import raise ImportError
            sys.modules[name] = module
        return importlib.reload(icu_module).pyicu

    yield reload
    for name, module in saved.items():
        sys.modules.pop(name, None)
        if module is not None:
            sys.modules[name] = module
    importlib.reload(icu_module)


def test_module_named_icu_is_used(reload_icu):
    fake = types.ModuleType("icu")
    assert reload_icu(icu=fake, PyICU=None) is fake


def test_old_module_name_is_the_fallback(reload_icu):
    fake = types.ModuleType("PyICU")
    assert reload_icu(icu=None, PyICU=fake) is fake


def test_no_icu_module_leaves_none(reload_icu):
    assert reload_icu(icu=None, PyICU=None) is None


def test_installed_pyicu_is_found():
    """Runs only where PyICU is installed (the pre-release job installs it)."""
    pytest.importorskip("icu")
    assert icu_module.pyicu is not None
