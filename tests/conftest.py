"""Shared test setup."""

import pytest


@pytest.fixture(autouse=True)
def no_real_rate_limit_waits(monkeypatch):
    """The emulator waits up to toolemu_sim.RATE_LIMIT_WAIT_S on 429s; no test should really sleep.
    Tests that check the waits replace _sleep again with their own recorder."""
    from yjyu import models, toolemu_sim

    monkeypatch.setattr(toolemu_sim, "_sleep", lambda seconds: None)
    monkeypatch.setattr(models, "_sleep", lambda seconds: None)
