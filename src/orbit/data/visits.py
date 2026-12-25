"""Made-up visits to the shop: page views, baskets, checkouts and payments, as one table.

The Olist orders say who BOUGHT, and when. They do not say who VISITED the shop, looked at a
product and left, or came back a week later. Product numbers (how many people use the shop,
how many come back, where they give up before paying) need those visits, so this script makes
them up, with a fixed random seed, and writes them into the table `events`.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.visits              # make up the events and write the table
    uv run python -m orbit.data.visits --dry-run    # make them up and print the summary only
    POSTGRES_DB=orbit_042 uv run python -m orbit.data.visits   # into another database

What this script does:
    1. It reads the real orders of four months, April to July 2018 (days of the shop's clock,
       Brasilia time), with the person who placed each one (customer_unique_id), their state,
       the products they bought, and how often every product was sold.
    2. It makes up the visitors: every real buyer of those months, plus 150,000 made-up
       visitors who never buy. Each visitor gets a state, a main device and a "kind"
       (casual, regular or loyal) that decides how often they come back and when they stop.
    3. For every visitor it chooses the days on which they come, and on each such day one to
       three sessions (a session is one sitting: events less than 30 minutes apart). Each
       session is a few page views, and sometimes a basket and a checkout that is abandoned.
    4. Every real order becomes the payment step of a session of its buyer: some page views,
       the products added to the basket, a checkout, and the payment at the exact moment of
       the real order.
    5. It deletes the events of three days on which, in our story, the tracking was broken,
       and keeps only the events inside the four months.
    6. In ONE transaction it deletes the table `events` if it exists, creates it again, copies
       all events in with COPY, and builds two indexes. Running it twice gives the same table.

What is real and what is made up:
    real      the orders, their buyers (customer_unique_id), the buyers' states, the products
              of each order and the moment of each payment
    made up   every page view, basket, checkout, device and traffic channel; all visitors whose
              id starts with "v"; every visit of a buyer other than the one with the payment;
              the three days without events

Patterns built in on purpose, for the pages of the phase that use this table:
    - a weekly rhythm (busier on Monday, quieter on Saturday) and a daily one (busy in the
      evening, empty at night) in each visitor's LOCAL time, which depends on their state;
    - visitors who come once and never again, visitors who come for a few weeks and stop
      (churn), and loyal ones who come almost every day (streaks of days in a row);
    - sessions: events inside a session are less than 30 minutes apart (sometimes 10 to 25
      minutes), and two sessions of the same visitor are always more than 30 minutes apart;
    - drop-off on the way to paying: many views, fewer baskets, fewer checkouts, few payments;
    - three days with no events at all, although the real orders go on on those days.

Words used below:
    event         a small record of one thing that happened: "visitor X viewed product Y at
                  14:02:31"
    visitor       one person, as the shop sees them; a buyer's visitor_id is their real
                  customer_unique_id, a made-up visitor's id is "v" and a number
    session       one sitting of a visitor: events with less than 30 minutes between them
    UTC           the world's reference clock; Brazil's times are 3 to 5 hours behind it
    time zone     a region that uses the same clock; Sao Paulo is UTC-3, Manaus UTC-4
    seed          the starting number of the random generator: the same seed gives the same
                  "random" numbers, so everyone gets the same made-up visits
    COPY          PostgreSQL's command for loading many rows in one go
    transaction   a group of changes that the database makes all together or not at all
"""

import argparse
import random
import time
from bisect import bisect
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from itertools import accumulate
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------------------------------------
# The settings of the made-up world. Change them and you get another world; keep them and
# everyone gets exactly the same table.
# ---------------------------------------------------------------------------------------------

SEED = 42  # the starting number of the random generator
TABLE = "events"  # the table this script writes

# The clock of the shop. We read Olist's timestamps as Brasilia time, the clock of Sao Paulo,
# for every order, wherever the buyer lives (the dataset does not say; this is our
# assumption). The shop's "day" is a day on this clock, and so are the dates below.
SHOP_TIME_ZONE = "America/Sao_Paulo"

# The four months: the shop's days from 1 April to 31 July 2018. Olist's orders are complete
# in these months. As UTC moments: from 2018-04-01 03:00 UTC up to (not including)
# 2018-08-01 03:00 UTC, because Brasilia's clock is 3 hours behind UTC.
FIRST_DAY = date(2018, 4, 1)
LAST_DAY = date(2018, 7, 31)
WINDOW_START = datetime(2018, 4, 1, tzinfo=ZoneInfo(SHOP_TIME_ZONE)).astimezone(UTC)
WINDOW_END = datetime(2018, 8, 1, tzinfo=ZoneInfo(SHOP_TIME_ZONE)).astimezone(UTC)

# The made-up visitors who never buy. Together with the real buyers of the four months
# (about 25,000 people) this gives about 2 million events.
ANON_VISITORS = 150_000

# Days (of the shop's clock) on which, in our story, the tracking code of the website was broken: the
# table has no events on them, while the real orders go on. 'Time, dates and missing days'
# needs such holes.
OUTAGE_DAYS = (date(2018, 5, 16), date(2018, 7, 3), date(2018, 7, 4))

# The time zone of every Brazilian state, as named in the time zone database. A visitor is
# busy at 21:00 on THEIR clock: 00:00 UTC in Sao Paulo (UTC-3), 01:00 UTC in Manaus (UTC-4).
# (Two small corners differ from their state: western Amazonas and the island of Fernando de
# Noronha. We give each state one zone.) In April to July 2018 no Brazilian clock moved for
# summer time, so each state has one offset from UTC during the whole window.
STATE_TIME_ZONES = {
    "AC": "America/Rio_Branco",  # UTC-5
    "AM": "America/Manaus",  # UTC-4
    "RO": "America/Porto_Velho",  # UTC-4
    "RR": "America/Boa_Vista",  # UTC-4
    "MT": "America/Cuiaba",  # UTC-4
    "MS": "America/Campo_Grande",  # UTC-4
    "PA": "America/Belem",  # UTC-3, like every state below
    "AP": "America/Belem",
    "TO": "America/Araguaina",
    "MA": "America/Fortaleza",
    "PI": "America/Fortaleza",
    "CE": "America/Fortaleza",
    "RN": "America/Fortaleza",
    "PB": "America/Fortaleza",
    "PE": "America/Recife",
    "AL": "America/Maceio",
    "SE": "America/Maceio",
    "BA": "America/Bahia",
    "SP": "America/Sao_Paulo",
    "RJ": "America/Sao_Paulo",
    "MG": "America/Sao_Paulo",
    "ES": "America/Sao_Paulo",
    "PR": "America/Sao_Paulo",
    "SC": "America/Sao_Paulo",
    "RS": "America/Sao_Paulo",
    "GO": "America/Sao_Paulo",
    "DF": "America/Sao_Paulo",
}

EVENT_TYPES = ("page_view", "add_to_cart", "checkout", "payment")  # the steps, in order

# How busy each day of the week is, Monday first (1.0 = an average day).
WEEKDAY_WEIGHTS = (1.12, 1.08, 1.04, 1.00, 0.96, 0.84, 0.96)

# How busy each hour of the day is, on the visitor's own clock, from 00:00 to 23:00.
HOUR_WEIGHTS = (3, 1.5, 1, 0.5, 0.5, 0.5, 1, 2, 4, 6, 7, 8, 8, 7, 7, 7, 7, 7, 8, 10, 12, 12, 9, 5)

# Devices: the share of visitors whose main device each one is. A session is on the main
# device with probability SAME_DEVICE, otherwise on another one.
DEVICES = {"mobile": 0.62, "desktop": 0.31, "tablet": 0.07}
SAME_DEVICE = 0.88

# Where a session comes from (its traffic channel): a visitor's first session, and later ones.
FIRST_CHANNELS = {"search": 0.36, "ads": 0.26, "social": 0.16, "direct": 0.14, "email": 0.08}
RETURN_CHANNELS = {"direct": 0.38, "search": 0.22, "email": 0.18, "ads": 0.12, "social": 0.10}


@dataclass(frozen=True)
class Kind:
    """A kind of visitor: how often they come back, and for how long.

    daily_visit   the chance of a visit on each day after the first one, while they still
                  come (on an average weekday; busy days a little more, quiet days less)
    mean_days     how long, on average, they keep coming before they stop for good; the real
                  length is drawn at random for each visitor (an exponential distribution:
                  many stop soon, a few stay very long)
    anon_share    the share of made-up visitors of this kind
    buyer_share   the share of real buyers of this kind (buyers come back more often)
    """

    name: str
    daily_visit: float
    mean_days: float
    anon_share: float
    buyer_share: float


KINDS = (
    Kind("casual", daily_visit=0.03, mean_days=10, anon_share=0.86, buyer_share=0.55),
    Kind("regular", daily_visit=0.15, mean_days=40, anon_share=0.11, buyer_share=0.35),
    Kind("loyal", daily_visit=0.55, mean_days=150, anon_share=0.03, buyer_share=0.10),
)

# A visitor who has stopped coming comes back once more with this chance (see active_days).
COMEBACK_CHANCE = 0.10

# Inside a session.
MEAN_EXTRA_VIEWS = 2.5  # page views after the first one, on average (so 3.5 per session)
CART_CHANCE = 0.11  # chance that a session without payment puts something in the basket
CHECKOUT_CHANCE = 0.30  # chance that such a basket reaches the checkout (and is abandoned)
LONG_PAUSE_CHANCE = 0.04  # chance that a step takes 10 to 25 minutes (still the same session)
SESSION_GAP = timedelta(minutes=30)  # the rule: 30 quiet minutes end a session


# ---------------------------------------------------------------------------------------------
# What goes in and what comes out.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Order:
    """One real order, as the generator needs it.

    purchased_at   order_purchase_timestamp from Olist, without a time zone (Brasilia time)
    product_ids    the products of its items, without repeats (may be empty: 775 Olist
                   orders have no items)
    """

    order_id: str
    person: str  # customer_unique_id: the same for every order of one person
    state: str  # the two-letter state of the customer, such as SP
    purchased_at: datetime
    product_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Product:
    """One product: its id, its category (may be empty), and how many times it was sold."""

    product_id: str
    category: str | None
    sold: int


@dataclass(frozen=True)
class Event:
    """One row of the table `events` (event_id is added when the table is written)."""

    visitor_id: str
    event_time: datetime  # with time zone UTC
    event_type: str  # page_view, add_to_cart, checkout or payment
    device: str  # mobile, desktop or tablet
    channel: str  # where the session came from: search, ads, social, direct, email
    state: str  # the visitor's state; its time zone is STATE_TIME_ZONES[state]
    product_id: str | None = None  # for page_view and add_to_cart
    order_id: str | None = None  # for payment only: the real order


@dataclass
class Visits:
    """What generate() returns: the events in time order, and facts to check them by.

    sessions       how many sessions the events form, by the 30-minute rule; a correct
                   sessionization query on the table must find exactly this number
    visitors       how many different visitors have at least one event
    kinds          how many visitors of each kind (casual, regular, loyal) have events
    dropped_orders real orders of the window whose payment event was lost (outage days)
    """

    events: list[Event]
    sessions: int = 0
    visitors: int = 0
    kinds: Counter = field(default_factory=Counter)
    dropped_orders: int = 0


# ---------------------------------------------------------------------------------------------
# Small helpers for drawing random things.
# ---------------------------------------------------------------------------------------------


class Picker:
    """Draws items at random with given weights, fast, many times.

    In:  a dict {item: weight} (or a list of items and a list of weights).
    pick(rng) returns one item; items with a bigger weight come up more often.
    It keeps the running totals of the weights, so each draw is a binary search.
    """

    def __init__(self, items, weights=None):
        if weights is None:  # a dict was given
            items, weights = list(items.keys()), list(items.values())
        self.items = list(items)
        self.totals = list(accumulate(weights))

    def pick(self, rng: random.Random):
        return self.items[bisect(self.totals, rng.random() * self.totals[-1])]


def geometric(rng: random.Random, mean: float) -> int:
    """A whole number 0, 1, 2, ... with the given average: 'how many more?'.

    Small numbers are the most likely (like counting the coin tosses before the first head).
    """
    stop = 1 / (1 + mean)  # the chance to stop at each step
    count = 0
    while rng.random() > stop:
        count += 1
    return count


def step_seconds(rng: random.Random) -> int:
    """The time between two events of one session, in whole seconds (always under 30 min).

    Mostly 5 seconds to a few minutes; with LONG_PAUSE_CHANCE a long pause of 10 to 25 minutes
    (the visitor read reviews, or answered the phone), which is still the same session.
    """
    if rng.random() < LONG_PAUSE_CHANCE:
        return rng.randint(10 * 60, 25 * 60)
    return min(5 + int(rng.expovariate(1 / 50)), 9 * 60)


def local_to_utc(day: date, seconds: int, zone: ZoneInfo) -> datetime:
    """The UTC moment of `seconds` after midnight of `day` on the clock of `zone`.

    Example: 2018-05-02, 21:00 (75,600 s) in America/Manaus (UTC-4) is 2018-05-03 01:00 UTC.
    """
    midnight = datetime(day.year, day.month, day.day, tzinfo=zone)
    return (midnight + timedelta(seconds=seconds)).astimezone(UTC)


def weekday_weight(day: date) -> float:
    """How busy this day is: WEEKDAY_WEIGHTS of its day of the week (Monday is 0)."""
    return WEEKDAY_WEIGHTS[day.weekday()]


# ---------------------------------------------------------------------------------------------
# Sessions: lists of events, built forward in time from a start moment.
# ---------------------------------------------------------------------------------------------


@dataclass
class Session:
    """One sitting of one visitor: its events in time order, and whether it is fixed.

    fixed is True for a session that holds a real payment: it must never be dropped or moved.
    """

    events: list[Event]
    fixed: bool = False

    @property
    def start(self) -> datetime:
        return self.events[0].event_time

    @property
    def end(self) -> datetime:
        return self.events[-1].event_time


@dataclass
class Visitor:
    """Everything the generator decides about one visitor before making their sessions."""

    visitor_id: str
    state: str
    device: str  # the main device
    kind: Kind
    first_day: date  # the visitor's own (local) date of their first visit
    favourite: list[str] = field(default_factory=list)  # categories they like (buyers)


class World:
    """The made-up world: the products to look at and the rules for drawing sessions.

    It is built once from the real products, and then makes the sessions of every visitor.
    """

    def __init__(self, products: list[Product], rng: random.Random):
        self.rng = rng
        # Page views pick a product the way the real sales do: a product sold 50 times is
        # looked at 50 times more often than one sold once (plus one, so that every product
        # can be seen).
        self.all_products = Picker([p.product_id for p in products], [p.sold + 1 for p in products])
        by_category = defaultdict(list)
        for p in products:
            if p.category:
                by_category[p.category].append(p)
        self.by_category = {
            category: Picker([p.product_id for p in items], [p.sold + 1 for p in items])
            for category, items in by_category.items()
        }
        self.category_of = {p.product_id: p.category for p in products}
        self.devices = Picker(DEVICES)
        self.first_channels = Picker(FIRST_CHANNELS)
        self.return_channels = Picker(RETURN_CHANNELS)
        self.hours = Picker(range(24), HOUR_WEIGHTS)

    def product_for(self, visitor: Visitor) -> str:
        """A product for one page view: half of a buyer's views are in a category they buy."""
        if visitor.favourite and self.rng.random() < 0.5:
            picker = self.by_category.get(self.rng.choice(visitor.favourite))
            if picker:
                return picker.pick(self.rng)
        return self.all_products.pick(self.rng)

    def device_for(self, visitor: Visitor) -> str:
        """The device of one session: usually the visitor's main one."""
        if self.rng.random() < SAME_DEVICE:
            return visitor.device
        return self.devices.pick(self.rng)

    def browsing_session(self, visitor: Visitor, start: datetime, channel: str) -> Session:
        """A session without a payment, starting at `start` (a UTC moment).

        Page views; with CART_CHANCE something goes into the basket after one of them; with
        CHECKOUT_CHANCE that basket reaches the checkout, and the visitor leaves there.
        """
        rng, device = self.rng, self.device_for(visitor)
        steps: list[tuple[str, str | None]] = []  # (event type, product), in order
        views = 1 + geometric(rng, MEAN_EXTRA_VIEWS)
        for _ in range(views):
            steps.append(("page_view", self.product_for(visitor)))
        if rng.random() < CART_CHANCE:
            # The basket gets the product of one of the views (after that view).
            where = rng.randrange(views)
            steps.insert(where + 1, ("add_to_cart", steps[where][1]))
            if rng.random() < CHECKOUT_CHANCE:
                steps.append(("checkout", None))
        return self._timed(visitor, start, device, channel, steps)

    def payment_session(self, visitor: Visitor, order: Order, channel: str) -> Session:
        """The session of one real order: views, basket, checkout, and the payment.

        The payment lands exactly on the order's real moment; the steps before it are made up
        and placed backwards from there.
        """
        rng, device = self.rng, self.device_for(visitor)
        bought = list(order.product_ids) or [self.product_for(visitor)]
        steps: list[tuple[str, str | None]] = []
        for _ in range(geometric(rng, 1.5)):  # looking around first
            steps.append(("page_view", self.product_for(visitor)))
        for product in bought:  # every product of the order: seen, then put in the basket
            steps.append(("page_view", product))
            steps.append(("add_to_cart", product))
        steps.append(("checkout", None))
        steps.append(("payment", None))
        paid_at = order.purchased_at.replace(tzinfo=ZoneInfo(SHOP_TIME_ZONE)).astimezone(UTC)
        session = self._timed(visitor, paid_at, device, channel, steps)
        shift = paid_at - session.end  # move the whole session so that it ends at paid_at
        events = []
        for e in session.events:
            moved = Event(
                e.visitor_id,
                e.event_time + shift,
                e.event_type,
                e.device,
                e.channel,
                e.state,
                e.product_id,
                order.order_id if e.event_type == "payment" else None,
            )
            events.append(moved)
        return Session(events, fixed=True)

    def _timed(self, visitor, start, device, channel, steps) -> Session:
        """Turn a list of steps into events, the first at `start`, each a step_seconds later."""
        events, moment = [], start
        for i, (event_type, product) in enumerate(steps):
            if i:
                moment += timedelta(seconds=step_seconds(self.rng))
            events.append(
                Event(
                    visitor.visitor_id,
                    moment,
                    event_type,
                    device,
                    channel,
                    visitor.state,
                    product,
                )
            )
        return Session(events)


# ---------------------------------------------------------------------------------------------
# The whole generator.
# ---------------------------------------------------------------------------------------------


def active_days(rng: random.Random, visitor: Visitor, last_day: date) -> list[date]:
    """The (local) days on which a visitor comes, from their first day to `last_day`.

    They come on their first day. Then they keep coming for a random number of days
    (on average visitor.kind.mean_days), and on each of those days they come with the chance
    kind.daily_visit, a little more on busy weekdays. After that they have churned: they stop
    coming. A few (COMEBACK_CHANCE) come back once more, 20 to 60 days later, for example
    because of an e-mail from the shop: they are "resurrected" for one day.
    """
    kind = visitor.kind
    stays = int(rng.expovariate(1 / kind.mean_days))  # how many more days they keep coming
    days = [visitor.first_day]
    for n in range(1, stays + 1):
        day = visitor.first_day + timedelta(days=n)
        if day > last_day:
            break
        if rng.random() < kind.daily_visit * weekday_weight(day):
            days.append(day)
    if rng.random() < COMEBACK_CHANCE:
        day = visitor.first_day + timedelta(days=stays + rng.randint(20, 60))
        if day <= last_day:
            days.append(day)
    return days


def session_starts(rng: random.Random, world: World, day: date, zone: ZoneInfo) -> list[datetime]:
    """The start moments (UTC) of a visitor's sessions on one local day: one, two or three.

    Each start is drawn from HOUR_WEIGHTS on the visitor's own clock, so a visitor in Manaus
    is busy at 21:00 Manaus time, which is 01:00 UTC the next day.
    """
    count = 1 + (rng.random() < 0.15) + (rng.random() < 0.03)
    seconds = sorted(world.hours.pick(rng) * 3600 + rng.randrange(3600) for _ in range(count))
    return [local_to_utc(day, s, zone) for s in seconds]


def keep_apart(sessions: list[Session]) -> list[Session]:
    """Keep sessions more than 30 minutes apart, so that the 30-minute rule finds each one.

    In:  one visitor's sessions, in any order.
    Out: the sessions to keep, in time order.
    1. Payment sessions (fixed) are always kept. Two of them less than 30 minutes apart (two
       orders placed one right after the other) are merged into one session.
    2. A made-up session is kept only if it is more than 30 minutes away from every session
       kept so far; otherwise it is dropped.
    """
    kept: list[Session] = []
    for session in sorted((s for s in sessions if s.fixed), key=lambda s: s.start):
        if kept and session.start - kept[-1].end <= SESSION_GAP:
            merged = sorted(kept[-1].events + session.events, key=lambda e: e.event_time)
            kept[-1] = Session(merged, fixed=True)
        else:
            kept.append(session)
    for session in sorted((s for s in sessions if not s.fixed), key=lambda s: s.start):
        far = all(
            session.start - other.end > SESSION_GAP or other.start - session.end > SESSION_GAP
            for other in kept
        )
        if far:
            kept.append(session)
    return sorted(kept, key=lambda s: s.start)


def shop_day(moment: datetime) -> date:
    """The shop's date (Brasilia clock) of a UTC moment: 2018-05-17 01:30 UTC is 2018-05-16."""
    return moment.astimezone(ZoneInfo(SHOP_TIME_ZONE)).date()


def in_window(moment: datetime) -> bool:
    """True if the moment is inside the four months and not on a day of the tracking outage."""
    return WINDOW_START <= moment < WINDOW_END and shop_day(moment) not in OUTAGE_DAYS


def generate(
    orders: list[Order],
    products: list[Product],
    seed: int = SEED,
    anon_visitors: int = ANON_VISITORS,
) -> Visits:
    """Make up all events.

    In:  the real orders (any period: only those paid inside the window are used), the
         products with how often each was sold, the seed, and the number of made-up visitors.
    Out: a Visits object: the events sorted by time, and the facts to check them by.
    The same inputs and the same seed always give exactly the same events.
    """
    rng = random.Random(seed)
    world = World(products, rng)
    # A visitor in Acre (UTC-5) is two hours behind Brasilia, so their 31 March can already
    # be the shop's 1 April: their days may start one day early.
    first_local_day = FIRST_DAY - timedelta(days=1)
    last_local_day = LAST_DAY

    # Step 1: the real orders paid inside the window, grouped by the person who placed them.
    shop_zone = ZoneInfo(SHOP_TIME_ZONE)
    orders_of: dict[str, list[Order]] = defaultdict(list)
    for order in sorted(orders, key=lambda o: (o.purchased_at, o.order_id)):
        paid_at = order.purchased_at.replace(tzinfo=shop_zone).astimezone(UTC)
        if WINDOW_START <= paid_at < WINDOW_END:
            orders_of[order.person].append(order)

    # Step 2: the visitors. First the real buyers: their first visit is on the day of their
    # first order or up to a few weeks before it (never before the window).
    visitors: list[Visitor] = []
    buyer_kinds = Picker([k for k in KINDS], [k.buyer_share for k in KINDS])
    for person, their_orders in orders_of.items():
        first_order_day = their_orders[0].purchased_at.date()
        lag = 0 if rng.random() < 0.35 else min(1 + geometric(rng, 4), 21)
        favourite = sorted(
            {world.category_of.get(p) for o in their_orders for p in o.product_ids} - {None}
        )
        visitors.append(
            Visitor(
                visitor_id=person,
                state=their_orders[0].state,
                device=world.devices.pick(rng),
                kind=buyer_kinds.pick(rng),
                first_day=max(first_order_day - timedelta(days=lag), FIRST_DAY),
                favourite=favourite,
            )
        )

    # Then the made-up visitors who never buy: they live in the states the buyers live in,
    # and their first visit falls on a day of the window, more often on busy weekdays.
    states = Picker(Counter(o.state for os in orders_of.values() for o in os) or {"SP": 1})
    days = [FIRST_DAY + timedelta(days=n) for n in range((LAST_DAY - FIRST_DAY).days + 1)]
    first_days = Picker(days, [weekday_weight(d) for d in days])
    anon_kinds = Picker([k for k in KINDS], [k.anon_share for k in KINDS])
    for n in range(1, anon_visitors + 1):
        visitors.append(
            Visitor(
                visitor_id=f"v{n:07d}",
                state=states.pick(rng),
                device=world.devices.pick(rng),
                kind=anon_kinds.pick(rng),
                first_day=first_days.pick(rng),
            )
        )

    # Step 3: the sessions of every visitor.
    result = Visits(events=[])
    seen_orders = 0
    for visitor in visitors:
        zone = ZoneInfo(STATE_TIME_ZONES[visitor.state])
        sessions: list[Session] = []
        for day in active_days(rng, visitor, last_local_day):
            if day < first_local_day:
                continue
            for start in session_starts(rng, world, day, zone):
                # "direct" is a placeholder: the real channel is chosen below.
                sessions.append(world.browsing_session(visitor, start, "direct"))
        # Step 4: the payment session of every real order of this visitor.
        for order in orders_of.get(visitor.visitor_id, []):
            sessions.append(world.payment_session(visitor, order, "direct"))
        sessions = keep_apart(sessions)
        # The channel: the first session of a visitor comes from FIRST_CHANNELS, later ones
        # from RETURN_CHANNELS. It is set now, when the order of the sessions is known.
        kept_events: list[Event] = []
        kept_sessions = 0
        for i, session in enumerate(sessions):
            channel = (world.first_channels if i == 0 else world.return_channels).pick(rng)
            # Step 5: drop the events outside the window and on the outage days.
            events = [_with_channel(e, channel) for e in session.events if in_window(e.event_time)]
            seen_orders += sum(e.event_type == "payment" for e in events)
            if events:
                kept_sessions += 1
                kept_events.extend(events)
        if kept_events:
            result.events.extend(kept_events)
            result.sessions += kept_sessions
            result.visitors += 1
            result.kinds[visitor.kind.name] += 1

    # Everything in time order (ties: by visitor, then by step of the funnel).
    step = {t: i for i, t in enumerate(EVENT_TYPES)}
    result.events.sort(key=lambda e: (e.event_time, e.visitor_id, step[e.event_type]))
    result.dropped_orders = sum(len(os) for os in orders_of.values()) - seen_orders
    return result


def _with_channel(event: Event, channel: str) -> Event:
    """The same event with another traffic channel (events are frozen, so make a new one)."""
    return Event(
        event.visitor_id,
        event.event_time,
        event.event_type,
        event.device,
        channel,
        event.state,
        event.product_id,
        event.order_id,
    )


def count_sessions(events: list[Event], gap: timedelta = SESSION_GAP) -> int:
    """Count sessions the way a query would: per visitor, a new one after more than `gap`.

    In:  events in any order. Out: the number of sessions. The tests use it to check that the
    generator's own count is what a sessionization query will find.
    """
    last_seen: dict[str, datetime] = {}
    sessions = 0
    for e in sorted(events, key=lambda e: (e.visitor_id, e.event_time)):
        previous = last_seen.get(e.visitor_id)
        if previous is None or e.event_time - previous > gap:
            sessions += 1
        last_seen[e.visitor_id] = e.event_time
    return sessions


def summary(visits: Visits) -> str:
    """A few lines that describe the generated events, printed after a run."""
    events = visits.events
    by_type = Counter(e.event_type for e in events)
    days = {shop_day(e.event_time) for e in events}
    lines = [
        f"events      {len(events):,}",
        f"visitors    {visits.visitors:,}  ("
        + ", ".join(f"{k} {n:,}" for k, n in sorted(visits.kinds.items()))
        + ")",
        f"sessions    {visits.sessions:,}  (by the 30-minute rule)",
        "steps       " + ", ".join(f"{t} {by_type[t]:,}" for t in EVENT_TYPES),
        f"days        {len(days)} with events, from {min(days)} to {max(days)} (Brasilia clock)"
        if days
        else "days        none",
        f"no events   {', '.join(str(d) for d in OUTAGE_DAYS)} (the tracking outage)",
        f"lost        {visits.dropped_orders} real orders of the window have no payment event",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# The database: read the real orders, write the table.
# ---------------------------------------------------------------------------------------------

# The real orders of the window, read with a margin of a day on each side; generate() keeps
# exactly those paid inside the window. One row per order: the
# products of its items are collected into a list with array_agg.
ORDERS_SQL = """
SELECT o.order_id, c.customer_unique_id, c.customer_state, o.order_purchase_timestamp,
       coalesce(array_agg(DISTINCT i.product_id) FILTER (WHERE i.product_id IS NOT NULL),
                '{}') AS product_ids
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN order_items AS i ON i.order_id = o.order_id
WHERE o.order_purchase_timestamp >= %(start)s AND o.order_purchase_timestamp < %(end)s
GROUP BY o.order_id, c.customer_unique_id, c.customer_state, o.order_purchase_timestamp
"""

# Every product with its English category (when it has one) and how many items were sold.
PRODUCTS_SQL = """
SELECT p.product_id, coalesce(t.product_category_name_english, p.product_category_name),
       count(i.order_id) AS sold
FROM products AS p
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
LEFT JOIN order_items AS i ON i.product_id = p.product_id
GROUP BY 1, 2
ORDER BY 1
"""

CREATE_SQL = f"""
DROP TABLE IF EXISTS {TABLE};
CREATE TABLE {TABLE} (
    event_id    bigint      PRIMARY KEY,   -- 1, 2, 3, ... in time order
    visitor_id  text        NOT NULL,      -- customer_unique_id of a buyer, or v0000001
    event_time  timestamptz NOT NULL,      -- the moment, stored in UTC
    event_type  text        NOT NULL
        CHECK (event_type IN ('page_view', 'add_to_cart', 'checkout', 'payment')),
    device      text        NOT NULL,      -- mobile, desktop, tablet
    channel     text        NOT NULL,      -- search, ads, social, direct, email
    state       text        NOT NULL,      -- the visitor's state, such as SP
    product_id  text,                      -- for page_view and add_to_cart
    order_id    text                       -- for payment: the real order
);
"""

INDEX_SQL = f"""
CREATE INDEX {TABLE}_visitor_time ON {TABLE} (visitor_id, event_time);
CREATE INDEX {TABLE}_time ON {TABLE} (event_time);
"""

COLUMNS = (
    "event_id, visitor_id, event_time, event_type, device, channel, state, product_id, order_id"
)


def read_inputs(conn) -> tuple[list[Order], list[Product]]:
    """Read the real orders around the window and all products from the shop's database."""
    margin = timedelta(days=1)
    start = datetime(FIRST_DAY.year, FIRST_DAY.month, FIRST_DAY.day) - margin
    end = datetime(LAST_DAY.year, LAST_DAY.month, LAST_DAY.day) + 2 * margin
    rows = conn.execute(ORDERS_SQL, {"start": start, "end": end}).fetchall()
    orders = [Order(r[0], r[1], r[2], r[3], tuple(sorted(r[4]))) for r in rows]
    products = [Product(r[0], r[1], r[2]) for r in conn.execute(PRODUCTS_SQL).fetchall()]
    return orders, products


def write_events(conn, events: list[Event]) -> None:
    """Replace the table `events` with these events, all in one transaction.

    The connection must not be in autocommit mode: psycopg opens a transaction at the first
    command, and conn.commit() at the end saves everything at once. If anything fails, nothing
    changes.
    """
    with conn.cursor() as cur:
        cur.execute(CREATE_SQL)
        with cur.copy(f"COPY {TABLE} ({COLUMNS}) FROM STDIN") as copy:
            for event_id, e in enumerate(events, start=1):
                copy.write_row(
                    (
                        event_id,
                        e.visitor_id,
                        e.event_time,
                        e.event_type,
                        e.device,
                        e.channel,
                        e.state,
                        e.product_id,
                        e.order_id,
                    )
                )
        cur.execute(INDEX_SQL)
    conn.commit()
    conn.execute(f"ANALYZE {TABLE}")  # fresh statistics, so that queries get good plans
    conn.commit()


def main() -> None:
    """Read the command line, read the orders, make up the events, write the table."""
    parser = argparse.ArgumentParser(description="Make up visits to the shop (table events).")
    parser.add_argument("--seed", type=int, default=SEED, help="the random seed (default 42)")
    parser.add_argument(
        "--dry-run", action="store_true", help="make up the events, print, write nothing"
    )
    args = parser.parse_args()

    # Imported here, so that the tests of this file need no settings file and no database.
    from orbit.data.shop_db import connect

    started = time.perf_counter()
    with connect() as conn:
        # Step 1: the real orders and products.
        orders, products = read_inputs(conn)
        # Steps 2 to 5: make up the events.
        visits = generate(orders, products, seed=args.seed)
        made = time.perf_counter()
        print(summary(visits))
        print(f"made up in {made - started:.1f} s")
        # Step 6: write the table, unless this is a dry run.
        if not args.dry_run:
            write_events(conn, visits.events)
            print(f"wrote table {TABLE} in {time.perf_counter() - made:.1f} s")


if __name__ == "__main__":
    main()
