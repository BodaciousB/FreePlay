from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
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

	def find_match(self, room_id: str) -> MatchResult:
		"""Find the longest interval shared by the largest number of players.

		CalendarRepository.get_available_times(room_id) is expected to return
		a mapping from player identifiers to (start, end) interval pairs for
		that room. Boundaries may be datetime objects or ISO 8601 strings.
		"""
		player_availabilities = self._calendar_repository.get_available_times(
			room_id
		)
		events: dict[datetime, list[tuple[Any, int]]] = defaultdict(list)

		for player_id, available_ranges in player_availabilities.items():
			for available_range in available_ranges:
				try:
					start_value, end_value = available_range
				except (TypeError, ValueError) as error:
					raise ValueError(
						"Each available range must contain a start and end time."
					) from error

				start_time = self._to_datetime(start_value)
				end_time = self._to_datetime(end_value)
				if end_time <= start_time:
					raise ValueError("Availability end time must follow start time.")

				events[start_time].append((player_id, 1))
				events[end_time].append((player_id, -1))

		timestamps = sorted(events)
		active_intervals: Counter[Any] = Counter()
		matching_ranges: list[tuple[datetime, datetime, int]] = []

		for index, timestamp in enumerate(timestamps):
			for player_id, change in events[timestamp]:
				active_intervals[player_id] += change
				if active_intervals[player_id] == 0:
					del active_intervals[player_id]

			if index == len(timestamps) - 1:
				continue

			next_timestamp = timestamps[index + 1]
			player_count = len(active_intervals)
			if player_count == 0:
				continue

			if (
				matching_ranges
				and matching_ranges[-1][1] == timestamp
				and matching_ranges[-1][2] == player_count
			):
				matching_ranges[-1] = (
					matching_ranges[-1][0],
					next_timestamp,
					player_count,
				)
			else:
				matching_ranges.append(
					(timestamp, next_timestamp, player_count)
				)

		if not matching_ranges:
			return MatchResult(
				best_start_time=None,
				best_end_time=None,
				available_player_count=0,
			)

		best_range = max(
			matching_ranges,
			key=lambda interval: (
				interval[2],
				interval[1] - interval[0],
			),
		)
		return MatchResult(
			best_start_time=best_range[0],
			best_end_time=best_range[1],
			available_player_count=best_range[2],
		)

	@staticmethod
	def _to_datetime(value: Any) -> datetime:
		if isinstance(value, datetime):
			return value
		if isinstance(value, str):
			return datetime.fromisoformat(value)
		raise TypeError(
			"Availability boundaries must be datetimes or ISO 8601 strings."
		)
