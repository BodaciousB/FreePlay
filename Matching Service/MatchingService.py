from collections import Counter
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MatchResult:
	best_start_time: Any | None
	best_end_time: Any | None
	available_player_count: int

	def get_best_time(self) -> str:
		if self.best_start_time is None:
			return ""
		if self.best_start_time == self.best_end_time:
			return str(self.best_start_time)
		return f"{self.best_start_time} - {self.best_end_time}"

	def get_available_player_count(self) -> int:
		return self.available_player_count


class MatchingService:
	def __init__(self, calendar_repository: Any) -> None:
		self._calendar_repository = calendar_repository

	def find_match(self) -> MatchResult:
		"""Find the time shared by the largest number of players.

		CalendarRepository.get_available_times() is expected to return a
		mapping from player identifiers to their available times.
		"""
		player_availabilities = self._calendar_repository.get_available_times()
		player_counts: Counter[Any] = Counter()

		for available_times in player_availabilities.values():
			# Avoid counting a player more than once for the same time.
			player_counts.update(set(available_times))

		if not player_counts:
			return MatchResult(
				best_start_time=None,
				best_end_time=None,
				available_player_count=0,
			)

		matching_time, count = player_counts.most_common(1)[0]
		return MatchResult(
			best_start_time=matching_time,
			best_end_time=matching_time,
			available_player_count=count,
		)
