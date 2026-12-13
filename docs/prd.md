# Product brief: trade triage

## User
A supply-chain analyst at an economics ministry. The government's list of "critical" products has
more than 2,000 entries; she has to propose **20** to work on first, and defend the choice.

## Problem
"Critical" alone does not rank anything. What makes an import dangerous is the combination:
critical **and** supplied by very few countries **and** bought from countries that are politically far
away. Nobody gives her that combination per product, with sources she can check.

## User stories
1. As an analyst, I see what share of my country's imports is critical, concentrated and distant, so
   I can say how exposed we are compared with a rival.
2. As an analyst, I get a ranked list of 20 critical products with the facts behind each one
   (suppliers, shares, distance), so I can defend every line in a meeting.
3. As an analyst, I see whether the ranking survives other definitions (thresholds), so nobody can say
   the result is an artefact of one choice.
4. As an analyst, I see which critical products are *becoming* concentrated, so the list is not only
   about yesterday.
5. As the team lead, I know the numbers are refreshed when new trade data are published, and that a
   change of source is visible.

## Success measures
| Measure | Target |
|---|---|
| Out-of-sample replication of published numbers (MGI) | within 5 points for most rows, every gap explained |
| Conclusion robust to thresholds | holds in most cells of the sensitivity grid, and the page says how many |
| Early warning beats the obvious rule ("already close to the line") | higher average precision, interval reported |
| Explanations faithful to the facts | 100% of shipped explanations pass all four checks |
| Freshness | a new BACI release reaches a pull request within a month, without manual work |

## Out of scope (v1)
Firm-level data, input-output links between products, forecasting trade values, policy advice.
