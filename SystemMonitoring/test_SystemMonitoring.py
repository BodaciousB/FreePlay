import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("SystemMonitoring.py")
SPEC = spec_from_file_location("system_monitoring_module", MODULE_PATH)
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
SystemMonitor = MODULE.SystemMonitor


class FakeCalendarRepository:
    pass


class TestSystemMonitor(unittest.TestCase):
    def setUp(self):
        self.repository = FakeCalendarRepository()
        self.monitor = SystemMonitor("monitor-1", self.repository)

    def test_stores_monitor_id_and_calendar_repository(self):
        self.assertEqual(self.monitor.monitorId, "monitor-1")
        self.assertIs(self.monitor._calendarRepository, self.repository)

    def test_starts_with_no_detected_errors(self):
        self.assertEqual(self.monitor.getDetectedErrors(), [])
        self.assertFalse(self.monitor.hasErrors())

    def test_reports_detected_errors(self):
        self.monitor.detectedErrors.append("Calendar unavailable")

        self.assertEqual(
            self.monitor.getDetectedErrors(),
            ["Calendar unavailable"],
        )
        self.assertTrue(self.monitor.hasErrors())

    def test_detected_errors_preserve_order(self):
        self.monitor.detectedErrors.extend(
            ["First error", "Second error", "Third error"]
        )

        self.assertEqual(
            self.monitor.getDetectedErrors(),
            ["First error", "Second error", "Third error"],
        )

    def test_has_errors_is_false_after_errors_are_cleared(self):
        self.monitor.detectedErrors.append("Temporary error")
        self.assertTrue(self.monitor.hasErrors())

        self.monitor.detectedErrors.clear()

        self.assertFalse(self.monitor.hasErrors())
        self.assertEqual(self.monitor.getDetectedErrors(), [])


if __name__ == "__main__":
    unittest.main()
