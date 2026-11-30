from typing import List, Protocol


class CalendarRepository(Protocol):
    """Dependency used by SystemMonitor to access calendar data."""


class SystemMonitor:
    def __init__(self, monitorId: str, calendarRepository: CalendarRepository) -> None:
        self.monitorId = monitorId
        self.detectedErrors: List[str] = []
        self._calendarRepository = calendarRepository

    def getDetectedErrors(self) -> List[str]:
        return self.detectedErrors

    def hasErrors(self) -> bool:
        return bool(self.detectedErrors)
