"""Tests for monitor_service scheduling logic."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.services import monitor_service


class TestScheduleMonitor:
    def test_schedule_adds_job(self):
        sched = MagicMock()
        with patch("src.services.monitor_service.get_scheduler", return_value=sched):
            monitor_service.schedule_monitor(42, MagicMock())
        sched.add_job.assert_called_once()
        call_kwargs = sched.add_job.call_args
        assert call_kwargs.kwargs["id"] == "monitor_42"

    def test_unschedule_removes_job_when_exists(self):
        sched = MagicMock()
        sched.get_job.return_value = MagicMock()
        with patch("src.services.monitor_service.get_scheduler", return_value=sched):
            monitor_service.unschedule_monitor(42)
        sched.remove_job.assert_called_once_with("monitor_42")

    def test_unschedule_noop_when_missing(self):
        sched = MagicMock()
        sched.get_job.return_value = None
        with patch("src.services.monitor_service.get_scheduler", return_value=sched):
            monitor_service.unschedule_monitor(99)
        sched.remove_job.assert_not_called()


@pytest.mark.asyncio
async def test_restore_monitors_schedules_all():
    monitors = [{"id": 1}, {"id": 2}]
    mock_bot = MagicMock()
    with (
        patch("src.services.monitor_service.repo.get_active_monitors", new=AsyncMock(return_value=monitors)),
        patch("src.services.monitor_service.schedule_monitor") as mock_schedule,
    ):
        count = await monitor_service.restore_monitors(mock_bot)

    assert count == 2
    assert mock_schedule.call_count == 2
