from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from CalendarRepository import CalendarRepository


@dataclass
class MatchResult:
    """The best time found by the matching service."""

    bestStartTime: Optional[datetime] = None
    bestEndTime: Optional[datetime] = None
    availablePlayerCount: int = 0


class MatchingService:
    """Matches player availability and calculates the best meeting time."""

    def __init__(self, calendarRepository: CalendarRepository):
        self.calendarRepository = calendarRepository

    def calculateBestTime(self) -> MatchResult:
        """Find the time range with the largest number of available players."""
        availabilities = self.calendarRepository.getAllAvailabilities()

        start_times = set()
        end_times = set()
        for availability in availabilities:
            start_times.add(availability.startTime)
            end_times.add(availability.endTime)

        best_result = MatchResult()

        for start_time in sorted(start_times):
            for end_time in sorted(end_times):
                if end_time <= start_time:
                    continue

                available_users = set()
                for availability in availabilities:
                    if (availability.startTime <= start_time
                            and availability.endTime >= end_time):
                        available_users.add(availability.userId)

                if len(available_users) > best_result.availablePlayerCount:
                    best_result = MatchResult(
                        bestStartTime=start_time,
                        bestEndTime=end_time,
                        availablePlayerCount=len(available_users),
                    )

        return best_result

    def getAvailablePlayerCount(self, startTime: datetime,
                                endTime: datetime) -> int:
        """Return the number of players available for a time range."""
        availabilities = self.calendarRepository.getAllAvailabilities()
        available_users = {
            availability.userId
            for availability in availabilities
            if availability.startTime <= startTime
            and availability.endTime >= endTime
        }
        return len(available_users)
