# 046 · Messy data in SQL

`DE` · `Build` · [Phase 04: Questions in SQL](README.md) · 30 minutes

**Goal:** tidy untidy data inside the database. A script makes up a small table of customer contacts, as untidy as real ones: e-mail addresses with capitals, spaces and typos, phone numbers written seven ways, lists of interests typed into one cell, and a profile in JSON. You pull the mail provider out of the addresses, unpack the lists, read the JSON, and recommend friends from mutual friends. On the real shop you find the median order value per category, the outliers of the prices, and the unusual days of revenue, and you take random samples that come out the same every time. Two views and twelve library questions keep the result.

**You will learn:** how regular expressions cut text apart, and why `trim()` is not enough; how to turn a list in one cell into rows with `UNNEST`, and back with `array_agg`; how to read JSON stored in a `jsonb` column, and the trap of a value that has two types; what `LATERAL` does, when it is slow and when it is fast, measured on this server; how to find mutual friends with a self-join; what the median and percentiles are, and why the average lies about prices; what the standard deviation and a z-score are, and two rules for outliers; how to flag an unusual day against the days before it; and how to take a sample you can take again, exactly the same.

**Words you need first:**

- **SQL and a query:** SQL is the language of databases; a query is a question written in it, `SELECT columns FROM table WHERE condition` ('SELECT and the order of execution').
- **GROUP BY and aggregate functions:** `GROUP BY` puts the rows with the same value into one group; `count`, `sum` and `avg` (the average) turn each group into one value.
- **CTE:** a named step of a query, `WITH name AS (...)`, which the next steps read like a table; a **view** is a saved query with a name ('CTEs, subqueries and views').
- **NULL and the empty text:** NULL is the database's mark for "no value here"; the empty text `''` is a value, a text with no letters in it ('NULL: the value that is not there').
- **Window function and frame:** a calculation over other rows that keeps every row, `function(...) OVER (...)`; the **frame** says which rows each row looks at, and `RANGE` counts days on the calendar instead of rows ('Window functions: running totals').
- **JSON and regular expression:** JSON is a text format for nested data, `{"newsletter": true, "channels": ["sms"]}`; a regular expression is a small language for the form of a text, such as `^OR-\d{5}$` ('Structured output').
- **First normal form:** the rule that every cell holds one value, not a list ('Keys and normal forms').
- **Index:** a sorted list of a column's values with the rows they are in, so that the database finds rows without reading the whole table ('Indexes and query plans').
- **psql:** PostgreSQL's own tool for typing SQL, which runs inside the database's container.

> **From Priya, head of the shop:** We want to e-mail customers about the things they like, but the contact list from our sign-up form is a mess: addresses in capitals, "gmial.com", phone numbers written every possible way, interests typed into one box. Before anyone sends a single e-mail, I need it tidy, and I need it done in the database, where the data lives. And when I ask what a typical order looks like, people give me the average, which a few very expensive items blow up: I want the median order value per category, and a warning on the days that look strange.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Make up the contacts, tidy text, lists and JSON, find mutual friends, compute medians, outliers and unusual days, take samples, save two views and twelve library questions | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Most are about the SQL this iteration builds on: window frames, LAG, top N per group, the row hash, first normal form and NULL. Two come from further back: the pattern of a text in a JSON schema, and what to do with a missing value before training a model. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 046` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **table** holds data in rows (records) and columns (kinds of values); a **query** is a question written in SQL, the language of databases; **NULL** is the database's mark for "no value here".

**1.** *(review: 'Window functions: running totals')* The shop sold nothing for 73 days before 23 December 2016. For that day, what does the frame `RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW` hold, over one row per day with sales? (A **frame** is the set of rows a window function looks at for the current row.)

- A. The day and the 6 rows before it, reaching back to October 2016
- B. Every row of the table
- C. Only the rows whose day lies at most 6 calendar days before 23 December: here, the day itself
- D. Nothing: RANGE needs a number column, not a date

**Your answer:**

**2.** *(review: 'Window functions: running totals')* What does `sum(revenue) OVER ()` give on each row, with nothing inside the brackets?

- A. A running total, growing row by row
- B. The revenue of the row itself
- C. An error: OVER needs an ORDER BY
- D. The total of all rows, the same on every row: without ORDER BY the frame is the whole partition

**Your answer:**

**3.** *(review: 'Window functions: comparing rows in time')* Daily revenue has one row per day **with sales**; days without a sale have no row. What does `lag(revenue) OVER (ORDER BY day)` give for a day that follows a gap of three empty days? (**LAG** gives a value from the row before the current one.)

- A. The revenue of the last day that had sales, four days earlier: LAG counts rows, not days
- B. 0, the revenue of yesterday
- C. NULL, because yesterday has no row
- D. The average of the three empty days

**Your answer:**

**4.** *(review: 'Window functions: ranking')* Snowflake, BigQuery and DuckDB can write `QUALIFY rank() OVER (...) <= 3` to keep the top three of each group. What do you write in PostgreSQL?

- A. The same: PostgreSQL 19 added QUALIFY
- B. Give the places in a CTE (or a subquery in FROM), and keep `WHERE place <= 3` in the outer query: PostgreSQL has no QUALIFY
- C. `HAVING rank() OVER (...) <= 3`
- D. `WHERE rank() OVER (...) <= 3`

**Your answer:**

**5.** *(review: 'Window functions: ranking')* Five states have exactly one seller each, and they are the states with the fewest sellers. What do `ORDER BY sellers LIMIT 3` and `ORDER BY sellers FETCH FIRST 3 ROWS WITH TIES` return?

- A. Both return all five states
- B. LIMIT 3 returns three of the five, chosen by luck; WITH TIES returns all five, because they tie with the third
- C. Both return three states, always the same three
- D. LIMIT 3 returns five; WITH TIES returns three

**Your answer:**

**6.** *(review: 'Duplicates and upserts')* Our **row hash** (a fingerprint of a row, computed with md5) writes `coalesce(x::text, '\N')` for every column before hashing. Why the `'\N'`?

- A. md5 cannot read NULL and would stop with an error
- B. It makes the hash shorter
- C. It sorts the NULLs to the end
- D. So that NULL and the empty text `''` give different hashes: otherwise a value going from empty to missing would not count as a change

**Your answer:**

**7.** *(review: 'Keys and normal forms')* A sheet has one row per customer and a cell `interests: toys, books, garden`. Which rule does it break, and what is the usual fix?

- A. The third normal form; move the interests to the orders table
- B. No rule: a list is one value
- C. The first normal form (one value in each cell); one row per customer and interest
- D. The second normal form; add a surrogate key

**Your answer:**

**8.** *(review: 'NULL: the value that is not there')* Some contacts have NULL in `email`, others the empty text `''`. Does `WHERE email IS NULL` find both?

- A. Yes: PostgreSQL stores `''` as NULL
- B. No: `''` is a value (a text with no letters), so `IS NULL` finds only the NULLs; `email = ''` finds the others
- C. No: it finds only the `''` rows
- D. It finds both, but only in a column marked NOT NULL

**Your answer:**

**9.** *(review: 'Structured output')* A JSON schema gives `order_id` the pattern `^OR-\d{5}$`, a **regular expression** (`^` the start, `\d` a digit, `{5}` exactly five times, `$` the end). Which text fits?

- A. `OR-20417`
- B. `OR-2041`
- C. `order OR-20417`
- D. `OR-204170`

**Your answer:**

**10.** *(review: 'Look before you model')* Two products have no weight. Why is it a trap to fill the missing weights with 0 before computing the weight of each parcel?

- A. 0 is not allowed in a numeric column
- B. The database refuses to add 0 to a weight
- C. Because the median weight would become NULL
- D. A weight of 0 is a false fact, not a blank: a parcel would look as if it weighed nothing. Fill with a typical value such as the median, or leave it missing, and flag it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to cut text, unpack lists and read JSON inside the database; what LATERAL does; how to find mutual friends; how to describe a set of numbers with the median, percentiles and the standard deviation; how to spot outliers and unusual days; and how to take a sample that comes out the same every time. Every new word is explained the first time it appears.

### 1. Real data is untidy, and our made-up contacts

Data typed by people is untidy. One person writes `Ana.Silva@Gmail.com `, another `ana.silva@gmial.com`, a third leaves the box empty. Before such data can be counted, it has to be **cleaned**: written the same way, repaired where the repair is certain, and marked where it is not.

The shop's data is untidy in some places, and in this iteration we use them: the table `geolocation` (map positions of zip code areas) writes the city of Sao Paulo as `sao paulo` in 135,800 rows and as `são paulo` in 24,918, and some city names hold leftovers of web pages, such as `florian&oacute;polis`. The prices of `order_items` have extreme values: the cheapest item cost 0.85 reais (the money of Brazil), the dearest 6,735.00.

But the shop has **no e-mail addresses, no phone numbers, no lists typed into one cell and no JSON**. So a script, [`src/orbit/data/contacts.py`](../../src/orbit/data/contacts.py), makes up a table `customer_contacts` for 5,000 real customers. **Everything in it is made up** except the customer ids and their cities and states. A fixed **seed** (the starting number of the random number generator) makes it the same for everyone, and running the script twice gives the same table. One row:

| contact_id | email | phone | interests | friends | profile |
|---|---|---|---|---|---|
| 7 | `rodrigo_rocha@bol.com.br` | `011 97420 4151` | `bed bath table / Housewares / telephony / bed_bath_table` | `{}` (no friends) | `{"device": "desktop", "channels": ["push", "whatsapp"], "newsletter": true, ...}` |

The untidiness is built in on purpose, with known shares: about 4% of the addresses are missing (NULL), 2% are the empty text `''`, 3% are not an address at all, 3% have a mistyped provider, 6% carry a "+tag", 12% have capital letters and 5% spaces or a tab around them. Knowing the truth lets the tests check that the cleaning finds it.

### 2. Cutting text: string functions and regular expressions

A **string** is a piece of text. PostgreSQL has small functions for it: `lower(t)` writes it in small letters, `trim(t)` removes the spaces at both ends, `split_part(t, '@', 2)` cuts `t` at every `@` and gives the second piece, `length(t)` counts its characters, and `translate(t, 'ãé', 'ae')` replaces characters one by one (we removed the accents of the city names with it: 8,011 different names became 5,969).

For anything harder there are **regular expressions**: patterns that describe the form of a text, like a stencil you hold against it. 'Structured output' used one, `^OR-\d{5}$`. The pieces used on this page:

| Piece | Means | Example |
|---|---|---|
| `^` and `$` | the start and the end of the text | `^a` = starts with a |
| `.` | any one character | `a.c` fits abc, a7c |
| `[a-z0-9._%+-]` | one character from the list (a to z, 0 to 9, and `._%+-`) | |
| `[^@]` | one character that is **not** `@` | |
| `\d`, `\D` | a digit; anything that is not a digit | |
| `\s` | a space, a tab or a line break | |
| `+`, `*`, `{2,}` | the piece before it one or more times, zero or more, two or more | `\d+` = one or more digits |
| `( )` | a group: a part of the match that can be cut out | `@(.+)$` = everything after the @ |
| `a\|b` | a or b | |

How to use them in PostgreSQL: `t ~ 'pattern'` is true when the text matches (`~*` ignores capital letters, `!~` means "does not match"); `substring(t from '@(.+)$')` gives the part that the group matched; `regexp_match(t, '^([^@]+)@(.+)$')` gives an array (a list, part 3) of all groups; `regexp_replace(t, 'pattern', 'new', 'g')` replaces every match (`'g'` for global, all of them, not only the first).

**The pattern of an address.** This page calls an address valid when, after cleaning, it fits

`^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$`

Read it out loud: "from the start, one or more letters, digits or `._%+-`; then an `@`; then one or more letters, digits, dots or hyphens; then a dot and at least two letters, up to the end". `ana.silva@gmail.com` fits; `ana.silva@@gmail.com` (two @), `ana.silva at gmail.com` (no @), `alinesoares82@` (nothing after it) and `joão.gomes@live.com` (a letter with an accent) do not. This pattern is a practical rule, not the official one: the full standard for addresses allows far more, and the only real test of an address is a message that arrives.

**The trap of trim().** `trim()` removes **spaces** only. Our addresses passed the pattern 4,478 times after `lower(trim(email))`, but 4,555 times after `lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))`, which removes spaces **and tabs** (`^\s+` = spaces or tabs at the start, `|` or, `\s+$` = at the end). The difference, 77, is exactly the number of addresses with a tab: invisible on screen, fatal for a comparison.

**Three ways to cut out the provider**, and how they differ on broken input:

| email | `split_part(e, '@', 2)` | `substring(e from '@(.+)$')` | `(regexp_match(e, '^([^@]+)@(.+)$'))[2]` |
|---|---|---|---|
| `ana.silva@gmail.com` | gmail.com | gmail.com | gmail.com |
| `ana.silva@@gmail.com` | (empty text: the piece between the two @) | @gmail.com | @gmail.com |
| `ana.silva at gmail.com` | (empty text) | NULL | NULL |

So check the address first, and cut afterwards. Then **repair what is certain**: `gmial.com`, `gamil.com` and `gmail.con` are certainly `gmail.com`. A small table of typos, joined on the provider, repairs them (`VALUES ('gmial.com', 'gmail.com'), ...` is a table written inside the query). Before the repair the count showed 17 providers, seven of them typos such as `hotmail.co` (18 addresses) and `gamil.com` (17); after it, 10. Two more tidy steps: `regexp_replace(email, '\+[^@]*@', '@')` removes a "+tag" (`ana+promo@gmail.com` is the same mailbox as `ana@gmail.com` at most providers; 266 addresses had one), and `regexp_replace(phone, '\D', '', 'g')` keeps only the digits of a phone number: `+55 11 98765-4321` becomes `5511987654321`, and its last 11 digits, `11987654321`, are the Brazilian mobile number (2 digits of area code and 9 digits). 198 numbers had only 9 digits: no area code, and no way to guess it.

### 3. Lists packed into one cell: arrays and UNNEST

`bed bath table / Housewares / telephony / bed_bath_table` is a list typed into one cell. It breaks the **first normal form** (one value in each cell, 'Keys and normal forms'): "how many contacts like housewares?" becomes a text search. The fix is to turn the list into rows. In PostgreSQL this goes through an **array**: a list of values of one type kept in one cell, written `{a,b,c}`, with its own type (`text[]` is an array of texts, `integer[]` of whole numbers).

- `string_to_array(t, ',')` cuts a text at every comma into an array. On contact 7 it gives **one** element, the whole text, because contact 7 used slashes.
- `regexp_split_to_array(t, '[,;/]')` cuts wherever the pattern matches: at a comma, a semicolon or a slash. It gives four elements.
- `unnest(array)` turns an array into **rows**, one per element, like tipping a bag of marbles onto the table. Written in `FROM`, `CROSS JOIN unnest(...)` repeats the contact's row once per element.
- `WITH ORDINALITY` after `unnest(...)` adds the position: 1, 2, 3, 4.
- `array_agg(x)` is the opposite: it collects the values of a group back into one array. `array_agg(DISTINCT x ORDER BY x)` drops repeats and sorts.

Each piece then needs tidying: `regexp_replace(lower(trim(piece)), '\s+', '_', 'g')` turns ` Housewares ` into `housewares` and `bed bath table` into `bed_bath_table`. Counted as typed, the interests showed 135 different spellings; tidied, 64 interests. The ranking changes too: by the raw text, `bed_bath_table` led with 529 contacts; tidied, it has 676, level with `sports_leisure`.

Arrays have their own tests, which the array of friends in our table uses:

| Test | Means | Contact 1 (friends `{877,1652,2679,3045,3243,3441}`) |
|---|---|---|
| `cardinality(a)` | the number of elements | 6 |
| `a @> ARRAY[877, 1652]` | a contains all of them | true |
| `a && ARRAY[1652, 9999]` | a and the other share at least one | true |
| `3045 = ANY (a)` | 3045 is one of the elements | true |

When is an array in a column right? For a short list that is always read whole and rarely searched (the tags of a photo, say). When people ask "who likes X?" or need a key per element, store one row per element, as the first normal form says.

### 4. JSON in a column: jsonb

**JSON** is a text format for nested data with six kinds of value: an object `{"key": value}`, a list `[...]` (also called an array), a string `"text"`, a number, `true` or `false`, and `null` ('Structured output'). PostgreSQL stores it in two types: `json` keeps the text as it came, `jsonb` parses it once into a binary form (the "b"), which is faster to search and can be indexed. Use `jsonb`. The `profile` of contact 1:

```json
{"device": "mobile", "signup": "2018-08-01", "channels": ["email", "whatsapp"],
 "address": {"city": "rio de janeiro", "state": "RJ"}, "newsletter": false}
```

The operators, on that profile:

| Operator | Gives | Example | Result |
|---|---|---|---|
| `->` | the value of a key, **as JSON** | `profile -> 'address'` | `{"city": "rio de janeiro", "state": "RJ"}` |
| `->>` | the value of a key, **as text** | `profile -> 'address' ->> 'city'` | `rio de janeiro` |
| `#>>` | the value at a path, as text | `profile #>> '{address,state}'` | `RJ` |
| `?` | does the key exist? | `profile ? 'newsletter'` | true |
| `@>` | does it contain this piece? | `profile @> '{"device": "mobile"}'` | true here, and for 3,149 contacts in all |
| `jsonb_typeof(j)` | the kind of value | `jsonb_typeof(profile -> 'channels')` | `array` |
| `jsonb_array_elements_text(j)` | one row per element of a JSON list | over `profile -> 'channels'` | `email`, `whatsapp` |

`->` keeps JSON (to go deeper), `->>` gives text (to compare or cast: `(profile ->> 'signup')::date` turns the text into a date). PostgreSQL 17 and later also have `JSON_TABLE`, which turns a JSON document into rows and columns in one step.

**One key, two types.** JSON does not force a type on a key. In our profiles, `newsletter` is `true` or `false` 4,294 times, the **text** `"yes"` or `"no"` 304 times, and missing 402 times. `jsonb_typeof(profile -> 'newsletter')` shows it: `boolean` or `string`. Counted naively, `profile -> 'newsletter' = 'true'`, 1,913 contacts want the newsletter; reading `"yes"` as yes too, 2,050. A JSON column moves the work of checking types from the moment of writing to every query that reads it.

### 5. LATERAL: a subquery that sees the row on its left

A subquery in `FROM` normally cannot see the other tables of the same `FROM`. Try it and PostgreSQL says: `invalid reference to FROM-clause entry for table "c"`, and suggests the fix: `HINT: To reference that table, you must mark this subquery with LATERAL.`

**LATERAL** put before a subquery in `FROM` lets it use the columns of the tables to its left, and runs it **once for every row on the left**, like a waiter who asks each guest at the table for their own order. Two forms: `CROSS JOIN LATERAL (...)` keeps only the rows for which the subquery returns something; `LEFT JOIN LATERAL (...) ON true` keeps every row, with NULL where it returns nothing (`ON true` because there is nothing else to match on).

Three uses on this page:

1. **The top row for each row.** "Which category has each contact bought most often?" is a subquery that counts the person's items per category, sorts, and keeps `LIMIT 1`. With LATERAL, it runs for each contact with that contact's `person`. `LIMIT 3` gives the **top N per group**, another way to do what 'Window functions: ranking' did with ROW_NUMBER: the three dearest items of telephony were 2,428.00, 2,299.99 and 1,520.88 reais.
2. **Naming a computed value.** `CROSS JOIN LATERAL (SELECT lower(regexp_replace(c.email, ...)) AS email_clean) AS e` computes the cleaned address once per row and gives it a name that the rest of the query uses. Our view `contacts_clean` is built this way.
3. **`unnest` is LATERAL already.** A function in `FROM` may always use the columns to its left: `FROM customer_contacts AS c CROSS JOIN unnest(c.friends)` needs no keyword.

**What it costs.** "Once per row" can be slow. We timed the most bought category of the first 500 contacts, three ways (medians of 3 runs):

| Way | Time |
|---|---|
| `LEFT JOIN LATERAL`, no index for the search | 6,396 ms |
| one join of all 500 people with their orders, then `ROW_NUMBER` | 23.8 ms |
| `LEFT JOIN LATERAL`, after an index on `customers(customer_unique_id)` and one on `orders(customer_id)` | 12.0 ms |

Without an index, each of the 500 runs reads the whole tables `customers` and `orders` to find one person: 500 times the work. One join reads them once for everyone. With the two indexes, each run finds its person's rows directly, and LATERAL becomes the fastest. So LATERAL is good when the subquery can use an index and the outer rows are few, or when you need `LIMIT` per row; it is a trap over many rows with nothing to search by. (The script builds the indexes inside a transaction and throws them away, so the database stays unchanged.)

### 6. Friends of friends: mutual friends

"People you may know" suggests the people with whom you share the most friends. Our made-up contacts keep their friends as an array (friendship goes both ways: if A lists B, B lists A). The recipe:

1. **An edge list:** `unnest` the arrays into a table of pairs (person, friend), one row per friendship and direction. Our 10,532 friendships give 21,064 rows.
2. **A self-join on the friend:** join the edge list to itself where `b.friend = a.friend`. Each row then says "a and b both know this friend". `GROUP BY a.person, b.person` and `count(*)` give the number of mutual friends of each pair. `b.person > a.person` keeps each pair once; `b.person <> a.person` keeps both directions, for a list per person.
3. **Leave out the people who are friends already:** `NOT EXISTS (SELECT 1 FROM edges WHERE person = a.person AND friend = b.person)`.
4. **Keep the best suggestion per person:** `DISTINCT ON (person) ... ORDER BY person, mutual_friends DESC, other`, or LATERAL with `LIMIT 1`.

Contacts 1631 and 4807 are not friends, but share four friends: `{3364,3748,3912,4222}` (`ARRAY(SELECT unnest(a.friends) INTERSECT SELECT unnest(b.friends))` finds them: `INTERSECT` keeps what both lists hold). 4,488 contacts get a suggestion. The self-join's cost grows with the square of the number of friends of each friend: a friend with n friends makes n × (n − 1) pairs of people who share them. In a real social network with people who have thousands of friends, this is computed in a batch and stored, not on every page view.

### 7. The middle value: median and percentiles

The **average** (the mean) adds up all values and divides by how many there are. The **median** is the middle value when the values are sorted: half are below it, half above. For 10, 20, 30, 40 and 1000 the average is (10 + 20 + 30 + 40 + 1000) ÷ 5 = **220**, a value that no one paid; the median is **30**. One extreme value drags the average and leaves the median alone. That is why house prices and salaries are reported as medians.

The prices of the shop are like that: the average item cost **120.65** reais, the median **74.99**, and only 32,128 of the 112,650 items (28.5%) cost more than the average. A few very expensive items pull it up.

A **percentile** generalizes the median: the 90th percentile is the value below which 90% of the values lie. The 25th, 50th and 75th are the **quartiles** (Q1, the median, Q3). For the prices: Q1 = 39.90, median 74.99, Q3 = 134.90, 90th percentile 229.80, 99th percentile 890.00. The **mode** is the most frequent value: 59.90.

In PostgreSQL these are **ordered-set aggregates**, written with `WITHIN GROUP (ORDER BY ...)`:

- `percentile_cont(0.5) WITHIN GROUP (ORDER BY price)` is the median, **continuous**: when the place of the percentile falls between two values, it takes a value between them. The place is fraction × (n − 1), counting the sorted values from 0. Read it "the fraction times one less than the number of values". For 10, 20, 30, 40 and the median: 0.5 × 3 = 1.5, halfway between the values at places 1 and 2 (20 and 30): **25**. For the 90th percentile: 0.9 × 3 = 2.7, seven tenths of the way from 30 to 40: **37**.
- `percentile_disc(0.5) WITHIN GROUP (ORDER BY price)` is **discrete**: always one of the real values, the first whose share of values at or below it reaches the fraction. For 10, 20, 30, 40: 20 (two of four values, 50%, are at or below 20).
- `percentile_cont(ARRAY[0.25, 0.5, 0.75])` gives several at once, as an array.
- `mode() WITHIN GROUP (ORDER BY price)` gives the most frequent value.

`percentile_cont` works on numbers of type `double precision` (and on lengths of time), so a `numeric` price comes back as a `double precision`: round it with `round(x::numeric, 2)`. And it **cannot be a window function**: `percentile_cont(0.5) WITHIN GROUP (ORDER BY price) OVER ()` fails with `OVER is not supported for ordered-set aggregate percentile_cont`. For a median per group next to every row, compute it per group with `GROUP BY` and join it back; for a moving median, use LATERAL (part 9). Computing a median needs the values sorted, which costs more than an average; very large systems use approximate percentiles instead.

**The median order value per category,** the interview question. First decide the **grain**, what one value stands for: here, one order in one category, with its value = the sum of the prices of the order's items in that category. (An order with a lamp and two books counts once in each category.) Then the median per category:

| category | orders | average | median | average ÷ median |
|---|---|---|---|---|
| bed_bath_table | 9,417 | 110.12 | 88.00 | 1.25 |
| health_beauty | 8,836 | 142.45 | 84.99 | 1.68 |
| watches_gifts | 5,624 | 214.26 | 139.90 | 1.53 |
| telephony | 4,199 | 77.08 | 29.99 | 2.57 |

In telephony the average is 2.57 times the median: mostly cheap phone accessories and a few phones. A manager who reads "typical telephony order: 77 reais" is wrong by more than double. There are 74 categories in all, counting the two that `category_translation` does not translate and "(none)" for the 610 products without a category. Medians work on time too: delivered orders took on average 12 days 13 hours, with a median of **10 days 5 hours** and a 90th percentile of 23 days.

### 8. Spread and outliers

Two sets of numbers can have the same average and look nothing alike: 30, 30, 30 and 10, 20, 60 both average 30. The **spread** says how far the values lie from their average.

The **variance** is the average of the squared distances from the average; the **standard deviation** (σ, the Greek letter sigma) is its square root, back in the units of the values. For 10, 20, 60 with average 30:

  variance = ((10 − 30)² + (20 − 30)² + (60 − 30)²) ÷ n = (400 + 100 + 900) ÷ 3 = 466.67, so σ = √466.67 = **21.60**

Read it: "take each value minus the average, square it, add them up, divide by the number of values, and take the square root". Squaring makes every distance positive and weighs big distances more. That is the **population** standard deviation, `stddev_pop`, for when the values are everything there is. When the values are a **sample** of something bigger, divide by n − 1 instead: 1,400 ÷ 2 = 700, σ = **26.46**: `stddev_samp`, which is also what plain `stddev` means in PostgreSQL. Dividing by n − 1 corrects for a sample's values sitting closer to their own average than to the true one. With 112,650 prices the two agree to the cent (183.63).

A **z-score** says how many standard deviations a value is from the average: z = (value − average) ÷ σ. The dearest item, 6,735.00: (6,735.00 − 120.65) ÷ 183.63 = **36.0**. An **outlier** is a value far away from the others. Two common rules:

- **The 3-sigma rule:** an outlier has |z| > 3 (the bars `| |` mean "without its sign": −4 counts as 4). For prices that line is 120.65 + 3 × 183.63 = 671.56 reais, and **1,966** items lie above it.
- **Tukey's fences** (after the statistician John Tukey): compute the **IQR**, the interquartile range, Q3 − Q1 = 134.90 − 39.90 = 95.00. The fences are Q1 − 1.5 × IQR and Q3 + 1.5 × IQR: −102.60 and **277.40**. Outside them is an outlier: **8,427** items above, none below.

Why so different? The 3-sigma rule is built for numbers that pile up evenly around the average (a bell-shaped curve). Prices are **skewed**: many cheap, a long tail of dear ones. The tail inflates σ itself, so the 3-sigma line moves far out and the outliers hide behind the size they created. Quartiles hardly move when the extreme values grow, so Tukey's fences are **robust** (not pushed around by the outliers). For skewed data, prefer them, or take the logarithm of the values first.

**Outliers depend on the group.** A 500-reais item is normal in watches_gifts (upper fence 435.07) and extreme in telephony (fence 89.52). Computed inside each category, 9,367 items lie above their own category's fence; 2,501 of them are below the overall fence of 277.40, so the overall rule misses them; and 1,561 items above the overall fence are normal for their category. An outlier is not an error: Black Friday is real. Flag it, look at it, and decide; deleting it hides the most interesting row. The freight shows other oddities worth a look: 383 items had free delivery (0.00) and 4,124 had a delivery dearer than the item.

### 9. Unusual days

"Flag the unusual days" asks a z-score of each day against what was **usual just before it**: a growing shop that made 30,000 reais a day in 2018 would flag every day as unusual against the 2017 average. So each day gets a **rolling baseline**: the average and the standard deviation of the 28 days before it, with a window frame:

```sql
WINDOW w AS (ORDER BY day RANGE BETWEEN INTERVAL '28 days' PRECEDING
                                AND INTERVAL '1 day' PRECEDING)
```

`RANGE` counts calendar days ('Window functions: running totals'), so a gap in the data does not stretch the window; `1 day PRECEDING` leaves the day itself out, otherwise Black Friday would raise its own baseline. Twenty-eight days hold every weekday four times. A day is **unusual** when it has at least 20 days of history and |revenue − average| > 3 × σ. Black Friday 2017: (152,653.74 − 24,377.66) ÷ 6,974.85 = **z = 18.39**. Ten days of the shop are flagged; besides Black Friday, the Monday and the Thursday of its week (z = 6.45 and 3.69), and seven other days, all of them **above** their baseline.

None of the low days is flagged, and that is a lesson. In August 2018 the revenue fades because the data was taken while the days were filling: 9,633.61 on the 24th, 1,546.04 on the 29th. But each fading day enters the baseline of the next one, so σ grows (from 9,146 to 13,923) and the z-score of 29 August is only −2.08. This is called **masking**: earlier unusual values widen the baseline and hide the later ones. Remedies: a baseline that ignores flagged days, a robust baseline such as the median (since `percentile_cont` has no OVER, a LATERAL subquery computes the median of the 28 days before each day: 23,160.28 before Black Friday), or a fixed rule such as "below half of the median".

### 10. Reproducible sampling

A **sample** is a part of the rows chosen at random, to look at a big table quickly or to test an idea. A **reproducible** sample comes out the same every time: a colleague, a test or you next week get the same rows. Four ways in PostgreSQL:

- **random() and setseed().** `random()` gives a number from 0 up to (not including) 1, new on every call. `setseed(0.46)` sets the seed (a number from −1 to 1) for the rest of the session: after it, the series of numbers repeats. `SELECT setseed(0.46); SELECT ... FROM orders ORDER BY random() LIMIT 5;` gives the same 5 orders every time, as long as the table and the order in which the database reads it stay the same. `ORDER BY random()` sorts the whole table, which is slow on big tables.
- **TABLESAMPLE BERNOULLI (p)** after a table name keeps each row with a chance of p percent; it reads every row.
- **TABLESAMPLE SYSTEM (p)** keeps each **block** (a page of 8 kB of rows on disk) with a chance of p percent, with all its rows; it reads only the pages it keeps, so it is very fast.
- **REPEATABLE (seed)** after either one: the PostgreSQL 19 documentation says that "two queries that specify the same seed and argument values will select the same sample of the table, if the table has not been changed meanwhile."

That last condition matters: a new row, or a deleted one, can change the whole sample. The way that survives changes is **sampling by a hash**: a **hash** turns a text into a number that looks random but is always the same for the same text (md5, from 'Duplicates and upserts'). The **bucket** of an order is a number from 0 to 99 computed from the hash of its id:

```sql
('x' || left(md5(order_id), 8))::bit(32)::bigint % 100
```

Read it from the inside: the first 8 hexadecimal characters of the hash, read as a 32-bit number, and the rest of its division by 100. Order `00010242fe8c...` has the hash `13f5aa7e...`, which is the number 334,867,070, bucket **70**. "Bucket below 10" is a 10% sample: 10,063 of 99,441 orders (10.12%). The same order is always in it or always out, on every database, in Python as in SQL, and when new orders arrive the old ones keep their place. The same idea splits users into the groups of an experiment.

We timed about 1% of `geolocation` (1,000,163 rows) on this server, medians of 7 runs, and took 20 samples of 1% with each TABLESAMPLE method (seeds 1 to 20) to see how much the average latitude of a sample jumps:

| Method | Time | Rows | Average latitude (whole table: −21.176) |
|---|---|---|---|
| count of the whole table (the yardstick) | 41.4 ms | 1,000,163 | −21.176 |
| `TABLESAMPLE SYSTEM (1) REPEATABLE (46)` | 1.6 ms | 11,254 | −22.220; 20 seeds: σ = 0.663 |
| `TABLESAMPLE BERNOULLI (1) REPEATABLE (46)` | 31.0 ms | 9,984 | −21.147; 20 seeds: σ = 0.049 |
| `WHERE random() < 0.01` | 42.4 ms | about 9,900 to 10,100 | changes every run |
| `ORDER BY random() LIMIT 10000` | 174.0 ms | 10,000 | changes every run |
| hash bucket < 1 (md5 of each row) | 459.0 ms | 9,836 | −21.213 |

SYSTEM is twenty times faster than BERNOULLI, but **less random**: the rows of `geolocation` sit on disk in the order of their zip codes (PostgreSQL's statistics, the view `pg_stats`, give a correlation of 0.99999 between the zip code and the position on disk, where 1 would be a perfect order), so one block holds neighbours, and a sample of whole blocks holds clumps of neighbours. Its 11,254 rows came from 2,288 zip prefixes, BERNOULLI's 9,984 rows from 6,024, and the average latitude of SYSTEM's samples jumped thirteen times more from seed to seed. The hash costs the most here, because md5 runs on every row; it pays when the sample must stay the same as the data grows.

### Key terms

| Term | Meaning |
|---|---|
| **Data cleaning** | Making data written in many ways the same, repairing what is certain and marking what is not |
| **Regular expression** | A pattern for the form of a text, such as `^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$` for an e-mail address |
| **`~` (match operator)** | True when a text matches a regular expression; `~*` ignores capital letters, `!~` means "does not match" |
| **regexp_replace** | Replaces what a regular expression matches; with `'g'`, every match |
| **split_part** | Cuts a text at a separator and gives the piece with a given number |
| **Array** | A list of values of one type in one cell, written `{a,b,c}`; type `text[]`, `integer[]` |
| **UNNEST** | Turns an array into rows, one per element; `WITH ORDINALITY` adds the position |
| **array_agg** | The opposite of UNNEST: collects the values of a group into one array |
| **JSON** | A text format for nested data: objects, lists, strings, numbers, true/false and null |
| **jsonb** | PostgreSQL's type for JSON stored parsed, in binary form: faster to search than `json` |
| **-> and ->>** | Take a key out of JSON: `->` gives JSON, `->>` gives text; `#>>` takes a path |
| **LATERAL** | A subquery in FROM that may use the columns of the tables to its left; it runs once per row on the left |
| **Edge list** | A table of pairs (person, friend), one row per friendship and direction |
| **Mutual friend** | Someone who is a friend of both people of a pair |
| **Median** | The middle value when the values are sorted; half below, half above |
| **Percentile** | The value below which a given share of the values lie; the 90th has 90% below it |
| **Quartiles** | The 25th, 50th and 75th percentiles (Q1, the median, Q3) |
| **percentile_cont / percentile_disc** | PostgreSQL's percentiles: continuous (between two values when needed) or discrete (always a real value) |
| **Mode** | The most frequent value |
| **Ordered-set aggregate** | An aggregate written with `WITHIN GROUP (ORDER BY ...)`, such as percentile_cont; it cannot run with OVER |
| **Variance** | The average of the squared distances of the values from their average |
| **Standard deviation** | The square root of the variance: a typical distance from the average; `stddev_pop` divides by n, `stddev_samp` by n − 1 |
| **Z-score** | (value − average) ÷ standard deviation: how many standard deviations a value is from the average |
| **Outlier** | A value far away from the others; not necessarily an error |
| **IQR** | The interquartile range, Q3 − Q1 |
| **Tukey's fences** | Q1 − 1.5 × IQR and Q3 + 1.5 × IQR; values outside them are outliers |
| **Skewed data** | Values with a long tail on one side, such as prices: the average lies far from the median |
| **Robust** | Not pushed around by extreme values: the median and the quartiles are robust, the average and σ are not |
| **Rolling baseline** | The average and spread of the days just before each day, the "usual" to compare it with |
| **Masking** | Earlier unusual values widen the baseline and hide later ones |
| **Reproducible sampling** | Taking a random sample that comes out the same every time |
| **TABLESAMPLE** | A clause after a table name that reads a random part of it: BERNOULLI by row, SYSTEM by block; REPEATABLE (seed) repeats it |
| **setseed** | Sets the seed of random() for the session, so that the series of numbers repeats |
| **Hash sampling** | Keeping the rows whose key hashes into chosen buckets: the same rows every time, even as data grows |

### Common mistakes

- Cleaning with `trim()` and missing the tabs: 77 of our addresses. Use `regexp_replace(t, '^\s+|\s+$', '', 'g')`.
- Cutting the provider before checking the address: `split_part` on `ana@@gmail.com` gives an empty text, `substring` gives `@gmail.com`.
- Counting typed lists as they are: 135 spellings instead of 64 interests, and the wrong one on top.
- Treating NULL and `''` as the same, or counting only one of them as "no e-mail".
- Reading a JSON key with `->` and comparing it to text, or forgetting that the same key can hold `true` and `"yes"`.
- A LATERAL subquery over thousands of rows with no index to search by: 6.4 s for 500 contacts, 23.8 ms as one join.
- Reporting the average of skewed numbers as "typical": telephony's average order is 2.57 times its median.
- Not saying the grain of a median: per item, per order, or per order and category give different answers.
- Writing `percentile_cont(...) OVER (...)`: it is not allowed. Group and join back, or use LATERAL.
- Using the 3-sigma rule on skewed data: the outliers inflate σ and hide. Use Tukey's fences, or the logarithm.
- Deleting outliers without looking: Black Friday is an outlier, and it is real.
- A baseline that includes the day itself, or that has swallowed earlier unusual days (masking).
- Believing `REPEATABLE` gives the same sample forever: only while the table is unchanged. Hash the key instead.
- Using `TABLESAMPLE SYSTEM` for statistics on data stored in clumps: fast, but its samples jump thirteen times more here.

### Read more

- PostgreSQL docs, [*Pattern Matching*](https://www.postgresql.org/docs/current/functions-matching.html): `~`, `regexp_match`, `regexp_replace`, `regexp_split_to_array`, and the full language of regular expressions.
- PostgreSQL docs, [*Array Functions and Operators*](https://www.postgresql.org/docs/current/functions-array.html) and [*JSON Functions and Operators*](https://www.postgresql.org/docs/current/functions-json.html); [*JSON Types*](https://www.postgresql.org/docs/current/datatype-json.html) on `json` against `jsonb`.
- PostgreSQL docs, [*Table Expressions*](https://www.postgresql.org/docs/current/queries-table-expressions.html): LATERAL subqueries and functions in FROM.
- PostgreSQL docs, [*Aggregate Functions*](https://www.postgresql.org/docs/current/functions-aggregate.html): `percentile_cont`, `percentile_disc`, `mode`, `stddev_samp`, `stddev_pop`.
- PostgreSQL docs, [*SELECT*](https://www.postgresql.org/docs/current/sql-select.html) (the TABLESAMPLE clause) and [*Mathematical Functions*](https://www.postgresql.org/docs/current/functions-math.html) (`random`, `setseed`).
- NIST/SEMATECH *e-Handbook of Statistical Methods*, [*What are outliers in the data?*](https://www.itl.nist.gov/div898/handbook/prc/section1/prc16.htm): Tukey's fences, explained by a standards institute.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`, with the database running (`docker compose -f infra/docker-compose.yml ps` says `healthy`). No graphics card is needed.

The SQL of this iteration is in the folder [`sql/046-messy-data-in-sql/`](../../sql/046-messy-data-in-sql/). Every file starts with a comment that says how to run it and what it does, and every query in it has a line `-- question:` with its question in plain English. They all run the same way: **psql** (PostgreSQL's tool for SQL) inside the container reads the file from this computer:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/FILE.sql
```

(`docker exec -i` runs a command inside the container `orbit-postgres` and passes it what comes after `<`, the file; `-U orbit` is the user, `-d orbit` the database.) The six practice files only read. Two queries fail on purpose, to show an error; psql prints it and goes on.

**What stays in the database after this practice:** the made-up table `customer_contacts` and the two views `contacts_clean` and `unusual_days`, all from step 1 (a **view** is a saved query, it stores no rows). To remove all three: `DROP VIEW contacts_clean, unusual_days; DROP TABLE customer_contacts;`. Reloading the shop with the loader keeps the table and the views only if it does not touch them; run step 1 and `clean_views.sql` again if they are gone.

### 1. Make up the contacts, and create the two views (1 min)

[`src/orbit/data/contacts.py`](../../src/orbit/data/contacts.py) reads the real customers who bought something, picks 5,000 of them with a fixed seed, makes up an untidy e-mail, phone, interests, friends and JSON profile for each, and writes the table `customer_contacts` in one transaction. Read the text at the top of the file while it runs (about 2 seconds):

```bash
uv run python -m orbit.data.contacts
```

It prints:

```
5,000 made-up contacts in customer_contacts
  e-mail: 4,698 given, 191 NULL, 111 empty
  phone missing: 313
  interests NULL: 260, empty: 236
  friendships: 10,532; contacts without friends: 432
  newsletter in the profile: 'missing' 402, 'no' 167, 'yes' 137, False 2,381, True 1,913
wrote table customer_contacts. To remove it: DROP TABLE customer_contacts CASCADE;
```

Run it again: the same numbers. The script creates the table if it does not exist and empties it if it does (with `TRUNCATE`), so views built on it stay in place.

Then create the product of this iteration, two views, with [`clean_views.sql`](../../sql/046-messy-data-in-sql/clean_views.sql):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
    < sql/046-messy-data-in-sql/clean_views.sql
```

`-v ON_ERROR_STOP=1` stops at the first error; `-1` runs the whole file as one transaction. `contacts_clean` gives one tidy row per contact: the cleaned address, whether it is valid, the provider with typos repaired, the 11-digit phone, the interests as an array without repeats, the newsletter as true, false or NULL, the device, channels, city, state, signup day and friends. `unusual_days` gives each day's revenue against the 28 days before it, with its z-score and the flag `is_unusual`. Steps 3 to 5 read them; the next steps explain every piece of them.

### 2. Cut text apart (2 min)

[`1_text_and_regex.sql`](../../sql/046-messy-data-in-sql/1_text_and_regex.sql) sorts the addresses into four kinds, shows the trap of `trim()`, cuts the provider in three ways, counts the providers before repair, removes the +tags, keeps the digits of the phones, and looks at the real city names of `geolocation`:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/1_text_and_regex.sql
```

What to look at, in the order it prints:

- The first rows: `Alinesantos55@Hotmail.Com`, `andré.costa@gmail.com`, `+5511928480448`, `bed bath table / Housewares / ...`. This is what "typed by people" looks like.
- 191 NULL, 111 empty, 143 broken, 4,555 that look like an address. After `trim()` only 4,478 pass; 77 addresses hide a tab.
- The broken ones: two @, a word instead of @, nothing after @, an accented letter.
- `split_part` on `ana.silva@@gmail.com` gives an empty text, `substring` gives `@gmail.com`: check first, cut afterwards.
- 17 providers before repair, seven of them typos (`hotmail.co` 18, `gamil.com` 17, ...).
- The phones in eight shapes (every digit shown as `#`), and their digits: 2,533 numbers have 11 digits, 665 have 12 (a leading 0), 1,291 have 13 (a leading 55), and 198 only 9 (no area code).
- `sao paulo` 135,800 rows, `são paulo` 24,918, `sp` 3; 8,011 city names, 5,969 without accents; and names such as `florian&oacute;polis`.

### 3. Lists, arrays and JSON (2 min)

[`2_lists_and_json.sql`](../../sql/046-messy-data-in-sql/2_lists_and_json.sql) cuts the typed interests into arrays and rows, counts them before and after tidying, uses the array of friends, reads the JSON profile, and shows the trap of the newsletter's two types. It also reads the view `contacts_clean` from step 1:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/2_lists_and_json.sql
```

Look at contact 7: `string_to_array(..., ',')` gives one element (it used slashes), `regexp_split_to_array(..., '[,;/]')` gives four, and `unnest ... WITH ORDINALITY` turns them into four numbered rows, `bed_bath_table` twice. Then 135 spellings against 64 tidy interests; the array tests on contact 1 (`@>`, `&&`, `= ANY`); `->` against `->>` on the profile; the four channels; 3,149 mobile users found with `@>`; and the newsletter: `boolean` 4,294 times, `string` 304 times, missing 402 times, so 1,913 naive yeses against 2,050.

### 4. LATERAL and mutual friends (1 min)

[`3_lateral_and_friends.sql`](../../sql/046-messy-data-in-sql/3_lateral_and_friends.sql) first shows the error of a subquery without LATERAL (with PostgreSQL's hint), then finds each contact's most bought category with **LATERAL** (a subquery in FROM that runs once per row on its left), counts how many people named a category they really bought, finds the three dearest items of three categories with `LATERAL ... LIMIT 3`, and builds "people you may know" from mutual friends:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/3_lateral_and_friends.sql
```

What we got: of 4,504 contacts with interests, 2,881 (64.0%) named a category they bought (the generator put a bought category first for 60% of the people; chance did the rest). The edge list has 21,064 rows for 10,532 friendships; contacts 1631 and 4807 share four friends; the best suggestions have four mutual friends.

### 5. Medians, outliers and unusual days (2 min)

[`4_median_and_percentiles.sql`](../../sql/046-messy-data-in-sql/4_median_and_percentiles.sql) compares the average and the median, `percentile_cont` and `percentile_disc`, describes the prices, answers the interview question (the **median** order value per category; the median is the middle value of the sorted values), shows that a median cannot run with OVER, and takes the median of the delivery times. [`5_spread_and_outliers.sql`](../../sql/046-messy-data-in-sql/5_spread_and_outliers.sql) computes both standard deviations of 10, 20, 60, counts the outliers of the prices with the 3-sigma rule and Tukey's fences, overall and per category, looks at strange freight, and lists the unusual days:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/4_median_and_percentiles.sql
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/5_spread_and_outliers.sql
```

Find in the output: average 220 and median 30 of the five small numbers; 25 and 20 for the two medians of 10, 20, 30, 40; prices average 120.65, median 74.99; the table of medians per category, with telephony's 77.08 against 29.99; `OVER is not supported for ordered-set aggregate percentile_cont`; a median delivery of 10 days 05:13:10. In the second file: 21.60 and 26.46; 1,966 items above three sigmas against 8,427 above the fence; the fences per category (telephony 89.52, watches_gifts 435.07); the ten unusual days with Black Friday at z = 18.39; and the fading last days of August 2018, none of them flagged.

### 6. Samples you can take again (1 min)

[`6_sampling.sql`](../../sql/046-messy-data-in-sql/6_sampling.sql) uses `random()` with and without `setseed()`, picks 5 orders with `ORDER BY random()`, takes 1% of `geolocation` with `TABLESAMPLE BERNOULLI` and `SYSTEM`, with and without `REPEATABLE`, and takes a 10% sample of the orders by the hash of their id. Run it **twice** and compare:

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/6_sampling.sql
```

The same in both runs: the three numbers after `setseed(0.46)` (0.779586, 0.104252, 0.626493 for us), the 5 orders, the 9,984 rows of `BERNOULLI (1) REPEATABLE (46)` (twice in each run), the 11,254 rows of `SYSTEM (1) REPEATABLE (46)`, and the 10,063 orders of the hash sample. Different in each run: the first three random numbers and the samples without a seed. The hash sample keeps the shares of the order statuses: 97.02% delivered in all orders, 97.04% in the sample.

### 7. Check it and measure it (1 min)

```bash
uv run python -m orbit.data.messy
uv run pytest tests/test_messy.py
uv run python -m orbit.data.question_library
uv run python sql/046-messy-data-in-sql/measure.py --runs 7
```

The first command runs [`src/orbit/data/messy.py`](../../src/orbit/data/messy.py), which prints a short report from the two views (4,555 good addresses, 4,489 full phone numbers, 2,050 who want the newsletter, the providers, the ten unusual days). The same file holds the **Python twins** of the SQL: the cleaning of an address, a phone and a list, the reading of the newsletter, `percentile_cont`, `percentile_disc`, Tukey's fences, the unusual days and the hash bucket, each written again in Python.

The tests, [`tests/test_messy.py`](../../tests/test_messy.py), check the twins on the examples of this page and against **numpy** (a Python library for numbers, whose `percentile` with `method="linear"` is `percentile_cont`), and check the generator: the same seed gives the same contacts, friendship goes both ways, every kind of untidiness is there. The last test writes the contacts and runs `clean_views.sql` inside a transaction that it throws away, and compares every one of the 5,000 rows of `contacts_clean`, every unusual day, 500 hash buckets and two percentiles with the twins; it is skipped when the database is not running.

The question library (the questions of the phase in plain English, each with its checked query) gets twelve entries from [`library.sql`](../../sql/046-messy-data-in-sql/library.sql): the median order value per category, the price percentiles, the price outliers per category, the unusual days, the median delivery days per state, the 10% hash sample, the contacts per provider, the broken addresses, the contacts per interest, the newsletter per device, people you may know, and the share of contacts who bought one of their interests. The contact entries read the made-up table, so step 1 must have run.

The last command, [`measure.py`](../../sql/046-messy-data-in-sql/measure.py), times the five ways of sampling and LATERAL against a join (about a minute; it changes nothing). Ours:

```
About 1% of geolocation, medians of 7 runs:
  full count (yardstick)               41.4 ms   1,000,163 rows   average latitude -21.176
  TABLESAMPLE SYSTEM (1)                1.6 ms      11,254 rows   average latitude -22.220
  TABLESAMPLE BERNOULLI (1)            31.0 ms       9,984 rows   average latitude -21.147
  WHERE random() < 0.01                42.4 ms       9,949 rows   average latitude -21.158
  ORDER BY random() LIMIT 10000       174.0 ms      10,000 rows   average latitude -21.211
  hash bucket < 1 (of 100)            459.0 ms       9,836 rows   average latitude -21.213

Average latitude of 20 samples of 1% (seeds 1 to 20):
  SYSTEM     from -22.089 to -19.633, standard deviation 0.663
  BERNOULLI  from -21.252 to -21.053, standard deviation 0.049

Most bought category of 500 contacts, medians of 3 runs:
  LATERAL, once per contact         6396.2 ms
  one join + ROW_NUMBER               23.8 ms
  LATERAL with two indexes            12.0 ms
  same answer: True (495 contacts with a category)
```

We ran it three times: SYSTEM 1.6 to 1.7 ms, BERNOULLI 28.1 to 36.1 ms, the hash 459 to 529 ms; LATERAL without indexes 6,378 to 6,501 ms, the join 22.8 to 23.8 ms, LATERAL with indexes 10.3 to 12.0 ms. Yours will differ a little: other programs use the same server.

### What you built

- The made-up contacts, with untidiness built in on purpose: [`src/orbit/data/contacts.py`](../../src/orbit/data/contacts.py)
- Six practice files, each query with its question in plain English: [`sql/046-messy-data-in-sql/`](../../sql/046-messy-data-in-sql/)
- The views `contacts_clean` and `unusual_days`: [`clean_views.sql`](../../sql/046-messy-data-in-sql/clean_views.sql)
- The Python twins of the cleaning and the statistics, and a report: [`src/orbit/data/messy.py`](../../src/orbit/data/messy.py)
- Twelve questions with their checked queries for the question library: [`library.sql`](../../sql/046-messy-data-in-sql/library.sql)
- A measuring script, sampling and LATERAL: [`measure.py`](../../sql/046-messy-data-in-sql/measure.py)
- Tests: [`tests/test_messy.py`](../../tests/test_messy.py)

**For the assistant:** contact details come from `contacts_clean`, never from the raw `customer_contacts`, and they are made up. "Typical" order values are medians, with the grain said out loud. An unusual day comes from `unusual_days`; a low day there may be masked, so say so.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **regular expression** is a pattern for the form of a text; **UNNEST** turns an array (a list in one cell) into rows; **LATERAL** lets a subquery in FROM use the row on its left; the **median** is the middle value of the sorted values; the **standard deviation** is a typical distance from the average.

**1.** 4,478 addresses passed the pattern after `lower(trim(email))`, but 4,555 after `lower(regexp_replace(email, '^\s+|\s+$', '', 'g'))`. Why?

- A. `regexp_replace` also repairs the mistyped providers
- B. `trim` removes the capital letters too
- C. `trim` removes spaces only; 77 addresses had a tab around them, which `\s` also matches
- D. `lower` works differently after `trim`

**Your answer:**

**2.** What does `split_part('ana.silva@@gmail.com', '@', 2)` give?

- A. `gmail.com`
- B. `@gmail.com`
- C. An empty text: the second piece is the nothing between the two @
- D. NULL

**Your answer:**

**3.** Contact 7 typed `bed bath table / Housewares / telephony / bed_bath_table`. Why does `string_to_array(interests, ',')` give one element, and what gives four?

- A. There is no comma in it, so nothing is cut; `regexp_split_to_array(interests, '[,;/]')` cuts at commas, semicolons and slashes
- B. `string_to_array` only works on numbers; `unnest` gives four
- C. The capitals stop it; `lower()` first gives four
- D. `string_to_array` drops repeats; `array_agg` gives four

**Your answer:**

**4.** Counted as `profile -> 'newsletter' = 'true'`, 1,913 contacts want the newsletter; reading the text "yes" as yes too, 2,050. What does the difference show?

- A. 137 profiles have no newsletter key at all
- B. `->` cannot compare with `true`
- C. The view counts some contacts twice
- D. JSON does not force a type: in 137 profiles the same key holds the text `"yes"` (`jsonb_typeof` says `string`), which the naive count misses

**Your answer:**

**5.** The most bought category of 500 contacts took 6,396 ms with LATERAL, 23.8 ms as one join with ROW_NUMBER, and 12.0 ms with LATERAL after two indexes. What explains it?

- A. LATERAL is always slow, and the indexes only made the measurement wrong
- B. LATERAL runs its subquery once per contact: without an index each run reads the whole `customers` and `orders` tables; with the indexes each run finds its rows directly
- C. ROW_NUMBER uses the indexes, LATERAL does not
- D. The join gave a different, smaller answer

**Your answer:**

**6.** In telephony the average order value is 77.08 reais and the median 29.99. What does that tell Priya?

- A. The data of telephony is broken
- B. Half of the orders cost more than 77.08
- C. The median is wrong, because it ignores most orders
- D. A few expensive orders (phones) pull the average up; a typical telephony order is about 30 reais, and "77" would mislead by more than double

**Your answer:**

**7.** For the values 10, 20, 30 and 40, what do `percentile_cont(0.5)` and `percentile_disc(0.5)` give?

- A. 25 and 20: cont takes the value halfway between 20 and 30 (place 0.5 × 3 = 1.5), disc takes the first real value with half the values at or below it
- B. 20 and 25
- C. 25 and 25
- D. 30 and 20

**Your answer:**

**8.** On the prices, the 3-sigma rule flags 1,966 items (above 671.56) and Tukey's fences 8,427 (above 277.40). Why such a difference?

- A. Tukey's fences count every item twice
- B. The 3-sigma rule uses the median
- C. Prices are skewed: the expensive items inflate the standard deviation itself, pushing the 3-sigma line far out; quartiles hardly move, so the fences stay close
- D. 1,966 is a mistake; both rules always agree

**Your answer:**

**9.** On 29 August 2018 the revenue was 1,546.04 against a baseline average of 30,469.30, but its z-score was only −2.08 and the day is not flagged. Why?

- A. The fading days before it had already entered the baseline and widened its standard deviation to 13,923: earlier unusual days masked this one
- B. Low days are never flagged by a z-score
- C. The day has fewer than 20 days of history
- D. RANGE skipped the days of August

**Your answer:**

**10.** You need the same 10% sample of orders next month, when thousands of new orders have arrived. Which way keeps the old orders in or out of the sample as before?

- A. `TABLESAMPLE BERNOULLI (10) REPEATABLE (46)`: the seed fixes the sample forever
- B. Hash buckets: `('x' || left(md5(order_id), 8))::bit(32)::bigint % 100 < 10` puts each order in the same bucket whatever else is in the table
- C. `setseed(0.46)` and `WHERE random() < 0.1`
- D. `TABLESAMPLE SYSTEM (10)`, because it reads whole blocks

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Regular expression:** a pattern for the form of a text. **Array:** a list of values in one cell; **UNNEST** turns it into rows.
- **Median / percentile:** the middle value / the value below which a given share of the values lie.
- **Standard deviation:** a typical distance of the values from their average; a **z-score** is the distance of one value in standard deviations.

### Data engineering

**1. Find the median order value per category.**

*Think of the grain first (what one order value is), then percentile_cont in a GROUP BY, the difference from percentile_disc, and why not the average.*

**2. Extract the domain from an e-mail address in SQL.**

*Think of cleaning first (spaces, tabs, capitals), checking that it is an address, then cutting after the @, and of typos.*

**3. A column holds a JSON array (or a list in a text). Turn it into one row per element.**

*Think of UNNEST and jsonb_array_elements, of LATERAL and why a function in FROM needs no keyword, and of the first normal form.*

**4. Flag the days whose metric is more than 3 standard deviations away from the usual.**

*Think of a rolling baseline with a window frame, leaving the day itself out, the minimum history, and what hides an unusual day.*

**5. Recommend friends to each user by the number of mutual friends.**

*Think of an edge list, a self-join on the friend, removing existing friends, and the best suggestion per user.*

**6. Take a random sample of a table that you can reproduce exactly.**

*Think of setseed, TABLESAMPLE with REPEATABLE and its limit, and hashing a key.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 24 | Compute a median and other percentiles with PERCENTILE_CONT | [Interview question 1](#answers-interview-questions), [Theory, part 7](#7-the-middle-value-median-and-percentiles), [Practice, step 5](#5-medians-outliers-and-unusual-days-2-min) |
| DE 29 | Mutual friends, and recommending friends from them | [Interview question 5](#answers-interview-questions), [Theory, part 6](#6-friends-of-friends-mutual-friends), [Practice, step 4](#4-lateral-and-mutual-friends-1-min) |
| DE 53 | Flag anomalies more than 3 standard deviations from a rolling window | [Interview question 4](#answers-interview-questions), [Theory, parts 8 and 9](#9-unusual-days), [Practice, step 5](#5-medians-outliers-and-unusual-days-2-min) |
| DE 54 | Pull the domain out of an e-mail address with a regular expression | [Interview question 2](#answers-interview-questions), [Theory, part 2](#2-cutting-text-string-functions-and-regular-expressions), [Practice, step 2](#2-cut-text-apart-2-min) |
| DE 55 | Unpack JSON and arrays with UNNEST and LATERAL | [Interview question 3](#answers-interview-questions), [Theory, parts 3 to 5](#3-lists-packed-into-one-cell-arrays-and-unnest), [Practice, steps 3 and 4](#3-lists-arrays-and-json-2-min) |
| DE 70 | Take a reproducible random sample | [Interview question 6](#answers-interview-questions), [Theory, part 10](#10-reproducible-sampling), [Practice, step 6](#6-samples-you-can-take-again-1-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 046 | [Messy data in SQL](phase-04-analytics-sql/046-messy-data-in-sql.md) | Build | 6/10 | 9/10 | 2027-02-07 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 7 of the practice (put the next free numbers in the first column):

```
| N | 046 · Messy data in SQL | The most bought category of 500 made-up contacts, median of 3 runs | LATERAL with two indexes: 12.0 ms | one join + ROW_NUMBER: 23.8 ms; LATERAL without indexes: 6,396 ms | `uv run python sql/046-messy-data-in-sql/measure.py --runs 7` |
| N+1 | 046 · Messy data in SQL | A 1% sample of geolocation (1,000,163 rows), median of 7 runs | TABLESAMPLE SYSTEM: 1.6 ms | BERNOULLI 31.0 ms, ORDER BY random() 174.0 ms, hash 459.0 ms | `uv run python sql/046-messy-data-in-sql/measure.py --runs 7` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 046: Messy data in SQL"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Window functions: running totals', theory part 3. RANGE counts values of the ORDER BY column, here days on the calendar: the frame holds every row whose day lies at most 6 days before the current day. After 73 empty days that is only 23 December itself. This iteration's unusual days use `RANGE BETWEEN INTERVAL '28 days' PRECEDING AND INTERVAL '1 day' PRECEDING` for the same reason: a gap must not stretch the baseline.
*Why not the others:* A: that is ROWS, which counts rows and reached back to 5 October 2016. B: the frame is bounded by the interval. D: RANGE with an interval works on dates and times.

**2. D.** Taught in 'Window functions: running totals', theory part 4. Without ORDER BY the frame is the whole partition, and without PARTITION BY the partition is all rows: every row shows the grand total. The z-score of a price on this page uses `avg(price) OVER ()` and `stddev_samp(price) OVER ()` in the same way.
*Why not the others:* A: a running total needs ORDER BY. B: the function looks at the frame, not only at the row. C: OVER () with nothing inside is allowed.

**3. A.** Taught in 'Window functions: comparing rows in time', theory part 5. LAG gives the row before, whatever its date; a day without a sale has no row, so LAG jumps over the gap without a word. That is why this iteration's baseline uses RANGE on the calendar instead of counting rows.
*Why not the others:* B: there is no row with 0; a missing day is not a zero row unless you build one. C: NULL comes only at the very first row. D: LAG takes one value; it averages nothing.

**4. B.** Taught in 'Window functions: ranking', theory part 3. PostgreSQL has no QUALIFY (it answered `syntax error`); the window function is computed in a CTE or a subquery, and the outer query filters on its result. This iteration shows a third way to get the top N per group: LATERAL with LIMIT.
*Why not the others:* A: PostgreSQL 19 has no QUALIFY. C: HAVING filters groups after GROUP BY, before the window functions exist. D: window functions are not allowed in WHERE.

**5. B.** Taught in 'Window functions: ranking', theory part 3. LIMIT cuts after three rows even in the middle of a tie, so which three of the five appear is luck; `FETCH FIRST 3 ROWS WITH TIES` keeps every row that ties with the third. This iteration's `LIMIT 1` per contact orders by count and then by name, so ties are decided the same way every time.
*Why not the others:* A: LIMIT 3 returns three. C: which three is not fixed without a tie-breaker. D: it is the other way round.

**6. D.** Taught in 'Duplicates and upserts', theory part 7. `coalesce(x, '\N')` puts a mark where the value is NULL. Without it, NULL would turn into nothing when glued into the text, exactly like `''`, and the hash could not tell them apart. This iteration counts NULL and `''` addresses separately (191 and 111) for the same reason.
*Why not the others:* A: md5 of a text works; the problem is that NULL would vanish in the gluing. B: an md5 hash always has 32 characters. C: hashing does not sort anything.

**7. C.** Taught in 'Keys and normal forms', theory part 4. The first normal form asks one value per cell; a list in a cell makes "who likes toys?" a text search. The fix is one row per element, which PostgreSQL does with `unnest()`: this iteration's interests are exactly such a list.
*Why not the others:* A: the third normal form is about columns that depend on other non-key columns. B: what counts as one value depends on the questions you ask; here people ask about single interests. D: the second normal form is about keys of several columns.

**8. B.** Taught in 'NULL: the value that is not there', theory part 1. PostgreSQL keeps NULL and `''` apart: `''` is a text of length 0, a value. `IS NULL` finds only the NULLs; to treat both as "no e-mail", test `email IS NULL OR email = ''`, or `coalesce(email, '') = ''`. Our contacts have 191 of one and 111 of the other.
*Why not the others:* A: that is what Oracle does, not PostgreSQL. C: `IS NULL` never finds a value. D: a NOT NULL column has no NULLs at all.

**9. A.** Taught in 'Structured output', theory part 2. `^` and `$` pin the pattern to the whole text, and `\d{5}` asks for exactly five digits. This iteration's pattern for an address is built from the same pieces.
*Why not the others:* B: four digits. C: the text does not start with `OR-`, and `^` demands the start. D: six digits; `$` demands the end after five.

**10. D.** Taught in 'Look before you model', theory part 3. 0 is a value that says "weighs nothing"; a hole says "we do not know". Filling with the median keeps a typical value, and a flag tells the model the value was missing. This iteration's medians come back as the "typical" value that an average is not.
*Why not the others:* A: 0 is a perfectly allowed number, which is the danger. B: adding 0 works, and gives a wrong total. C: a median skips NULL; it does not become NULL.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** `trim()` removes only the space character. `\s` in a regular expression matches spaces, tabs and line breaks, so `regexp_replace(email, '^\s+|\s+$', '', 'g')` cleans both ends fully. The 77 addresses with a tab looked fine on screen and failed every comparison.
*Why not the others:* A: the typo repair is a separate step, after the check. B: `trim` does not touch letters; `lower` does. D: `lower` works the same on any text.

**2. C.** `split_part` cuts at every `@`: the pieces are `ana.silva`, an empty text, and `gmail.com`. The second is the empty text. That is why the address is checked against the pattern first, and cut afterwards.
*Why not the others:* A: `gmail.com` is the third piece. B: that is what `substring(e from '@(.+)$')` gives. D: `split_part` gives an empty text, not NULL, when the piece is empty.

**3. A.** `string_to_array` cuts only at the separator it is given, and contact 7 used slashes. A regular expression with a list, `[,;/]`, cuts at any of the three separators people used. Then each piece is trimmed, written small and spaces become underscores.
*Why not the others:* B: `string_to_array` works on text, and `unnest` turns an array into rows; it does not cut text. C: capitals do not affect cutting. D: `string_to_array` keeps repeats, and `array_agg` collects rows into an array.

**4. D.** The newsletter key is a boolean in 4,294 profiles and a string, `"yes"` or `"no"`, in 304. `profile -> 'newsletter' = 'true'` matches only the boolean true. Reading both types (`CASE jsonb_typeof(...)`) finds the 137 text yeses as well: 1,913 + 137 = 2,050.
*Why not the others:* A: the 402 profiles without the key are NULL in both counts. B: comparing a jsonb value with `'true'` works; it gave 1,913. C: the view has one row per contact.

**5. B.** LATERAL runs its subquery once for each of the 500 contacts. With nothing to search by, each run reads the tables `customers` and `orders` whole to find one person: 500 full reads. One join reads them once for everyone. With indexes on `customers(customer_unique_id)` and `orders(customer_id)` each run jumps straight to its rows, and LATERAL becomes the fastest of the three.
*Why not the others:* A: with the indexes it was the fastest, and the answer was checked to be the same. C: the join did not need the indexes; it reads everything once. D: the script checked: all three answers were the same.

**6. D.** The average is pulled by the few expensive orders; the median is the middle order. A typical telephony order is 29.99 reais (cables, cases), and the average is 2.57 times bigger because of some phones. For "typical", report the median, and say the grain (one order in one category).
*Why not the others:* A: skewed data is normal, not broken. B: half of the orders cost more than the **median**, 29.99, not the average. C: the median uses the order of all values; it is not moved by the extreme ones, which is the point.

**7. A.** For cont: place = 0.5 × (4 − 1) = 1.5, halfway between the values at places 1 and 2 (20 and 30): 25. For disc: the first value with at least half of the values at or below it: 20 (two of four).
*Why not the others:* B: the two are swapped. C: disc never invents a value between two real ones. D: 30 has three of four values at or below it; the first value reaching half is 20.

**8. C.** The standard deviation is computed from the same values, so a long tail of expensive items makes σ large (183.63 on an average of 120.65), and three of them reach 671.56. Quartiles depend on the order of the values, not on how big the extreme ones are, so Q1, Q3 and the fences barely move. For skewed data the fences (or the logarithm of the values) are the better rule.
*Why not the others:* A: each item is counted once. B: the 3-sigma rule uses the average and σ; the fences use quartiles. D: the two rules measure different things, and on skewed data they disagree a lot.

**9. A.** The baseline of 29 August holds the 28 days before it, among them 24 to 28 August, which were already fading. Those low values pulled the average down a little and pushed σ up a lot, from 9,146 to 13,923, so 29 August was only 2.08 standard deviations below. This is masking.
*Why not the others:* B: a z-score flags low days as well (|z| > 3). C: it had 28 days of history. D: RANGE counts calendar days and skipped nothing.

**10. B.** The bucket depends only on the order's own id: `md5` gives the same hash for the same text, on any database, and other rows do not matter. New orders fall into their own buckets; the old ones stay where they were.
*Why not the others:* A: REPEATABLE gives the same sample only "if the table has not been changed meanwhile". C: setseed repeats the series of numbers, but they are handed out in the order of the rows read, which changes when rows are added. D: SYSTEM is the least stable and the least random of all.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find the median order value per category.

```sql
WITH order_category AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.order_id,
           sum(i.price) AS order_value          -- one order's items in one category
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
)
SELECT category,
       count(*) AS orders,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY order_value) AS median,
       avg(order_value) AS average
FROM order_category
GROUP BY category
ORDER BY orders DESC;
```

- **The grain first:** is an order value per item, per order, or per order and category? Here one order in one category, so an order with a lamp and two books counts once in each. Say whether delivery costs and canceled orders count.
- **percentile_cont(0.5)** is the median, interpolated between the two middle values when the count is even; **percentile_disc(0.5)** returns a real value. Both are **ordered-set aggregates** (`WITHIN GROUP (ORDER BY ...)`), and in PostgreSQL they **cannot be window functions**: for a median next to every row, group and join back.
- **Why the median:** order values are **skewed**. In our telephony category the average is 77.08 and the median 29.99. In other databases: `MEDIAN()` (Snowflake, Oracle), `PERCENTILE_CONT(x, 0.5) OVER (PARTITION BY ...)` (BigQuery, where it is a window function), or approximate versions such as `APPROX_QUANTILES` on very large data.
- **Without percentile functions:** number the rows of each category with `ROW_NUMBER` and `count(*) OVER`, and average the one or two middle rows.

#### 2. Extract the domain from an e-mail address in SQL.

```sql
SELECT split_part(e, '@', 2) AS domain
FROM customer_contacts
CROSS JOIN LATERAL (SELECT lower(regexp_replace(email, '^\s+|\s+$', '', 'g')) AS e) AS c
WHERE e ~ '^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$';
```

- **Clean first:** remove spaces and tabs at both ends (`trim()` misses tabs: 77 of our addresses), write it in small letters (domains do not care about capitals).
- **Check, then cut:** a pattern rejects `ana@@gmail.com`, `ana at gmail.com`, `ana@`. Then `split_part(e, '@', 2)`, or `substring(e from '@(.+)$')`, or `(regexp_match(e, '@(.+)$'))[1]`; in other databases `REGEXP_SUBSTR` or `REGEXP_EXTRACT`.
- **Then the business part:** repair certain typos with a mapping table (`gmial.com` to `gmail.com`), decide whether `+tags` are removed (`regexp_replace(e, '\+[^@]*@', '@')`), and keep the original column untouched next to the clean one. Count what could not be parsed, and report it.

#### 3. A column holds a JSON array (or a list in a text). Turn it into one row per element.

```sql
-- an array column
SELECT c.contact_id, friend FROM customer_contacts AS c CROSS JOIN unnest(c.friends) AS friend;
-- a JSON array inside jsonb
SELECT c.contact_id, channel
FROM customer_contacts AS c
CROSS JOIN LATERAL jsonb_array_elements_text(c.profile -> 'channels') AS channel;
-- a list typed into text
SELECT c.contact_id, trim(item)
FROM customer_contacts AS c
CROSS JOIN unnest(regexp_split_to_array(c.interests, '[,;/]')) AS item;
```

- **UNNEST** turns an array into rows; `WITH ORDINALITY` adds the position. For JSON, `jsonb_array_elements` (JSON values) or `jsonb_array_elements_text` (text); `->` keeps JSON, `->>` gives text; PostgreSQL 17 and later also have `JSON_TABLE`.
- **LATERAL:** the function uses a column of the row to its left. A function in FROM is lateral automatically; a subquery needs the keyword. In other databases: `CROSS JOIN UNNEST` (BigQuery, Trino), `LATERAL FLATTEN` (Snowflake), `explode` (Spark).
- **Empty lists:** `CROSS JOIN` drops rows whose array is empty or NULL; `LEFT JOIN LATERAL ... ON true` keeps them.
- **Back again:** `array_agg(x)` or `jsonb_agg(x)` with GROUP BY. And say why: the list in one cell breaks the **first normal form**; if people query single elements, store one row per element.

#### 4. Flag the days whose metric is more than 3 standard deviations away from the usual.

```sql
WITH daily AS (SELECT day, sum(revenue) AS revenue FROM ... GROUP BY day),
b AS (
    SELECT day, revenue,
           count(*) OVER w AS n, avg(revenue) OVER w AS mean, stddev_samp(revenue) OVER w AS sd
    FROM daily
    WINDOW w AS (ORDER BY day RANGE BETWEEN INTERVAL '28 days' PRECEDING
                                    AND INTERVAL '1 day' PRECEDING)
)
SELECT day, revenue, (revenue - mean) / NULLIF(sd, 0) AS z
FROM b
WHERE n >= 20 AND abs(revenue - mean) > 3 * sd;
```

- **A rolling baseline:** the usual is the recent past, not the whole history (a growing shop would flag everything). 28 days hold each weekday four times; **RANGE** counts calendar days, so gaps do not stretch it; ending at `1 day PRECEDING` keeps the day out of its own baseline.
- **z = (value − mean) ÷ σ**; flag |z| > 3, with a minimum history and `NULLIF(sd, 0)`. Our Black Friday: z = 18.39; ten days flagged in all.
- **Weak points:** **masking** (our fading last days of August 2018 were never flagged, because each widened the next day's σ); the weekly pattern (compare with the same weekday, or model it); skewed metrics (use the median and quartiles, or the logarithm). A rolling median needs LATERAL in PostgreSQL, because `percentile_cont` has no OVER.
- **In production:** alert only after a check of the data itself (a missing load looks like a crash), and tune the threshold on past incidents.

#### 5. Recommend friends to each user by the number of mutual friends.

```sql
WITH edges AS (                         -- one row per friendship and direction
    SELECT user_id AS person, friend_id AS friend FROM friendships
    UNION ALL
    SELECT friend_id, user_id FROM friendships
)
SELECT DISTINCT ON (a.person) a.person, b.person AS suggestion, count(*) AS mutual
FROM edges AS a
JOIN edges AS b ON b.friend = a.friend AND b.person <> a.person
WHERE NOT EXISTS (SELECT 1 FROM edges AS e WHERE e.person = a.person AND e.friend = b.person)
GROUP BY a.person, b.person
ORDER BY a.person, count(*) DESC, b.person;
```

- **Both directions:** a friendship stored once must appear as (A, B) and (B, A), so `UNION ALL` the two (our arrays already list both sides).
- **The self-join on the friend** finds every pair who share someone; `count(*)` is the number of mutual friends. Remove the people themselves and the existing friends (`NOT EXISTS`), then keep the top suggestion per user (`DISTINCT ON`, `ROW_NUMBER`, or LATERAL with LIMIT).
- **Cost:** a friend with n friends creates n × (n − 1) pairs; popular accounts explode the join. Real systems cap the fan-out, compute it in batches and store it. Our 5,000 made-up contacts: 4,488 suggestions, the best with four mutual friends.

#### 6. Take a random sample of a table that you can reproduce exactly.

- **TABLESAMPLE:** `FROM t TABLESAMPLE BERNOULLI (1) REPEATABLE (46)` keeps each row with 1% chance; the same seed gives the same sample **while the table is unchanged**. `SYSTEM` samples whole 8 kB blocks: on our geolocation table 1.6 ms against 31.0 ms, but its samples were clumped (the average latitude jumped thirteen times more from seed to seed).
- **setseed + random():** `SELECT setseed(0.46);` then `ORDER BY random() LIMIT n` or `WHERE random() < p`; repeatable only on the same data read in the same order, and `ORDER BY random()` sorts the whole table.
- **Hashing a key (the robust one):** `WHERE ('x' || left(md5(id), 8))::bit(32)::bigint % 100 < 10`, or `FARM_FINGERPRINT` in BigQuery, `HASH` in Snowflake. The same id is always in or out, on any system, in any language, and new rows do not move the old ones. It is also how users are assigned to the groups of an experiment.
- **Check the sample:** compare a few shares with the whole table (our hash sample: 97.04% delivered against 97.02%).

---

<!-- nav:start -->
**Previous:** [045 · Time, dates and missing days](045-time-dates-and-missing-days.md) · **Next:** [047 · Why did the number drop?](047-why-did-the-number-drop.md) · [Phase 04: Questions in SQL](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, in 8 iterations)
<!-- nav:end -->
