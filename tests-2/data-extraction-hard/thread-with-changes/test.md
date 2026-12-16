---
title: A meeting thread that keeps changing
description: the final state after reschedules, a room swap and a substitute attendee
difficulty: hard
scoring:
- method: json_match
  weight: 1
  expected:
    meeting: Q1 vendor review
    date: '2026-02-20'
    time: '10:30'
    room: 2A
    attendees:
    - Ana Duarte
    - Lena Fischer
    - Priya Raman
    - Tom Okafor
    action_items:
    - owner: Ana Duarte
      item: supplier list
      due: '2026-02-16'
    - owner: Tom Okafor
      item: scoring sheet
      due: '2026-02-17'
    - owner: Lena Fischer
      item: renewal quotes
      due: '2026-02-18'
  unordered_lists: true
  sort_lists_by: owner
---
# A meeting thread that keeps changing

Every early fact is overridden later: date, time, room and one attendee. Only the final state counts.

## Prompt
Here is an email thread. Extract the meeting's final, agreed state as JSON with exactly these keys:
`meeting` (its title), `date` (YYYY-MM-DD), `time` (24-hour HH:MM), `room` (just the room code, e.g. `4B`),
`attendees` (the people actually attending, as full names), and `action_items`: a list of objects with `owner`
(full name), `item` (one of `supplier list`, `scoring sheet`, `renewal quotes`) and `due` (YYYY-MM-DD).

```
From: Priya Raman · Mon 9 Feb 2026, 09:12
Subject: Q1 vendor review
Team, let's hold the Q1 vendor review on Thursday 19 February at 14:00 in Room 4B.
Invited: Priya Raman, Tom Okafor, Lena Fischer, Marco Bianchi.

From: Tom Okafor · Mon 9 Feb 2026, 11:40
I can't do Thursday afternoon. Could we move it to Friday 20 Feb, same time?

From: Priya Raman · Mon 9 Feb 2026, 15:03
Moved to Friday 20 February, but at 10:30, because 4B is booked at 14:00. We'll use Room 2A.
Lena, please bring the renewal quotes by Wednesday 18 Feb. Tom will draft the scoring sheet by the 17th.

From: Marco Bianchi · Tue 10 Feb 2026, 08:55
I'm on leave that week, so count me out. Ana Duarte from procurement will join in my place.
Ana, the supplier list is due Monday the 16th. Can you own it?

From: Ana Duarte · Tue 10 Feb 2026, 09:20
Yes, I'll send the supplier list by Monday 16 Feb.
```

Reply with the JSON only.

## Reference answer
```json
{
  "meeting": "Q1 vendor review",
  "date": "2026-02-20",
  "time": "10:30",
  "room": "2A",
  "attendees": [
    "Ana Duarte",
    "Lena Fischer",
    "Priya Raman",
    "Tom Okafor"
  ],
  "action_items": [
    {
      "owner": "Ana Duarte",
      "item": "supplier list",
      "due": "2026-02-16"
    },
    {
      "owner": "Tom Okafor",
      "item": "scoring sheet",
      "due": "2026-02-17"
    },
    {
      "owner": "Lena Fischer",
      "item": "renewal quotes",
      "due": "2026-02-18"
    }
  ]
}
```
