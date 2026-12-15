---
title: Meeting details from an email thread
description: "an email thread that reschedules a meeting"
difficulty: medium
scoring:
  - method: json_match
    weight: 1
    unordered_lists: true
    expected:
      title: "Q2 budget review"
      date: "2026-05-07"
      start_time: "14:30"
      duration_minutes: 45
      timezone: "Europe/London"
      location: "Room 4B"
      organizer: "Priya Natarajan"
      attendees: ["Priya Natarajan", "Marcus Bell", "Sofia Grant", "Tomás Ruiz"]
---
# Meeting details from an email thread

The final facts are spread across replies that change earlier ones: only the latest version counts.

## Prompt
Read this email thread and extract the FINAL agreed meeting details as JSON with exactly these keys: `title`, `date` (YYYY-MM-DD), `start_time` (24-hour HH:MM), `duration_minutes` (number), `timezone` (IANA name, e.g. America/New_York), `location`, `organizer` (full name), `attendees` (list of full names of everyone attending, organizer included).

```
From: Priya Natarajan
To: Marcus Bell, Sofia Grant, Dan Okafor
Date: Mon 27 Apr 2026
Subject: Q2 budget review

Hi all, let's do the Q2 budget review on Wednesday 6 May at 2pm London time, one hour, in Room 2A.

---
From: Dan Okafor
I'm on leave that week, so count me out. Tomás Ruiz from finance will cover for me.

---
From: Marcus Bell
Wednesday clashes with the board call. Could we do Thursday instead?

---
From: Priya Natarajan
Fine: Thursday 7 May, same time but start half an hour later, and let's keep it to 45 minutes.
2A is booked, so we'll use Room 4B. Tomás, you're in.
```

Reply with only the JSON, in one ```json block.

## Reference answer
````text
```json
{
  "title": "Q2 budget review",
  "date": "2026-05-07",
  "start_time": "14:30",
  "duration_minutes": 45,
  "timezone": "Europe/London",
  "location": "Room 4B",
  "organizer": "Priya Natarajan",
  "attendees": ["Priya Natarajan", "Marcus Bell", "Sofia Grant", "Tomás Ruiz"]
}
```
````
