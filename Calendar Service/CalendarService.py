from datetime import datetime

class Availability:
    def __init__(self, dayOfWeek, startTime, endTime, roomId):
        if not isinstance(startTime, datetime) or not isinstance(endTime, datetime):
            raise TypeError("Start time and end time must be datetime objects.")

        if endTime <= startTime:
            raise ValueError("Invalid time range.")

        self.dayOfWeek = dayOfWeek
        self.startTime = startTime
        self.endTime = endTime
        self.roomId = roomId

    def updateAvailability(self, startTime, endTime):
        if not isinstance(startTime, datetime) or not isinstance(endTime, datetime):
            raise TypeError("Start time and end time must be datetime objects.")

        if endTime <= startTime:
            raise ValueError("Invalid time range.")

        self.startTime = startTime
        self.endTime = endTime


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

        return self.matchingService.calculateBestTime(self.roomId)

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
