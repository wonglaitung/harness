"""run_goal 部分成功判定：有足够产出时不让 CI 误红。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from harness import GoalStatus

SCRIPT = Path(__file__).parent.parent / "scripts" / "run_goal.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("run_goal_partial", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_hk_goal_is_narrow():
    module = _load_module()
    assert "至少 1 份" in module.get_default_goal("hk-stocks-alpha")
    assert "至少 1 份" in module.get_verification_criteria("hk-stocks-alpha")


def test_partial_success_requires_report():
    module = _load_module()
    assert module._partial_ok(GoalStatus.MAX_RESETS, 2, 1) is True
    assert module._partial_ok(GoalStatus.TIMEOUT, 1, 1) is True
    assert module._partial_ok(GoalStatus.MAX_RESETS, 0, 1) is False
    assert module._partial_ok(GoalStatus.MAX_RESETS, 1, 2) is False
    assert module._partial_ok(GoalStatus.ERROR, 5, 1) is False
    assert module._partial_ok(GoalStatus.ACHIEVED, 0, 1) is False
