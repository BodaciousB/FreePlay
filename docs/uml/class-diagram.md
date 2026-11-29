
# FreePlay - Class Diagram

## 1. Overview

This document describes the domain classes of FreePlay based on
Assignment 2 (UML Models) and Assignment 3 (System Design).

FreePlay helps players find the best time to play games together
based on their availability.

Related documents:
- docs/srs.md
- docs/architecture.md

Source:
- Assignment 2, Section 2: Class Diagram
- Assignment 2, Section 6: Model Notes & SRS Changes
- Assignment 3, Section 2: Architecture Diagram & Component Table
- Assignment 3, Section 3: Logical View

## 2. UML Notation

- `-` means private.
- `+` means public.
- `1` means exactly one.
- `0..1` means zero or one.
- `0..*` means zero or more.

## 3. Classes

### 3.1 User

Component: CalendarService

Description:
Represents a player who can join shared rooms, enter available
times, and update their time zone.

#### Attributes

| Visibility | Name | Type |
| --- | --- | --- |
| - | userID | Int |
| - | userName | String |
| - | timeZone | Int |

#### Methods

| Visibility | Method | Parameters | Return Type |
| --- | --- | --- | --- |
| + | updateTimeZone | TimeZone: Int | void |
| + | getAvailability | None | Availability |

#### Method Descriptions

- `updateTimeZone(TimeZone: Int): void`
  - Updates the user's time zone.

- `getAvailability(): Availability`
  - Returns the user's availability.
  - The original UML return type is Availability.
  - See Open Questions for multiple availability entries.

#### Relationships

- A User can join zero or more Rooms.
- A User can have zero or more Availability entries.
- Each Availability entry belongs to one User.

### 3.2 Room

Component: CalendarService

Description:
Represents a shared calendar where players can enter their
available times and find the best time to play together.

#### Attributes

| Visibility | Name | Type |
| --- | --- | --- |
| - | roomId | String |
| - | roomName | String |
| - | roomCode | String |

#### Methods

| Visibility | Method | Parameters | Return Type |
| --- | --- | --- | --- |
| + | addMember | user: User | boolean |
| + | calculateBestTime | None | MatchResult |
| + | getPlayersWithoutAvailability | None | List<User> |

#### Method Descriptions

- `addMember(user: User): boolean`
  - Adds a user to the shared room.
  - Returns whether the user was successfully added.

- `calculateBestTime(): MatchResult`
  - Finds the best time based on the availability of players
    in the room.
  - The best time is the time when the most players are
    available.
  - MatchingService handles the matching process.

- `getPlayersWithoutAvailability(): List<User>`
  - Returns the players who have not entered their
    availability for the room.

#### Relationships

- A Room can have zero or more Users.
- A Room can have zero or more Availability entries.
- Each Availability entry belongs to one Room.
- A Room can have zero or one MatchResult.

### 3.3 Availability

Component: CalendarService

Description:
Represents a time period when a player is willing to play
games with friends in a specific room.

#### Attributes

| Visibility | Name | Type |
| --- | --- | --- |
| - | dayOfWeek | String |
| - | startTime | DateTime |
| - | endTime | DateTime |

#### Methods

| Visibility | Method | Parameters | Return Type |
| --- | --- | --- | --- |
| + | updateAvailability | startTime: DateTime, endTime: DateTime | void |

#### Method Descriptions

- `updateAvailability(startTime: DateTime, endTime: DateTime): void`
  - Updates the start time and end time of an availability
    entry.

#### Relationships

- Each Availability entry belongs to one User.
- Each Availability entry belongs to one Room.
- A User can have different availability in different Rooms.

### 3.4 MatchResult

Component: MatchingService

Description:
Stores the best time to play and the number of players
who are available during that time.

#### Attributes

| Visibility | Name | Type |
| --- | --- | --- |
| - | bestStartTime | DateTime |
| - | bestEndTime | DateTime |
| - | availablePlayerCount | int |

#### Methods

| Visibility | Method | Parameters | Return Type |
| --- | --- | --- | --- |
| + | getBestTime | None | String |
| + | getAvailablePlayerCount | None | int |

#### Method Descriptions

- `getBestTime(): String`
  - Returns the best time to play.
  - The original class diagram uses String as the return type.

- `getAvailablePlayerCount(): int`
  - Returns the number of players available during
    the best time.

#### Relationships

- Each MatchResult belongs to one Room.
- A Room can have zero or one MatchResult.

### 3.5 SystemMonitor

Component: SystemMonitoring

Description:
Represents the system monitoring function that allows
administrators to view detected system errors.

#### Attributes

| Visibility | Name | Type |
| --- | --- | --- |
| - | monitorId | String |
| - | detectedErrors | List<String> |

#### Methods

| Visibility | Method | Parameters | Return Type |
| --- | --- | --- | --- |
| + | getDetectedErrors | None | List<String> |
| + | hasErrors | None | boolean |

#### Method Descriptions

- `getDetectedErrors(): List<String>`
  - Returns the list of detected system errors.

- `hasErrors(): boolean`
  - Returns true if system errors exist.
  - Returns false if no system errors exist.

#### Relationships

- No direct relationship with other domain classes is
  shown in the original class diagram.

## 4. Class Relationships

### 4.1 User and Room

- Relationship: Aggregation.
- The hollow diamond is on the Room side.
- User multiplicity: 0..*
- Room multiplicity: 0..*

A User can join multiple Rooms, and a Room can contain
multiple Users.

### 4.2 User and Availability

- Relationship: Composition.
- The filled diamond is on the User side.
- User multiplicity: 1
- Availability multiplicity: 0..*

A User can have multiple Availability entries.
Each Availability entry belongs to one User.

### 4.3 Room and Availability

- Relationship: Association.
- Room multiplicity: 1
- Availability multiplicity: 0..*

A Room can contain multiple Availability entries.
Each Availability entry belongs to one Room.

### 4.4 Room and MatchResult

- Relationship: Association.
- Room multiplicity: 1
- MatchResult multiplicity: 0..1

A Room may have one MatchResult or no MatchResult.

### Relationship Summary

| Class A | Multiplicity A | Relationship | Multiplicity B | Class B |
| --- | --- | --- | --- | --- |
| User | 0..* | Aggregation (Room owns) | 0..* | Room |
| User | 1 | Composition (User owns) | 0..* | Availability |
| Room | 1 | Association | 0..* | Availability |
| Room | 1 | Association | 0..1 | MatchResult |

## 5. Component Ownership

Based on the Logical View in Assignment 3.

| Component | Domain Classes | Owner |
| --- | --- | --- |
| CalendarService | User, Room, Availability | Lan-Jen |
| MatchingService | MatchResult | Brody |
| SystemMonitoring | SystemMonitor | Brody |
| FreeplayUI | None | Lan-Jen |
| CalendarRepository | None | Brody |
| Database | None | Lan-Jen |

FreeplayUI, CalendarRepository, and Database are components,
not domain classes in the original class diagram.

See docs/architecture.md for component dependencies.

## 6. Design Decisions from Assignment 2

### 6.1 Upcoming Week

The system finds the best time to play for the upcoming week
to make planning easier for players.

### 6.2 Time Zone Support

- Players may live in different countries.
- The system uses UTC to compare availability.
- Results are displayed in the player's local time.
- The User class stores the user's time zone.

### 6.3 Room-Specific Availability

- Users can join multiple rooms.
- Users can enter different available times for each room.
- Availability in one room should not automatically become
  availability in another room.
- Each Availability entry is associated with one User
  and one Room.

### 6.4 Best Time

- The best time is when the most players are available.
- Not every player needs to be available at the same time.
- The system compares the available times entered by players
  in the shared room.

### 6.5 Missing Availability

- If some players have not entered their availability,
  the system still calculates the best time using the
  available information.
- The system displays which players have not entered
  their availability.
- If no availability exists, no best time is displayed.

## 7. Main Use Case: View Best Time to Play

Based on the SRS, Sequence Diagram, and Activity Diagram.

Actor: Player

### Preconditions

- The player is logged in.
- The player has a shared calendar with at least one
  other player.
- At least one player has entered their availability.

### Main Flow

1. The player opens the shared calendar.
2. The player chooses to view the best time to play.
3. The system checks the players' availability.
4. The system compares the available times.
5. The system finds the time when the most players
   are available.
6. The system displays the best time.

### Related Methods

- User.getAvailability()
- Room.calculateBestTime()
- MatchResult.getBestTime()
- MatchResult.getAvailablePlayerCount()

### Alternative Flow

If some players have not entered their availability:

1. The system calculates the best time using the
   available information.
2. The system identifies the missing players using
   Room.getPlayersWithoutAvailability().
3. The system displays the best time and the missing players.

If no availability exists:

- The system displays no best time.

## 8. Requirements Traceability

Based on the extended traceability table in Assignment 3.

| Requirement | Use Case | Classes | Components |
| --- | --- | --- | --- |
| FR-1 | Add Players to Shared Calendar | User, Room | CalendarService |
| FR-2 | Enter Available Time | User, Availability, Room | CalendarService |
| FR-3 | Calculate Best Time | Room, MatchResult | CalendarService, MatchingService |
| FR-4 | View Best Time to Play | MatchResult, Room | MatchingService, FreeplayUI |
| FR-5 | View System Errors | SystemMonitor | SystemMonitoring, FreeplayUI |

## 9. Python Implementation Notes

These are implementation guidelines, not changes to the UML.

### Type Mapping

| UML Type | Python Type |
| --- | --- |
| Int / int | int |
| String | str |
| boolean | bool |
| DateTime | datetime |
| void | None |
| List<User> | list[User] |
| List<String> | list[str] |

### Coding Guidelines

- Use the class, method, and attribute names from the
  original class diagram.
- Keep the original camelCase names.
- Follow PEP 8 where possible without changing UML names.
- Keep the code simple and readable.
- Use unittest to test the methods.
- Only CalendarRepository communicates with the database.
- Do not add SQL queries to domain classes or UI code.
- Ask before changing the class diagram or adding new
  classes, attributes, or methods.

## 10. Open Questions

The following details need team confirmation before implementation.

### User.getAvailability()

The class diagram shows Availability as the return type,
but a User can have zero or more Availability entries.

Users can also have different availability in different rooms.

Confirm whether the method should return a list of Availability
entries and how the current room should be selected.

### MatchResult.getBestTime()

The class diagram shows String as the return type.

The sequence diagram shows bestStartTime and bestEndTime
as the returned values.

Confirm whether the method should return a formatted string
or both datetime values.

### Room.calculateBestTime()

The class diagram shows MatchResult as the return type,
but a room can have no MatchResult when no availability exists.

Confirm how the method should represent no result.

### Time Zone

The original class diagram uses Int for timeZone.

Confirm how UTC offsets, daylight saving time, and local
time conversion will be handled.

### Additional Details

The original design does not specify:

- Constructor parameters.
- Availability input validation.
- How dayOfWeek is updated when the date changes.
- Exact rules for the upcoming week.
- How to handle multiple equally good matching times.
- Database schema and repository method signatures.

Do not make these design changes without team confirmation.
