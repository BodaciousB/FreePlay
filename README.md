# FreePlay

FreePlay helps players find the best time to play together based on their availability.

## Requirements

- Python 3.11
- Git
- pip


## How to Run

Clone the repository:

```sh
git clone https://github.com/BodaciousB/FreePlay.git
cd FreePlay
```

### Mac / Linux

Run these commands in the terminal:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export FREEPLAY_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python -m flask --app 'FreePlayUI/FreePlayUI.py:create_app' run
```

### Windows

Run these commands in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FREEPLAY_SECRET_KEY = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python.exe -m flask --app "FreePlayUI/FreePlayUI.py:create_app" run
```

Open http://127.0.0.1:5000 in your browser.

Keep the terminal open while using the website. Do not share or commit the secret key.


## View Best Time to Play

1. Log in as Alex and create a room.
2. Copy the room code.
3. Enter an available time from 6 PM to 9 PM.
4. Log out and log in as Sam.
5. Join the same room using the room code.
6. Enter an available time from 7 PM to 10 PM on the same day.
7. The system shows 7 PM to 9 PM as the best time for two players.
8. Log out and log in as Ben.
9. Join the same room without entering any availability.
10. The system still shows the best time and lists Ben as missing availability.

Use a date within the next seven days.

## Run Tests

Run these commands from the project folder:

```sh
PYTHONPATH=. python "Calendar Service/test_CalendarService.py"
python CalendarRepository/test_CalendarRepository.py
python -m unittest Database.test_Database
python "Matching Service/test_MatchingService.py"
python -m unittest FreePlayUI.test_FreePlayUI
```
