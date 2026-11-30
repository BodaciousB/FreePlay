class CalendarRepository:
    """Read and save calendar/player data through Database only.

    The Database API names are kept as method parameters here because the
    repository interface is not yet confirmed by the team.
    """

    def __init__(self, database=None):
        if database is None:
            try:
                from Database import Database
                database = Database()
            except (ImportError, AttributeError):
                from Database import Database
                database = Database.Database()

        self.database = database

    def get_calendar(self, *args, **kwargs):
        """Return stored calendar data."""
        return self.database.get_calendar(*args, **kwargs)

    def save_calendar(self, calendar, *args, **kwargs):
        """Save calendar data."""
        return self.database.save_calendar(calendar, *args, **kwargs)

    def get_player(self, *args, **kwargs):
        """Return stored player data."""
        return self.database.get_player(*args, **kwargs)

    def save_player(self, player, *args, **kwargs):
        """Save player data."""
        return self.database.save_player(player, *args, **kwargs)

    def get_calendar_data(self, *args, **kwargs):
        return self.get_calendar(*args, **kwargs)

    def save_calendar_data(self, calendar, *args, **kwargs):
        return self.save_calendar(calendar, *args, **kwargs)

    def get_player_data(self, *args, **kwargs):
        return self.get_player(*args, **kwargs)

    def save_player_data(self, player, *args, **kwargs):
        return self.save_player(player, *args, **kwargs)

    def get_available_times(self, *args, **kwargs):
        """Return a mapping of player identifiers to their available times."""
        return self.database.get_available_times(*args, **kwargs)
