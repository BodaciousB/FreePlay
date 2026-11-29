from datetime import datetime

class Availability:
    def __init__(self, dayOfWeek, startTime, endTime):
        if endTime <= startTime:
            raise ValueError("Invalid time range.")

        self.dayOfWeek = dayOfWeek
        self.startTime = startTime
        self.endTime = endTime

    def updateAvailability(self, startTime, endTime):
        if endTime <= startTime:
            raise ValueError("Invalid time range.")

        self.startTime = startTime
        self.endTime = endTime
