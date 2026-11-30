import os

from flask import (
    Flask,
    abort,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


def create_app(calendar_service=None, secret_key=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = (
        secret_key or os.environ.get("FREEPLAY_SECRET_KEY")
    )

    @app.route("/", methods=["GET", "POST"])
    def home():
        if request.method == "POST":
            userName = request.form.get("username", "").strip()

            if not userName:
                return render_template(
                    "login.html",
                    error_message="Please enter a username.",
                ), 400

            if calendar_service is None:
                return render_template(
                    "login.html",
                    error_message="Calendar service is not configured.",
                ), 503

            if not app.config["SECRET_KEY"]:
                return render_template(
                    "login.html",
                    error_message="The session secret key is not configured.",
                ), 503

            user = calendar_service.getOrCreateUser(userName)
            session.clear()
            session["userID"] = user.userID
            session["userName"] = user.userName
            return redirect(url_for("rooms"))

        return render_template("login.html")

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

        if calendar_service is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Calendar service is not configured.",
            ), 503

        room = calendar_service.createRoom(session["userID"], roomName)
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

        if calendar_service is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Calendar service is not configured.",
            ), 503

        room = calendar_service.joinRoom(session["userID"], roomCode)
        if room is None:
            return render_template(
                "rooms.html",
                userName=session["userName"],
                error_message="Room code not found.",
            ), 404

        return redirect(
            url_for("shared_calendar", room_code=room.roomCode)
        )

    @app.route("/rooms/<room_code>")
    def shared_calendar(room_code):
        if "userID" not in session or "userName" not in session:
            return redirect(url_for("home"))

        if calendar_service is None:
            abort(503, description="Calendar service is not configured.")

        room = calendar_service.getRoomForMember(
            session["userID"],
            room_code,
        )
        if room is None:
            abort(404)

        return render_template(
            "shared_calendar.html",
            roomName=room.roomName,
            roomCode=room.roomCode,
        )

    return app


if __name__ == "__main__":
    create_app().run()
