import os

from flask import Flask, redirect, render_template, request, session, url_for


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

        return render_template("rooms.html", userName=session["userName"])

    return app


if __name__ == "__main__":
    create_app().run()
