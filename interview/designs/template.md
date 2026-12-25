# Design: template

Copy this file for every system design you prepare, and name the copy after the system, for example `late-deliveries.md`. It follows the **seven steps of a design answer** from iteration 023, *From a business goal to an ML task*: requirements, metrics, data, features, model, serving, monitoring. The same seven steps come back in every design review of the course and in the design round of a real interview.

**One page.** If a step needs more than five lines, you are writing an essay: keep the decision and its reason, and cut the rest. In an interview you have about 45 minutes for all of it.

**Rule for every line:** a fact needs its source (a page of the course, a query, a measurement). Where you have no fact yet, write the question you would ask, or your assumption, and mark it *assumed*.

## 0. The goal in one sentence

- **The business goal, in the words of the person who asked:** _"fewer angry customers", "more sales", "less fraud" ..._
- **The decision or action the prediction will change:** _who does what differently because of it? If nobody acts on it, stop here: no model is needed._
- **The prediction task:** _"for each ___, at the moment ___, predict ___"._
- **Is machine learning needed?** _What does the simplest rule, or what the business does today, already achieve?_

## 1. Requirements

_The questions you ask before you design. Each answer changes the design._

- **Who uses the prediction, and how?** _a person on a screen, another program, a customer ..._
- **When is the prediction needed?** _the moment of prediction: what is known at that moment, and what is not yet._
- **How many, how fast?** _predictions per day, and on the busiest day; how long a prediction may take._
- **What does a mistake cost?** _a missed case against a false alarm: which one hurts more, and whom?_
- **Limits:** _privacy, money, hardware, explanations someone needs, what must never happen._

## 2. Metrics

_Three levels, from the one the company cares about to the one you can compute today._

- **Business metric** (what the company cares about): _the number on the boss's dashboard, with today's value._
- **Online metric** (measured on live traffic after the launch, often in an A/B test): _what you compare between the group that gets the model and the group that does not, and how long until you know._
- **Offline metric** (measured on past data before the launch): _the score on a test set that the model never saw, always next to the baseline._
- **Guardrail metric** (a number that must not get worse): _..._

## 3. Data

- **Where the examples come from:** _tables, logs, events; how many rows._
- **The label:** _its exact definition, which rows have one, how rare the interesting answer is, and how long until it is known._
- **The split:** _how you keep a test set the model never sees (by time when the future is predicted)._
- **Traps:** _missing values, duplicates, a grain that fans out, labels that arrive late, leakage (the answer hiding in an input)._

## 4. Features

_The inputs, grouped by where they come from. Only what is known at the moment of prediction._

- _..._

## 5. Model

- **Baseline first:** _the simplest prediction, and its score._
- **First model:** _a simple one that is easy to explain and check._
- **Later, if the numbers ask for it:** _a stronger model, and what it would cost._

## 6. Serving

- **Batch or online:** _predictions computed ahead on a schedule, or at the moment of each request?_
- **Where the prediction goes, and who reads it:** _..._
- **How fast and how much:** _from the requirements._

## 7. Monitoring

- **What you watch:** _the inputs (do they still look like the training data?), the predictions (has their share changed?), the label once it arrives, the business metric._
- **When you retrain, and what triggers an alarm:** _..._

## Risks and trade-offs

_Two or three things that can go wrong, or decisions with a cost on both sides, and what you would do about each._

## Questions they may ask

_Write a short answer to each question an interviewer would probably ask about this design._
