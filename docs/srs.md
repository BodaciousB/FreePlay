# FreePlay - Software Requirements Specification (SRS)

- Project name: FreePlay
- Team name: PlayMates
- Team members: Brody Garcia, LanJen Hsieh
- Course: CS 2450-02
- Version: 0.1
- Date: 9/24/2026

## 1. Preface

Intended readers: Instructor, team members, and future developers of the system.

### Version History

| Version | Date | Authors | Changes |
| --- | --- | --- | --- |
| 0.1 | 9/24/2026 | Brody Garcia, LanJen Hsieh | First draft |

## 2. Introduction

### 2.1 Project Proposal

#### Problem Statement

People who enjoy playing games with friends may have different schedules, so it's difficult to find a time when everyone is available. They may often need to ask each other when they are free before finding a time that works for everyone.

#### Target Users

People who regularly play games with friends and need to coordinate a time to play together.

#### In Scope

- This system is based on a shared calendar where users can add their friends to it.
- Users and their friends will then input dates when they have free time into the calendar.
- The system will then show users dates where the most players can play games together.

#### Out of Scope

- The system will not allow users to play games directly through the system.
- The system will not track a user's entire personal schedule or all of their free time. Users will only enter the times they are willing to play with friends.

### 2.2 Stakeholder Analysis

#### Group 1: Players (End Users)

Players may have different schedules, so it's difficult to find time to play together. Some players may also want to keep their free time private instead of sharing all of their availability.

Elicitation method: Interview / observation.

#### Group 2: System Administrators (System Managers)

System administrators need tools to manage user accounts, handle system problems, and make sure the system continues to work properly.

Elicitation method: Observation.

## 3. Glossary

- Availability: The times when a user is willing to play games with friends.
- Best time: The time when the largest number of selected users are available to play.

## 4. User Requirements

### 4.1 User Stories

#### US-1

As a player, I want to choose and share the times I am available to play, so that my friends can know when I am willing to play games with them.

Stakeholder: Players (End Users).

Acceptance Criteria:

- AC1: Given that a player is logged in, when they share an available time, then their friends can see that time.

#### US-2

As a player, I want to see when the most players are available, so that we can easily find time to play together.

Stakeholder: Players (End Users).

Acceptance Criteria:

- AC1: Given that players have shared their available times, when a player checks the group availability, then the system shows the times when the most players are available.

#### US-3

As a system administrator, I want to check for system errors, so that I can help keep the system working properly.

Stakeholder: System Administrators (System Managers).

Acceptance Criteria:

- AC1: Given that the administrator is logged in, when the administrator checks the system for errors, then the system should display any detected errors.

### 4.2 Use Case

- Use case name: View Best Time to Play
- Expands user story: US-2
- Actor: Player

#### Preconditions

- Player must have at least one other person they want to play with.
- Player must be logged in and have a shared calendar with the other players.
- At least one player must have entered their available times.

#### Main Flow

1. Player opens the shared calendar.
2. Player chooses to view the best time to play.
3. The system compares the available times entered by the players.
4. The system finds the time when the most players are available.
5. The system displays the best time to the player.

#### Alternative / Exception Flow

- A1: At step 3, if some players have not entered their available times, then the system calculates the best time using the available information and displays which players have not entered their times.

#### Postconditions

Success ending:
- Player can see the best time when the most players are available.

Failure ending:
- If no availability information has been entered, no best time is displayed.

## 5. System Architecture

Not specified in Assignment 1.

See docs/architecture.md for the system architecture.

## 6. System Requirements Specification

### 6.1 Functional Requirements

| ID | Requirement | From Story |
| --- | --- | --- |
| FR-1 | The system shall allow users to invite/add other users to a shared calendar. | US-1 |
| FR-2 | The system shall allow users to input dates when they have free time into the shared calendar. | US-1 |
| FR-3 | The system shall take the user inputs and calculate the best time, where the most users have overlapping free time. | US-2 |
| FR-4 | When showing availability to users, the system shall show the best time when the most users are available. | US-2 |
| FR-5 | The system shall allow system administrators to view detected system errors. | US-3 |

### 6.2 Non-Functional Requirements

| ID | Requirement | Type |
| --- | --- | --- |
| NFR-1 | The system shall update and show best time within 4 seconds of last user input. | Product |
| NFR-2 | The system shall be available to users 99% of the time, where users will have access to their calendar data daily. | Product |
| NFR-3 | The system shall allow new users to create an account and begin entering their available times within 2 minutes. | Product |

## 7. System Models

See docs/uml/ for UML diagrams.

## 8. System Evolution

Not specified in Assignment 1.

## 9. Appendices

### Appendix A - Open Questions

Not specified in Assignment 1.

### Appendix B - Changes from Assignment 2

- The system finds the best time to play for the upcoming week
  to make planning easier for players.
- The system uses UTC to compare availability and displays
  the results in the player's local time.
- Users can enter different available times for each room
  because they may play with different groups of friends.