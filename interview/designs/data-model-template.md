# Data model: template

Copy this file for every data model you prepare for an interview, and name the copy after the business, for example `data-model-rides.md`. It follows the drill *Drill: model five businesses*: the first two minutes (parts 0 to 4), then what the rest of a thirty-minute round asks (parts 5 to 9). The steps inside parts 2 to 4 are the four steps of Ralph Kimball and Margy Ross (*The Data Warehouse Toolkit*, third edition, 2013, chapter 3): choose the business process, declare the grain, identify the dimensions, identify the facts.

**One page.** If a part needs more than six lines, keep the decision and its reason, and cut the rest. On a whiteboard you have about two minutes for parts 0 to 4 and about thirty for all of it.

**Words used below.** An **entity** is a kind of thing the business keeps track of (a rider, a ride, a zone). A **relationship** says how two entities are linked (a rider requests rides). Its **cardinality** says how many of one can go with one of the other: one-to-one, one-to-many, many-to-many. The **grain** of a table is what one of its rows stands for. A **fact table** holds one row per event or measurement, with the numbers you add up (**measures**); a **dimension table** describes the who, what, where and when that you filter and group by. An **assumption** is a guess you say out loud and write down, so that the interviewer can correct it.

**Rule for every line:** this is a design for an interview, not a fact about a real company. Where you do not know, write the question you would ask, or your assumption, and mark it *assumed*.

## 0. The business in one sentence

- **What the business sells, to whom, and how it earns money:** _"riders pay for rides, drivers get a share" ..._
- **Which model the interviewer wants:** _the app's own tables (for taking orders) or the analytical tables (for answering questions)? Ask; if they say "both", start with the entities and turn them into facts._

## 1. Questions to ask first, and assumptions said out loud

_Three or four questions, each one whose answer would change the model. Write the answer you got, or your assumption marked *assumed*._

- **Who uses the model, for which questions?** _write three questions it must answer, for example "cancel rate per zone per hour"._
- **What counts as ___?** _the definition that decides the grain: a ride that was requested, or only one that happened?_
- **How much, how fast?** _rows per day; daily reports or live numbers._
- **What changes over time and must be remembered?** _prices, plans, addresses, statuses._
- **The edge case of this business:** _the one the interviewer will push on (see part 4)._

## 2. Business processes

_The verbs of the business: things that happen and leave a record. Name them all in one line, then say which one you model first and why (usually the one that brings the money)._

- _..._
- **First:** _..._

## 3. Fact tables and their grain

_One line per fact table. Say the grain as a sentence that starts "one row per", then its measures and the dimensions it points to._

| Fact table | One row per | Measures | Dimensions |
|---|---|---|---|
| _..._ | _..._ | _..._ | _..._ |

- **Events that did not happen:** _does any question need rows for what did not happen (a request nobody took, a night nobody booked)? Which table holds them?_
- **State over time:** _is a daily snapshot needed (one row per thing per day), and which of its numbers must never be added up across days?_

## 4. The main tables and how they connect

_Five to eight boxes. Mark every link with its cardinality and read one out loud: "one rider makes zero or many requests; each request has exactly one rider"._

```mermaid
erDiagram
    ENTITY_A ||--o{ ENTITY_B : "verb"
```

- **Many-to-many links and the table in the middle:** _..._
- **One person in two roles?** _..._
- **The tricky point, and how the model handles it:** _..._

## 5. Keys

- **Which ids come from the source, and which keys do you make yourself?** _..._
- **What happens to a row that points to something you have never seen?** _..._

## 6. History

- **What changes, and which way do you keep it?** _overwrite (type 1), a new row with valid-from and valid-to dates (type 2), or a value copied into the fact at the moment of the event._
- **Which date does each report use?** _the date of the request, of the payment, of the night stayed ..._

## 7. Test the model with three questions

_For each question of part 1, sketch the query in two lines: which fact, which dimensions, which filter. If a question cannot be answered, the model is missing something: fix it here._

1. _..._
2. _..._
3. _..._

## 8. Size and physical choices

- **Rows per day and per year, the biggest table:** _..._
- **Partition by:** _usually the event date; the column most filters use._
- **What lives in the warehouse, and what stays raw in the lake:** _for example location pings every few seconds._

## 9. Questions they may ask

_Write a short answer to each follow-up an interviewer would probably ask: a change in the business (a new product, a second country, a new currency), a definition ("what is an active user?"), a scale problem (one account with millions of followers)._
