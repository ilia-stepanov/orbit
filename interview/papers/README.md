# Papers

Your notes on the research papers you read, one file per paper. Started in iteration 026, *How to read a paper*.

**Why write it down:** "Tell me about a paper you read recently. What did you like about it?" is asked in about 35 of 100 AI engineering interview loops and about 10 of 100 machine learning ones (25 of 100 at research labs), say the question banks. A paper read once and never written about is gone in a month. These notes are what you reread the evening before an interview.

## How to use this folder

1. **Start a note** for every paper you read past the first pass: copy the template and name the copy `author-year-short-title.md`, all in lower case with hyphens.

   ```bash
   cp interview/papers/template.md interview/papers/wei-2022-chain-of-thought.md
   ```

2. **Read in three passes** (S. Keshav, *How to Read a Paper*, 2007), and fill in the part of the note that belongs to each pass:
   - **Pass 1, 5 to 10 minutes:** title, abstract, introduction, section headings, conclusions, a glance at the references. Answer the five Cs: category, context, correctness, contributions, clarity. Decide whether to go on.
   - **Pass 2, up to an hour:** the whole paper, skipping proofs. Look hard at the figures: labeled axes, error bars, baselines, ablations. Fill in the claims and their evidence.
   - **Pass 3, a few hours, only for papers you build on:** re-create the work, in your head or in code, and challenge every assumption.
3. **Write the three-minute retelling** in six parts: what it is, the problem, two or three ideas with their evidence, where you saw one in your own work (with a number), what you would question, what you liked. Say it out loud with a timer, and write the seconds in the note.
4. **Add a row** to the list below.

Only facts about the paper and your own thoughts go into a note. If you did not read a part, write that you did not.

## For interviews, keep two papers ready

- **One classic, tied to your work:** for example the paper of a phase, with a number from Orbit.
- **One recent AI paper:** the AI question asks for "a recent AI paper or development you care about". Candidates you have already met: the chain-of-thought paper (Wei and others, 2022, [arXiv:2201.11903](https://arxiv.org/abs/2201.11903)), whose ablation matches your own prompt experiment, or the *Qwen3 Technical Report* (2025, [arXiv:2505.09388](https://arxiv.org/abs/2505.09388)), about the model on your server.

## The papers

Every phase of the course names one paper (see the phase pages). Add a row when you start a note.

| Paper | Phase | Passes done | Note | Retold out loud? |
|---|---|---|---|---|
| Pedro Domingos, *A Few Useful Things to Know About Machine Learning* (2012) | 02 · One model, end to end | _1, 2 or 3_ | [domingos-2012-a-few-useful-things.md](domingos-2012-a-few-useful-things.md) | _seconds_ |
