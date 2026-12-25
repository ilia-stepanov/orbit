# How I use AI assistants in my work

Started in iteration 027, *Review: the whole loop, small*. Interviews now ask "How do you use AI tools in your work?" The question banks estimate about 15 machine learning engineering interviews out of 100 ask it, and 35 out of 100 at Meta. An **AI assistant** here is a language model that helps you work: a chat, a helper inside your code editor, or an agent that reads files and runs commands for you. **AI-assisted work** is work in which such an assistant does some of the steps and you stay responsible for the result.

The interviewer listens for judgment, not enthusiasm: what you hand over, how you check it, and where you do not use it. "I use it for everything" and "I never use it" are both weak answers.

- **Length:** about one minute out loud, about 130 to 170 words.
- **Shape:** what for, how I check, one failure I caught, where I do not use it.
- **Honest:** only what you really do. If you have not used a tool, do not name it.

## What I use, and for what

_Name the tools you really use, and two or three kinds of work you hand over. Ideas: a first draft of a test, the boilerplate around an idea, explaining an error message, a first look at an unfamiliar library, turning notes into a clear page, a quick prototype to compare two options._

## How I check what it gives me

_Two or three habits, each with an example. Ideas from this course:_

- _I run it. Code I have not seen run is not working code; tests come first (the six broken versions of two sum in 'Drill: two numbers that add up' show whether tests catch anything)._
- _I compare it with the documentation of the version I have installed. Libraries change after an assistant's knowledge stops: in scikit-learn 1.10, the version this project pins, the setting `alpha` replaces the older `C` of logistic regression ('The first model, end to end')._
- _I never take a number from it. Speeds, memory and scores come from a run on my own machine, with the command next to the number (the course's rule "measure, do not remember")._
- _I count important things two independent ways (the label `late`: 6,534 in Python and in SQL, 'The first prediction')._

## One failure I caught

_A true story, in a few sentences: what the assistant got wrong, how you noticed, what you changed so that it cannot happen again. If this course was built with AI agents for you, facts in the repo you may use if they match your memory:_

- _The rules for agents in `CLAUDE.md` say that language models put the right answer of a quiz on B far too often, that the owner noticed, and that a script (`scripts/check_iterations.py --key`) now picks the letters at random and checks the result._
- _The same file says the first drafts were too advanced for the reader and had to be rewritten, and that more comments in the scripts were asked for._

_Write your own version, or another failure you remember better._

## Where I do not use it, or slow down

_Ideas: decisions that need the business (what "late" means, which mistake costs more); secrets and personal data (passwords from `.env`, customer addresses) never go to an outside service; code I cannot check; anything I would not be able to explain line by line in a review._

## The whole answer

_Join the four parts into 130 to 170 words. Read it out loud with a timer._

Time out loud: ___ seconds

## Old versions

_Paste each old version here with its date when you rewrite it._
