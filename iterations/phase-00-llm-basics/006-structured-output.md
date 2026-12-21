# 006 · Structured output

`AI` · `Build` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** make the model fill in a form with fixed fields, every time: describe the form once in Python, let the model server allow only answers of that shape while the model writes, check every answer with code, and send a wrong answer back to the model to be repaired.

**You will learn:** why free text breaks the programs that read it, what JSON and a JSON schema are, how Pydantic turns a Python class into checks and a schema, the difference between asking in the prompt, JSON mode and constrained decoding, how constrained decoding works token by token, how to repair a wrong answer with feedback, and what all of this costs in speed and in quality.

**Words you need first:**

- **LLM** (large language model): a program that learned from a huge amount of text to guess what comes next. We run **Qwen3-8B** on our own server.
- **Token:** a small piece of text (a word, part of a word, a digit) that the model reads and writes as one unit. The model writes its answer one token at a time.
- **Logit:** the raw score the model gives every possible next token before one is picked; **softmax** turns the scores into probabilities.
- **The model server:** the program from 'Serve the model as an API' that keeps Qwen3-8B loaded and answers requests from other programs, in the shape of OpenAI's API.
- **System prompt:** the first message of a conversation, with the app's standing instructions to the model.

> **From Maya, head of data:** Support gets thousands of customer messages a day, and today they are only text. I want every message as a row in our tables, with the same columns every time (the kind of problem, the order number, how urgent it is), so that we can count complaints per kind and per day. The model can read the messages, but a row with a missing column, or "urgent" where only low, normal or high are allowed, breaks the nightly load for everyone. I need answers that fit the form every time, or a clear "could not read this one".

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Ask the server for exact shapes, then read 16 messages in five ways | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

These 10 questions are about what earlier iterations taught: the ideas this page builds on (logits and softmax, the stateless server and its checks, bytes and tokens, prompts that fix the format) and one older one. Each question names the iteration it comes from, and nothing in it is new. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 006` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. If you get one wrong, reread that part of the iteration it names.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess what comes next. A **token** is a small piece of text that the model reads and writes as one unit. The **model server** is our program that keeps Qwen3-8B (the LLM we run) loaded and answers requests from other programs.

**1.** *(review: 'Messages, roles and the context window')* Our model server is stateless: it keeps nothing from one request to the next. The model wrote a wrong answer, and you want it to correct that answer. What must the next request contain?

- A. Only the words "Try again"; the server remembers the rest
- B. Only the new instruction, because the old answer is now stored in the model's weights (its learned numbers)
- C. A request number, so that the server can find the old conversation
- D. The whole conversation again: the system prompt, the question, the model's wrong answer, and the new message

**Your answer:**

**2.** *(review: 'Tokens and generation')* Softmax is the formula that turns the model's scores (logits) into probabilities. The logit of one token is set to minus infinity. What probability does that token get?

- A. A small one, about 1%
- B. A negative one
- C. Exactly 0: it can never be picked
- D. The same as before, because softmax ignores very low scores

**Your answer:**

**3.** *(review: 'Serve the model as an API')* A request to our server says `"max_tokens": "many"`. The server answers with the status code 422 before the model does any work. What checked the request and refused it?

- A. The model, which read the word "many" and did not understand it
- B. curl (the program that sent the request), before sending it
- C. Pydantic, the library that checks data against a description of a valid request (the class `ChatRequest`), inside FastAPI (the library our server is written with)
- D. The driver of the graphics card

**Your answer:**

**4.** *(review: 'Tokens and generation')* Why can Qwen's tokenizer (the program that cuts text into tokens) write any text at all, even an emoji or a made-up word, without ever needing an "unknown" token?

- A. BPE (byte-pair encoding) starts its dictionary from the 256 possible bytes, so anything can at least be written byte by byte
- B. It has a token for every word of every language
- C. It replaces an unknown word with the closest English word
- D. It leaves out what it does not know

**Your answer:**

**5.** *(review: 'Prompting techniques')* The `zero_shot` prompt got 14 of 20 refund decisions right, but only 4 of its 20 replies were the one word that was asked for (REFUND or NO_REFUND); the others added long explanations. With clear instructions about the format, 20 of 20 replies had the right shape. What was the lesson?

- A. Zero-shot prompts always give wrong decisions
- B. The model could not read the refund policy
- C. The temperature was too high
- D. A program needs the answer in a fixed shape, and a model left to itself adds text around it; instructions about the format fixed the shape, which is a separate problem from getting the decision right

**Your answer:**

**6.** *(review: 'Tokens and generation')* You write the start of the model's reply yourself, for example you end the prompt with `{`, so that the model will most likely go on with JSON. What is this trick called?

- A. Prefilling
- B. Fine-tuning
- C. Top-p
- D. Tokenizing

**Your answer:**

**7.** *(review: 'Tokens and generation')* The sampling setting top-k is 20. Which tokens can be picked as the next one?

- A. Only the 20 most likely tokens; all the others are thrown away before the pick
- B. Any token, but the 20 most likely ones twice as often
- C. Only the tokens with a probability above 20%
- D. The first 20 tokens of the vocabulary (the model's dictionary of tokens)

**Your answer:**

**8.** *(review: 'How a language model works')* In a test, the assistant told a customer that Orbit's support is open around the clock. That is false, and it said it as calmly as everything else. Why do language models do this?

- A. They copy from a database of wrong facts
- B. They were trained to write likely text, one token after another; a fluent answer that sounds likely can be false, and nothing inside the model checks it against the truth
- C. Somebody programmed that sentence into the model
- D. Because the temperature was 0

**Your answer:**

**9.** *(review: 'Messages, roles and the context window')* What does the model really receive when you send it a chat request?

- A. The settings, such as temperature and max_tokens, written into the text
- B. Only the newest user message
- C. A list of Python dictionaries, one per message
- D. One long row of tokens: the messages written out by the chat template (the model's recipe for turning messages into one text), with special tokens such as `<|im_start|>` around each message

**Your answer:**

**10.** *(review: 'Setup and first LLM call')* Qwen3-8B has about 8.2 billion weights (the numbers it learned). We store each one in fp16, a number format of 2 bytes. About how much memory do the weights take?

- A. About 4 GB
- B. About 16 GB
- C. About 32 GB
- D. About 64 GB

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to get answers in an exact shape from a model that only knows how to write likely text, and how to check them. Every new word is explained the first time it appears.

**Quick reminder.** An **LLM** (large language model) writes its answer one **token** (a small piece of text) at a time. For every step it gives each of the about 152,000 tokens in its vocabulary a score, the **logit**; **softmax** turns the scores into probabilities, and one token is picked. Our **model server** (from 'Serve the model as an API') runs Qwen3-8B on one graphics card and answers requests in the shape of OpenAI's API.

### 1. Free text is not data

A person reads "Where is my food?? Order OR-20417, it's been an hour and a half." and knows at once: a late delivery, order OR-20417, the customer is upset. A program that loads rows into a table knows none of that. It needs **structured data**: the same fields, with the same names and the same kinds of values, every time. Think of a paper form at a doctor's office: name here, date of birth there, tick one box. Anyone can type the form into a computer without guessing, because every answer has its place.

So we ask the model to fill in a form. The first attempt most people make is a short prompt: "Turn the customer's message into a JSON support ticket." We sent that, with 16 made-up customer messages, to our server. Not one answer of 16 could be loaded:

- **13 of 16 began with a code fence**, ```` ```json ````, the way chat models were trained to show code to people. A program that reads the answer as data fails at the very first character.
- **Every answer chose its own fields.** One wrote `order_id`, another `order_number`; 9 answers had a `priority` field and 7 had none; one had `ticket_type`, another `issue`, another `customer_concern`. Maya's table cannot have a different set of columns for every row.
- **It invented things.** The first answer had `"timestamp": "2023-10-05T14:30:00Z"`, a date and time that appears nowhere in the message. Another said the customer had "even reset my password", which they never wrote. The model writes likely text, and a ticket usually has a timestamp.

None of this is a bug in the model. It did what it was asked: write something that looks like a JSON ticket. The rest of this theory is about asking precisely, enforcing the shape, and checking the result.

### 2. JSON and JSON schema

**JSON** (JavaScript Object Notation) is a text format for data that almost every program can read. It has six kinds of value: an **object** (named fields in curly brackets, `{"urgency": "high"}`), a **list** (called an **array**, `["a", "b"]`), a **string** (text in double quotes, `"OR-20417"`), a **number** (`12`, `-3.5`), `true` or `false`, and `null` (nothing, "no value"). A quote inside a string must be written with a backslash, `\"`, and a line break as `\n`, so that the program reading it knows where the string ends.

A **schema** is a description of what data must look like: which fields, which types, which values are allowed. A **JSON schema** is a schema written in JSON itself, in a standard format that many tools understand. Part of the schema of Orbit's ticket:

```json
{
  "type": "object",
  "properties": {
    "category": {"enum": ["late_delivery", "missing_item", "wrong_item", "damaged_item",
                          "refund", "driver", "payment", "account", "other"], "type": "string"},
    "order_id": {"anyOf": [{"type": "string", "pattern": "^OR-\\d{5}$"}, {"type": "null"}]},
    "urgency":  {"enum": ["low", "normal", "high"], "type": "string"},
    "wants_human": {"type": "boolean"}
  },
  "required": ["category", "order_id", "urgency", "wants_human"]
}
```

How to read it: the answer is an object; `category` must be one of nine fixed words (`enum`, short for enumeration: a list of allowed values); `order_id` is either a string of the form "OR- and five digits" or `null` (`anyOf`: any one of these options); `wants_human` is `true` or `false`; and all of them must be present (`required`). The **`pattern`** is a **regular expression**: a small language for the form of a text. `^OR-\d{5}$` reads "the start, then OR-, then exactly five digits (`\d` means a digit), then the end". So `OR-20417` fits, and `4471` or `N/A` do not.

### 3. Pydantic: the form as a Python class

Writing JSON schemas by hand is slow and easy to get wrong. In Python we describe the form once, as a class, and let **Pydantic** (a library for checking data against a description, the same one our server has used since 'Serve the model as an API' to refuse broken requests with 422) do the rest. Our form, in [`src/orbit/llm/structured.py`](../../src/orbit/llm/structured.py), shortened:

```python
class SupportTicket(BaseModel):
    category: Category  # one of nine fixed words
    order_id: Annotated[str, Field(pattern=r"^OR-\d{5}$")] | None  # "OR-12345" or nothing
    urgency: Literal["low", "normal", "high"]
    language: str = Field(pattern=r"^[a-z]{2}$")  # two small letters: en, pt, ar
    summary: str = Field(max_length=120)  # at most 120 characters
    wants_human: bool
```

Each line is a field with a **type hint**: a note that says what kind of value the field holds. `str` is text, `bool` is true or false, `Literal["low", "normal", "high"]` means exactly one of these three texts, and `| None` means "or nothing". `Field(...)` adds rules that go further than the type, such as a `pattern` or a `max_length`. From this one class Pydantic does three jobs:

1. **Validation** (checking data before using it): `SupportTicket.model_validate(data)` checks every field and either gives back a `SupportTicket` object or raises a `ValidationError` that lists every problem, for example `urgency: Input should be 'low', 'normal' or 'high'`.
2. **Conversion**: the result is a Python object, so the rest of the code writes `ticket.urgency` and the code checker knows it is a string.
3. **The JSON schema**: `SupportTicket.model_json_schema()` writes the schema of part 2 for us. The prompt, the server and the checks all use the same description, so they can never disagree.

**Why not a dataclass?** Python's own **dataclass** (a class that only holds named fields) also takes type hints, but it does not check them: `Ticket(urgency="urgent")` is accepted without a word, because Python does not check type hints while a program runs. Data that comes from outside the program (a model, a web request, a file from another team) must be checked when it arrives, at the **boundary**. Dataclasses are fine for data the program makes itself; Pydantic is for data it receives.

### 4. Four levels of help, from asking to enforcing

There are four things you can do, and good systems combine them:

| Level | What it does | What it guarantees |
|---|---|---|
| **The prompt** | Shows the schema in the system prompt and asks for "only the JSON object" | Nothing. The model usually obeys, but may add a fence, a sentence, a wrong field or a wrong value |
| **JSON mode** | The server lets the model write only valid JSON (OpenAI's `"response_format": {"type": "json_object"}`) | The answer is valid JSON. Not which fields it has, nor their types |
| **Constrained decoding** | The server lets the model write only JSON that fits the schema (`{"type": "json_schema", ...}`); OpenAI calls it **Structured Outputs** | The answer fits the schema: every field, every type, every allowed value |
| **Check and repair** | Your code validates the answer and, if it fails, sends it back with what was wrong | That nothing wrong goes further: you get a checked form or a clear failure |

We measured all of them on the same 16 messages (in the practice). With the schema in the prompt and nothing enforced, 15 of 16 answers were valid on the first try: Qwen3-8B follows a clear schema well, at temperature 0 and also at temperature 1.0 (the same 15 of 16). With the short prompt, JSON mode gave 0 valid tickets of 16: every answer was JSON, but with fields such as `subject` and `status` that the model chose itself. And with the short prompt and the schema enforced, 12 of 16 were valid, but only 6 of those 12 had the right category (part 7). **The prompt says what you want; the constraint makes the shape certain; the checks catch what neither can promise.**

A warning that OpenAI's documentation also gives: in JSON mode, always ask for JSON in the prompt as well, or "the model may generate an unending stream of whitespace" (spaces and line breaks). We tried JSON mode with the prompt "Say hello to Orbit." and an early version of our server that allowed up to 20 spaces and line breaks in a row. The model, which wanted to write "Hello!", could not; it wrote 20 characters of spaces and line breaks first, then `{"error": "Invalid request"}`. A model that is forced away from what it wants to write escapes into whatever is still allowed.

### 5. How constrained decoding works

A **grammar** is a set of rules that says which texts are valid: here, the rules of JSON together with the rules of one schema. **Constrained decoding** (also called **guided decoding** or **grammar-constrained decoding**) applies the grammar while the model writes, one token at a time:

1. The model gives every possible next token its score (logit), as always.
2. For each candidate token, the grammar asks: "if this token were added, could the answer still become valid?"
3. Every token for which the answer is no gets the score **minus infinity**. Softmax gives it a probability of exactly 0 (e to the power of minus infinity is 0), so it can never be picked.
4. Temperature, top-k and top-p then pick among the tokens that are left, as usual. When the answer is complete, the only token left is the end-of-answer token.

An example with our ticket. The answer so far is `{"category": "` and the model's favourite next token is `urgent`. The grammar checks: is `{"category": "urgent` the start of something valid? No: no allowed category starts with "urgent". So `urgent` gets minus infinity, and the best allowed token wins, for example `late`. Then `_delivery`, then `"`. The model never had the chance to write a wrong value. It is like a form on a website whose "country" field is a drop-down list: you cannot type a country that does not exist.

**Our version**, in [`src/orbit/serving/json_constraint.py`](../../src/orbit/serving/json_constraint.py), is written to be read:

- `JsonGrammar.status(text)` reads the answer so far from left to right and says **partial** (a valid start), **complete** (a whole valid answer) or **invalid** (no continuation can make it valid). `{"ok": tr` is partial; `{"ok": true}` is complete; `{"ok": "yes"` is invalid.
- `JsonConstraint` is a **logits processor**: Transformers' hook for changing the scores before a token is picked. It checks the candidate tokens **best first**, and stops at the first allowed one when the temperature is 0 (greedy decoding). With sampling it looks at the 64 best tokens and keeps up to 20 allowed ones, because top-k = 20 picks among 20 anyway. It never needs to check all 151,936 tokens, except in the rare step where none of the 64 best is allowed.
- **It checks bytes, not characters.** A **byte** is the smallest unit of stored text: "a" is 1 byte, "é" is 2, "🚚" is 4. Qwen's tokenizer works on bytes (BPE starts from the 256 possible bytes), and one token can end in the middle of a character. So the grammar reads bytes: any byte of 128 or more is part of a character such as "é", and is allowed inside a string. The Arabic and Portuguese messages in our test came out right.
- **It allows only a little whitespace** (spaces and line breaks between the parts of the JSON): one space, or one line break followed by up to 16 spaces. JSON itself allows any amount; without a limit, a model under constraints can fill its answer with line breaks, as part 4 showed.
- **It enforces** types, the fields of an object (all of them, in the schema's order), `enum`, `anyOf`, lists and `null`. **It does not enforce** `pattern`, `max_length` or number ranges: Pydantic checks those afterwards. A schema keyword that it cannot enforce at all, such as `oneOf`, is refused with the status code 400, so that nobody believes an answer was checked when it was not.

**The real engines** do the same job much faster. vLLM, the inference engine (a program built only to run models fast) that replaces our server later in the course, uses libraries such as xgrammar: they turn the grammar into a **state machine** (a machine that is always in one of a fixed set of states, and moves to the next state with each piece of text) and work out, ahead of time, which tokens are allowed in which state. A client asks vLLM for it with the same `response_format` field as ours, so the client code in this iteration keeps working. OpenAI's Structured Outputs (with `"strict": true`) have rules of their own: every field must be listed as required (an optional field is written as "this type or null", as our `order_id` is), every object must say `"additionalProperties": false` (no fields beyond the listed ones), and a few keywords such as `allOf` and `not` are not supported.

**What constrained decoding cannot do:**

- **It guarantees the shape, not the truth.** A category can be the wrong one of the nine, and an order number can be one the customer never wrote.
- **It cannot stop the answer from being cut off.** If the answer hits `max_tokens` (the longest answer allowed), it ends in the middle of the JSON, with `finish_reason: "length"`. Always check that field.
- **It can lower quality** if the shape fights what the model wants to write (part 7).

**Function calling**, later in the course ('Function calling'), uses the same machinery. The model asks to run a tool (a program, such as a database query) by writing a JSON object with the tool's name and its arguments, and each tool has a schema for its arguments. Getting tool calls right is structured output.

### 6. Check and repair

However the answer was made, the code that receives it checks it, in three layers:

1. **Syntax**: is it JSON at all? `json.loads(text)` either reads it or raises an error, such as `Expecting value: line 1 column 1 (char 0)` for an answer that starts with ```` ``` ````.
2. **The schema**: the right fields, types and allowed values? `SupportTicket.model_validate(data)`, with Pydantic's list of problems. This layer also checks what our grammar does not enforce, such as the `pattern` of `order_id`.
3. **Meaning**: rules that no schema can express. Ours: the order number must appear, letter for letter, in the customer's message (`ticket_rules`). A schema can say "OR- and five digits", but not "and the customer really wrote it". An invented order number that looks real is worse than none, because nobody notices it.

**Parse robustly.** Before layer 1, `find_json()` takes the JSON out of a code fence and cuts away any words before the first `{` and after the last `}`. That rescues the most common failure of an answer written without constraints. It is a repair, not a guarantee: it does not turn bad JSON into good JSON.

**Retry with feedback.** When a check fails, `ask_structured()` does not only ask again. The server is **stateless** (it keeps nothing between requests), so the next request carries the whole conversation, plus the model's wrong answer as an `assistant` message, plus a `user` message that says exactly what was wrong:

```
The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$'
(you wrote "OR-4471"). Write the whole answer again, corrected: only the JSON object.
```

This is what happened with message 11 ("My order number is 4471, the delivery is late again."): the first answer had `"order_id": "OR-4471"`, the model's guess at the right form; the repair gave `null`, the honest answer, because the message has no order number in Orbit's form. Feedback works because it is specific. "Wrong, try again" at temperature 0 would give the same answer again, since the model would read the same text.

**Give up on time.** After `max_attempts` tries (3 by default) the reply says "not valid", with every attempt and its problem. Maya's pipeline puts such a message into a separate pile for a person to read (a **dead-letter queue**, a place where the records that could not be processed are kept for a person to look at, which the data phases build), instead of loading a guess into the table.

Two kinds of retry exist in Orbit, and both are needed. 'A client that survives errors' retries when the request **failed** (no answer: the server was busy, the network broke). This iteration retries when the request **worked** but the answer is **wrong**. The function that sends the requests can be that client, so the two work together.

### 7. What it costs

**Speed.** We measured how fast the model wrote, in tokens per second, over the same 16 messages (practice, step 3):

| Way | What the server enforces | Tokens per second |
|---|---|---|
| schema in the prompt | nothing | 17.3 |
| schema in the prompt | the schema (greedy decoding) | 16.5 |
| short prompt | the schema, which the prompt never showed | 11.4 |

When the prompt shows the schema, the model's favourite token is almost always allowed, so the grammar checks one or two tokens per step, and the cost is small: about 5% in this run (between 1% and 5% over three runs; the speeds of all ways move by a few percent from run to run). When the model fights the grammar, its favourite tokens are forbidden again and again, and many candidates must be checked at each step; our simple checker then cost a third of the speed. With sampling (temperature 1.0), where it collects up to 20 allowed tokens per step, we measured 15.6 against 16.6 tokens per second (`uv run python scripts/structured_demo.py --temperature 1.0 --ways prompt schema`). Real engines, which know the allowed tokens in advance, pay less per step, but often pay once at the start for each new schema: OpenAI's documentation says the first request with a new schema has extra latency, because the schema is turned into its machine first. Our grammar needs no such step.

**Fewer tokens can make it faster overall.** Our ticket answers were about 65 tokens; the free-form answers of the short prompt were about 100, because the model added fields nobody asked for. A tight schema writes less.

**Quality.** Forcing a shape the model was not told about gives answers that fit and mean little. In the "forced" way (short prompt, schema enforced), 12 tickets of 16 passed every check, but only 6 of those 12 had the right category, against 14 of 16 when the prompt explained the schema; the model also marked 13 of the 16 messages as highly urgent, and said that all 16 customers wanted a person. So: always explain the form in the prompt too. And mind the **order of the fields**: the model writes them in the schema's order, and each field can only use what was written before it. A field such as `reasoning` placed before `category` works like the chain of thought from 'Prompting techniques'; placed after it, it can only defend a category already chosen.

### Key terms

| Term | Meaning |
|---|---|
| **Structured output** | An answer from a model in an exact shape that a program can read, such as a JSON object with fixed fields |
| **JSON** | A text format for data: objects {"name": value}, arrays [1, 2], strings, numbers, true, false and null |
| **JSON schema** | A description, written in JSON, of the shape that JSON data must have: fields, types, allowed values |
| **Enum** | A fixed list of allowed values, such as low, normal, high |
| **Regular expression (pattern)** | A small language for the form of a text, such as ^OR-\d{5}$ for "OR- and five digits" |
| **Pydantic** | A Python library: you describe a form as a class with type hints, and it validates data against it and writes its JSON schema |
| **Type hint** | A note in Python code that says what kind of value something holds, such as str or bool |
| **Validation** | Checking data against the rules before using it |
| **Dataclass** | A plain Python class that holds named fields; it does not check their types |
| **JSON mode** | The server makes sure the answer is valid JSON, but not which fields it has |
| **Grammar** | A set of rules that says which texts are valid |
| **Constrained decoding** | Letting the model pick each next token only among the tokens that keep the answer valid for a grammar; also called guided decoding or Structured Outputs |
| **Logits processor** | A hook in Transformers that changes the scores of the next token before one is picked |
| **response_format** | The field of an OpenAI-style chat request that asks for JSON mode or for a JSON schema |
| **Retry with feedback** | Sending a wrong answer back to the model, with what was wrong, and asking for a corrected one |
| **Dead-letter queue** | A place where records that could not be processed are kept for a person to look at |

### Common mistakes

- Reading the model's answer as JSON without a check, and letting one bad answer break a whole pipeline.
- Asking for JSON without showing the exact fields, and getting different fields in every answer.
- Using JSON mode and believing the fields are checked. It guarantees valid JSON, nothing more.
- Enforcing a schema without explaining it in the prompt: the shape is right, the content is poor.
- Trusting a schema-valid answer as true. The schema checks the shape; meaning needs rules of its own, and invented values (order numbers, dates) need checking against the source.
- Retrying without saying what was wrong, at temperature 0: the same input gives the same wrong answer.
- Retrying forever. Set a limit, and keep the failures where a person can see them.
- Forgetting `finish_reason: "length"`: a cut-off answer is broken JSON, even under constraints.
- Putting the reasoning field after the answer field: the reasoning can then only defend the answer.

### Read more

- OpenAI API docs, [*Structured Outputs*](https://developers.openai.com/api/docs/guides/structured-outputs): JSON mode against Structured Outputs, and the rules for schemas in strict mode.
- vLLM docs, [*Structured Outputs*](https://docs.vllm.ai/en/latest/features/structured_outputs.html): the same `response_format` field on the engine we use later, and its other kinds of constraint.
- Pydantic docs, [*Models*](https://docs.pydantic.dev/latest/concepts/models/) and [*JSON Schema*](https://docs.pydantic.dev/latest/concepts/json_schema/).
- Brandon T. Willard and Rémi Louf, [*Efficient Guided Generation for Large Language Models*](https://arxiv.org/abs/2307.09702) (2023): constrained decoding as a state machine over the vocabulary, the idea behind the Outlines library.

## Practice

You need **two terminals** (text windows where you type commands): one for the server, which keeps running, and one for everything else. In both, go to the project folder: `cd ~/orbit`.

### 1. Start the server, with its new field (1 min)

The model server, [`src/orbit/serving/llm_server.py`](../../src/orbit/serving/llm_server.py), understands a new field of a chat request in this iteration: **`response_format`**, with the same name and shape as in OpenAI's API. Without it, everything works as before. The rules it enforces live in a new file, [`src/orbit/serving/json_constraint.py`](../../src/orbit/serving/json_constraint.py). Start the server in the first terminal:

```bash
CUDA_VISIBLE_DEVICES=0 uv run uvicorn orbit.serving.llm_server:app --port 8000
```

(`CUDA_VISIBLE_DEVICES=0`: use only GPU 0, the first graphics card. **uvicorn** is the program that runs the server and listens at door number 8000, the **port**.) Wait for `Application startup complete.`, about 20 seconds.

### 2. Ask for an exact shape with curl (2 min)

In the second terminal. **curl** is a program that sends an HTTP request (the language of the web) from the terminal. First the same question three times: as free text, in **JSON mode**, and with a **JSON schema** that allows two fields, a `greeting` and a `mood` from a fixed list:

```bash
curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Say hello to Orbit."}], "temperature": 0}'

curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Say hello to Orbit."}], "temperature": 0,
       "response_format": {"type": "json_object"}}'

curl http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Say hello to Orbit."}], "temperature": 0,
       "response_format": {"type": "json_schema", "json_schema": {"name": "greeting", "schema":
         {"type": "object", "properties": {"greeting": {"type": "string"},
                                           "mood": {"enum": ["happy", "calm", "excited"]}}}}}}'
```

The `content` of the three answers, on our server:

```
Hello! I'm Orbit, your friendly AI assistant. How can I help you today? 😊
{"greeting": "Hello, Orbit! How can I assist you today?"}
{"greeting": "Hello, Orbit! How can I assist you today?","mood": "happy"}
```

The prompt never mentioned JSON. In JSON mode the model still had to start with `{`, and it chose a field name itself. With the schema it had to write exactly `greeting` and then `mood`, and the mood had to be one of the three words. Now a schema that our server cannot enforce (`oneOf`, "exactly one of these options"):

```bash
curl -i http://127.0.0.1:8000/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Hi"}], "response_format": {"type": "json_schema",
       "json_schema": {"name": "x", "schema": {"oneOf": [{"type": "string"}, {"type": "null"}]}}}}'
```

`HTTP/1.1 400 Bad Request` and `"code":"invalid_response_format"`, `"message":"The schema keyword 'oneOf' is not supported"`: refused before the model did any work, instead of being quietly ignored.

### 3. Read 16 customer messages in five ways (5 min)

```bash
uv run python scripts/structured_demo.py
```

It runs about six minutes. While it runs, read [`scripts/structured_demo.py`](../../scripts/structured_demo.py): the 16 made-up messages to Orbit's support (in English, Portuguese, Spanish and Arabic, some tricky on purpose), and the five ways. Three ways use a short prompt that does **not** show the schema ("Turn the customer's message into a JSON support ticket."), to see what the server alone can do; two show the schema in the system prompt:

| Way | Prompt | The server enforces | Tries |
|---|---|---|---|
| `naive` | short | nothing | 1 |
| `json_mode` | short | valid JSON | 1 |
| `forced` | short | the schema | 1 |
| `prompt` | with the schema | nothing | 1 |
| `schema` | with the schema | the schema | up to 3, with feedback |

The end of its output on our server:

```
--- forced: no schema in the prompt, schema enforced, 1 try
    -> The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$' (you wrote "N/A").
    -> The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$' (you wrote "4471").
    -> The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$' (you wrote "N/A").
    ... and 1 more problems (--show prints every answer)

--- prompt: schema in the prompt, nothing enforced, 1 try
    -> The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$' (you wrote "OR-4471").

--- schema: schema in the prompt, schema enforced, up to 3 tries with feedback
    -> The JSON does not fit the form: order_id: String should match pattern '^OR-\d{5}$' (you wrote "OR-4471").

way         valid  1st try  tries  category  s/msg tokens/s
naive        0/16     0/16     16      0/0    5.69     17.6
json_mode    0/16     0/16     16      0/0    5.40     17.4
forced      12/16    12/16     16      6/12   5.83     11.4
prompt      15/16    15/16     16     13/15   3.57     17.3
schema      16/16    15/16     17     14/16   3.94     16.5
```

The columns: **valid**, tickets that passed all three checks in the end; **1st try**, tickets whose first answer passed; **tries**, requests sent in all (17 for 16 messages means one answer was repaired); **category**, valid tickets whose category matched the one a person gave; **s/msg**, seconds per message; **tokens/s**, how fast the model wrote. Notice:

- **naive** and **json_mode**: 0 of 16. In the naive way, 13 answers failed on their first character, a ```` ```json ```` fence. JSON mode removed the fences, but every answer chose its own fields.
- **forced**: the server alone made 12 of 16 answers fit the form, but the model never saw the schema's meaning: only 6 of the 12 categories were right, and it wrote `"N/A"` (not applicable) where `null` belongs. Shape without understanding.
- **prompt**: with the schema in the prompt, Qwen3-8B got 15 of 16 right with no help from the server.
- **schema**: 16 of 16, with one repair, for message 11. The grammar let `"OR-4471"` through, because it does not enforce the `pattern`; Pydantic caught it, and the feedback fixed it.
- **The speed**: 16.5 tokens per second with the schema enforced, against 17.3 without; but 11.4 when the model fought a schema it was not told about. Your numbers may differ by a few percent from run to run.

Want to see every answer? `uv run python scripts/structured_demo.py --ways naive --show` prints them, with the invented timestamps. `--temperature 1.0` adds randomness: on our server the `prompt` and `schema` ways still gave 15 and 16 of 16.

### 4. Read the code, and stop the server (2 min)

In [`src/orbit/llm/structured.py`](../../src/orbit/llm/structured.py), read:

- `SupportTicket`: the form, as a Pydantic class (Pydantic is the library that checks data against a class like this one and writes its JSON schema).
- `parse()`: the three layers of checks (JSON, the schema, the rules of meaning).
- `ask_structured()`: the loop that asks, checks, and sends a wrong answer back with the feedback.

In [`src/orbit/serving/json_constraint.py`](../../src/orbit/serving/json_constraint.py), read `JsonConstraint._allowed()`: it checks the model's best tokens first, gives minus infinity as the score (logit) of every token that would break the answer, so that its probability becomes 0, and allows only the end token once the answer is complete. Then `JsonGrammar._object()`: the rule for one object, field by field. Then stop the server with **Ctrl+C** in its terminal.

### What you built

- A form for support messages and the code that fills it in reliably, [`src/orbit/llm/structured.py`](../../src/orbit/llm/structured.py): the schema from a Pydantic class, three layers of checks, and repair with feedback; tested without a model in [`tests/test_structured.py`](../../tests/test_structured.py)
- Constrained decoding in the model server: the field `response_format` (JSON mode and JSON schemas, in the shape of OpenAI's API), with the grammar in [`src/orbit/serving/json_constraint.py`](../../src/orbit/serving/json_constraint.py); tested without a graphics card in [`tests/test_json_constraint.py`](../../tests/test_json_constraint.py) (`uv run pytest tests/test_json_constraint.py tests/test_structured.py`)
- A comparison of five ways to get a form from the model, with the command that reproduces it

**For the assistant and the data platform:** every later place where the model's answer is read by a program (tool calls, the text-to-SQL answers, the judges that grade answers in the evals phase) uses this pattern: a Pydantic form, the schema enforced by the server, checks, and repair.

## Quiz after

These questions are about what you built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **JSON** is a text format for data; a **JSON schema** describes which fields and values the JSON must have; **constrained decoding** means the server lets the model write only tokens that keep the answer valid for the schema; **JSON mode** means it only enforces valid JSON.

**1.** The naive way (a short prompt, no schema shown, nothing enforced) gave 0 valid tickets of 16, and 13 of its answers failed on their very first character. Why?

- A. The model refused to answer
- B. They started with a ```` ```json ```` code fence, the way chat models show code to people, so the text was not JSON from its first character
- C. They were written in Portuguese
- D. The server cut them off at max_tokens

**Your answer:**

**2.** JSON mode, with the same short prompt, also gave 0 valid tickets of 16. What does that show?

- A. JSON mode is broken on our server
- B. The answers were not valid JSON
- C. JSON mode makes sure the answer is valid JSON, but not which fields it has: the model chose fields of its own, such as `subject` and `status`
- D. The model needed more tokens

**Your answer:**

**3.** In the `forced` way the server enforced the schema, which the short prompt never showed. 12 of 16 tickets passed every check, but only 6 of those 12 had the right category. What does that teach?

- A. Constrained decoding makes the model smarter
- B. The schema had a mistake in it
- C. The category field is not checked by the grammar
- D. Constrained decoding guarantees the shape, not the meaning: the model must fill every field, but fills them well only when the prompt explains the form

**Your answer:**

**4.** `JsonConstraint` finds that a candidate token would break the answer. What does it do with that token's score (logit)?

- A. Lowers it by 10%
- B. Moves the token to the end of the vocabulary
- C. Sets it to minus infinity, so softmax gives it a probability of exactly 0 and it can never be picked
- D. Lets the model write it, and deletes it afterwards

**Your answer:**

**5.** Message 11 says "My order number is 4471". Even with the schema enforced, the first answer had `"order_id": "OR-4471"`, which breaks the pattern "OR- and five digits". Why did the grammar let it through?

- A. Our grammar enforces types, fields and allowed values, but not `pattern`; Pydantic checked the pattern after the answer was written, and the retry with feedback repaired it
- B. "OR-4471" matches the pattern
- C. The grammar was switched off for this message
- D. Grammars never apply to text inside strings

**Your answer:**

**6.** What did the second request for message 11 carry?

- A. Only the error message
- B. The system prompt, the customer's message, the model's wrong answer as an assistant message, and a user message that said exactly what was wrong and asked for the whole answer again
- C. The first request again, unchanged, but with a higher temperature
- D. Only the corrected order number

**Your answer:**

**7.** With the schema enforced and explained in the prompt, the model wrote 16.5 tokens per second, almost as fast as with nothing enforced (17.3). In the `forced` way it wrote 11.4. Why the difference?

- A. When the prompt explains the schema, the model's favourite token is almost always allowed, so the grammar checks one or two tokens per step; in `forced`, its favourites were forbidden again and again, and many more had to be checked
- B. The forced way ran a bigger model
- C. The forced answers were much longer
- D. Another program was using the graphics card

**Your answer:**

**8.** Why does our grammar check the answer as bytes, and not as characters?

- A. Because one token can end in the middle of a character: "é" takes 2 bytes, and a token may hold only the first of them
- B. Bytes are easier to type
- C. JSON is a binary format, not text
- D. The model writes exactly one byte per step

**Your answer:**

**9.** A ticket passed the schema, but its `order_id`, "OR-99999", appears nowhere in the customer's message. Which layer of checks catches it?

- A. The JSON syntax check (`json.loads`)
- B. Pydantic's check of types and patterns
- C. The grammar on the server
- D. Our own rule of meaning (`ticket_rules`), because no schema can say "the customer really wrote this"

**Your answer:**

**10.** What does Pydantic give us that a plain Python dataclass does not?

- A. Faster code
- B. A way to save data into a database
- C. It checks the data when it arrives (types, allowed values, patterns) with clear messages about what is wrong, and writes the JSON schema of the form
- D. Nothing; they are the same thing

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **LLM** (large language model): a program that learned from a huge amount of text to guess the next piece of text, one **token** (small piece of text) at a time.
- **JSON:** a text format for data; a **JSON schema** describes the fields and values that JSON must have.
- **Structured output:** an answer from the model in an exact shape that a program can read.

### AI engineering

**1. How do you get reliable JSON out of a language model?**

*Think in layers: what you ask for, what the server enforces, what your code checks, and what happens when a check fails.*

**2. What is the difference between JSON mode and constrained decoding (Structured Outputs)? When is each enough?**

*JSON mode = the server enforces valid JSON. Constrained decoding = it enforces a schema.*

**3. How does grammar-constrained decoding work, inside the model's generation loop?**

*A grammar is a set of rules for which texts are valid. Think of the scores (logits) of the next token.*

**4. Do structured outputs make a model slower? What does the overhead depend on?**

*Think of the work per token, the work per schema, and the number of tokens written.*

### Coding and data engineering

**5. Pydantic or dataclasses for the schemas of your data? How do you validate data at the boundary of a system?**

*A dataclass is Python's plain class with named fields; Pydantic checks data against such a class. The boundary is where data comes in from outside.*

**6. Write the code that robustly reads and validates JSON from a model's answer.**

*What can go wrong with the text, the JSON, the fields and the meaning, and what do you do in each case?*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 93 | JSON mode or constrained decoding (Structured Outputs): what does each guarantee? | [Interview question 2](#answers-interview-questions), [Theory, part 4](#4-four-levels-of-help-from-asking-to-enforcing) |
| AI 94 · ML 245 | How does grammar-constrained decoding work, and how does function calling use it? | [Interview question 3](#answers-interview-questions), [Theory, part 5](#5-how-constrained-decoding-works) |
| AI 263 | What latency do structured outputs add? | [Interview question 4](#answers-interview-questions), [Theory, part 7](#7-what-it-costs) |
| AI 428 · DE 177 | Type hints, Pydantic and dataclasses for schemas and validation | [Interview question 5](#answers-interview-questions), [Theory, part 3](#3-pydantic-the-form-as-a-python-class) |
| AI 438 | How do you robustly parse and validate JSON written by a model? | [Interview questions 1 and 6](#answers-interview-questions), [Theory, part 6](#6-check-and-repair) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 006 | [Structured output](phase-00-llm-basics/006-structured-output.md) | Build | 6/10 | 9/10 | 2026-12-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice. Use the next free number in the first column. A row there always says what it was compared with; here, Orbit's way against the same prompt with nothing enforced, and against the first prompt people write:

```
| 3 | 006 · Structured output | Support messages read into a valid ticket, out of 16 (Qwen3-8B, temperature 0) | 16/16, schema in the prompt + constrained decoding + repair (16.5 tokens/s) | 15/16 schema in the prompt only (17.3 tokens/s); 0/16 short prompt | `uv run python scripts/structured_demo.py`, with the server running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git add -A
git commit -m "Iteration 006: structured output"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Messages, roles and the context window': the model and the server keep nothing between two requests, so each request must carry everything the model needs. To correct an answer, the next request holds the system prompt, the question, the model's own wrong answer (as an `assistant` message) and the new message, like reading the whole story again to a helpline where a new person picks up every time. This iteration's repair works exactly so.
*Why not the others:* A: the server remembers nothing, so "Try again" alone has no question to try. B: the weights do not change while the model answers; nothing of a conversation is stored in them. C: our server keeps no conversations to look up; services that offer that still send the whole history to the model underneath.

**2. C.** Taught in 'Tokens and generation': softmax raises e to the power of each score and divides by the sum of all of them. e to the power of minus infinity is 0, so that token's probability is exactly 0, whatever the other scores are, and no temperature, top-k or top-p setting can bring it back. This iteration uses exactly that to forbid tokens.
*Why not the others:* A: a very low but finite score gives a tiny chance; minus infinity gives none. B: softmax never gives a negative probability: e to any power is positive or zero. D: softmax uses every score, and a very low one is what makes a probability small.

**3. C.** Taught in 'Serve the model as an API': our server describes a valid request as a Pydantic class, `ChatRequest`, where `max_tokens` must be a whole number. FastAPI reads the body into that class, Pydantic finds that "many" is not a number, and the server answers 422 before our code or the model runs. This iteration uses the same library to check the model's answers.
*Why not the others:* A: the model never saw the request. B: curl sends whatever it is given. D: the graphics card does no work for a refused request.

**4. A.** Taught in 'Tokens and generation': BPE builds its dictionary by starting from the 256 possible bytes and gluing together frequent pairs. Because every single byte stays in the dictionary, any text, even a made-up word or an emoji, can be written as bytes if no bigger token fits. That is also why one token can hold half of a character, which matters in this iteration.
*Why not the others:* B: no dictionary can hold every word, and Qwen's has about 151,000 tokens. C: no translation happens; every language is cut into tokens the same way. D: nothing is dropped; that is the point of starting from bytes.

**5. D.** Taught in 'Prompting techniques': `zero_shot` got the decisions about as right as other prompts but added long explanations around the label, so a program could use only 4 replies of 20. Clear instructions about the format made 20 of 20 replies the right shape, while the decisions hardly changed (13 of 20). The shape and the correctness of an answer are two separate problems, and this iteration attacks the first one with stronger tools.
*Why not the others:* A: zero-shot got 14 of 20 decisions right, as many as few-shot. B: the decisions show that it read the policy. C: the run used temperature 0, no randomness at all.

**6. A.** Taught in 'Tokens and generation': writing the beginning of the model's reply yourself is called prefilling. Start the reply with `{` and the most likely continuation is JSON. It steers the start of the answer, but checks nothing after that; constrained decoding, in this iteration, steers every token.
*Why not the others:* B: fine-tuning changes the model's weights by more training; prefilling changes only the text. C: top-p is a filter on the probabilities of the next token. D: tokenizing is cutting text into tokens.

**7. A.** Taught in 'Tokens and generation': top-k keeps only the k most likely tokens, here 20, and throws the rest away before the pick; the pick is then made among those 20 by their probabilities. Qwen3's makers recommend top-k = 20, which our server uses when sampling. Our constrained decoding keeps up to 20 allowed tokens for the same reason.
*Why not the others:* B: tokens outside the top 20 cannot be picked at all. C: a threshold on probability is a different filter; top-p adds tokens until their chances add up to p. D: the order of the vocabulary has nothing to do with it.

**8. B.** Taught in 'How a language model works': a language model learned one skill, guessing a likely next token, from huge amounts of text. A calm, fluent sentence about opening hours is very likely text, whether or not it is true for Orbit, and nothing inside the model compares it with the facts. That is a hallucination. This iteration saw it too: the model invented a timestamp for a ticket.
*Why not the others:* A: the model has no database; it has learned numbers. C: nobody writes sentences into a model. D: temperature 0 only means the most likely token is always picked; a likely sentence can still be false.

**9. D.** Taught in 'Messages, roles and the context window': the chat template writes the messages as one text, with special tokens such as `<|im_start|>` and `<|im_end|>` around each message and the role names as ordinary words, and the model reads that as one row of token numbers. Our server's `/tokenize` address shows that text.
*Why not the others:* A: settings such as temperature steer how the server picks tokens and never appear in the text. B: the whole conversation is sent and read. C: the list of messages exists only in our program; the model sees tokens.

**10. B.** Taught in 'Setup and first LLM call': memory for the weights = number of weights × bytes per weight = 8.2 billion × 2 bytes ≈ 16.4 billion bytes ≈ 16 GB. PyTorch reported it as 15.3 GiB, the same amount in a slightly bigger unit.
*Why not the others:* A: 4 GB would be about half a byte per weight (int4). C: 32 GB is fp32, 4 bytes per weight, and the whole memory of one V100. D: 64 GB would be 8 bytes per weight.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Chat models were trained on many conversations in which code and data are shown inside ```` ``` ```` fences, so for "give me JSON" the most likely start is ```` ```json ````. `json.loads` reads the text from the first character and fails at once: `Expecting value: line 1 column 1 (char 0)`. Cutting the JSON out of the fence (`find_json`) rescues such answers, but in the naive way the fields were wrong as well.
*Why not the others:* A: all 16 answered, at length (about 100 tokens each). C: the three non-English messages were only 3 of 16, and language does not break JSON. D: every answer ended on its own, with `finish_reason: "stop"`.

**2. C.** JSON mode only enforces the grammar of JSON: braces, quotes, commas. The short prompt never said which fields to use, so the model invented its own (`subject`, `status`, `customer_message`), and Pydantic refused every answer: `category: Field required; order_id: Field required; ...`. Valid JSON is not the same as the right JSON.
*Why not the others:* A: every answer was valid JSON, which is all that JSON mode promises. B: they were valid JSON; they failed at the schema check. D: the answers were complete and ended on their own.

**3. D.** The grammar forced every field, every type and every allowed value, so 12 answers passed all checks. But the model had to choose among nine categories it was never told about, and chose badly: "Where is my food?" became `account`, 13 of 16 messages were marked highly urgent, and all 16 customers supposedly wanted a person. Constrained decoding fixes the form; the prompt must still explain the task.
*Why not the others:* A: the model's knowledge does not change; it only lost the freedom to write other shapes. B: the same schema gave 14 right categories of 16 when the prompt explained it. C: the category was enforced (one of the nine words); it was the right shape and the wrong meaning.

**4. C.** Softmax turns a score of minus infinity into a probability of exactly 0 (e to the power of minus infinity is 0). Temperature, top-k and top-p run after our processor and pick only among the tokens with a real score. So a forbidden token cannot be picked by any setting.
*Why not the others:* A: a lowered score still leaves a chance, and the shape would only be likely, not certain. B: the order of the vocabulary does not matter to the pick. D: nothing is ever taken back; a written token is final, which is why the check comes before the pick.

**5. A.** Our grammar is a teaching version: it enforces the structure of the JSON and the types and allowed values of each field, and leaves `pattern`, `max_length` and number ranges to Pydantic. "OR-4471" is a valid string, so the grammar allowed it; Pydantic refused it (`String should match pattern '^OR-\d{5}$'`), and the feedback led the model to `null`. Real engines can enforce patterns too, but the checks in the code stay, because no grammar covers meaning.
*Why not the others:* B: the pattern needs five digits, "4471" has four. C: the grammar was on for every answer of this way. D: the grammar does apply inside strings, for example to the nine allowed categories.

**6. B.** The server is stateless, so the repair request carries the whole conversation: the system prompt, the customer's message, the wrong answer as an `assistant` message, and a `user` message with the exact problem and "Write the whole answer again, corrected: only the JSON object". The model can then see its own mistake and the reason.
*Why not the others:* A: without the conversation the model would not know what to correct. C: at temperature 0 the same request gives the same answer; we send feedback, not luck. D: the request asks for the whole form again, so that it is checked as a whole.

**7. A.** For each new token, our grammar checks candidates best first, and with greedy decoding it stops at the first allowed one. When the prompt explains the schema, the model's favourite token almost always fits, so about one check per step: 16.5 against 17.3 tokens per second. In `forced`, the model wanted to write its own fields again and again; each time the favourites were refused and many more tokens had to be checked, sometimes the whole vocabulary: 11.4 tokens per second.
*Why not the others:* B: the same Qwen3-8B on the same card ran every way. C: tokens per second does not depend on the length of the answer, and the forced answers were about 67 tokens, near the 65 of `schema`. D: the card ran only our server.

**8. A.** Qwen's tokenizer works on bytes (BPE starts from the 256 possible bytes), and a token can stop in the middle of a character: "é" is 2 bytes, "🚚" is 4. Read as characters, such a half character would look like garbage. Read as bytes, any byte of 128 or more is part of a character and is allowed inside a string, so the Arabic and Portuguese tickets came out right.
*Why not the others:* B: nobody types bytes; the choice is about where tokens can end. C: JSON is text. D: one step writes one token, which can be several bytes, such as ` "` (a space and a quote).

**9. D.** "OR-99999" is valid JSON, a string, and fits the pattern "OR- and five digits", so the first three checks pass. Only a rule that compares the answer with the source can catch it: `ticket_rules` checks that the order number appears, letter for letter, in the customer's message. Invented values that look real are the most dangerous ones, because nobody notices them.
*Why not the others:* A: it is valid JSON. B: it has the right type and the right form. C: the grammar enforces the shape of the JSON, not where a value came from.

**10. C.** Python does not check type hints while a program runs, so a dataclass accepts `urgency="urgent"` without a word. Pydantic validates every field when the data arrives, gives a list of exact problems that we can even send back to the model, turns the data into a Python object, and writes the JSON schema that we give to the prompt and the server. Data from outside the program (a model, a request, a file) needs exactly that.
*Why not the others:* A: validation costs a little time; speed is not the point. B: neither saves to a database. D: they look alike, but only Pydantic checks.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you get reliable JSON out of a language model?

In layers, because each one covers what the others cannot:

1. **Define the form once, in code.** A **Pydantic** model (a Python class whose fields have types and rules) is the single source: the prompt, the server and the checks all use its **JSON schema** (`model_json_schema()`), so they can never disagree.
2. **Ask precisely.** Put the schema and the meaning of each field in the **system prompt** (the app's standing instructions): allowed values, what to write when a value is unknown (`null`), "never invent an order number". Our measurement: with the schema in the prompt, 15 of 16 answers were valid with no other help; with a short "give me JSON" prompt, 0 of 16.
3. **Enforce the shape on the server.** Use **constrained decoding** (OpenAI's **Structured Outputs**, vLLM's `response_format` with a `json_schema`): at each step, tokens that would break the schema get probability 0. Then the answer is always parseable and has every field. **JSON mode** alone guarantees only valid JSON.
4. **Validate in code, always.** Three layers: syntax (`json.loads`), the schema (Pydantic, which also checks what the server may not enforce, such as patterns and lengths), and **business rules** (rules of meaning, such as "the order number appears in the message"). Check `finish_reason`: a cut-off answer is broken JSON even under constraints.
5. **Repair, then give up.** On a failure, **retry with feedback**: send the wrong answer and the exact error back, and ask for a corrected answer. Limit the tries (we use 3), and send what still fails to a **dead-letter queue** for a person, instead of loading a guess.
6. **Measure it**: valid rate, repairs, categories against labelled examples, latency. Ours: 16 of 16 valid with one repair, 14 of 16 categories right, 16.5 tokens per second.

#### 2. What is the difference between JSON mode and constrained decoding (Structured Outputs)? When is each enough?

- **JSON mode** (`{"type": "json_object"}`) enforces the **grammar of JSON**: braces, quotes, commas, valid values. It guarantees that `json.loads` works. It says nothing about the fields: in our test, with a short prompt, every answer was valid JSON and 0 of 16 had our fields. The model must still be asked for JSON in the prompt, or it may fill the answer with whitespace (we saw 20 characters of spaces and line breaks before a made-up `{"error": "Invalid request"}`).
- **Constrained decoding / Structured Outputs** (`{"type": "json_schema", ...}`, with `"strict": true` at OpenAI) enforces a **specific schema**: exactly these fields, these types, these allowed values. OpenAI's strict mode requires every field to be listed as required (optional ones become "type or null") and `additionalProperties: false`, and does not support some keywords (`allOf`, `not`).
- **When is each enough?** JSON mode is enough when the fields are free (for example "any metadata as JSON") or when the provider has nothing better. Use a schema whenever a program reads fixed fields. Neither replaces validation in code: the schema may not cover patterns or ranges on every server, and neither checks meaning.
- **Prompt-only** is the weakest: it works well with a strong model and a clear schema (15 of 16 for us), but "usually" is not a guarantee for a nightly pipeline.

#### 3. How does grammar-constrained decoding work, inside the model's generation loop?

- **The loop:** a language model writes one token at a time. At each step it gives every token in the vocabulary a score (**logit**), the scores go through temperature, top-k, top-p and softmax, and one token is picked.
- **The constraint:** before the pick, a **logits processor** (a hook that changes the scores) asks the **grammar** which tokens keep the answer valid. All others get **minus infinity**, so softmax gives them probability exactly 0. Sampling then chooses among the allowed tokens only; when the answer is complete, only the end-of-answer token is allowed.
- **The grammar** is the JSON grammar plus the schema, compiled into a **state machine** or a **pushdown automaton** (a state machine with a stack, which can track nested brackets). Each state knows which bytes may come next.
- **The hard part is tokens, not characters.** A token can be several characters (` "` is a space and a quote) or half a character (byte-level BPE). So the engine must know, for each state, which of about 150,000 tokens fit. Fast engines (xgrammar, Outlines, llguidance) precompute this per state, and cache it. Our teaching version instead checks the model's best tokens first, by re-reading the answer, and stops at the first allowed one with greedy decoding.
- **Details that matter:** limit whitespace, or a constrained model can write line breaks forever; check `finish_reason`, because `max_tokens` can still cut the JSON; the field order in the schema is the writing order, so put a `reasoning` field before the answer field if you want the model to think first.
- **Function calling** is the same machinery: the model writes `{"name": ..., "arguments": {...}}`, and the arguments must fit the tool's schema.

#### 4. Do structured outputs make a model slower? What does the overhead depend on?

- **Per token:** the work to find the allowed tokens at each step. In our server: 16.5 tokens per second with the schema against 17.3 without, about 5% (1% to 5% over three runs), because the model's favourite token was almost always allowed. When the model fought a schema it was not told about, it fell to 11.4, because many candidates had to be checked per step. With sampling (temperature 1.0): 15.6 against 16.6. Engines that precompute masks (xgrammar) keep the per-token cost small, and can overlap it with the graphics card's work.
- **Per schema:** turning a schema into a state machine takes time. OpenAI documents extra latency on the first request with a new schema; engines cache compiled grammars, so the cost is paid once per schema. Our grammar needs no compile step.
- **Per answer:** the number of tokens written. A tight schema can make the whole answer **faster**: our tickets were about 65 tokens, while free-form JSON answers were about 100. Short field names and enums help; free-text fields cost the most.
- **Retries:** each repair is a full extra request. Constraints reduce repairs; checks that the server cannot enforce still cause some (1 of 16 for us).
- **How to measure:** tokens per second and time per request with and without the constraint, on the same prompts, and time to first token for a new schema.

#### 5. Pydantic or dataclasses for the schemas of your data? How do you validate data at the boundary of a system?

- **Type hints** (notes such as `urgency: str`) are not checked while Python runs. A **dataclass** uses them only as documentation: `Ticket(urgency="urgent")` or even `Ticket(urgency=5)` is accepted.
- **Pydantic** validates when an object is made: types, allowed values (`Literal`), patterns, lengths, ranges, nested objects, and custom rules (`field_validator`). It **coerces** carefully (for example the text "5" can become the number 5 in its default mode, or be refused in strict mode), gives a clear list of errors with the place of each, turns JSON into Python objects and back, and writes the **JSON schema**.
- **The rule:** validate at the **boundary**, where data enters from outside (an API request, a file from another team, a message from a queue, an answer from a model), and use plain dataclasses inside, where your own code made the data and checking again only costs time. In data engineering the same idea is a **data contract** (an agreed schema between the team that produces data and the teams that use it), checked when data lands.
- **What to do with bad records:** do not let one bad row stop the whole load, and do not load a guess. Put it into a **dead-letter queue** with the error, count them, and alert when the share grows.
- In our code: `SupportTicket` (Pydantic) checks every model answer; our server's `ChatRequest` (Pydantic) checks every request, and refuses broken ones with 422.

#### 6. Write the code that robustly reads and validates JSON from a model's answer.

```python
def parse(text: str, form: type[BaseModel], rules=None) -> BaseModel:
    # 0. A model may wrap JSON in a ```json fence or add words around it.
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        raise NotValid("The answer contains no JSON object.")
    # 1. Syntax.
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError as error:
        raise NotValid(f"The answer is not valid JSON: {error}.") from None
    # 2. The schema: fields, types, allowed values, patterns.
    try:
        value = form.model_validate(data)
    except ValidationError as error:
        raise NotValid(f"The JSON does not fit the form: {explain(error)}.") from None
    # 3. Meaning: rules no schema can express.
    if rules:
        rules(value)
    return value
```

Around it: check `finish_reason == "length"` first (a cut-off answer); on `NotValid`, send the answer and the message back and retry, at most 3 times; keep every attempt for the logs; put what still fails into a dead-letter queue. Things to say in the interview: prefer server-side constrained decoding so that step 0 rarely matters; never "fix" JSON with clever string replacements that could change its meaning; errors should be short and exact, because they become the feedback; and test the parser with fences, extra words, missing fields, wrong values and invented IDs (our `tests/test_structured.py` does).

---

<!-- nav:start -->
**Previous:** [005 · Prompting techniques](005-prompting-techniques.md) · **Next:** [007 · A client that survives errors](007-a-client-that-survives-errors.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 16 iterations)
<!-- nav:end -->
