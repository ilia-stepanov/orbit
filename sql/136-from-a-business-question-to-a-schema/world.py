"""Make up four weeks of Orbit's feed, its ads and one experiment, always the same way.

This file only makes rows in memory; build.py (in the same folder) writes them into the
database. You can look at a few rows without a database:

    uv run python sql/136-from-a-business-question-to-a-schema/world.py

Everything here is MADE UP. Orbit's feed and its ads do not exist, and no public dataset has
users, ads and an experiment in one place. The numbers below (how often people open the feed,
how often they click, how often a click ends in a purchase) are chosen to look like a small,
ordinary ad business. The point of the data is the SHAPE of the tables and the traps in them,
not the numbers themselves.

What this script does:
    1. It makes 4 advertisers, 8 campaigns (some paid per click, some per thousand views),
       24 ads and 10,000 users, each user with a hidden "activity": how often they open the
       feed. The activity is never written to the database; it only drives the made-up
       behavior, as real life drives real behavior.
    2. For each of the 28 days (Monday 2 November to Sunday 29 November 2026) and each user,
       it makes the feed sessions of the day: how many, when, and how far down the user
       scrolled (positions viewed).
    3. In each session it places ads at fixed positions of the feed. The experiment of the
       last two weeks, "ads_earlier", moves the first ad from position 6 to position 3 for half
       of the users (the treatment group). The other half (the control group) keeps the old
       layout. Every ad the user scrolls past is an impression; some impressions get a click;
       some clicks lead to a purchase (a conversion) hours or days later.
    4. It writes down the experiment as a well-built system would: who was assigned to which
       group and when (at the first feed session of the experiment: eligibility), and when each
       assigned user first reached position 3 (exposure, logged in BOTH groups).
    5. It adds the advertisers' purchases that did not come from a click, and the ad server's
       billing (what each campaign was charged per day).
    6. It loses three hours of one campaign's event log on purpose (an outage), so that the
       reconciliation in build.py has something real to find.

Words used below:
    seed              the starting number of a random number generator. The same seed gives
                      the same "random" numbers, so every run makes exactly the same rows.
    session           one visit to the feed, from opening it to leaving it
    position          the place of an item in the feed, counted from the top: 1, 2, 3, ...
    impression        one ad shown on the screen (the user scrolled past its position)
    click             the user tapped the ad
    conversion        a purchase at the advertiser's shop, reported by the advertiser
    CPC / CPM         two ways to charge an advertiser: per click (cost per click), or per
                      thousand impressions (cost per mille, "mille" being Latin for thousand)
    invalid click     a click that the fraud filter throws out (a robot, a double tap); it is
                      kept in the log, marked, and never charged
    assignment        the record "this user is in this group of this experiment, since then"
    exposure          the first moment the two groups actually differ for a user: here, the
                      moment the user scrolls to position 3, where the treatment shows an ad and
                      the control shows a post. Logged in both groups.
    Poisson           a rule for random counts of events that happen independently at some
                      average rate: "on average 0.7 sessions a day" gives some days 0, some 1,
                      a few 3
"""

import hashlib
import math
import random
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

SEED = 136  # the seed of all the made-up numbers: change it and every row changes
FIRST_DAY = date(2026, 11, 2)  # a Monday
DAYS = 28  # four whole weeks, Monday to Sunday
END = datetime(2026, 11, 30, tzinfo=UTC)  # the data stops here (exclusive): nothing at or after
EXPERIMENT_ID = "ads_earlier"
EXPERIMENT_START = datetime(2026, 11, 16, tzinfo=UTC)  # day 15, a Monday; runs until END
TREATMENT_SHARE = 50  # out of 100: half of the users go to the treatment group
USERS = 10_000
SECONDS_PER_POSITION = 8  # how long a user takes to scroll past one item of the feed
CONTROL_SLOTS_START = 6  # control: ads at positions 6, 12, 18, ...
TREATMENT_SLOTS_START = 3  # treatment: ads at positions 3, 9, 15, ...
SLOT_EVERY = 6  # one ad every six positions in both layouts
EXPOSURE_POSITION = 3  # the first position where the two layouts differ
TREATMENT_DEPTH_FACTOR = 0.90  # in the treatment, people scroll about 10% less (ads annoy)
INVALID_CLICK_SHARE = 0.03  # 3% of clicks are thrown out by the fraud filter
ORGANIC_BUYER_SHARE = 0.05  # 5% of users buy once at an advertiser without any click
OUTAGE = (3, date(2026, 11, 10), 14, 17)  # campaign 3 lost its log on 10 November, 14:00-17:00

# (advertiser_id, name, industry, average purchase value in reais)
ADVERTISERS = (
    (1, "Lumen Lamps", "home", 140.0),
    (2, "Trailhead Shoes", "fashion", 210.0),
    (3, "Pixel Phones", "electronics", 900.0),
    (4, "Green Basket", "groceries", 60.0),
)

# (campaign_id, advertiser_id, name, objective, billing, bid, first day, last day,
#  weight in the ad server, chance that a valid click ends in a purchase)
# The bid is in reais: per click for CPC, per thousand impressions for CPM.
CAMPAIGNS = (
    (1, 1, "Lamps for winter", "sales", "CPC", 3.00, 1, 28, 3, 0.12),
    (2, 1, "Lumen brand week", "awareness", "CPM", 20.00, 1, 14, 2, 0.04),
    (3, 2, "Running season", "sales", "CPC", 4.50, 1, 28, 3, 0.10),
    (4, 2, "New trail collection", "sales", "CPM", 32.50, 8, 28, 2, 0.08),
    (5, 3, "Pixel 12 launch", "sales", "CPC", 6.00, 1, 28, 2, 0.06),
    (6, 3, "Trade in your phone", "leads", "CPC", 4.00, 1, 21, 2, 0.14),
    (7, 4, "Fresh every day", "sales", "CPM", 15.00, 1, 28, 3, 0.20),
    (8, 4, "First order free delivery", "sales", "CPC", 2.00, 1, 28, 3, 0.24),
)
ADS_PER_CAMPAIGN = 3
AD_FORMATS = ("image", "video", "carousel")


@dataclass
class World:
    """All the made-up rows, one list of tuples per table of the model (see model.sql)."""

    advertisers: list = field(default_factory=list)
    campaigns: list = field(default_factory=list)
    ads: list = field(default_factory=list)
    users: list = field(default_factory=list)
    sessions: list = field(default_factory=list)
    impressions: list = field(default_factory=list)
    clicks: list = field(default_factory=list)
    conversions: list = field(default_factory=list)
    assignments: list = field(default_factory=list)
    exposures: list = field(default_factory=list)
    billing: list = field(default_factory=list)
    lost_impressions: int = 0  # how many impressions the outage removed from the event log


def day_of(moment: datetime) -> date:
    """The day (in UTC, the world's reference clock) of a moment."""
    return moment.astimezone(UTC).date()


def variant_of(user_id: int, experiment_id: str = EXPERIMENT_ID) -> str:
    """Put a user into a group of an experiment, the same group every time.

    In:  a user id and an experiment id.
    Out: "treatment" or "control".
    How: md5 (a function that turns any text into a long number that looks random) of
    "experiment:user"; the number modulo 100 (the remainder after dividing by 100) is a
    bucket from 0 to 99, and buckets below TREATMENT_SHARE are the treatment. The same user
    always lands in the same bucket, and another experiment shuffles the users differently,
    because its name is part of the text.
    """
    digest = hashlib.md5(f"{experiment_id}:{user_id}".encode()).hexdigest()
    bucket = int(digest, 16) % 100
    return "treatment" if bucket < TREATMENT_SHARE else "control"


def poisson(rng: random.Random, mean: float) -> int:
    """A random count with the given average (Knuth's method: multiply random numbers until
    the product falls below e^-mean; the number of steps minus one is the count)."""
    limit, count, product = math.exp(-mean), 0, rng.random()
    while product > limit:
        count += 1
        product *= rng.random()
    return count


def geometric(rng: random.Random, mean: float) -> int:
    """A random whole number 0, 1, 2, ... with the given average, small numbers most likely
    (how many more items a user scrolls past before leaving)."""
    keep_going = mean / (1 + mean)  # the chance to scroll one more position
    return int(math.log(1 - rng.random()) / math.log(keep_going))


def ad_positions(depth: int, treated: bool) -> list[int]:
    """The positions of the ads a user sees in a session that went `depth` positions deep.

    In:  how many positions the user viewed, and whether the treatment layout is shown.
    Out: the ad positions at or above the depth, such as [3, 9] for depth 10 in treatment
         and [6] for depth 10 in control.
    """
    start = TREATMENT_SLOTS_START if treated else CONTROL_SLOTS_START
    return list(range(start, depth + 1, SLOT_EVERY))


def make_world(seed: int = SEED) -> World:
    """Make every row of the made-up feed, ads and experiment.

    In:  the seed (the default gives the rows the page talks about).
    Out: a World with one list of tuples per table, in the column order of model.sql.
    """
    rng = random.Random(seed)
    world = World()

    # Step 1: who advertises what. Each ad gets its own click chance (CTR) between 1% and 4%.
    for advertiser_id, name, industry, _value in ADVERTISERS:
        world.advertisers.append((advertiser_id, name, industry))
    ads_by_campaign: dict[int, list[tuple[int, float]]] = {}
    for c in CAMPAIGNS:
        campaign_id, advertiser_id, name, objective, billing, bid, first, last = c[:8]
        world.campaigns.append(
            (
                campaign_id,
                advertiser_id,
                name,
                objective,
                billing,
                bid,
                FIRST_DAY + timedelta(days=first - 1),
                FIRST_DAY + timedelta(days=last - 1),
            )
        )
        ads_by_campaign[campaign_id] = []
        for k in range(ADS_PER_CAMPAIGN):
            ad_id = campaign_id * 10 + k + 1  # ads 11, 12, 13 belong to campaign 1
            ctr = rng.uniform(0.01, 0.04)
            world.ads.append((ad_id, campaign_id, AD_FORMATS[k]))
            ads_by_campaign[campaign_id].append((ad_id, ctr))
    campaign_of_ad = {ad[0]: ad[1] for ad in world.ads}
    info = {c[0]: c for c in CAMPAIGNS}
    value_of = {a[0]: a[3] for a in ADVERTISERS}

    # Step 1b: the users. Activity: average feed sessions per day, from a long-tailed
    # (lognormal) spread: most users come rarely, a few come many times a day. Heavy users
    # also scroll deeper, and some users click more than others (click_taste).
    activity, click_taste = {}, {}
    for user_id in range(1, USERS + 1):
        signup = FIRST_DAY - timedelta(days=rng.randint(0, 700))
        platform = rng.choices(("android", "ios", "web"), weights=(55, 35, 10))[0]
        world.users.append((user_id, signup, platform))
        activity[user_id] = rng.lognormvariate(-0.9, 1.0)
        click_taste[user_id] = rng.lognormvariate(-0.125, 0.5)  # average about 1

    # Steps 2 and 3: sessions, impressions, clicks and conversions, user by user.
    session_id = impression_id = click_id = 0
    billing: dict[tuple[int, date], list] = {}  # (campaign, day) -> [impressions, clicks, spend]
    for user_id in range(1, USERS + 1):
        starts = []
        for d in range(DAYS):
            day_start = datetime.combine(FIRST_DAY + timedelta(days=d), datetime.min.time(), UTC)
            for _ in range(poisson(rng, activity[user_id])):
                starts.append(day_start + timedelta(seconds=rng.randrange(86_400)))
        starts.sort()
        assigned_at = next((s for s in starts if s >= EXPERIMENT_START), None)
        variant = variant_of(user_id)
        if assigned_at is not None:
            # Step 4a: assignment at eligibility, the first feed session of the experiment.
            world.assignments.append((EXPERIMENT_ID, user_id, variant, assigned_at))
        exposed = False
        mean_extra = 2 + 3 * min(activity[user_id], 3.0)  # heavy users scroll deeper
        for start in starts:
            in_experiment = assigned_at is not None and start >= assigned_at
            treated = in_experiment and variant == "treatment"
            extra = mean_extra * (TREATMENT_DEPTH_FACTOR if treated else 1.0)
            depth = 1 + geometric(rng, extra)
            session_id += 1
            world.sessions.append((session_id, user_id, start, depth))
            if in_experiment and not exposed and depth >= EXPOSURE_POSITION:
                # Step 4b: exposure, logged in both groups when position 3 comes on screen.
                exposed = True
                at = start + timedelta(seconds=EXPOSURE_POSITION * SECONDS_PER_POSITION)
                world.exposures.append((EXPERIMENT_ID, user_id, at))
            day = day_of(start)
            live = [
                c
                for c in CAMPAIGNS
                if FIRST_DAY + timedelta(days=c[6] - 1)
                <= day
                <= FIRST_DAY + timedelta(days=c[7] - 1)
            ]
            for position in ad_positions(depth, treated):
                campaign = rng.choices(live, weights=[c[8] for c in live])[0]
                ad_id, ctr = rng.choice(ads_by_campaign[campaign[0]])
                shown_at = start + timedelta(seconds=position * SECONDS_PER_POSITION)
                if shown_at >= END:
                    continue  # the session ran past midnight at the very end of the data
                impression_id += 1
                cpm_cost = round(campaign[5] / 1000, 6) if campaign[4] == "CPM" else 0.0
                lost = (
                    campaign[0] == OUTAGE[0]
                    and day_of(shown_at) == OUTAGE[1]
                    and OUTAGE[2] <= shown_at.hour < OUTAGE[3]
                )
                bill = billing.setdefault((campaign[0], day_of(shown_at)), [0, 0, 0.0])
                bill[0] += 1
                bill[2] += cpm_cost
                if lost:
                    world.lost_impressions += 1
                else:
                    world.impressions.append(
                        (impression_id, session_id, user_id, ad_id, shown_at, position, cpm_cost)
                    )
                if rng.random() >= ctr * click_taste[user_id]:
                    continue  # no click
                click_id += 1
                clicked_at = shown_at + timedelta(seconds=rng.randint(1, 20))
                valid = rng.random() >= INVALID_CLICK_SHARE
                cpc_cost = campaign[5] if (valid and campaign[4] == "CPC") else 0.0
                if valid:  # billed on the day of the click (it may be past midnight)
                    click_bill = billing.setdefault((campaign[0], day_of(clicked_at)), [0, 0, 0.0])
                    click_bill[1] += 1
                    click_bill[2] += cpc_cost
                if not lost:
                    world.clicks.append(
                        (click_id, impression_id, user_id, ad_id, clicked_at, valid, cpc_cost)
                    )
                if not valid or rng.random() >= info[campaign_of_ad[ad_id]][9]:
                    continue  # no purchase after this click
                converted_at = clicked_at + timedelta(seconds=round(rng.expovariate(1 / 48) * 3600))
                if converted_at >= END:
                    continue  # it happens after the data stops: not seen yet
                value = round(rng.lognormvariate(math.log(value_of[campaign[1]]) - 0.18, 0.6), 2)
                world.conversions.append((0, user_id, campaign[1], converted_at, value))

    # Step 5a: purchases at the advertisers that no ad click led to.
    window = (END - datetime.combine(FIRST_DAY, datetime.min.time(), UTC)).total_seconds()
    start_of_data = datetime.combine(FIRST_DAY, datetime.min.time(), UTC)
    for user_id in range(1, USERS + 1):
        if rng.random() < ORGANIC_BUYER_SHARE:
            advertiser_id = rng.choice(ADVERTISERS)[0]
            converted_at = start_of_data + timedelta(seconds=rng.randrange(int(window)))
            value = round(rng.lognormvariate(math.log(value_of[advertiser_id]) - 0.18, 0.6), 2)
            world.conversions.append((0, user_id, advertiser_id, converted_at, value))
    # Number the purchases in the order they happened (the ids above were only placeholders).
    world.conversions.sort(key=lambda row: row[3])
    world.conversions = [(i + 1, *row[1:]) for i, row in enumerate(world.conversions)]

    # Step 5b: the ad server's billing, one row per campaign per day, money to the cent.
    for (campaign_id, day), (shown, clicked, spend) in sorted(billing.items()):
        world.billing.append((campaign_id, day, shown, clicked, round(spend, 2)))
    return world


def main() -> None:
    """Make the world and print how many rows each table gets, and a few of them."""
    world = make_world()
    for name in (
        "advertisers",
        "campaigns",
        "ads",
        "users",
        "sessions",
        "impressions",
        "clicks",
        "conversions",
        "assignments",
        "exposures",
        "billing",
    ):
        rows = getattr(world, name)
        print(f"{name:12} {len(rows):>8,}   first row: {rows[0]}")
    print(f"impressions lost in the outage: {world.lost_impressions}")


if __name__ == "__main__":
    main()
