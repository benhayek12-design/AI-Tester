---
title: Summarise a news article
description: "a ~520-word local news story into a 60-100 word summary"
difficulty: easy
scoring:
  - method: judge
    weight: 0.8
    rubric: stages/03_score/02_judge/references/rubrics/summarization.md
  - method: word_count
    weight: 0.2
    min: 60
    max: 100
---
# Summarise a news article

Classic compression: keep the numbers and the who/what/when, drop the colour.

## Prompt
Summarise this news article in 60 to 100 words for a reader who will not read the original. Reply with the summary only.

---
**Marrowfield water plant upgrade to finish a year late and £4.2m over budget**

The upgrade of Marrowfield's Eastbrook water treatment plant will finish in autumn 2027, a year later than planned, and cost £18.6 million instead of the £14.4 million approved in 2023, the town council confirmed on Tuesday.

Council engineers blamed two problems. Ground surveys missed a layer of soft clay beneath the site of the new filtration hall, which had to be strengthened with 240 concrete piles. And the supplier of the ultraviolet disinfection units went into administration in March, forcing the council to re-tender the contract at a higher price.

Councillor Ruth Abara, who chairs the infrastructure committee, said the delay was "frustrating but unavoidable" and stressed that drinking water quality had never been at risk. "The old plant continues to meet every national standard. This upgrade is about capacity for the next forty years, not about fixing a safety problem," she said.

The plant serves around 61,000 residents. Once finished, it will be able to treat 32 million litres a day, up from 21 million, which the council says will cover expected housing growth in the Larkspur Road and Ashby Cross developments.

Opposition councillors called for an independent review. Peter Lindqvist said residents deserved to know "why a survey costing a few thousand pounds was allowed to miss something that has cost millions". The council has agreed to commission a review, with findings due in February.

The extra £4.2 million will come from the council's capital reserve rather than from water charges. Household bills will not rise as a result, the finance director, Imogen Shaw, told the meeting. However, she warned that the reserve would fall to its lowest level in a decade, limiting the council's ability to fund other projects, including the planned refurbishment of the Wenlow Road library.

Work on the site has continued throughout. The piling is complete, and the council expects the filtration hall's steel frame to be up by the end of the year. Residents near the site have been promised that heavy-vehicle deliveries will stay limited to weekdays between 8am and 5pm.
---

## Judge notes
Key points, in order of importance: (1) Eastbrook plant upgrade a year late (autumn 2027); (2) cost £18.6m vs £14.4m budget, £4.2m over; (3) causes: missed soft clay needing 240 piles, and UV supplier's administration forcing a pricier re-tender; (4) water quality never at risk; (5) capacity 21m to 32m litres/day for ~61,000 residents and growth; (6) overrun paid from capital reserve, bills not rising, but the reserve hits a ten-year low, squeezing other projects such as the library; (7) independent review agreed, findings in February. Facts a summary must not get wrong: the numbers, that bills do not rise, that safety was not at risk.

## Reference answer
Marrowfield's Eastbrook water treatment plant upgrade will finish in autumn 2027, a year late, at £18.6 million rather than the approved £14.4 million. Engineers blame soft clay missed by surveys, which needed 240 piles, and the collapse of the UV equipment supplier, which forced a costlier re-tender. Water quality was never at risk. The upgraded plant will raise capacity from 21 to 32 million litres a day. The £4.2 million overrun comes from reserves, so bills will not rise, though other projects may suffer. An independent review will report in February.
