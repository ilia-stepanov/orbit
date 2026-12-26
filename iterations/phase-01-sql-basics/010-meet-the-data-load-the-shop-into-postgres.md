# 010 · Meet the data: load the shop into Postgres

`DE` · `Build` · [Phase 01: The shop's database](README.md) · 30 minutes

**Goal:** start Orbit's shop database, PostgreSQL, in a container on our server, download about 100,000 real orders of a Brazilian online marketplace, and load them into nine tables that check their own data. Every later iteration of this phase, and every later phase that needs the shop, uses this one database.

**You will learn:** what a database, a table, a row and a column are; how a primary key names one row and a foreign key links rows of two tables; what CSV files are; what Docker, an image, a container and a volume are, and how Docker Compose starts them from one file; how to load a big file into PostgreSQL quickly, safely, and so that a second run does no harm; and how to make a project start the same way on every machine.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool from 'Setup and first LLM call' that installs Python and the libraries the project needs. `uv run python ...` runs a Python file with them.
- **Server / client:** a program that runs all the time and answers requests / a program that sends them ('Serve the model as an API').
- **Port:** a numbered door on a computer at which one server listens. **127.0.0.1** (also called **localhost**) is the address that means "this same computer".
- **Git:** the tool that keeps the history of the project. The file **`.gitignore`** lists what git must skip, such as data and the file of secrets, **`.env`**.

> **From Maya, head of data:** Right now our order data lives in a pile of spreadsheet files that people email to each other, and two people never get the same total from them. Please set up the shop's real database on our server, load all the orders into it, and make the database itself refuse data that makes no sense, such as an order from a customer who does not exist. Make it so that anyone can start the same database on their own machine with one command: every report, model and pipeline we build this year will read from it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Start the database, load the shop, look inside, try to break the keys | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: the project setup from 'Setup and first LLM call' (this iteration adds a database to it), servers and ports from 'Serve the model as an API' (a database is a server too), and a few ideas about failures, data formats and choices that a data engineer uses every day. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 010` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **package** is ready-made code that a project installs; a **request** is one question that a client sends to a server; a **token** is a small piece of text that a language model reads and writes as one unit.

**1.** *(review: 'Setup and first LLM call')* The project lists the packages it needs in `pyproject.toml` (the project's settings file), for example `torch>=2.6` ("2.6 or newer"). What does the lock file `uv.lock` add?

- A. The exact version chosen for every package, including the packages those packages need, so that every machine installs exactly the same thing
- B. A password that locks the project against other users
- C. A copy of every package's code, so the project works without internet forever
- D. The list of files that git must skip

**Your answer:**

**2.** *(review: 'Setup and first LLM call')* Which of these must stay OUT of git?

- A. The `.venv/` folder (the installed packages), data, model weights, and the secrets in `.env`
- B. `pyproject.toml` and `uv.lock`
- C. The Python code in `src/`
- D. The iteration pages in `iterations/`

**Your answer:**

**3.** *(review: 'Serve the model as an API')* Our model server listens on `127.0.0.1:8000`. Who can reach it?

- A. Anyone on the internet who knows the server's name
- B. Every computer in the same building
- C. Only programs running on the same computer, because 127.0.0.1 means "this same computer"
- D. Nobody, until a password is set

**Your answer:**

**4.** *(review: 'Serve the model as an API')* What is a **port**?

- A. The cable that connects the server to the network
- B. A folder where a server keeps its files
- C. The name of the computer on the network
- D. A numbered door on a computer: one computer runs many servers, each listening at its own number, such as 8000

**Your answer:**

**5.** *(review: 'A client that survives errors')* A request to a server failed. In which case should the client try again after a short wait?

- A. The server answered 503 ("not available right now", for example while it restarts): the trouble may pass
- B. The server answered 422 ("your request is not valid"): the same request will be refused again
- C. The server answered 404 ("this address does not exist")
- D. In every case: retrying never hurts

**Your answer:**

**6.** *(review: 'A client that survives errors')* What is an **idempotent** request?

- A. A request that is always answered within one second
- B. A request that has the same effect whether it is done once or many times, so a retry is safe
- C. A request that can only be sent once
- D. A request that the server must answer from its memory

**Your answer:**

**7.** *(review: 'Structured output')* Maya's pipeline reads the model's answers into a table. An answer fails the checks three times in a row. What did 'Structured output' say to do with it?

- A. Load it anyway: a guess is better than a gap
- B. Delete it and tell nobody
- C. Put it into a **dead-letter queue**, a separate pile of records that could not be processed, for a person to look at
- D. Stop the whole pipeline until someone fixes the model

**Your answer:**

**8.** *(review: 'Thinking models and choosing a model')* Qwen3, our language model, comes with the **Apache 2.0** license (the legal text that says what you may do with it). What does that allow?

- A. Use for school only
- B. Free use, also in a company's products
- C. Use only through the maker's paid service
- D. Use only by companies with fewer than 700 million users

**Your answer:**

**9.** *(review: 'Messages, roles and the context window')* Our model server is **stateless**. What does that mean?

- A. It never writes anything to disk
- B. It has no graphics card
- C. It keeps nothing from one request to the next, so every request must carry everything that is needed, such as the whole conversation
- D. It answers every question the same way

**Your answer:**

**10.** *(review: 'Thinking models and choosing a model')* On hard questions our model used about 2,410 tokens per answer with thinking on and about 260 with it off. Paying per token, how much more does an answer with thinking cost?

- A. About the same
- B. About twice as much
- C. About four times as much
- D. About nine times as much

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a database is, how it keeps its data correct, and how to start one that behaves the same on every machine. Every new word is explained the first time it appears.

### 1. A database: tables, rows and columns

A **database** is a program that stores data and answers questions about it, for many users at once, without losing anything when the power goes out. Ours is **PostgreSQL**, often called **Postgres**: free, about 30 years old, and one of the most used databases in the world. It is a **server**: it runs all the time, listens on a **port** (door number 5432 by default), and **clients** (our Python code, a tool where you type questions) connect to it and send their questions.

A database keeps its data in **tables**. A table looks like a sheet in a spreadsheet:

| order_id | customer_id | order_status | order_purchase_timestamp |
|---|---|---|---|
| e481f51c... | 9ef432eb... | delivered | 2017-10-02 10:56:33 |
| 53cdb2fc... | b0830fb4... | delivered | 2018-07-24 20:41:37 |

- A **row** is one record: here, one order.
- A **column** is one kind of value that every row has: here, the order's status. Every column has a name and a **type**: the kind of value it may hold. A column of type `timestamp` (a date and a time of day) refuses the value "yesterday-ish", and a column of type `integer` (a whole number) refuses "five".

How is that different from a spreadsheet? A spreadsheet lets you type anything into any cell. A database **checks** every value against rules you give it once, and refuses whatever breaks them. That is what Maya asked for: data that cannot be wrong in certain ways, whoever writes it. The questions themselves are asked in **SQL** (Structured Query Language), the language of databases, which the next iterations teach. One example, so you know what it looks like: `SELECT count(*) FROM orders;` means "count the rows of the table orders".

### 2. Where the data comes from: CSV files from a real shop

The data arrives as **CSV** files ("comma-separated values"): plain text files that hold a table, one row per line, the values separated by commas, the first line (the **header**) naming the columns. The start of `olist_sellers_dataset.csv`:

```
"seller_id","seller_zip_code_prefix","seller_city","seller_state"
"3442f8959a84dea7ee197c632cb2df15","13023",campinas,SP
```

A value in "quotes" may hold commas and even line breaks. That matters: a customer's review comment can take three lines of the file and still be **one** record. So you count the records of a CSV file with a program that understands the quotes, never by counting lines.

Our data is the **Olist dataset**, *Brazilian E-Commerce Public Dataset by Olist*. Olist runs a marketplace in Brazil where small shops sell through one big online store, and it published real orders from 2016 to 2018, made anonymous (the names of companies in the review texts were replaced by the names of the great houses of *Game of Thrones*). What we confirmed on 2026-12-25 (Rule 5 of the course: a dataset is checked in the iteration that first uses it):

- **Where:** Kaggle, a website that hosts public datasets: [kaggle.com/datasets/olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), version 2 of 2021-10-01. The download address `https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce` works without an account.
- **Size:** one ZIP file (a file that holds other files, packed smaller) of **44.7 MB** (44,717,580 bytes), which unpacks into nine CSV files of **126 MB**.
- **License:** **CC BY-NC-SA 4.0**, a Creative Commons license: you may share and change the data if you name Olist (BY), do not use it to make money (NC, non-commercial) and share what you make from it under the same license (SA, share alike). Learning with it on our own server is fine. Selling a product built on it would not be.

The nine files, with the number of records we loaded:

| Table | What one row is | Rows |
|---|---|---|
| `customers` | the customer of one order, with zip code, city and state | 99,441 |
| `orders` | one order: who, its status, and five dates (bought, approved, given to the carrier, delivered, promised) | 99,441 |
| `order_items` | one item of an order: product, seller, price, delivery cost | 112,650 |
| `order_payments` | one payment of an order (an order can be paid in parts) | 103,886 |
| `order_reviews` | one review: 1 to 5 stars and an optional comment, in Portuguese | 99,224 |
| `products` | one product: its category and its size and weight | 32,951 |
| `sellers` | one seller, with zip code, city and state | 3,095 |
| `category_translation` | the English name of each Portuguese category name | 71 |
| `geolocation` | a map position (latitude, longitude) of a Brazilian zip code area | 1,000,163 |

Why does `customers` have exactly as many rows as `orders`? Because Olist gives the customer a new `customer_id` for **every order**. The real person is `customer_unique_id`: 96,096 different people placed the 99,441 orders. A trap worth remembering: "count the customers" means counting `customer_unique_id`, not `customer_id`.

**The download is untrusted data.** It comes from outside, so we read it and never run anything from it. Our download code unpacks the ZIP into a new, empty folder, and first checks every name inside: a file named `../../.bashrc` would otherwise be written outside our folder, over one of our own files (this trick is called **zip slip**). It also prints the file's **SHA-256** fingerprint (64 characters computed from all its bytes: change one byte and the fingerprint changes completely), so we notice if the file on the website ever changes.

### 3. Keys: how a row is named, and how rows point to each other

The shop's data is split into nine tables instead of one big sheet. An order has many items; writing the customer's city again on every item would store the same fact many times, and sooner or later the copies would disagree. Why tables are split exactly this way is the subject of 'Keys and normal forms'. Here we need the two kinds of **keys** that hold the pieces together.

A **primary key** is the column, or the group of columns, whose value is different in every row, so that it names exactly one row. It is like a passport number: two people can have the same name, never the same passport number. `order_id` is the primary key of `orders`. The database **enforces** it: it refuses a second row with the same `order_id`, and refuses a row without one. It also builds an **index** for it (a sorted list of the key's values that points to the rows, like the index at the back of a book) to check new rows quickly; 'Indexes and query plans' looks inside it.

Sometimes one column is not enough. In `order_items`, the item number `order_item_id` is 1, 2, 3 inside every order, so it repeats across orders; the order repeats across its items. Together they are unique: (order 00010242..., item 1) names exactly one item. A primary key of several columns is a **composite key**. And `order_reviews` taught us not to trust a name: `review_id` looks like a key, but **789** review ids appear on more than one order. Its primary key is (`review_id`, `order_id`). One table has no primary key at all: in `geolocation` the same zip code area appears again and again with slightly different positions, so nothing in it is unique.

A **foreign key** is a column whose values must exist as the primary key of another table. `orders.customer_id` is a foreign key to `customers.customer_id`: every order must belong to a customer who exists. The database then refuses two things: an order whose customer is not in `customers`, and deleting a customer who still has orders. A foreign key is a promise, kept by the database, that a link never points to nothing.

The nine tables and their foreign keys (`──<` reads "one ... has many ...": one customer row has many orders):

```
customers ──< orders ──< order_items >── products
                │              │
                │              └────────> sellers
                ├──< order_payments
                └──< order_reviews

category_translation   (English names of the products' categories: no foreign key, see below)
geolocation            (map positions of zip code areas: no keys at all)
```

Not every link that looks natural can be a foreign key. 610 products have no category, and 13 products use two categories (`pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`) that `category_translation` does not list. A foreign key from `products` to `category_translation` would make the database refuse those 13 products, so we left it out. Real data is often like that: the keys you can enforce are the ones the data really keeps.

### 4. Containers: a sealed box for a program

We could install PostgreSQL directly on the server. But then the database depends on everything else installed there: the version of Linux, the libraries, the settings. Another machine has other versions, and "it works on my machine" begins. **Docker** solves this with containers.

- An **image** is a packed, read-only copy of a program together with everything it needs to run: the files of a small Linux, the libraries, the program and its default settings. Images are downloaded from **Docker Hub**, a public library of images. We use `postgres:19.0-trixie`: PostgreSQL 19.0 (released on 2026-11-19, the newest major version when this page was written) on Debian "trixie", a Linux. On our server it takes 681 MB of disk (176 MB to download).
- A **container** is a running copy of an image, sealed off from the rest of the computer: it sees its own files, its own processes and its own network, not the server's. It is like a shipping container: whatever is inside, the ship, the crane and the truck handle it the same way.
- A **volume** is a folder that Docker keeps outside the container. A container can be deleted and created again from its image at any time; anything it wrote inside itself is lost then. The database's files therefore live in a volume, ours is named `orbit_pgdata`, and survive.
- A **port mapping** connects a door of the computer to a door of the container. `127.0.0.1:5432:5432` means: door 5432 of this computer, but only for programs on this same computer (127.0.0.1), leads to door 5432 inside the container. Without the `127.0.0.1:` part, Docker would open the database to the whole network.

**A pinned version.** `postgres:19.0-trixie` names an exact version. The tag `postgres:latest` would mean "whatever is newest on the day you download it": next year it could be version 20, which refuses to open the files of version 19 without a conversion. Pinning means that today and next year, on every machine, the same database starts.

**A container is not a virtual machine.** A **virtual machine** (VM) imitates a whole computer, with its own **operating system** (the base program that runs a computer and shares it among other programs, such as Linux or Windows). A container has no operating system of its own: it shares the server's Linux **kernel** (the core of the operating system), which keeps containers apart from each other and limits what each one may use. So a container starts in about a second and costs little memory: our database container used **244 MiB** of memory with the shop loaded. The price: it is less sealed than a VM, and a Linux container needs a Linux kernel underneath (on a Mac or Windows laptop, Docker quietly runs a small Linux VM for it).

### 5. Docker Compose: the whole system in one file

Starting a container by hand takes a long command with many settings, easy to get wrong. **Docker Compose** is a tool that reads the settings of one or more containers (called **services**) from a file and starts them all with one command. Our file is [`infra/docker-compose.yml`](../../infra/docker-compose.yml) (`infra/` is the project's folder for everything that runs the system). Its core, without the comments:

```yaml
name: orbit
services:
  postgres:
    image: postgres:19.0-trixie        # the pinned image
    container_name: orbit-postgres
    env_file:
      - path: ../.env                  # user, password and database name
        required: true
    ports:
      - "127.0.0.1:5432:5432"          # this computer only
    volumes:
      - pgdata:/var/lib/postgresql     # the data lives in the volume
    restart: unless-stopped            # start again after a crash or a reboot
    healthcheck:                       # how Docker checks that the database answers
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
volumes:
  pgdata:
```

The file is written in **YAML**, a text format for settings in which indentation (the spaces at the start of a line) shows what belongs to what. The **healthcheck** runs `pg_isready`, a small program inside the image that asks the database "are you ready?", every 5 seconds; `docker compose ps` then says `healthy` only when the database really answers, not only when the container runs. Later phases add their services (object storage, Kafka, Airflow) to the same file, so that one command starts the whole of Orbit: one system, set up once.

**The password stays out of git.** The file says *where* the password is (`../.env`, in the project folder), not what it is. `.env` is listed in `.gitignore`, so it never leaves the server. The project keeps a committed [`.env.example`](../../.env.example) with the same names and a placeholder value, so a new person knows what to fill in. One trap: the image uses `POSTGRES_PASSWORD` only on the **first** start, when it creates the database in an empty volume. Changing it in `.env` later changes nothing inside the database; you would change it with SQL (`ALTER USER orbit PASSWORD '...'`) or start from an empty volume.

### 6. Loading the data: fast, checked, and safe to run twice

The loader is [`src/orbit/data/shop_db.py`](../../src/orbit/data/shop_db.py). It writes the nine tables down as data in Python, and turns each one into the SQL command that creates it, for example:

```sql
CREATE TABLE order_items (
    order_id text NOT NULL,
    order_item_id integer NOT NULL,
    product_id text NOT NULL,
    seller_id text NOT NULL,
    shipping_limit_date timestamp NOT NULL,
    price numeric(10, 2) NOT NULL,
    freight_value numeric(10, 2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id) REFERENCES orders (order_id),
    FOREIGN KEY (product_id) REFERENCES products (product_id),
    FOREIGN KEY (seller_id) REFERENCES sellers (seller_id)
);
```

Read it line by line: each column has a name, a type, and `NOT NULL` if it may never be empty (**NULL** is the database's mark for "no value here", such as the delivery date of an order that has not arrived; 'NULL: the value that is not there' is about its strange behavior). `numeric(10, 2)` is an exact decimal number with 2 digits after the point, right for money: a column of type `double precision` stores numbers that are only close, and adding up a million prices would drift by a few cents. The zip code prefix is `text`, not a number, so that `01037` keeps its leading zero. The column names are exactly those of the CSV files, spelling mistakes included (`product_name_lenght`), so that queries written anywhere for the Olist data work here too.

**COPY instead of INSERT.** The usual SQL command for adding a row is `INSERT`. One `INSERT` per row means 1.5 million commands, each a trip to the server and back. **COPY** is PostgreSQL's command for loading a whole file into a table in one go. Our loader sends each CSV file over the connection with `COPY ... FROM STDIN WITH (FORMAT csv, HEADER true)` (STDIN, "standard input": the data comes from our program, so the file does not have to be inside the container; HEADER true: skip the first line). PostgreSQL still checks every value against its type and every key while it loads: a bad row stops the load with an error that names it.

**All or nothing: one transaction.** A **transaction** is a group of changes that the database makes all together or not at all. It ends with a **commit** (save, and show the changes to everyone) or a **rollback** (throw them all away). Our loader does everything inside one transaction: delete the nine tables if they exist (`DROP TABLE IF EXISTS ... CASCADE`), create them again, copy the nine files in, and check that every table has as many rows as its file has records. Only then does it commit. Two things follow:

- **Safe to run twice.** The second run deletes what the first one made and builds the same thing again. Running it once or ten times leaves the same nine full tables. (The idea is the one of an **idempotent** request from 'A client that survives errors'.) The price: whatever you build on these tables yourself, such as an index or a view, is deleted with them and must be made again.
- **Never half loaded.** If anything fails in the middle (a wrong file, a lost connection), nothing is committed, and the database keeps exactly what it had before. Someone who reads the tables during a reload never sees half of it: the `DROP` locks the tables, so the reader waits until the commit and then sees the new data. We tried it: a `SELECT count(*) FROM orders` sent in the middle of a load waited 5.5 seconds and then answered 99,441. ('Transactions and isolation' looks at such waits closely.)

The order of loading matters: a table comes after the tables its foreign keys point to (customers before orders, orders before items), because a row can only point to a row that already exists.

How the loader checks its own work, before and after:

1. **Before:** the header of every CSV file must name exactly the columns of its table, in the same order. A renamed column fails before anything is changed.
2. **After:** the number of rows in each table must equal the number of records in its file. A mismatch raises an error, which rolls the whole transaction back.
3. **Afterwards:** `ANALYZE` makes PostgreSQL read a sample of every table and save **statistics** about it (how many rows, which values are common), which it uses to plan queries well.

### 7. The same on every machine

The interview question of this iteration asks how to set up a development environment that works the same everywhere. The answer is: write down every piece, pinned, in files that live in git, and let tools rebuild the rest. Our project now has all the layers:

| Layer | Pinned by | Rebuilt with |
|---|---|---|
| Python and its packages | `pyproject.toml` and the lock file `uv.lock` | `uv sync` |
| Programs that run beside our code (the database) | an image with an exact tag, `postgres:19.0-trixie` | `docker compose -f infra/docker-compose.yml up -d` |
| How the services are connected (ports, volumes, health checks) | `infra/docker-compose.yml` | the same command |
| Settings and secrets | `.env.example` in git, `.env` on each machine | copy and fill in |
| The data | the download address and the SHA-256 fingerprint | `uv run python -m orbit.data.shop_db` |
| The tables | the table definitions in `shop_db.py` | the same command |

This iteration added one Python package: **psycopg**, the library that lets Python talk to PostgreSQL (`uv add "psycopg[binary]"`; `[binary]` means "with PostgreSQL's own client code already built in", so nothing has to be compiled). The labs of this phase use it to open two connections at once and to time queries.

Our own Python code runs on the server itself, through uv. A team that ships its code to other machines also packs it into an image of its own, from a recipe file called a **Dockerfile**; the interview answers below show a short one. For our database, the ready-made image is all we need.

### Key terms

| Term | Meaning |
|---|---|
| **Database** | A program that stores data, checks it against rules, and answers questions about it for many users at once; ours is PostgreSQL |
| **PostgreSQL (Postgres)** | A free, widely used database server; it listens on port 5432 by default |
| **Table** | Data in rows and columns, like a sheet of a spreadsheet, where every column has a name and a type |
| **Row** | One record of a table, such as one order |
| **Column** | One kind of value that every row of a table has, with a name and a type, such as order_status of type text |
| **Primary key** | The column or columns whose value is different in every row, so that it names exactly one row; the database refuses duplicates and empty values |
| **Composite key** | A primary key made of several columns, such as (order_id, order_item_id) |
| **Foreign key** | A column whose values must exist as the primary key of another table, such as orders.customer_id in customers |
| **CSV** | Comma-separated values: a text file that holds a table, one row per line, the first line naming the columns |
| **Docker** | The tool that downloads images and runs them as containers |
| **Image** | A packed, read-only copy of a program and everything it needs to run, such as postgres:19.0-trixie |
| **Container** | A running copy of an image, sealed off from the rest of the computer, sharing its kernel |
| **Volume** | A folder that Docker keeps outside a container, so that its data survives when the container is deleted |
| **Port mapping** | A link from a door of the computer to a door of a container, such as 127.0.0.1:5432:5432 |
| **Docker Compose** | A tool that starts several containers (services) with their settings from one YAML file |
| **Pinned version** | An exact version number instead of "the newest", so that every machine runs the same thing |
| **Virtual machine** | An imitation of a whole computer with its own operating system; heavier and more sealed than a container |
| **Transaction / commit / rollback** | Changes made all together or not at all / saving them / throwing them away |
| **COPY** | PostgreSQL's command for loading a whole file into a table in one go |
| **NOT NULL** | A rule that a column may never be empty |
| **numeric** | An exact decimal number type, right for money |
| **Zip slip** | A file inside a ZIP with a name like ../../file, which writes outside the folder you unpack into |
| **SHA-256** | A fingerprint of a file computed from all its bytes; any change gives a different fingerprint |

### Common mistakes

- Counting the customers with `customer_id`. In Olist it is new for every order; the person is `customer_unique_id` (96,096 people, 99,441 ids).
- Trusting a column called `..._id` to be unique without checking: `review_id` repeats 789 times.
- Storing zip codes, phone numbers or ids with leading zeros as numbers: `01037` becomes `1037`.
- Storing money in floating-point columns (`double precision`) instead of `numeric`.
- Counting the records of a CSV file by its lines: `olist_order_reviews_dataset.csv` has 104,720 lines but 99,224 records, because comments hold line breaks.
- Using `postgres:latest` instead of a pinned version.
- Publishing the database port to every address (`5432:5432` without `127.0.0.1:`).
- Writing the password into the Compose file, which goes into git. It belongs in `.env`.
- Changing `POSTGRES_PASSWORD` in `.env` after the first start and expecting the database to follow.
- Mounting the volume at the old place, `/var/lib/postgresql/data`, with PostgreSQL 18 or newer: their image expects `/var/lib/postgresql`.
- `docker compose down -v`: the `-v` deletes the volumes, and with them the database.
- Loading with one `INSERT` per row, or loading without a transaction, so that a failure leaves half the data in.
- Unpacking a downloaded ZIP into a folder that already holds other files, or running something that came with it.

### Read more

- PostgreSQL docs, [*Constraints*](https://www.postgresql.org/docs/current/ddl-constraints.html): NOT NULL, primary keys and foreign keys, with examples.
- PostgreSQL docs, [*COPY*](https://www.postgresql.org/docs/current/sql-copy.html), and psycopg docs, [*Using COPY TO and COPY FROM*](https://www.psycopg.org/psycopg3/docs/basic/copy.html).
- Docker docs, [*What is a container?*](https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/) and [*Docker Compose*](https://docs.docker.com/compose/).
- The official image on Docker Hub, [*postgres*](https://hub.docker.com/_/postgres): its settings (`POSTGRES_PASSWORD`, `POSTGRES_DB`) and the new place of the data since version 18.
- The dataset: [*Brazilian E-Commerce Public Dataset by Olist*](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), and its license, [*CC BY-NC-SA 4.0*](https://creativecommons.org/licenses/by-nc-sa/4.0/).
- The paper of this phase: Edgar Codd, *A Relational Model of Data for Large Shared Data Banks* (1970), the paper that invented tables with keys. Read the first few pages.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. **Docker** (the tool that runs containers) is already installed on the server; `docker compose version` should print a version.

### 1. Start the database (2 min)

The database needs a password, which lives in the file **`.env`** (listed in `.gitignore`, so it never goes into git). If `.env` does not exist yet, make it from the example and put a password of your own into it:

```bash
ls .env || cp .env.example .env      # copy the example only if .env is missing
nano .env                            # nano: a small text editor; set POSTGRES_PASSWORD, then Ctrl+O, Enter, Ctrl+X
```

Then start the database with **Docker Compose** (the tool that starts containers from the file [`infra/docker-compose.yml`](../../infra/docker-compose.yml)):

```bash
docker compose -f infra/docker-compose.yml up -d
docker compose -f infra/docker-compose.yml ps
```

- `-f infra/docker-compose.yml`: which Compose file to use.
- `up -d`: create and start the services of the file; `-d` ("detached") runs them in the background, so the terminal is free again.
- `ps`: list the running services and their state.

The first time, Docker downloads the **image** (the packed program, 176 MB) and creates the **volume** `orbit_pgdata` (the folder that keeps the data). On our server that took 16 seconds. Wait until the state says `healthy`:

```
NAME             IMAGE                  ...   STATUS                   PORTS
orbit-postgres   postgres:19.0-trixie   ...   Up 8 seconds (healthy)   127.0.0.1:5432->5432/tcp
```

`127.0.0.1:5432->5432/tcp` is the **port mapping**: door 5432, for this computer only. (If the container is already running from an earlier session, `up -d` says so and changes nothing.)

### 2. Download the shop and load it (3 min)

```bash
uv run python -m orbit.data.shop_db
```

`python -m orbit.data.shop_db` runs the file [`src/orbit/data/shop_db.py`](../../src/orbit/data/shop_db.py) as a program. Open it while it runs: the top lists its six steps, and the nine tables are written as data under `SHOP_TABLES`. The download itself is in [`src/orbit/data/olist.py`](../../src/orbit/data/olist.py). What we got on our server, on the first run:

```
Downloading https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce ...
olist.zip: 44,717,580 bytes, SHA-256 967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784
Unpacked 9 CSV files into /home/ztadmin/orbit/data/raw/olist
Loading the shop into PostgreSQL:
  customers                 99,441 rows    0.46 s
  sellers                    3,095 rows    0.01 s
  category_translation          71 rows    0.00 s
  products                  32,951 rows    0.18 s
  orders                    99,441 rows    1.20 s
  order_items              112,650 rows    1.83 s
  order_payments           103,886 rows    0.93 s
  order_reviews             99,224 rows    1.06 s
  geolocation            1,000,163 rows    1.20 s

Loaded 1,550,922 rows in 9.3 s (one commit).
Size on disk (the table with its indexes):
  customers                  20.1 MB
  ...
  geolocation                70.9 MB
The whole database:         200.3 MB
```

Notice:

- **The download and the unpack took 7.6 s** (`/usr/bin/time uv run python -m orbit.data.olist`, with an empty `data/raw/`). The files went into `data/raw/olist/`; `data/` is in `.gitignore`, so the data never goes into git.
- **1,550,922 rows in 9.0 to 9.3 s** over four runs, about 10.6 s for the whole command. About 7 s of it is the nine COPYs; the rest is counting the records of every file again, for the check, and the commit. The seconds per table follow the size of the files, plus the work of checking keys: `orders` (17.7 MB of CSV, a primary key and a foreign key to check for every row) took about as long as `geolocation` (61.3 MB, nothing to check), 1.1 to 1.2 s each.
- **200 MB on disk** for 126 MB of CSV: 146 MB of tables, 46 MB of indexes (one for every primary key) and about 8 MB that every empty PostgreSQL database holds. A table is bigger than its file because every row also carries about 24 bytes of the database's own bookkeeping; a date and time is smaller (8 bytes instead of 19 characters).
- **Run the command again.** It says `The CSV files are already in ...`, skips the download, and loads the same 1,550,922 rows again. Same result: the loader is safe to run twice.

### 3. Look inside, and try to break the keys (3 min)

Open **psql**, PostgreSQL's own tool for typing SQL, inside the container:

```bash
docker exec -it orbit-postgres psql -U orbit -d orbit
```

(`docker exec -it orbit-postgres` runs a command inside the running container, in this terminal; `-U orbit` is the user, `-d orbit` the database. Inside the container psql needs no password.) The prompt becomes `orbit=#`. Commands that start with a backslash are psql's own; SQL commands end with a semicolon `;`.

```sql
\dt
\d orders
SELECT count(*) FROM orders;
SELECT count(DISTINCT customer_unique_id) FROM customers;
```

`\dt` lists the nine tables; `\d orders` shows the columns of `orders`, their types, which may be empty (`not null`), its primary key (`"orders_pkey" PRIMARY KEY, btree (order_id)`: btree is the kind of index) and its foreign keys, in both directions (`Referenced by:` lists the three tables that point to it). The two counts give 99,441 orders and 96,096 people.

Now try to put wrong data in. Each of these three commands must be refused:

```sql
INSERT INTO orders (order_id, customer_id, order_status, order_purchase_timestamp, order_estimated_delivery_date)
VALUES ('test-order-1', 'nobody-has-this-id', 'created', '2018-10-20 10:00', '2018-11-01');

INSERT INTO customers (customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state)
SELECT customer_id, 'x', '00000', 'x', 'SP' FROM customers LIMIT 1;

DELETE FROM customers WHERE customer_id = (SELECT customer_id FROM orders LIMIT 1);
```

What our database answered:

```
ERROR:  insert or update on table "orders" violates foreign key constraint "orders_customer_id_fkey"
DETAIL:  Key (customer_id)=(nobody-has-this-id) is not present in table "customers".
ERROR:  duplicate key value violates unique constraint "customers_pkey"
DETAIL:  Key (customer_id)=(06b8999e2fba1a1fbc88172c00ba8bc7) already exists.
ERROR:  update or delete on table "customers" violates foreign key constraint "orders_customer_id_fkey" on table "orders"
DETAIL:  Key (customer_id)=(9ef432eb6251297304e76186b10a928d) is still referenced from table "orders".
```

The first: an order from a customer who does not exist (the **foreign key**). The second: a second customer with an id that is taken (the **primary key**; the `SELECT ... LIMIT 1` copies the id of one existing customer). The third: deleting a customer who still has an order (the foreign key, seen from the other side). Maya's wish, kept by the database itself. Leave psql with `\q`.

### 4. From Python, and the tests (1 min)

Every later piece of Orbit connects through one function, `connect()`, which reads the password from `.env`:

```bash
uv run python -c "
from orbit.data.shop_db import connect
with connect() as conn:
    print(conn.execute('SELECT count(*), sum(price) FROM order_items').fetchone())
"
```

It printed `(112650, Decimal('13591643.70'))`: 112,650 items worth 13,591,643.70 reais, to the cent (`Decimal` is Python's exact decimal number, the partner of `numeric`). Then the tests:

```bash
uv run pytest tests/test_shop_db.py
```

[`tests/test_shop_db.py`](../../tests/test_shop_db.py) needs no database, no Docker and no internet. It writes the first two lines of each real CSV file into a temporary folder and checks that every table has exactly the columns of its file, in the same order; that every foreign key points to the primary key of a table loaded earlier; that the `.env` file is read right; and that a ZIP with a name like `../evil.csv`, or with a file nobody expected, is refused before anything is written. 17 tests, 0.06 s.

### 5. Stop, start, and the data stays (1 min)

```bash
docker compose -f infra/docker-compose.yml restart
docker exec orbit-postgres psql -U orbit -d orbit -c "SELECT count(*) FROM orders;"
```

The restart took about 1 second, and the count is still 99,441: the data lives in the volume, not in the container. The commands to remember:

- `docker compose -f infra/docker-compose.yml stop`: stop the container; `start` starts it again.
- `docker compose -f infra/docker-compose.yml down`: delete the container (the volume stays; `up -d` makes a new container with the same data).
- `down -v`: delete the container **and the volume**: the whole database is gone. Use it only when you want to start from zero.

Leave the database running: the next iterations use it. (`restart: unless-stopped` in the Compose file also starts it again after a reboot of the server.)

### What you built

- The shop's database: PostgreSQL 19.0 in a container, set up in [`infra/docker-compose.yml`](../../infra/docker-compose.yml) with a pinned image, a volume, a health check and a door for this computer only; its password in `.env`, with [`.env.example`](../../.env.example) in git
- The download of the Olist data, checked and unpacked safely: [`src/orbit/data/olist.py`](../../src/orbit/data/olist.py)
- Nine tables with primary and foreign keys, and a loader that is fast (COPY), checked (headers before, row counts after) and safe to run twice (one transaction): [`src/orbit/data/shop_db.py`](../../src/orbit/data/shop_db.py)
- Tests that need no database: [`tests/test_shop_db.py`](../../tests/test_shop_db.py)
- A new package in the project: `psycopg[binary]`

**For the assistant:** every later piece of Orbit that needs the shop's data connects with `orbit.data.shop_db.connect()` and reads these nine tables, with these names. Do not start a second database for the shop.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **table** holds rows (records) and columns (kinds of values); a **primary key** names exactly one row; a **foreign key** must point to an existing primary key of another table; a **container** is a running, sealed copy of an **image** (a packed program).

**1.** Our Compose file runs the image `postgres:19.0-trixie` instead of `postgres:latest`. Why?

- A. A pinned version starts the same database on every machine, today and next year; `latest` could jump to a new major version that will not open the old files
- B. `latest` is a test version that may lose data
- C. Version 19.0 is the only one that understands CSV files
- D. Pinned images download faster

**Your answer:**

**2.** The table `customers` has 99,441 rows, exactly as many as `orders`, but only 96,096 different people bought something. Why?

- A. 3,345 customers were deleted when the data was made anonymous
- B. The loader loaded some customers twice
- C. Olist gives a new `customer_id` to every order; the same person keeps the same `customer_unique_id`
- D. Every customer placed exactly one order

**Your answer:**

**3.** You try to add an order whose `customer_id` is `nobody-has-this-id`. What happens?

- A. The order is added, and the customer is created automatically
- B. The database refuses it: the foreign key says every `customer_id` in `orders` must exist in `customers`
- C. The order is added with an empty customer
- D. The database refuses it because the order id is too short

**Your answer:**

**4.** Why is the primary key of `order_reviews` the pair (`review_id`, `order_id`), and not `review_id` alone?

- A. Two columns make the table faster
- B. PostgreSQL requires two columns in every primary key
- C. `order_id` alone would be enough, but we wanted to be safe
- D. `review_id` alone is not unique in this data: 789 review ids appear on more than one order

**Your answer:**

**5.** Why is `customer_zip_code_prefix` stored as `text` and not as a number?

- A. Text takes less space than numbers
- B. PostgreSQL cannot store numbers of five digits
- C. A zip code like `01037` would lose its leading zero as a number, and nobody adds or multiplies zip codes
- D. The CSV file has the zip codes in quotes, so they must be text

**Your answer:**

**6.** You ran the loader four times. Each time it ended with the same 1,550,922 rows. What makes it safe to run again?

- A. Inside one transaction it deletes the nine tables, creates them, and loads them again, and only then commits, so every run ends in the same state
- B. It skips the tables that are already full
- C. PostgreSQL ignores rows that it has seen before
- D. The second run only loads the rows that changed

**Your answer:**

**7.** `olist_order_reviews_dataset.csv` has 104,720 lines, but the table has 99,224 rows, and the loader's own check passed. How?

- A. The loader dropped 5,496 broken reviews
- B. Some review comments, inside quotes, contain line breaks, so one record can take several lines; the check counts records with a reader that understands quotes
- C. The last 5,496 lines of the file are empty
- D. The check only looks at the first 1,000 lines

**Your answer:**

**8.** What does the port mapping `127.0.0.1:5432:5432` in the Compose file do?

- A. It gives the container the address 127.0.0.1 on the internet
- B. It limits the database to 5,432 connections
- C. Door 5432 of this computer, reachable only by programs on this same computer, leads to door 5432 inside the container
- D. It opens door 5432 to every computer on the network

**Your answer:**

**9.** You run `docker compose -f infra/docker-compose.yml down`, then `up -d`. Is the shop still there?

- A. No: `down` deletes everything, and you must load the data again
- B. Only the tables, without their rows
- C. Only if you ran `stop` first
- D. Yes: `down` deletes the container, but the data lives in the named volume `orbit_pgdata`, which only `down -v` deletes

**Your answer:**

**10.** The nine CSV files take 126 MB, but the loaded database takes 200 MB. Where does the difference come from?

- A. PostgreSQL keeps a copy of every CSV file
- B. The indexes of the primary keys (46 MB), the bookkeeping that every row carries, and about 8 MB that even an empty database holds
- C. The database stores text in two languages
- D. The size includes the 681 MB image, divided by three

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Docker:** a tool that runs programs in **containers**, sealed boxes made from **images** (a packed program with everything it needs).
- **Database:** a program that stores data in **tables** of rows and columns and checks it against rules, such as **primary keys** (a value that names one row) and **foreign keys** (a value that must exist in another table).
- **Development environment:** everything a programmer needs to run a project on their machine: the language, the libraries, the database, the settings.

### Data engineering

**1. How do you set up a development environment that works the same on every machine?**

*Think of every layer: the Python packages, the programs beside them such as the database, the settings and secrets, and the data. How is each one pinned, and how is it rebuilt?*

**2. What is the difference between a container and a virtual machine? When would you use each?**

*Think of what each one brings with it (a whole operating system or not), how fast it starts, and how sealed off it is.*

**3. How do you use Docker for local development of a data project?**

*Think of Docker Compose, volumes, ports for this computer only, health checks, and where the passwords live.*

**4. What are primary and foreign keys? Why let the database enforce them instead of the application?**

*Think of what the database refused in the practice, and of all the programs that write into the same tables.*

**5. You must load a 10 GB CSV file into PostgreSQL every night. How do you do it fast and safely?**

*Think of COPY against INSERT, transactions, checks before and after, and what happens when the job runs twice.*

### Python

**6. How do you manage the dependencies of a Python project, and how do you put it into a Docker image?**

*Dependencies are the packages a project needs. Think of uv (or Poetry), the lock file, and a Dockerfile, the recipe for building an image.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 184 | How do you manage a Python project's dependencies (uv or Poetry) and package it with Docker? | [Interview question 6](#answers-interview-questions), [Theory, part 7](#7-the-same-on-every-machine) |
| DE 334 | How do you use Docker for local development? | [Interview questions 1 to 3](#answers-interview-questions), [Theory, parts 4 and 5](#4-containers-a-sealed-box-for-a-program) and [Practice, steps 1 and 5](#1-start-the-database-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 010 | [Meet the data: load the shop into Postgres](phase-01-sql-basics/010-meet-the-data-load-the-shop-into-postgres.md) | Build | 6/10 | 9/10 | 2027-01-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column). A row there always says what it was compared with; here, the database on disk against the files it came from:

```
| N | 010 · Meet the data: load the shop into Postgres | Load of the Olist shop into PostgreSQL 19.0 (9 tables, 1,550,922 rows, keys checked, one transaction) | 9.3 s, 200 MB on disk | the 9 CSV files: 126 MB | `uv run python -m orbit.data.shop_db`, with the database running |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: `.env` and `data/` must **not** be in the list (they are in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 010: load the shop into Postgres"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Setup and first LLM call', theory part 8. `pyproject.toml` allows a range ("2.6 or newer"); the lock file records exactly which version was chosen for every package, including the dependencies of dependencies. Then `uv sync` installs the same versions on every machine. This iteration does the same for the database: an exact image version instead of "the newest".
*Why not the others:* B: a lock file locks versions, not people; it holds no password. C: it lists versions and fingerprints, not the code itself; the packages are downloaded. D: that is `.gitignore`.

**2. A.** Taught in 'Setup and first LLM call', theory part 8. Git keeps what is needed to rebuild the project. `.venv/` can be rebuilt with `uv sync`, data and weights are too big and can be downloaded again, and secrets must never be shared. This iteration adds two cases: the database's password lives in `.env`, and the shop's data in `data/`, both skipped by git.
*Why not the others:* B: these two files are exactly what rebuilds the environment: commit them. C: the code is the heart of the project. D: the pages are the course itself.

**3. C.** Taught in 'Serve the model as an API', theory part 1. 127.0.0.1, also called localhost, means "this same computer". A server that listens there can only be reached by programs on the same machine, which is right for a server without a login. This iteration opens the database's door the same way.
*Why not the others:* A: for that the server would have to listen on all addresses, and the network would have to let the requests in. B: other computers in the building reach the server through its network address, not through 127.0.0.1. D: the address decides who can reach it; a password is a separate thing.

**4. D.** Taught in 'Serve the model as an API', theory part 1. A port is a numbered door: one computer runs many servers, each listening at its own number. Our model server uses 8000; the database of this iteration uses 5432, PostgreSQL's usual number.
*Why not the others:* A: the cable is hardware; a port is a number in software. B: a server's files live in folders; a port is about the network. C: the name or address of the computer is the part before the colon, such as 127.0.0.1.

**5. A.** Taught in 'A client that survives errors', theory part 1. 503 is a **transient** failure: the server is busy or restarting, and it may pass, so a retry after a wait is worth it. A 422 or a 404 is **permanent** for that request: the same request gets the same answer.
*Why not the others:* B: the request itself is wrong; it must change before it can succeed. C: the address does not exist; asking again will not create it. D: retrying permanent failures wastes the server's work, and retrying too much can overload a server that is in trouble.

**6. B.** Taught in 'A client that survives errors', theory part 4. An idempotent request has the same effect once or many times: "what is the price?" is idempotent, "charge 10 euros" is not. This iteration builds a loader with the same property: running it twice leaves the same tables.
*Why not the others:* A: idempotence is about the effect, not the speed. C: a request that can only be sent once is the opposite worry. D: where the server finds its answer does not matter.

**7. C.** Taught in 'Structured output', theory part 6. After a few failed attempts, the record goes into a dead-letter queue, a pile that a person looks at later, instead of a guess going into the table. The same idea runs through this iteration: the loader refuses a file whose columns are wrong instead of loading it anyway.
*Why not the others:* A: a wrong record in a table spreads into every report that reads it. B: deleting it silently hides the problem. D: one bad record should not stop the thousands of good ones.

**8. B.** Taught in 'Thinking models and choosing a model', theory part 6. Apache 2.0 allows nearly everything, including use in a company's products. This iteration reads another license, the dataset's CC BY-NC-SA 4.0, which does *not* allow commercial use.
*Why not the others:* A: Apache 2.0 has no such limit. C: Qwen3's weights are open: we run them on our own server. D: the rule about 700 million users is in Meta's Llama 3 license, not in Apache 2.0.

**9. C.** Taught in 'Messages, roles and the context window', theory part 1. The model server forgets each request when it has answered it, so the app sends the whole conversation every time. A database is the opposite: its whole job is to keep state (the data) safely between requests, which is why it needs a volume that survives the container.
*Why not the others:* A: the server may write logs; stateless is about remembering requests. B: it runs the model on a graphics card. D: with sampling, the same question can get different answers.

**10. D.** Taught in 'Thinking models and choosing a model', theory part 3. Services charge per token, and thinking tokens are billed like answer tokens: 2,410 ÷ 260 ≈ 9.3, so about nine times as much per answer.
*Why not the others:* A: the thinking tokens are paid for even when nobody reads them. B: twice would be about 520 tokens. C: four times would be about 1,040 tokens.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** A **pinned version** names one exact image, so every machine runs the same database, now and later. `latest` moves: next year it may be PostgreSQL 20, and a new major version does not open the files of the old one without a conversion. The same idea as the lock file for Python packages.
*Why not the others:* B: `latest` is a normal released version, only a moving one. C: every PostgreSQL version can load CSV with COPY. D: the download is the same size; only the name differs.

**2. C.** In the Olist data, `customer_id` is made new for every order, so there is one customer row per order: 99,441 each. The person behind it is `customer_unique_id`, and the database counted 96,096 different ones. So some people ordered more than once, and "how many customers?" must count `customer_unique_id`.
*Why not the others:* A: nothing was deleted; the loader's check compares every table with its file. B: the primary key `customer_id` makes a duplicate impossible: the database would refuse it. D: then the two counts would be equal, and they are not (99,441 against 96,096).

**3. B.** `orders.customer_id` is a **foreign key** to `customers`. PostgreSQL answered `violates foreign key constraint "orders_customer_id_fkey"` and `Key (customer_id)=(nobody-has-this-id) is not present in table "customers"`. Nothing was added.
*Why not the others:* A: a foreign key never creates rows; it only checks them. C: `customer_id` is `NOT NULL`, so it cannot be empty either. D: ids are text of any length; the length was not the problem.

**4. D.** We checked the data before choosing the key: 789 `review_id` values appear on more than one order, so `review_id` alone would make the load fail with a duplicate key. The pair (`review_id`, `order_id`) is unique in every row: a **composite key**.
*Why not the others:* A: a key is about naming rows, not speed; a bigger key even takes a bit more space. B: most of our tables have a key of one column. C: `order_id` alone repeats too: 547 orders have more than one review.

**5. C.** Brazilian zip codes can start with 0, such as `01037`. As a number, it would become `1037`, and it would no longer match the same zip code stored as text elsewhere. A useful rule: if you never calculate with it, store it as text.
*Why not the others:* A: a five-digit number would take less space than text, so space is not the reason. B: an `integer` holds numbers up to about 2 billion. D: quotes in a CSV file do not decide the type; they only protect commas and line breaks. The Olist files quote some values and not others of the same column (look at the ids in the first lines of `olist_order_items_dataset.csv`).

**6. A.** The loader's transaction is `DROP TABLE IF EXISTS ...`, nine `CREATE TABLE`, nine `COPY`, nine checks, then a commit. Whatever was there before, the end state is the same nine full tables. If something fails, nothing is committed and the old tables stay.
*Why not the others:* B: it does not look at what is there; it rebuilds everything. C: without the DROP, a second COPY would hit the primary keys and be refused, not ignored. D: it reloads every row; finding what changed is a later topic (change data capture).

**7. B.** A value in quotes may hold line breaks, and many review comments do (3,852 of them). `count_csv_records` reads the file with Python's `csv` reader, which understands quotes, and counts 99,224 records: exactly the rows in the table.
*Why not the others:* A: no row was dropped; COPY loads all or fails. C: the file has no empty lines at the end. D: the check reads the whole file.

**8. C.** The part before the first colon, `127.0.0.1`, says which address of the computer the door opens on: only "this same computer". The first 5432 is the door of the computer, the second the door inside the container. A program on another machine cannot reach the database at all.
*Why not the others:* A: 127.0.0.1 is never an internet address; it always means "this computer". B: the numbers are doors, not limits. D: that is what `5432:5432` without the address would do.

**9. D.** `down` deletes the container and its network, not the named volume. `up -d` creates a new container from the same image and mounts the same volume `orbit_pgdata`, with all the data. We saw the same with `restart`: 99,441 orders after one second. Only `down -v` deletes the volume.
*Why not the others:* A: that is `down -v`. B: tables and rows live in the same files in the volume; they stay or go together. C: `down` stops the container itself first.

**10. B.** The loader printed 200.3 MB for the whole database: 146 MB of tables, 46 MB of indexes (one for each primary key, used to check new rows quickly), and about 8 MB that even an empty database has (we measured 7.7 MB before loading). A table is bigger than its CSV because every row carries about 24 bytes of the database's bookkeeping.
*Why not the others:* A: COPY reads the file and keeps only the rows. C: the data is stored once, as it came. D: the image lives in Docker's own storage, not in the database.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you set up a development environment that works the same on every machine?

Pin every layer in files that live in git, and let tools rebuild the rest from them:

- **Language and packages:** `pyproject.toml` with a **lock file** (`uv.lock`), so `uv sync` installs the exact same versions everywhere, dependencies of dependencies included. Commit the lock file; never commit `.venv`.
- **Services beside the code** (database, queues, object storage): **Docker images with pinned tags** (`postgres:19.0-trixie`, not `latest`), started by **Docker Compose** from one file in the repository. One command, `docker compose up -d`, gives every developer the same database version with the same settings.
- **Settings and secrets:** a committed `.env.example` that lists every variable with a placeholder; the real `.env` stays on each machine and in `.gitignore`. In production, a **secrets manager** (a service that stores and hands out passwords) replaces the file.
- **Data and schema:** a script that downloads the data from a fixed address, checks its **checksum** (a fingerprint such as SHA-256), and creates the tables from code. It must be **idempotent**, safe to run again.
- **Checks:** tests that run without the services (fast, on every change), and a short README with the three commands. Often a **Makefile** or a task runner gives the commands short names.
- **One step further:** run the code itself in a container too (a **dev container**, or the same image in CI, the automatic checks that run on every change), so even the operating system is the same.

On our server: `uv sync`, `docker compose -f infra/docker-compose.yml up -d`, `uv run python -m orbit.data.shop_db` give the same nine tables with 1,550,922 rows in about 10 seconds.

#### 2. What is the difference between a container and a virtual machine? When would you use each?

- A **virtual machine** emulates a whole computer, managed by a **hypervisor** (the program that runs virtual machines). Each VM has its own **operating system kernel**. Strong isolation; starts in tens of seconds to minutes; costs gigabytes of memory per VM.
- A **container** is a group of normal processes on the host, kept apart by features of the Linux kernel: **namespaces** (each container sees its own files, processes and network) and **cgroups** (limits on CPU and memory). It shares the host's kernel. Starts in about a second; costs only what its programs use (our PostgreSQL: 244 MiB with the shop loaded).
- An **image** is built in **layers**: each step of the recipe adds one, and layers are shared between images and cached, so rebuilding after a small change is fast.
- **Use containers** for packaging and running applications and services, for local development, CI and most production deployments (often on Kubernetes, a system that runs containers on many machines).
- **Use VMs** when you need a different kernel or operating system (Windows on a Linux host), stronger isolation between untrusted customers, or to give a team a whole machine. In the cloud, containers usually run *inside* VMs anyway.
- A trap: on macOS and Windows, Docker runs a small Linux VM to host the containers, which is why file access from the host can be slow there.

#### 3. How do you use Docker for local development of a data project?

- **One Compose file** with every service the project needs: the database, object storage, a message broker. Pinned image tags; one command to start and stop.
- **Named volumes** for data that must survive (`orbit_pgdata`), so `down` and `up` keep the database; `down -v` when you want a clean start.
- **Ports on 127.0.0.1 only** (`127.0.0.1:5432:5432`): a local database with a simple password must not be open to the network.
- **Health checks** (`pg_isready`), so scripts and other services wait until the database really answers, not only until the container started (`depends_on` with `condition: service_healthy`).
- **Secrets from a git-ignored `.env`**, with a committed `.env.example`.
- **Seed and load scripts** that are idempotent, so anyone can rebuild the data: our loader drops and recreates the tables in one transaction.
- **Know the traps:** the official PostgreSQL image reads `POSTGRES_PASSWORD` only on the first start; since version 18 its data belongs at `/var/lib/postgresql`; `latest` tags move; files written by a container can belong to another user on the host.
- **Mirror production where it matters:** the same major version of the database as in production, so a query that works locally works there.

#### 4. What are primary and foreign keys? Why let the database enforce them instead of the application?

- A **primary key** is a column or set of columns that is unique and never empty in every row: it names exactly one row (`orders.order_id`; or a **composite key** such as `order_items (order_id, order_item_id)`). The database builds a **unique index** for it.
- A **foreign key** says that the values of a column must exist as the key of another table (`orders.customer_id` → `customers.customer_id`). It keeps **referential integrity**: no link points to nothing. The database refuses an order of an unknown customer and refuses to delete a customer who still has orders, unless you choose `ON DELETE CASCADE` (delete the orders too) or `SET NULL`.
- **Why in the database:** many programs write into the same tables (the shop, a support tool, a nightly job, a person with a SQL console). A rule in one application protects only that application; a rule in the database protects every writer, also the ones written next year. Checks in application code also have race conditions: two programs can each check "this id is free" and both insert it.
- **The costs:** every insert checks the keys (in our load, `orders` took as long as `geolocation`, a file three and a half times bigger with no keys), and a key that the data does not keep cannot be enforced (Olist's products use categories that the translation table does not have). Analytical warehouses often declare keys without enforcing them, and check them with data tests instead.
- **Choosing a key:** check uniqueness in the data first. Olist's `review_id` looks like a key but repeats 789 times.

#### 5. You must load a 10 GB CSV file into PostgreSQL every night. How do you do it fast and safely?

- **Fast: COPY, not INSERT.** One COPY streams the whole file; row-by-row INSERTs pay a round trip each. We loaded 1.55 million rows in about 7 seconds of COPY. For very large loads: load into a table without indexes and add them afterwards, or split the file and load parts in parallel.
- **Safe: load into a staging table, then swap.** COPY into `orders_staging` (a fresh table), check it, and then, in one short transaction, replace the live table (rename, or `INSERT ... ON CONFLICT` into it). Readers never see half a load. Our loader does the simple version: drop, create, load, check and commit in one transaction.
- **Idempotent:** a rerun after a failure must give the same result. Rebuild the table or the day's **partition** (a slice of a table, for example one day), or **upsert** (insert or update by key), never plain appends that double the rows.
- **Checks:** before, the header and the file size or checksum; after, the row count against the file, keys, and simple rules (no negative prices). A failure stops the swap and raises an alarm; bad rows can go to a **dead-letter** table.
- **Afterwards:** `ANALYZE` so the database plans queries with fresh statistics.
- **Operations:** a scheduler runs it and retries; the job logs rows and time, so a sudden change is noticed.

#### 6. How do you manage the dependencies of a Python project, and how do you put it into a Docker image?

- **Dependencies:** declare them in `pyproject.toml` with ranges (`psycopg[binary]>=3.3.11`), and let the tool resolve and record exact versions in a **lock file**. **uv** (`uv add`, `uv sync`, `uv run`) and **Poetry** (`poetry add`, `poetry install`) both do this; uv is newer and much faster. Commit `pyproject.toml` and the lock file; never commit the virtual environment. Separate groups for development tools (pytest, ruff).
- **A Dockerfile** is the recipe for an image. A short one with uv, following uv's documentation:

```dockerfile
# A small official Python image, pinned
FROM python:3.12-slim-trixie
# Take the uv program from uv's own image (pin its version in production)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
WORKDIR /app
# First only the dependency files, so the next layer stays cached while the code changes
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-dev
# Then the code and the project itself
COPY . .
RUN uv sync --locked --no-dev
CMD ["uv", "run", "python", "-m", "orbit.data.shop_db"]
```

(In a Dockerfile a comment must stand on a line of its own.)

- The points to say: a **pinned base image**; **`--locked`** fails the build if the lock file does not match `pyproject.toml`; **layer caching** (dependencies before code, so a code change does not reinstall everything); no development tools in the image; a `.dockerignore` that keeps `.venv`, `data/` and `.env` out of the image; no secrets baked into the image, only passed in when it runs; and, for production, a non-root user and a **multi-stage build** (build in one image, copy only the result into a smaller one).

---

<!-- nav:start -->
**Previous:** [009 · Review: talking to a model](../phase-00-llm-basics/009-review-talking-to-a-model.md) · **Next:** [011 · SELECT and the order of execution](011-select-and-the-order-of-execution.md) · [Phase 01: The shop's database](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 12 iterations)
<!-- nav:end -->
