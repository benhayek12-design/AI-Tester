---
title: Decisions and action items from a meeting
description: "a meeting transcript into decisions and owned action items"
difficulty: medium
scoring:
  - method: judge
    weight: 0.8
    rubric: stages/03_score/02_judge/references/rubrics/summarization.md
  - method: text_rules
    weight: 0.2
    must_include: [Priya, Marcus, Sofia, "12 June"]
---
# Decisions and action items from a meeting

Pulling structure out of talk: who agreed what, who owns which task, by when. One proposed task was dropped.

## Prompt
From this meeting transcript, list (a) the decisions made and (b) the action items, each with its owner and due date. Leave out anything that was discussed but not agreed. Use short bullet points under two headings, "Decisions" and "Action items".

```
Priya: Okay, launch planning for the Atlas app. Marcus, where are we on the beta?
Marcus: Crash rate is down to 0.4 percent. I think we're ready to go wider.
Priya: Good. Then we launch publicly on 24 June. Everyone fine with that?
Sofia: Fine by me, as long as the store listing is approved in time.
Marcus: Agreed.
Priya: Decided then. Sofia, can you submit the store listing?
Sofia: Yes, I'll have it submitted by 12 June.
Marcus: Should we also do a launch event? Maybe a live stream?
Priya: Let's not. Budget's tight; we'll revisit after launch.
Priya: Marcus, I need the final crash report before we commit.
Marcus: You'll have it by 10 June.
Sofia: What about pricing? Free with in-app purchases or a one-off fee?
Priya: Free with in-app purchases. We agreed that last quarter; let's keep it.
Priya: I'll write the press release myself, by 17 June. Thanks, everyone.
```

## Judge notes
Decisions: public launch on 24 June; pricing stays free with in-app purchases; no launch event or live stream for now (revisit after launch). Action items: Sofia submits the store listing by 12 June; Marcus delivers the final crash report by 10 June; Priya writes the press release by 17 June. The live stream is NOT an action item: an answer that lists it as one is wrong on accuracy. Owners and dates must match exactly.

## Reference answer
**Decisions**
- Public launch of the Atlas app on 24 June.
- Pricing stays free with in-app purchases.
- No launch event or live stream for now; revisit after launch.

**Action items**
- Marcus: final crash report, by 10 June.
- Sofia: submit the store listing, by 12 June.
- Priya: write the press release, by 17 June.
