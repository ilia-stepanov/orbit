"""Write a made-up access log of the model server: one line per request, a week of traffic.

Run (from the project folder, ~/orbit):

    uv run python labs/018-drill-count-things-with-python/make_log.py

It takes about 8 seconds and writes data/logs/access.log: 1,000,000 lines, about 104 MB.
The folder data/ is left out of git (see .gitignore), so the file stays on this computer.
Options: --lines 10000 writes a smaller file, --out PATH writes somewhere else.

The log is invented, but it imitates something real. Picture a month from now: the assistant
answers shoppers on the shop's website, and every question becomes one request to our model
server from 'Serve the model as an API'. A web server writes one line for every request it
answers: its access log. Ours looks like this:

    10.37.201.18 - - [07/Dec/2026:00:01:06 +0000] "POST /v1/chat/completions HTTP/1.1" 200 1762 318 353 19.799

    10.37.201.18                      the IP address of the computer that sent the request
    - -                               two fields web servers keep for old reasons (the user's
                                      name, when known); always "-" here
    [07/Dec/2026:00:01:06 +0000]      when the request arrived (+0000: the time zone, UTC)
    "POST /v1/chat/completions ..."   the method, the path (which service was asked) and the
                                      version of HTTP, the language of the web
    200                               the status code: how it went
    1762                              the size of the answer in bytes
    318 353                           prompt tokens and answer tokens (our two extra fields)
    19.799                            seconds from the request to the end of the answer

Up to the size, this is the "common log format" that web servers such as Apache and nginx have
written for decades (the time and the request count as one field each); the last three fields
are our own additions.

What the script does:
    1. Makes a pool of 200,000 shoppers' addresses. Some shoppers ask much more than others.
    2. Plants five special clients that a good analysis should notice (see SPECIAL below):
       a health check, Orbit's own support tool, a bot that copies our answers, a program
       stuck retrying, and a mobile network that hides many shoppers behind one address.
    3. Draws every request: who sent it, when, what was asked, and how it went.
    4. Sorts the requests by time and writes them, one line each.

Words used below:
    IP address    the number that names a computer on a network, written as four numbers from
                  0 to 255 with dots between them, such as 10.37.201.18
    10.x.x.x      a private range of addresses: it never appears on the public internet, so no
                  real person's address can be in this file
    status code   200 OK; 400 bad request (here: the conversation is too long for the model);
                  422 the request does not have the right shape; 503 the server is too busy
                  and refuses the request for now
    seed          the start value of the random number generator: the same seed gives the
                  same "random" numbers every time, so everyone gets the same file
    weight        how likely an item is to be drawn compared with the others: an item with
                  weight 2 is drawn twice as often as one with weight 1
    lognormal     a way to draw random numbers that are mostly small but sometimes very big,
                  like the lengths of questions or the activity of shoppers
"""

import argparse
import random
import time
from pathlib import Path

SEED = 18  # the seed: the same file every time (18, after the iteration's number)
START = 1_796_601_600  # Monday 7 December 2026, 00:00:00 UTC, in seconds since 1 January 1970
WEEK = 7 * 24 * 3600  # the log covers one week: 604,800 seconds
SHOPPERS = 200_000  # how many different shoppers' addresses the pool holds

# The five planted clients: address -> (share of all lines, what they are).
# A share of 0.04032 means 4.032% of the lines: 40,320 lines in a file of a million.
SPECIAL = {
    "10.0.0.2": (0.04032, "health check"),  # a monitor: GET /health every 15 s (40,320 a week)
    "10.37.201.18": (0.03187, "bot"),  # a program that asks for long answers, day and night
    "10.0.0.12": (0.02461, "support tool"),  # Orbit's support team drafting replies: allowed
    "10.88.4.150": (0.01834, "stuck retry"),  # gets 503, tries again at once, gets 503 again
    "10.140.0.1": (0.01209, "mobile network"),  # many shoppers' phones behind one address
}


def shopper_addresses(rng: random.Random) -> list[str]:
    """Make the pool of shoppers' addresses.

    In:  the random number generator.
    Out: 200,000 different addresses of the form 10.a.b.c, none equal to a planted one.
    """
    pool = set()
    while len(pool) < SHOPPERS:
        # randrange(16, 255) avoids 10.0.x.x to 10.15.x.x, where Orbit's own machines live
        address = f"10.{rng.randrange(16, 255)}.{rng.randrange(256)}.{rng.randrange(1, 255)}"
        if address not in SPECIAL:
            pool.add(address)
    return sorted(pool)  # sorted, so that the order (and so the file) never depends on chance


def chat_request(rng: random.Random, status: int, long_answers: bool = False) -> tuple:
    """Invent the numbers of one request to /v1/chat/completions.

    In:  the random number generator, the status code it got, and whether the client asks
         for long answers (the bot does).
    Out: (bytes, prompt tokens, answer tokens, seconds), the last four fields of the line.
    """
    if status == 200:
        # The prompt: about 250 tokens of system prompt plus the shopper's conversation.
        prompt = 250 + int(rng.lognormvariate(4.0, 0.8))
        # The answer: usually around 100 tokens, never more than the server's limit of 512.
        mu = 5.8 if long_answers else 4.6
        answer = min(512, max(1, int(rng.lognormvariate(mu, 0.5))))
        # Time: waiting in the queue, then about 0.08 s to the first token and 0.056 s for
        # each token after it (what we measured in 'Serve the model as an API').
        wait = rng.expovariate(1 / 0.5)  # on average 0.5 s in the queue
        seconds = wait + 0.08 + (answer - 1) * 0.056
        return 350 + 4 * answer, prompt, answer, seconds
    if status == 400:
        # Refused: the conversation is longer than the context window of 40,960 tokens.
        return 160, rng.randrange(40_961, 60_000), 0, rng.uniform(0.01, 0.05)
    if status == 422:
        # Refused by the checks before any token was counted.
        return 180, 0, 0, rng.uniform(0.001, 0.004)
    # 503: refused at once, because too many requests are waiting.
    return 120, 0, 0, rng.uniform(0.001, 0.003)


def make_lines(n: int, seed: int = SEED) -> list[str]:
    """Invent n log lines, sorted by time.

    In:  how many lines, and the seed.
    Out: a list of n lines of text, without the line break at the end.
    """
    rng = random.Random(seed)  # our own generator with a fixed seed: the same lines every time
    pool = shopper_addresses(rng)
    # Each shopper gets a weight: most are about 1, a few are 50 or 100 times more active.
    weights = [rng.lognormvariate(0, 1.2) for _ in pool]

    # --- 1. Decide who sent each request -----------------------------------------------------
    clients = []
    for address, (share, _) in SPECIAL.items():
        clients += [address] * round(n * share)
    # The rest of the lines come from the shoppers, drawn by weight. choices() draws with
    # replacement: the same shopper can be drawn many times, as in real life.
    clients += rng.choices(pool, weights=weights, k=n - len(clients))

    # --- 2. Invent each request ----------------------------------------------------------------
    requests = []
    checks = round(n * SPECIAL["10.0.0.2"][0])  # how many health checks the file holds
    check_number = 0
    for ip in clients:
        when = START + rng.uniform(0, WEEK)  # a moment somewhere in the week
        method, path = "POST", "/v1/chat/completions"
        if ip == "10.0.0.2":
            # The health check runs like a clock: evenly spread over the week.
            when = START + check_number * WEEK / checks
            check_number += 1
            method, path, status = "GET", "/health", 200
            numbers = (15, 0, 0, rng.uniform(0.0005, 0.002))
        elif ip == "10.88.4.150":
            status = 503 if rng.random() < 0.85 else 200  # mostly refused, so it retries
            numbers = chat_request(rng, status)
        elif ip == "10.37.201.18":
            status = 503 if rng.random() < 0.02 else 200
            numbers = chat_request(rng, status, long_answers=True)
        else:
            # Shoppers, the support tool and the mobile network: mostly fine.
            r = rng.random()
            status = 200 if r < 0.974 else 400 if r < 0.980 else 422 if r < 0.985 else 503
            numbers = chat_request(rng, status)
        requests.append((when, ip, method, path, status, numbers))

    # --- 3. Sort by time and write each request as one line ------------------------------------
    requests.sort(key=lambda request: request[0])
    lines = []
    for when, ip, method, path, status, (size, prompt, answer, seconds) in requests:
        # gmtime() turns seconds since 1970 into a date and time in UTC; strftime() writes it
        # as 07/Dec/2026:00:01:06 (%d day, %b month name, %Y year, %H:%M:%S the time).
        stamp = time.strftime("%d/%b/%Y:%H:%M:%S", time.gmtime(when))
        lines.append(
            f'{ip} - - [{stamp} +0000] "{method} {path} HTTP/1.1" '
            f"{status} {size} {prompt} {answer} {seconds:.3f}"
        )
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a made-up access log of the model server")
    parser.add_argument("--lines", type=int, default=1_000_000, help="how many lines")
    parser.add_argument("--out", type=Path, default=Path("data/logs/access.log"))
    args = parser.parse_args()

    start = time.perf_counter()
    lines = make_lines(args.lines)
    args.out.parent.mkdir(parents=True, exist_ok=True)  # make data/logs/ if it is missing
    args.out.write_text("\n".join(lines) + "\n")  # one line per request, each ending in \n
    size_mb = args.out.stat().st_size / 1e6
    seconds = time.perf_counter() - start
    print(f"Wrote {len(lines):,} lines ({size_mb:.0f} MB) to {args.out} in {seconds:.1f} s")


if __name__ == "__main__":
    main()
