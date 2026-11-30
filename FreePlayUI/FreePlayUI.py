import os
from datetime import datetime, timedelta, timezone
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from flask import (
    Flask,
    abort,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


_DEFAULT_SERVICE = object()


def _load_calendar_service():
    service_path = (
        Path(__file__).resolve().parents[1]
        / "Calendar Service"
        / "CalendarService.py"
    )
    spec = spec_from_file_location("freeplay_calendar_service", service_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load CalendarService from {service_path}")

    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def create_app(calendar_service=_DEFAULT_SERVICE, secret_key=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = (
        secret_key or os.environ.get("FREEPLAY_SECRET_KEY")
    )

    use_default_service = calendar_service is _DEFAULT_SERVICE
    service_module = _load_calendar_service() if use_default_service else None
    app.config["DATABASE_PATH"] = (
        Path(__file__).resolve().parents[1]
        / "Database"
        / "freeplay.db"
    )

    def get_calendar_service():
        if not use_default_service:
            return calendar_service

        if "calendar_service" not in g:
            from CalendarRepository.CalendarRepository import CalendarRepository
            from Database import Database

            database = Database(db_path=app.config["DATABASE_PATH"])
            g.request_database = database
            g.calendar_service = service_module.CalendarService(
                CalendarRepository(database)
            )

        return g.calendar_service

    @app.teardown_appcontext
    def close_request_database(_error=None):
        database = g.pop("request_database", None)
        if database is not None:
            database.close()

    def render_room(room, error_message=None, status=200):
        match_result = room.calculateBestTime()
        has_availability = any(
            member.getAvailability() for member in room.members
        )
        return render_template(
            "shared_calendar.html",
            room=room,
            roomName=room.roomName,
            roomCode=room.roomCode,
            match_result=match_result,
            has_availability=has_availability,
            missing_players=room.getPlayersWithoutAvailability(),
            error_message=error_message,
        ), status

    @app.route("/", methods=["GET", "POST"])
    def home():
        if request.method == "POST":
            userName = request.form.get("username", "").strip()

            if not userName:
                return render_template(
                    "login.html",
                    error_message="Please enter a username.",
                ), 400

            service = get_calendar_service()
            if service is None:
                return render_template(
                    "login.html",
                    error_message="Calendar service is not configured.",
                ), 503

            if not app.config["SECRET_KEY"]:
                return render_template(
                    "login.html",
                    error_message="The session secret key is not configured.",
                ), 503

            user = service.getOrCreateUser(userName)
            session.clear()
            session["userID"] = user.userID
            session["userName"] = user.userName
            return redirect(url_for("rooms"))

        return render_template("login.html")

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/rooms")
    def rooms():
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        return render_template(
            "rooms.html",
            userName=session["userName"],
        )

    @app.route("/rooms/create", methods=["POST"])
    def create_room():
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        roomName = request.form.get("room_name", "").strip()
        if not roomName:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Please enter a room name.",
            ), 400

        service = get_calendar_service()
        if service is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Calendar service is not configured.",
            ), 503

        room = service.createRoom(session["userID"], roomName)
        return redirect(
            url_for("shared_calendar", room_code=room.roomCode)
        )

    @app.route("/rooms/join", methods=["POST"])
    def join_room():
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        roomCode = request.form.get("room_code", "").strip()
        if not roomCode:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Please enter a room code.",
            ), 400

        service = get_calendar_service()
        if service is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Calendar service is not configured.",
            ), 503

        room = service.joinRoom(session["userID"], roomCode)
        if room is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Room code not found.",
            ), 404

        return redirect(
            url_for("shared_calendar", room_code=room.roomCode)
        )

    @app.route("/rooms/<room_code>", methods=["GET"])
    def shared_calendar(room_code):
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        service = get_calendar_service()
        if service is None:
            abort(503, description="Calendar service is not configured.")

        room = service.getRoomForMember(session["userID"], room_code)
        if room is None:
            abort(404)

        response, status = render_room(room)
        return response, status

    @app.post("/rooms/<room_code>/availability")
    def save_availability(room_code):
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        service = get_calendar_service()
        if service is None:
            abort(503, description="Calendar service is not configured.")

        room = service.getRoomForMember(session["userID"], room_code)
        if room is None:
            abort(404)

        try:
            start_local = datetime.fromisoformat(
                request.form.get("start_time", "")
            )
            end_local = datetime.fromisoformat(
                request.form.get("end_time", "")
            )
            start_timezone_offset = int(
                request.form.get("start_timezone_offset", "")
            )
            end_timezone_offset = int(
                request.form.get("end_timezone_offset", "")
            )
            if (
                start_local.tzinfo is not None
                or end_local.tzinfo is not None
                or not -840 <= start_timezone_offset <= 840
                or not -840 <= end_timezone_offset <= 840
            ):
                raise ValueError

            local_now = (
                datetime.now(timezone.utc)
                - timedelta(minutes=start_timezone_offset)
            ).replace(tzinfo=None)
            last_day = local_now.date() + timedelta(days=6)
            if (
                start_local < local_now
                or start_local.date() > last_day
                or end_local <= start_local
                or end_local.date() > last_day
            ):
                raise ValueError

            start_utc = start_local.replace(
                tzinfo=timezone(
                    timedelta(minutes=-start_timezone_offset)
                )
            ).astimezone(timezone.utc)
            end_utc = end_local.replace(
                tzinfo=timezone(
                    timedelta(minutes=-end_timezone_offset)
                )
            ).astimezone(timezone.utc)

            availability = service_module.Availability(
                start_local.strftime("%A"),
                start_utc,
                end_utc,
                room.roomId,
            )
        except (TypeError, ValueError):
            response, status = render_room(
                room,
                "Enter a valid time range within the next seven days.",
                400,
            )
            return response, status

        service.saveAvailability(session["userID"], availability)
        return redirect(
            url_for("shared_calendar", room_code=room.roomCode)
        )

    return app


if __name__ == "__main__":
    create_app().run()
