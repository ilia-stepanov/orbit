# Explaining a language model to someone who has never programmed

Started in iteration 009, *Review: talking to a model*. Interviews ask for this in many forms: "explain how a language model works to a person with no technical background", "explain a complex idea in plain words", "explain your model to someone from finance". Write your own version here, say it out loud, and rewrite it whenever you find a better way. Keep every version in the table at the end.

## Who is listening

_Picture one real person who has never written a line of code: a relative, a friend, someone from finance or sales. Write who it is, in one line. You explain to that person, not to an interviewer._

## My explanation

**Budget: 120 to 180 words**, about one minute out loud. Four parts, one or two sentences each:

1. What it does (in everyday words).
2. How it learned to do it.
3. Why it sometimes gets things wrong.
4. What we do about that.

_Write here._

## My analogy

_One everyday picture that you keep from the first sentence to the last. The keyboard on a phone that suggests the next word is the one the course used; you may find a better one. Write it here, and check that every part of your explanation still fits the picture._

## My number

_One real number from our own runs, said in everyday words. Pick one from the list below, or one from a later phase._

Numbers measured in phase 00 (each one is on the page named after it):

- The model we run has about 8.2 billion learned numbers and takes about 16 GB of memory. ('Setup and first LLM call')
- Its makers say it read about 36 trillion pieces of text: a person reading eight hours a day would need about 500,000 years for that. ('How a language model works')
- Asked eight questions about our company without the facts, it invented all eight answers, calmly, including a phone number. Allowed to say "I don't know", it admitted not knowing 7 times out of 8. Given the facts for four questions, it answered those four correctly. ('How a language model works')
- On our server it writes about 18 small pieces of text per second, so a long answer takes several seconds; showing the text while it is written made the first words appear after 0.08 seconds instead of 2.89. ('Serve the model as an API')
- Letting it "think" before answering raised the right answers on hard questions from 17 to 21 out of 24, but each answer took about nine times as long. ('Thinking models and choosing a model')

## Checklist

Tick each box after you have said the explanation out loud.

- [ ] No jargon. No "token", "parameter", "transformer", "neural network" or "training" without everyday words in their place.
- [ ] One analogy, kept to the end.
- [ ] One number from our own runs.
- [ ] It says what the model cannot do, not only what it can.
- [ ] It says what we do about that.
- [ ] 180 words or fewer, about one minute out loud (time it).
- [ ] It ends by asking whether it made sense, or by inviting a question.

## Questions they may ask back

Write a short, plain answer to each. The page named in brackets has the facts.

- "Does it understand what it says?" _(How a language model works)_
- "Where does it get its facts? Can it look things up?" _(How a language model works, part on hallucination)_
- "Does it learn from our conversation?" _(Messages, roles and the context window: the server keeps nothing between requests)_
- "Why does it sometimes take so long to answer?" _(Serve the model as an API; Thinking models and choosing a model)_

## Versions

| Date | Words | Seconds out loud | What I changed |
|---|---|---|---|
| | | | |
