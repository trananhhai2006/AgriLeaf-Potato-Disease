"""Mark versioned research dependencies without changing selection by default."""

import pytest

HISTORICAL = {
    "test_m04_robust.py": {
        "test_configuration_and_split_lock",
        "test_real_conflict",
        "test_handoff_and_backup",
    },
    "test_m04_spatial.py": {"test_locked_sampling_and_m5_contract"},
    "test_m05_frequency.py": {"test_release_when_present"},
}


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    for item in items:
        name = getattr(item, "originalname", None) or item.name.split("[", 1)[0]
        if name in HISTORICAL.get(item.path.name, ()):
            item.add_marker(pytest.mark.historical)
