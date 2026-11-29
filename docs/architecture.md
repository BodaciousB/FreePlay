# FreePlay - System Architecture

## 1. Overview

FreePlay helps players find the best time to play games together
based on their availability.

The system allows players to join shared calendars, enter their
available times, and view the best time when the most players
are available.

System administrators can also view detected system errors.

This document is based on Assignment 3 (System Design) and
the requirements and UML models from Assignments 1 and 2.

Related documents:
- docs/srs.md
- docs/uml/class-diagram.md

## 2. Architecture Decision

### 2.1 Client-Server Architecture

We chose client-server architecture because players use
different devices to access the same shared calendar and
enter their available times.

This supports FR-1 and FR-2.

### 2.2 Layered Architecture

We chose layered architecture because the system needs to
calculate the best time for players and display the result.

The UI, matching logic, and data storage are separated into
different components.

This supports FR-3 and FR-4.

### 2.3 Rejected Architecture

We considered pipe-and-filter architecture but decided
against it.

A one-way processing flow is not a good fit for our system
because players need to return to their shared calendars
and change their available times.

### 2.4 Architecture Risk

The biggest risk is the application server going down.

If the server stops working, players may not be able to
access their shared calendars.

Our design includes a backup application server so that
players can continue using the system if the main
application server fails.

The backup server is part of the planned system design,
not a confirmed feature of the working prototype.

## 3. Architecture Diagram

The system has four main layers:

1. User Interface Layer
2. Service Layer
3. Repository Layer
4. Database Layer

```mermaid
flowchart TD
    UI[FreeplayUI]
    CS[CalendarService]
    MS[MatchingService]
    SM[SystemMonitoring]
    CR[CalendarRepository]
    DB[Database]

    UI --> CS
    UI --> MS
    UI --> SM
    CS --> MS
    CS --> CR
    MS --> CR
    SM --> CR
    CR --> DB
```

An arrow means that one component can use or call another
component.

## 4. Component Responsibilities

| Component | Responsibility | A2 Classes It Owns | Owner |
| --- | --- | --- | --- |
| FreeplayUI | Lets players manage their availability and view the best time, and lets admins view system errors. | None | Lan-Jen |
| CalendarService | Manages users, shared rooms, and their available times. | User, Room, Availability | Lan-Jen |
| MatchingService | Coordinates the matching process and provides the best time to play. | MatchResult | Brody |
| SystemMonitoring | Detects system errors for admins to view. | SystemMonitor | Brody |
| CalendarRepository | Reads and saves calendar and player data. | None | Brody |
| Database | Stores the system data. | None | Lan-Jen |

Database is included in the architecture diagram and
development view in Assignment 3.

It does not own any domain classes from Assignment 2.

### 4.1 FreeplayUI

Owner: Lan-Jen

Responsibilities:
- Allow players to interact with shared calendars.
- Allow players to enter and manage their available times.
- Display the best time to play.
- Display the number of available players.
- Display players who have not entered their availability.
- Allow administrators to view detected system errors.

Dependencies:
- CalendarService
- MatchingService
- SystemMonitoring

FreeplayUI should not directly access CalendarRepository
or Database.

### 4.2 CalendarService

Owner: Lan-Jen

Responsibilities:
- Manage users.
- Manage shared rooms.
- Manage room membership.
- Manage player availability.
- Manage user time zones.
- Request the matching process when needed.
- Identify players who have not entered their availability.

Domain classes:
- User
- Room
- Availability

Dependencies:
- MatchingService
- CalendarRepository

CalendarService should not directly access Database.

### 4.3 MatchingService

Owner: Brody

Responsibilities:
- Compare the available times entered by players.
- Find the time when the most players are available.
- Provide the matching result.
- Provide the number of available players.

Domain class:
- MatchResult

Dependency:
- CalendarRepository

The matching logic belongs to MatchingService, not
FreeplayUI or CalendarService.

### 4.4 SystemMonitoring

Owner: Brody

Responsibilities:
- Detect system errors.
- Provide detected errors for administrators to view.
- Check whether system errors exist.

Domain class:
- SystemMonitor

Dependency:
- CalendarRepository

### 4.5 CalendarRepository

Owner: Brody

Responsibilities:
- Read calendar and player data.
- Save calendar and player data.
- Provide stored data to the service components.
- Communicate with Database.

Dependency:
- Database

CalendarRepository is the only component outside Database
that directly communicates with Database.

The current implementation proposes this repository interface:

- `readCalendar()`: return all stored rooms with their players and
  room-specific availability.
- `readPlayer(userID)`: return one player with their availability, or
  `None` when the player does not exist.
- `saveCalendar(calendar)`: insert or update a room and save its players.
- `savePlayer(player, roomId)`: save a player's membership and replace
  their availability for that room.

The team should confirm these method names and parameters before
other components depend on the complete interface.

### 4.6 Database

Owner: Lan-Jen

Responsibilities:
- Store user data.
- Store shared room data.
- Store room membership data.
- Store player availability data.

Database must support users joining multiple rooms and
having different availability in each room.

The exact database schema needs to be confirmed by
the team.

## 5. Component Dependencies

The following dependencies are based on the development
view in Assignment 3.

| Component | Can Use |
| --- | --- |
| FreeplayUI | CalendarService, MatchingService, SystemMonitoring |
| CalendarService | MatchingService, CalendarRepository |
| MatchingService | CalendarRepository |
| SystemMonitoring | CalendarRepository |
| CalendarRepository | Database |
| Database | None |

Dependency rules:

- FreeplayUI only calls the service components.
- CalendarService can call MatchingService and
  CalendarRepository.
- MatchingService only calls CalendarRepository.
- SystemMonitoring only calls CalendarRepository.
- Only CalendarRepository directly communicates
  with Database.
- Lower layers should not depend on higher layers.
- Do not put SQL queries in FreeplayUI or the service
  components.
- Do not put matching logic in FreeplayUI or Database.
- Do not add new component dependencies without
  discussing them with the team.

## 6. Four Architecture Views

### 6.1 Logical View

The logical view shows the domain classes and the
components that own them.

```mermaid
flowchart LR
    subgraph CS[CalendarService]
        U[User]
        R[Room]
        A[Availability]
    end

    subgraph MS[MatchingService]
        MR[MatchResult]
    end

    subgraph SM[SystemMonitoring]
        M[SystemMonitor]
    end

    U --- R
    U --- A
    R --- A
    R --- MR
```

| Component | Domain Classes |
| --- | --- |
| CalendarService | User, Room, Availability |
| MatchingService | MatchResult |
| SystemMonitoring | SystemMonitor |
| FreeplayUI | None |
| CalendarRepository | None |
| Database | None |

The diagram above shows class ownership and relationships.

See docs/uml/class-diagram.md for the full class
attributes, methods, relationships, and multiplicities.

### 6.2 Process View

The process view is based on the main use case from
Assignment 1 and the sequence diagram from Assignments
2 and 3.

Use case: View Best Time to Play

Actor: Player

Objects:

| Object | Class | Component |
| --- | --- | --- |
| u | User | CalendarService |
| r | Room | CalendarService |
| a | Availability | CalendarService |
| mr | MatchResult | MatchingService |

Main flow:

1. The player opens the shared calendar.
2. The player chooses to view the best time to play.
3. The system checks the players' availability.
4. The system compares the available times.
5. The system finds the time when the most players
   are available.
6. The system displays the best time and the number
   of available players.

Related methods:
- User.getAvailability()
- Room.calculateBestTime()
- MatchResult.getBestTime()
- MatchResult.getAvailablePlayerCount()

Alternative flow:

If some players have not entered their availability:

1. The system calculates the best time using the
   available information.
2. The system identifies the missing players using
   Room.getPlayersWithoutAvailability().
3. The system displays the best time and the missing
   players.

If no availability exists:

- The system displays no best time.

#### Component-Level Process

The following is an implementation guide based on
the architecture dependencies and the main use case.

```mermaid
sequenceDiagram
    actor Player
    participant UI as FreeplayUI
    participant CS as CalendarService
    participant MS as MatchingService
    participant CR as CalendarRepository
    participant DB as Database

    Player->>UI: View best time
    UI->>CS: Request best time
    CS->>MS: Request matching
    MS->>CR: Request room availability
    CR->>DB: Read availability
    DB-->>CR: Stored data
    CR-->>MS: Availability data

    alt Availability exists
        MS->>MS: Calculate best time
        MS-->>CS: MatchResult
        CS->>CR: Request room members and availability
        CR->>DB: Read room data
        DB-->>CR: Stored data
        CR-->>CS: Room data
        CS-->>UI: Result and missing players
        UI-->>Player: Display best time and missing players
    else No availability exists
        MS-->>CS: No result
        CS-->>UI: No result
        UI-->>Player: Display no best time
    end
```

The component-level messages describe responsibilities,
not confirmed Python method names.

The original UML method names must be preserved unless
the team agrees to change them.

### 6.3 Development View

The development view shows the component folders
and their owners.

Planned component structure from Assignment 3:

```text
FreePlay/
├── FreeplayUI/          # Lan-Jen
├── CalendarService/     # Lan-Jen
├── MatchingService/     # Brody
├── SystemMonitoring/    # Brody
├── CalendarRepository/  # Brody
└── Database/            # Lan-Jen
```

Folder dependencies:

- FreeplayUI -> CalendarService, MatchingService,
  SystemMonitoring
- CalendarService -> MatchingService, CalendarRepository
- MatchingService -> CalendarRepository
- SystemMonitoring -> CalendarRepository
- CalendarRepository -> Database

Repository documentation:

```text
.github/
└── copilot-instructions.md

docs/
├── srs.md
├── architecture.md
└── uml/
    └── class-diagram.md
```

The documentation folders are added for implementation
and AI development support.

Follow the existing repository folder structure.

Do not rename or move existing component folders
without discussing it with the team.

### 6.4 Physical View

The physical view describes the planned deployment
from Assignment 3.

The system includes:

- Player's Device
- Admin's Device
- Application Server
- Backup App Server
- Database Server

```mermaid
flowchart TD
    P["Player's Device<br/>Web Browser"]
    A["Admin's Device<br/>Web Browser"]

    subgraph AS[Application Server]
        AS1[FreeplayUI]
        AS2[CalendarService]
        AS3[MatchingService]
        AS4[SystemMonitoring]
        AS5[CalendarRepository]
    end

    subgraph BS[Backup App Server]
        BS1[FreeplayUI]
        BS2[CalendarService]
        BS3[MatchingService]
        BS4[SystemMonitoring]
        BS5[CalendarRepository]
    end

    subgraph DS[Database Server]
        DB[FreePlay Database]
    end

    P -->|HTTPS| AS
    A -->|HTTPS| AS
    AS -. Failover .-> BS
    AS5 -->|SQL| DB
    BS5 -->|SQL| DB
```

Both players and administrators access the system
through a web browser.

The main application server runs the UI, services,
and repository.

The backup application server runs the same components
and connects to the same database.

If the main application server fails, the planned
system redirects users to the backup server.

This is the planned deployment architecture.

The working prototype deployment may be simpler.
The actual deployment setup needs team confirmation.

## 7. Design Decisions from Assignment 2

### 7.1 Upcoming Week

The system finds the best time to play for the upcoming
week to make planning easier for players.

The exact start and end of the upcoming week need
to be confirmed.

### 7.2 Time Zone Support

Players may live in different countries.

- The system uses UTC to compare availability.
- Results are displayed in the player's local time.
- The User class stores the user's time zone.

The exact time zone conversion method needs to be
confirmed.

### 7.3 Room-Specific Availability

Users can join multiple rooms.

Users can enter different available times for each room
because they may play with different groups of friends.

Availability in one room should not automatically
be used in another room.

Each Availability entry belongs to one User and
one Room.

### 7.4 Best Time

The best time is the time when the most players
are available.

Not every player needs to be available at the same time.

The system compares the availability entered by
players in the shared room.

### 7.5 Missing Availability

If some players have not entered their availability,
the system still calculates the best time using
the available information.

The system also displays which players have not
entered their availability.

If no availability exists, no best time is displayed.

## 8. Non-Functional Requirements

### 8.1 NFR-1: Performance

Requirement:

The system shall update and show best time within
4 seconds of last user input.

Related components:
- FreeplayUI
- MatchingService

FreeplayUI handles the user inputs and requests the
matching process.

MatchingService performs the calculations needed
to find the best time.

Planned test from Assignment 3:

- Send 50 requests to MatchingService.
- Measure the response time of each request.
- At least 90% of the requests should respond
  in under 4 seconds.

This is the component-level performance test
planned in Assignment 3.

An additional end-to-end test is needed to check
the full requirement from user input to displaying
the best time.

### 8.2 NFR-2: Availability

Requirement:

The system shall be available to users 99% of the time,
where users will have access to their calendar data daily.

Related architecture decision:
- Main application server
- Backup application server

The backup application server is intended to reduce
downtime if the main application server fails.

The 99% availability target has not been verified.

### 8.3 NFR-3: Usability

Requirement:

The system shall allow new users to create an account
and begin entering their available times within
2 minutes.

Related components:
- FreeplayUI
- CalendarService

The account creation and availability input process
should be simple and easy to use.

The test procedure needs to be confirmed.

## 9. Requirements Traceability

Based on the extended traceability table in
Assignment 3.

| Functional Requirement | Use Case | Classes | Components | Diagrams |
| --- | --- | --- | --- | --- |
| FR-1: Allow players to invite or add others to a shared calendar. | Add Players to Shared Calendar | User, Room | CalendarService | Use Case, Class, Logical |
| FR-2: Allow players to enter their available times. | Enter Available Time | User, Availability, Room | CalendarService | Use Case, Class, Logical |
| FR-3: Calculate the best time based on the most available players. | Calculate Best Time | Room, MatchResult | CalendarService, MatchingService | Use Case, Class, Sequence, Activity, Logical, Process |
| FR-4: Display the best time for players to play together. | View Best Time to Play | MatchResult, Room | MatchingService, FreeplayUI | Use Case, Class, Sequence, Activity, Logical, Process |
| FR-5: Allow administrators to view detected system errors. | View System Errors | SystemMonitor | SystemMonitoring, FreeplayUI | Use Case, Class, Logical |

The Code column will be added in Assignment 4.

The Test column will be added in Assignment 5.

See docs/srs.md for the full functional and
non-functional requirements.

## 10. Implementation Guidelines

- Use Python 3.
- Follow PEP 8 where possible.
- Keep the original class, method, and attribute names
  from the UML class diagram.
- Keep the code simple and readable.
- Follow the component responsibilities and dependencies.
- Keep UI, service logic, repository logic, and database
  storage separate.
- Use unittest for testing.
- Use parameterized SQL queries.
- Ask before adding new external packages.
- Do not add new classes, methods, or dependencies
  without discussing the design when needed.
- Do not commit directly to main.
- Use one feature branch per use case.
- Review and test code before committing.
- Disclose AI use in the pull request.

See .github/copilot-instructions.md for project rules.

## 11. Working Prototype

The main use case for the working prototype is:

View Best Time to Play

The prototype needs enough functionality to support
the main use case.

Expected workflow:

1. A player accesses the system.
2. Players join a shared room.
3. Players enter their available times.
4. The system stores their availability.
5. The system calculates the best time to play.
6. The system displays the matching result.
7. The system displays any players who have not
   entered their availability.

Proposed prototype technologies:

- Python 3
- Flask for the web application
- SQLite for data storage
- HTML and CSS for the user interface
- unittest for testing

Proposed prototype features:

- Simple username login.
- Create or join a room using a room code.
- Enter available times.
- View the best time to play.

The technologies and simplified login process are
prototype proposals, not confirmed decisions from
Assignment 3.

Confirm them with the team before implementation.

The prototype should follow the existing component
architecture and should not change the original
requirements without team agreement.

## 12. Open Questions

The following details are not fully specified in
Assignments 1, 2, and 3.

### 12.1 Technology

- Confirm Flask as the web framework.
- Confirm SQLite as the database.
- Confirm any additional packages needed.

### 12.2 Database

- Confirm database table names.
- Confirm primary keys and foreign keys.
- Confirm how room membership is stored.
- Confirm how room-specific availability is stored.
- Confirm how system errors are stored, if needed.

### 12.3 Repository Interface

- Confirm the proposed method parameters and return types described in
  section 4.5.
- Confirm how services request and save data.
- Confirm how Database provides access to stored data.

### 12.4 Service Integration

- Confirm how CalendarService calls MatchingService.
- Confirm the input required by MatchingService.
- Confirm how MatchResult is returned.
- Confirm how missing availability is handled.
- Confirm how no matching result is represented.

### 12.5 Matching Rules

- Confirm the exact upcoming week date range.
- Confirm how time zones are converted.

### 12.6 User Access

- Confirm how players log in.
- Confirm how players create or join rooms.
- Confirm how administrators access system errors.
- Confirm how player and administrator access
  are separated.

### 12.7 Deployment

- Confirm how the working prototype will run.
- Confirm whether the prototype uses one local server.
- Confirm which parts of the planned deployment
  are included in the prototype.

Do not make major design changes without discussing
them with the team.

See docs/uml/class-diagram.md for additional open
questions related to the domain classes.