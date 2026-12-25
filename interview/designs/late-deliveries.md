# Design: warn the customers whose order will be late

Started in iteration 023, *From a business goal to an ML task*, from [the template](template.md). The parts written in plain text are facts from the course, each with the page or the query it comes from. The parts in *italics* are yours to fill: some now, some after the iteration named next to them. Mark your own guesses *assumed*.

The numbers marked *(query)* come from [`sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql`](../../sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql), run on 2026-12-25. The Olist data covers orders from 2016 to 2018.

## 0. The goal in one sentence

- **The business goal:** Noor, chief executive: "fewer angry customers".
- **What counts as angry:** an order whose review gave 1 or 2 stars out of 5 (its worst review, if it has several). Today: **14,533 of 98,673 reviewed orders, 14.73%** *(query)*.
- **Why late deliveries:** of the delivered orders with a review, **62.47%** of the late ones were angry (3,986 of 6,381), against **9.31%** of the ones on time (8,324 of 89,443): about 6.7 times as often *(query)*. The angry share climbs with the days late: 19.8% at one day late, 79.4% at eight or more *(query)*.
- **The limit of this lever:** late orders are **3,986 of the 14,533 angry orders, 27.4%** *(query)*. Even a perfect answer to lateness leaves about three angry orders in four untouched.
- **The decision the prediction changes:** Leo's support team warns the customer before the promised day passes, instead of answering "where is my order?" afterwards. ('The first prediction', Leo's ticket.)
- **The prediction task:** for each new order, at the moment of the purchase, predict whether it will arrive on a later day than the promised day.
- **Is machine learning needed?** The baseline "every order arrives on time" is right 93.23% of the time and catches 0 of the 6,534 late orders ('The first prediction'). *A simple rule to try before any model (for example, the seller and the customer in different states): write it here, with its score once you have one.*

## 1. Requirements

- **Who uses it:** Leo's support team, and through them the customer.
- **When:** at the purchase, or once a day for all open orders. *Which one does Leo need? Write the question you would ask him.*
- **How many:** about **222 orders a day** from January to August 2018, **1,176** on the busiest day, 24 November 2017 (Black Friday) *(query)*. A small job.
- **What a mistake costs:** a missed late order is a customer who may get angry (62.47% did). A false warning sends "sorry, your order may be late" to a customer whose parcel arrives on time. *Which one hurts more? Ask Leo, and write his answer.*
- **Limits:** *the data is personal (addresses, purchases): who may see the predictions?*

## 2. Metrics

- **Business metric:** the share of reviewed orders with 1 or 2 stars, today 14.73% *(query)*.
- **Proxy metric** (an easier number that should move with it): the share of angry customers among late orders, today 62.47% *(query)*. *Why could it improve while the business metric does not? Write one way.*
- **Online metric:** *what you would compare between customers who get the warning and customers who do not, and how many weeks you need. A review is answered about 13.2 days after the purchase (median, from the query). The way to run the comparison is taught in 'The first A/B test'.*
- **Offline metric:** accuracy, always next to the baseline's 93.23%, and the number of late orders caught. *Better scores for a rare answer come in 'Precision and recall'; where to set the line between "warn" and "do not warn" in 'The threshold is a business decision'.*
- **Guardrail metric:** *a number that must not get worse because of the warnings, for example the support messages per order. Write yours.*

## 3. Data

- **Examples:** the table `orders` of the shop's database; 96,470 delivered orders with a delivery date ('The first prediction').
- **The label:** late = 1 when the order arrived on a later day than the promised day, compared by the day and not by the minute; **6,534 late, 6.77%** ('The first prediction'). Shipped, canceled and undated orders have no known answer and are left out.
- **How long until the label is known:** the median delivery comes **10.2 days** after the purchase; the median promise is **24 days** *(query)*.
- **The split:** *how the newest orders are kept as an exam: fill in after 'Look before you model'.*
- **Traps:** the reviews have a grain trap: 547 orders have two or three reviews ('Joins and their traps'). *Add the traps you find in 'Look before you model'.*

## 4. Features

- **The rule:** only what is known at the purchase. The delivery date makes the label, so it is never an input ('The first prediction'; 'Leakage: when the answer hides in the data').
- *The inputs of the first model: fill in after 'The first model, end to end'.*
- *Three more inputs you would add, and where each comes from.*

## 5. Model

- **Baseline:** "every order arrives on time": accuracy 93.23%, 0 of 6,534 late orders caught ('The first prediction').
- *First model and its score on the exam: fill in after 'The first model, end to end'.*
- *What would make you try a stronger model?*

## 6. Serving

- *Batch (once a day, for all open orders) or online (at the purchase)? Use the requirements: about 222 orders a day. 'Online or batch?' comes back to this.*
- *Where the prediction is written, and how Leo's team sees it.*

## 7. Monitoring

- **What arrives late:** the label of an order is known only after its delivery, a median of 10.2 days later *(query)*, and its review after a median of 13.2 days. A drop in quality shows up weeks after it starts.
- *What you would watch every day before the labels arrive (the inputs, the share of orders called late), and what would make you retrain. 'Monitoring, drift and retraining' comes back to this.*

## Risks and trade-offs

- **Correlation is not causation:** late orders are angry far more often, but that does not prove that a warning makes them less angry. Only the online comparison can show it.
- **Promises that are too long:** the shop promises a median of 24 days and delivers in a median of 10.2 *(query)*; 70,929 of the delivered orders with a review arrived 8 or more days early. *Another framing would predict the delivery days and set a shorter, honest promise. What would it gain, and what would it risk?*
- *One more risk of your own.*

## Questions they may ask

- "Why not predict the angry review directly?" *Write your answer: think of when the review arrives, how many causes it has, and what action would follow.*
- "How do you know the warnings work?" *...*
- "What if the model warns too many customers?" *...*
