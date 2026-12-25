# My machine learning project: the late-delivery model

Started in iteration 027, *Review: the whole loop, small*. This is the answer to "Tell me about your most significant machine learning project", which the question banks estimate about 75 machine learning engineering interviews out of 100 ask. It is often the start of a **project deep dive**: the interviewer picks one project and asks deeper and deeper questions about it for 20 to 45 minutes.

- **Shape:** STAR (Situation, Task, Action, Result), as in [`tell-me-about-yourself.md`](tell-me-about-yourself.md). About two minutes out loud; the deep dive brings the details.
- **Honest:** the Orbit project is your own, built to learn, on real public data (Olist, a Brazilian marketplace, orders from 2016 to 2018) and a real server. No customer ever received a warning: the online part is a plan. Say exactly that. The numbers are real, and they hold up to questions.
- **"I", not "we".** Write what you decided and why.
- **This is draft 1.** The model of phase 02 is deliberately small and weak. Later phases make it stronger (better scores, a service, monitoring); rewrite this story after each of them, and keep the old drafts at the end.

## The one-minute version

_Four sentences, one per part of STAR. This is what you say first; everything below is what you say when they dig. Write it last._

## Situation

_One or two sentences: the business problem and why it mattered, with one number. Facts you can use:_

- _Support answers hundreds of "where is my order?" messages a week, most after the promised day ('The first prediction', Leo's ticket)._
- _6,534 of the 96,470 delivered orders arrived late, 6.77% ('The first prediction')._
- _62.47% of late orders with a review gave 1 or 2 stars, against 9.31% of the orders on time; but late orders are only 27.4% of all angry orders ('From a business goal to an ML task')._

## Task

_One sentence: what you had to build, and the constraint. Facts: the support team can call about one customer in twenty before the promised day, so what they need is a ranked list each morning, not a yes/no for every order ('The first model, end to end', Leo's ticket)._

## Action

_Three or four decisions, each with its reason. The longest part. Pick from these, and say them in your own words:_

- _**The label, written down and checked twice.** Late = delivered on a later day than promised, compared by the day: by the minute, 7,826 orders would count as late instead of 6,534, because the promised date has no time. Only delivered orders with a date (96,470); shipped orders have no answer yet. Counted in Python and again in SQL: both 6,534 ('The first prediction')._
- _**The baseline first.** "Every order arrives on time" is right 93.23% of the time and finds no late order, so accuracy alone means nothing here ('The first prediction')._
- _**An exam split by time.** Trained on orders bought before 1 June 2018 (77,867), tested on the 18,603 after (672 late, 3.61%). A random split would put half of the training orders in a test order's future; a rule that cannot work in real life then caught 231 late orders, against 0 with the split by time ('Look before you model')._
- _**Inputs known at the purchase, preparation inside the model.** Distance to the farthest seller, parcel weight, promised days; the gaps filled with medians and the columns scaled inside one scikit-learn pipeline, so that both are learned from the training orders only and travel with the model file ('The first model, end to end')._
- _**Scored the way the team will use it.** Not yes/no at 0.5 (which called 3 orders late and equals the baseline, 96.39%), but the late orders among the riskiest 5% ('The first model, end to end')._

## Result

_Before and after as numbers, the price, the limits, and what you learned. Facts:_

- _Among the 930 riskiest exam orders, 76 were late; a random pick finds about 33.6: 2.3 times as many ('The first model, end to end')._
- _Price: training 82 ms, a model file of 2,042 bytes, the whole run 3.25 s ('The first model, end to end')._
- _Limits: 596 of the 672 late exam orders are missed; the probabilities average 8.96% on the exam while 3.61% were late, because the model learned in stormier months ('The first model, end to end')._
- _What you learned, in one sentence: write it yourself. What surprised you most?_

Time out loud (aim for about 2 minutes): ___ seconds

## What they will dig into

_A deep dive goes down layer by layer. Write one or two lines for each, from the pages named._

- **Why this problem, and how would you know it worked?** _('From a business goal to an ML task': the action, the business metric 14.73%, the online test you would run)_
- **The data and the label.** _('The first prediction', 'Look before you model')_
- **Why logistic regression?** _('The first model, end to end': small, fast, gives a probability; the baseline of the models to come)_
- **How sure are you of the 2.3 times?** _('How to read a paper': compared with what, on which data, how big against the noise)_
- **What went wrong, or surprised you?** _(the label by the minute, the random split, the 0.991 for a wrong map point)_
- **What would you do next?** _(the weaknesses above, each with the later iteration that fixes it)_
- **What did you do, and what did tools or AI assistants do?** _([`how-i-use-ai-assistants.md`](how-i-use-ai-assistants.md))_

## Old drafts

_Paste each old draft here with its date when you rewrite the story._
