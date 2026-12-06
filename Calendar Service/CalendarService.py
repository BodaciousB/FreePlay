import uuid
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


class Availability:
    def __init__(self, dayOfWeek, startTime, endTime, roomId):
        Availability._validateTimeRange(startTime, endTime)

        self.dayOfWeek = dayOfWeek
        self.startTime = startTime
        self.endTime = endTime
        self.roomId = roomId

    def updateAvailability(self, startTime, endTime):
        Availability._validateTimeRange(startTime, endTime)

        self.startTime = startTime
        self.endTime = endTime

    @staticmethod
    def _validateTimeRange(startTime, endTime):
        if not isinstance(startTime, datetime) or not isinstance(endTime, datetime):
            raise TypeError("Start time and end time must be datetime objects.")

        if endTime <= startTime:
            raise ValueError("Invalid time range.")


class User:
    def __init__(self, userID, userName, timeZone):
        self.userID = userID
        self.userName = userName
        self.timeZone = timeZone
        self.availability = []

    def updateTimeZone(self, timeZone):
        self.timeZone = timeZone

    def getAvailability(self):
        return self.availability

    def addAvailability(self, availability):
        if not isinstance(availability, Availability):
            raise TypeError("Availability must be an Availability object.")

        self.availability.append(availability)


class Room:
    def __init__(self, roomId, roomName, roomCode, matchingService=None):
        self.roomId = roomId
        self.roomName = roomName
        self.roomCode = roomCode
        self.matchingService = matchingService
        self.members = []

    def calculateBestTime(self):
        if self.matchingService is None:
            raise ValueError("MatchingService is not configured.")

        return self.matchingService.find_match(self.roomId)

    def addMember(self, user):
        if not isinstance(user, User):
            raise TypeError("Room members must be User objects.")

        for member in self.members:
            if member.userID == user.userID:
                return False

        self.members.append(user)
        return True

    def getPlayersWithoutAvailability(self):
        playersWithoutAvailability = []

        for member in self.members:
            hasAvailability = False

            for availability in member.getAvailability():
                if availability.roomId == self.roomId:
                    hasAvailability = True
                    break

            if not hasAvailability:
                playersWithoutAvailability.append(member)

        return playersWithoutAvailability


class CalendarService:
    def __init__(self, calendarRepository=None, matchingService=None):
        if calendarRepository is None:
            from CalendarRepository.CalendarRepository import CalendarRepository
            calendarRepository = CalendarRepository()
        self.calendarRepository = calendarRepository

        if matchingService is None:
            matching_path = (
                Path(__file__).resolve().parents[1]
                / "Matching Service"
                / "MatchingService.py"
            )
            spec = spec_from_file_location(
                "freeplay_matching_service",
                matching_path,
            )
            if spec is None or spec.loader is None:
                raise ImportError(
                    f"Cannot load MatchingService from {matching_path}"
                )
            module = module_from_spec(spec)
            spec.loader.exec_module(module)
            matchingService = module.MatchingService(calendarRepository)
        self.matchingService = matchingService
        self.database = calendarRepository.database

    def getOrCreateUser(self, userName):
        user_data = self.database.get_user(user_name=userName)
        if user_data is None:
            user_id = self.database.save_user(userName, 0)
            user_data = self.database.get_user(user_id=user_id)

        return User(
            user_data["userID"],
            user_data["userName"],
            user_data["timeZone"],
        )

    def createRoom(self, userID, roomName):
        roomCode = uuid.uuid4().hex[:8].upper()
        roomId = self.database.save_room(roomName, roomCode)
        self.database.add_room_member(userID, roomId)
        return self.getRoomForMember(userID, roomCode)

    def joinRoom(self, userID, roomCode):
        room_data = self.database.get_room(room_code=roomCode)
        if room_data is None:
            return None

        self.database.add_room_member(userID, room_data["roomId"])
        return self.getRoomForMember(userID, roomCode)

    def getRoomForMember(self, userID, roomCode):
        room_data = self.database.get_room(room_code=roomCode)
        if room_data is None or not self.database.is_room_member(
            userID,
            room_data["roomId"],
        ):
            return None

        room = Room(
            room_data["roomId"],
            room_data["roomName"],
            room_data["roomCode"],
            self.matchingService,
        )
        for member_data in self.database.get_room_members(room.roomId):
            member = User(
                member_data["userID"],
                member_data["userName"],
                member_data["timeZone"],
            )
            for availability in self.getAvailability(
                member.userID,
                room.roomId,
            ):
                member.addAvailability(availability)
            room.addMember(member)

        return room

    def saveAvailability(self, userID, availability):
        if not isinstance(availability, Availability):
            raise TypeError("availability must be an Availability object.")

        return self.database.save_availability(
            userID,
            availability.roomId,
            availability.dayOfWeek,
            availability.startTime,
            availability.endTime,
        )

    def getAvailability(self, userID, roomId):
        availabilities = []

        for row in self.database.get_availability(userID, roomId):
            availability = Availability(
                row["dayOfWeek"],
                datetime.fromisoformat(row["startTime"]),
                datetime.fromisoformat(row["endTime"]),
                row["roomId"],
            )
            availabilities.append(availability)

        return availabilities
