"""The semantic layer: each key number of Orbit defined once, and turned into SQL on request.

From 'Define a number once: the semantic layer'. The definitions live next to the dbt models,
in warehouse/models/marts/_semantic_layer.yml, written in dbt's own format for a semantic
layer (the spec of dbt 1.12, which `dbt parse` checks and MetricFlow, dbt's engine for
metrics, can answer from). This module is Orbit's small compiler for that file: it reads the
metrics and writes the SQL for "this metric, by this grain, grouped by these columns, in this
period", against the table dbt builds (analytics.fact_orders). The console's tab Numbers and
the SQL assistant's definitions of numbers come from here.

How to run it, from the project folder (~/orbit). `list`, `sql` and `definitions` need
nothing but the file; `value`, `check` and `numbers` need the database with the dbt tables
built (`uv run dbt build --project-dir warehouse --profiles-dir warehouse`), and read it on
a READ ONLY connection:

    uv run python -m orbit.pipelines.semantic list
    uv run python -m orbit.pipelines.semantic sql late_delivery_rate --by month --from 2018-07-01 --to 2018-09-01
    uv run python -m orbit.pipelines.semantic value revenue --by month --group-by customer_state --from 2018-08-01 --to 2018-09-01
    uv run python -m orbit.pipelines.semantic value active_customers --to 2018-09-01
    uv run python -m orbit.pipelines.semantic definitions     # what the SQL assistant reads
    uv run python -m orbit.pipelines.semantic check           # every metric against the shop
    uv run python -m orbit.pipelines.semantic numbers         # the console's tab, in the terminal
    POSTGRES_DB=orbit_copy uv run python -m orbit.pipelines.semantic check

From Python:

    from orbit.pipelines.semantic import compile_sql, load_layer
    layer = load_layer()
    sql = compile_sql(layer, "revenue", grain="month", start=date(2018, 1, 1), end=date(2018, 9, 1))

What this script does:
    1. It reads the YAML file (PyYAML, the YAML reader that dbt itself uses) into small
       objects: the semantic model (its table, entities, dimensions, the day its metrics are
       counted on) and the metrics (simple, ratio, cumulative).
    2. It turns a metric's filter, written in dbt's template form
       {{ Dimension('order__order_status') }} <> 'canceled', into plain SQL on the table's
       column: order_status <> 'canceled'.
    3. It writes the SQL for a request: the metric, a time grain (day, week, month, quarter,
       year, or none), the categorical columns to group by, and a period as a half-open
       range of days (start included, end excluded, the rule of decision 0006):
         simple      SELECT grain, columns, AGG(expr) FROM table WHERE filter AND period
         ratio       the numerator and the denominator in one pass with FILTER (WHERE ...),
                     then numerator / denominator (NULL when the denominator is 0)
         cumulative  for each day, the input metric over the window of N days that ends with
                     that day (the day and the N - 1 days before it); without a grain, the
                     window that ends with the day before `end`
    4. It writes the definitions for the SQL assistant's prompt: one per metric, its label
       and its description, which name the shop's own tables and columns.
    5. `check` computes some metrics and compares them with a reference query on the shop's
       own tables (a verified query of the question library, or the rule of the handbook page
       "How Orbit defines its numbers" written as SQL): the proof that the one definition
       gives the numbers Orbit already trusted.
    6. `numbers` (and the console's tab Numbers) computes the key numbers for the last whole
       month and the month before, each from its one definition, with the change.
    Part 4b serves an exam variant: it writes the dbt models behind fact_orders as CTEs (named
    steps of one query, WITH name AS (...)), so a query that names fact_orders runs on the
    shop's own tables through the safe SQL tool.

Words used below:
    semantic layer   one agreed definition, in code, of each business number, which every
                     report and the assistant ask for by name
    semantic model   a table described for metrics: entities, dimensions, the time column
    entity           a column that names a thing (order, customer)
    dimension        a column to group or filter by: categorical or time
    measure          an aggregation of one column (sum of item_revenue); in dbt 1.12 written
                     as a simple metric
    metric           a named number made from measures: simple, ratio, cumulative
    grain            the unit of time the numbers are given per: one row per day, per month
    agg time dimension  the day a metric is counted on (purchase day, or delivery day)
    half-open range  start <= day < end: every day belongs to exactly one period
    CTE              a common table expression: a named step at the top of a query
"""

import argparse
import re
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import yaml

# ---------------------------------------------------------------------------------------------
# The settings.
# ---------------------------------------------------------------------------------------------

PROJECT = Path(__file__).resolve().parents[3]
LAYER_FILE = PROJECT / "warehouse" / "models" / "marts" / "_semantic_layer.yml"
SCHEMA = "analytics"  # where dbt builds the marts (profiles.yml, target dev and prod)
GRAINS = ("day", "week", "month", "quarter", "year")
AGGREGATIONS = {
    "sum": "sum({})",
    "count": "count({})",
    "count_distinct": "count(DISTINCT {})",
    "average": "avg({})",
    "min": "min({})",
    "max": "max({})",
}
# dbt's template for a dimension inside a filter: {{ Dimension('entity__column') }}
DIMENSION_TEMPLATE = re.compile(r"\{\{\s*Dimension\(\s*'(\w+?)__(\w+)'\s*\)\s*\}\}")


# ---------------------------------------------------------------------------------------------
# 1. Reading the file.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SemanticModel:
    """One table described for metrics.

    name                 the dbt model (and table) name, such as fact_orders
    primary_entity       the entity one row is (order)
    entities             {entity name: column}
    dimensions           {dimension name: "categorical" or "time"}
    agg_time_dimension   the time column a metric is counted on unless it names another
    """

    name: str
    primary_entity: str
    entities: dict[str, str]
    dimensions: dict[str, str]
    agg_time_dimension: str


@dataclass(frozen=True)
class Metric:
    """One named number.

    kind        "simple", "ratio" or "cumulative"
    model       the semantic model of a simple metric (None for the others)
    agg, expr   the aggregation and its column (simple)
    filter      dbt's filter template, or "" (simple)
    time        the agg time dimension of a simple metric
    numerator, denominator   metric names (ratio)
    input_metric, window_days  the metric summed over a window, and its days (cumulative)
    """

    name: str
    label: str
    description: str
    kind: str
    model: str | None = None
    agg: str = ""
    expr: str = ""
    filter: str = ""
    time: str = ""
    numerator: str = ""
    denominator: str = ""
    input_metric: str = ""
    window_days: int = 0


@dataclass
class Layer:
    """The whole semantic layer: the semantic models and the metrics, by name."""

    models: dict[str, SemanticModel] = field(default_factory=dict)
    metrics: dict[str, Metric] = field(default_factory=dict)


def text(value) -> str:
    """A description from YAML as one line: YAML's folded text (>) keeps a final line break."""
    return " ".join(str(value or "").split())


def window_days(window: str) -> int:
    """The days of a window: "90 days" -> 90. Only windows in days are used here; others raise ValueError."""
    number, unit = str(window).split()
    if unit.rstrip("s") != "day":
        raise ValueError(f"a window in {unit} is not supported here, only days: {window!r}")
    return int(number)


def parse_layer(data: dict) -> Layer:
    """Turn the content of the YAML file (a dict) into a Layer.

    In:  the dict yaml.safe_load returns: `models` (only those with semantic_model.enabled)
         and the top-level `metrics`.
    Out: the Layer. Raises ValueError for a metric whose type this compiler does not know.
    """
    layer = Layer()
    for model in data.get("models", []):
        if not (model.get("semantic_model") or {}).get("enabled"):
            continue  # a model described for dbt only, not for metrics
        entities, dimensions, primary = {}, {}, model.get("primary_entity", "")
        for column in model.get("columns", []):
            if "entity" in column:
                entity = column["entity"]
                entities[entity.get("name", column["name"])] = column["name"]
                if entity["type"] == "primary":
                    primary = entity.get("name", column["name"])
            if "dimension" in column:
                dimension = column["dimension"]
                dimensions[dimension.get("name", column["name"])] = dimension["type"]
        semantic = SemanticModel(
            model["name"], primary, entities, dimensions, model["agg_time_dimension"]
        )
        layer.models[semantic.name] = semantic
        for metric in model.get("metrics", []):
            layer.metrics[metric["name"]] = Metric(
                name=metric["name"],
                label=metric.get("label", metric["name"]),
                description=text(metric.get("description")),
                kind=metric["type"],
                model=semantic.name,
                agg=metric["agg"],
                expr=metric.get("expr", metric["name"]),
                filter=text(metric.get("filter")),
                time=metric.get("agg_time_dimension", semantic.agg_time_dimension),
            )
    for metric in data.get("metrics", []):
        kind = metric["type"]
        common = {
            "name": metric["name"],
            "label": metric.get("label", metric["name"]),
            "description": text(metric.get("description")),
            "kind": kind,
        }
        if kind == "ratio":
            layer.metrics[metric["name"]] = Metric(
                **common, numerator=metric["numerator"], denominator=metric["denominator"]
            )
        elif kind == "cumulative":
            layer.metrics[metric["name"]] = Metric(
                **common,
                input_metric=metric["input_metric"],
                window_days=window_days(metric["window"]),
            )
        else:
            raise ValueError(f"{metric['name']}: metrics of type {kind} are not supported")
    return layer


def load_layer(path: Path = LAYER_FILE) -> Layer:
    """Read the semantic layer file. safe_load: plain data only, no code in the YAML."""
    return parse_layer(yaml.safe_load(path.read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------------------------
# 2. Filters: from dbt's template to SQL.
# ---------------------------------------------------------------------------------------------


def render_filter(template: str, model: SemanticModel, alias: str = "") -> str:
    """dbt's filter template as plain SQL on the model's columns.

    In:  "{{ Dimension('order__order_status') }} <> 'canceled'", the semantic model, and the
         alias of its table in the query ("t" gives t.order_status; "": no alias).
    Out: "order_status <> 'canceled'". "" stays "". Raises ValueError for a dimension the
         model does not have, or an entity that is not the model's primary entity (this small
         compiler does not join other models).
    """

    def column(match: re.Match) -> str:
        entity, dimension = match.group(1), match.group(2)
        if entity != model.primary_entity or dimension not in model.dimensions:
            raise ValueError(f"{model.name} has no dimension {entity}__{dimension}")
        return f"{alias}.{dimension}" if alias else dimension

    return DIMENSION_TEMPLATE.sub(column, template).strip()


# ---------------------------------------------------------------------------------------------
# 3. Compiling a request into SQL.
# ---------------------------------------------------------------------------------------------


def check_request(layer: Layer, model: SemanticModel, grain: str | None, group_by) -> None:
    """Raise ValueError for an unknown grain or a group-by column that is not a categorical
    dimension of the model."""
    if grain is not None and grain not in GRAINS:
        raise ValueError(f"unknown grain {grain!r}; the grains are {GRAINS}")
    for name in group_by:
        if model.dimensions.get(name) != "categorical":
            known = sorted(d for d, kind in model.dimensions.items() if kind == "categorical")
            raise ValueError(f"{name} is not a dimension to group by; the dimensions are {known}")


def simple_parts(layer: Layer, name: str) -> tuple[Metric, SemanticModel, str, str]:
    """A simple metric with its model, its aggregation as SQL and its filter as SQL."""
    metric = layer.metrics[name]
    if metric.kind != "simple":
        raise ValueError(f"{name} is a {metric.kind} metric; a simple one is needed here")
    model = layer.models[metric.model]
    aggregate = AGGREGATIONS[metric.agg].format(metric.expr)
    return metric, model, aggregate, render_filter(metric.filter, model)


def period_sql(column: str, start: date | None, end: date | None) -> list[str]:
    """The conditions of a half-open period on a date column: start <= day < end."""
    conditions = []
    if start is not None:
        conditions.append(f"{column} >= DATE '{start.isoformat()}'")
    if end is not None:
        conditions.append(f"{column} < DATE '{end.isoformat()}'")
    return conditions


def assemble(keys: list[str], values: list[str], table: str, where: list[str]) -> str:
    """SELECT keys, values FROM table WHERE ... GROUP BY keys ORDER BY keys, on lines.

    keys are "expression AS name" texts; GROUP BY and ORDER BY use their positions (1, 2 ...)
    so the expression is written once."""
    lines = ["SELECT " + ",\n       ".join(keys + values), f"FROM {table}"]
    if where:
        lines.append("WHERE " + "\n  AND ".join(where))
    if keys:
        positions = ", ".join(str(i) for i in range(1, len(keys) + 1))
        lines += [f"GROUP BY {positions}", f"ORDER BY {positions}"]
    return "\n".join(lines)


def time_key(grain: str | None, column: str) -> list[str]:
    """The time column of the result: date_trunc('month', day)::date AS month, or nothing."""
    if grain is None:
        return []
    return [f"date_trunc('{grain}', {column})::date AS {grain}"]


def compile_sql(
    layer: Layer,
    name: str,
    grain: str | None = None,
    group_by: tuple[str, ...] | list[str] = (),
    start: date | None = None,
    end: date | None = None,
    schema: str = SCHEMA,
    with_parts: bool = False,
) -> str:
    """The SQL for one metric.

    In:  the layer; the metric's name; the grain (one of GRAINS, or None for one number per
         group); categorical dimensions to group by; the period as a half-open range of days
         on the metric's own time column (start included, end excluded; None: no limit); the
         schema of the tables; with_parts=True also returns the numerator and denominator of
         a ratio as columns.
    Out: one SELECT, with the grain first, then the group-by columns, then the metric under
         its own name. Raises KeyError for an unknown metric, ValueError for a request the
         metric cannot answer.
    """
    metric = layer.metrics[name]
    group_by = list(group_by)
    if metric.kind == "simple":
        _, model, aggregate, condition = simple_parts(layer, name)
        check_request(layer, model, grain, group_by)
        keys = time_key(grain, metric.time) + group_by
        where = ([condition] if condition else []) + period_sql(metric.time, start, end)
        return assemble(keys, [f"{aggregate} AS {name}"], f"{schema}.{model.name}", where)

    if metric.kind == "ratio":
        top, top_model, top_agg, top_filter = simple_parts(layer, metric.numerator)
        bottom, _, bottom_agg, bottom_filter = simple_parts(layer, metric.denominator)
        # One pass over one table works only when both parts come from the same table and are
        # counted on the same day; this small compiler does not join two tables.
        if (top.model, top.time) != (bottom.model, bottom.time):
            raise ValueError(f"{name}: numerator and denominator differ in table or time")
        check_request(layer, top_model, grain, group_by)
        # FILTER (WHERE ...) applies a condition to one aggregate only: both parts in one pass.
        top_sql = f"{top_agg} FILTER (WHERE {top_filter})" if top_filter else top_agg
        bottom_sql = f"{bottom_agg} FILTER (WHERE {bottom_filter})" if bottom_filter else bottom_agg
        # ::numeric: an integer divided by an integer would cut off the decimals (553 / 8314
        # is 0 in integer arithmetic); NULLIF turns a zero denominator into NULL, no error.
        values = [f"({top_sql})::numeric / NULLIF({bottom_sql}, 0) AS {name}"]
        if with_parts:
            values += [f"{top_sql} AS {top.name}", f"{bottom_sql} AS {bottom.name}"]
        keys = time_key(grain, top.time) + group_by
        where = period_sql(top.time, start, end)
        return assemble(keys, values, f"{schema}.{top_model.name}", where)

    # cumulative: the input metric over a moving window of days.
    inner, model, aggregate, condition = simple_parts(layer, metric.input_metric)
    check_request(layer, model, grain, group_by)
    days = metric.window_days
    table = f"{schema}.{model.name}"
    where = [condition] if condition else []
    if grain is None:
        # One number: the window of `days` days that ends with the day before `end`.
        if end is None:
            raise ValueError(f"{name}: a cumulative metric without a grain needs an end day")
        first = end - timedelta(days=days)
        where += period_sql(inner.time, first, end)
        return assemble(group_by, [f"{aggregate} AS {name}"], table, where)
    if grain != "day":
        raise ValueError(f"{name}: a cumulative metric is given per day or as one number")
    if start is None or end is None:
        raise ValueError(f"{name}: a cumulative metric per day needs a start and an end day")
    # One row per day of the period (generate_series gives timestamps: ::date makes them days),
    # joined to the orders of the window that ends with that day: day - days < order day <= day.
    series = (
        f"generate_series(DATE '{start.isoformat()}', DATE '{end.isoformat()}' - 1, "
        f"interval '1 day') AS s(day)\nJOIN {table} AS t\n"
        f"  ON t.{inner.time} > s.day::date - {days} AND t.{inner.time} <= s.day::date"
    )
    keys = ["s.day::date AS day"] + [f"t.{g} AS {g}" for g in group_by]
    where = [render_filter(inner.filter, model, alias="t")] if inner.filter else []
    return assemble(keys, [f"{aggregate} AS {name}"], series, where)


# ---------------------------------------------------------------------------------------------
# 4. The definitions for the SQL assistant.
# ---------------------------------------------------------------------------------------------


def term_of(metric: Metric) -> str:
    """The word the assistant's definitions use: the label in small letters, except
    abbreviations written in capitals (GMV)."""
    return metric.label if metric.label.isupper() else metric.label.lower()


def definitions(layer: Layer | None = None) -> list[dict[str, str]]:
    """One definition per metric, in the order of the file, for the prompt of the SQL
    assistant ('The schema as context' puts them in its layer "definitions").

    Out: [{"term": "late delivery rate", "rule": the description, "source": where it is
         defined}]. The rule is the metric's description, which names the shop's tables.
    """
    layer = layer or load_layer()
    where = LAYER_FILE.relative_to(PROJECT).as_posix()
    return [
        {"term": term_of(m), "rule": m.description, "source": f"{where}, metric {m.name}"}
        for m in layer.metrics.values()
    ]


# ---------------------------------------------------------------------------------------------
# 4b. The semantic model's table as a query on the shop's own tables (the "table" variant).
# ---------------------------------------------------------------------------------------------
#
# The SQL assistant reads only the shop's tables in public (the safe tool's allow-list), not
# the schema analytics. To let it count from fact_orders anyway, code writes the dbt models
# that make fact_orders as named steps (CTEs) in front of the assistant's query: each model's
# SQL, with ref('x') replaced by the step x and source('shop', 't') by the shop's table t.
# Nothing is copied by hand: the steps are made from the model files, so they cannot drift.

MODELS_DIR = PROJECT / "warehouse" / "models"
REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")
SOURCE = re.compile(r"\{\{\s*source\(\s*'shop'\s*,\s*'(\w+)'\s*\)\s*\}\}")


def model_sql(name: str, models_dir: Path = MODELS_DIR) -> str:
    """The SQL file of one dbt model, by its name (searched in every folder of models/)."""
    found = list(models_dir.rglob(f"{name}.sql"))
    if len(found) != 1:
        raise FileNotFoundError(f"{name}.sql: found {len(found)} files under {models_dir}")
    return found[0].read_text(encoding="utf-8")


def shop_steps(model: str = "fact_orders", models_dir: Path = MODELS_DIR) -> list[tuple[str, str]]:
    """The models that make `model`, in an order where each comes after what it reads.

    In:  the model's name and the models folder.
    Out: [(model name, its SQL with refs and sources replaced)], ending with the model
         itself. Raises ValueError for a model with other Jinja than ref and source (a macro
         would need dbt itself to be written out).
    """
    done: list[tuple[str, str]] = []

    def visit(name: str) -> None:
        if any(n == name for n, _ in done):
            return
        raw = model_sql(name, models_dir)
        for parent in REF.findall(raw):
            visit(parent)
        body = SOURCE.sub(lambda m: m.group(1), REF.sub(lambda m: m.group(1), raw))
        if "{{" in body or "{%" in body:
            raise ValueError(f"{name} uses Jinja other than ref and source")
        done.append((name, body.strip()))

    visit(model)
    return done


def with_shop_tables(sql: str, steps: list[tuple[str, str]]) -> str:
    """Put the steps in front of a query that reads the step of the last model.

    In:  the assistant's query, and shop_steps(). Out: the query with
         "WITH step AS (...), ..." in front, merged into its own WITH if it has one; a query
         that does not name the model is returned as it is.
    """
    name = steps[-1][0]
    if not re.search(rf"\b{name}\b", sql, flags=re.IGNORECASE):
        return sql
    ctes = ",\n".join(f"{n} AS (\n{body}\n)" for n, body in steps)
    stripped = sql.lstrip()
    if re.match(r"with\s+recursive\b", stripped, flags=re.IGNORECASE):
        return sql  # leave a recursive query alone: its WITH cannot take plain steps first
    if re.match(r"with\b", stripped, flags=re.IGNORECASE):
        return f"WITH {ctes},\n{stripped[4:].lstrip()}"
    return f"WITH {ctes}\n{stripped}"


def table_block(layer: Layer | None = None, path: Path = LAYER_FILE) -> str:
    """The text that shows the assistant the semantic model's table and how each metric is
    counted on it (for the "table" variant of the exam).

    Out: a few lines: the table, its columns with their descriptions, then one line per
         metric: "late_delivery_rate = late_deliveries / delivered_orders".
    """
    layer = layer or load_layer(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    lines = []
    for model in data.get("models", []):
        if model["name"] not in layer.models:
            continue
        lines.append(
            f"A ready table for the shop's key numbers: {model['name']}: {text(model['description'])}"
            " Use it in a query like any table (do not define it yourself: it is added in front"
            " of your query)."
        )
        for column in model.get("columns", []):
            about = f": {text(column['description'])}" if column.get("description") else ""
            lines.append(f"  {column['name']} {column['data_type']}{about}")
    lines.append("How each key number is counted on it (always count them this way):")
    for m in layer.metrics.values():
        if m.kind == "simple":
            model = layer.models[m.model]
            where = f" WHERE {render_filter(m.filter, model)}" if m.filter else ""
            how = f"{AGGREGATIONS[m.agg].format(m.expr)}{where}, by {m.time}"
        elif m.kind == "ratio":
            how = f"{m.numerator}::numeric / NULLIF({m.denominator}, 0)"
        else:
            how = f"{m.input_metric} over the {m.window_days} days that end with the day"
        lines.append(f"- {m.name} = {how}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------------
# 5. The proof: the metrics against the numbers Orbit already trusted.
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Check:
    """One comparison: a metric request against a reference query on the shop's own tables.

    what         what is compared, in words
    metric, grain, start, end   the request to the semantic layer
    reference    a query on the shop's tables in public, with the same columns in the same
                 order; "library:<name>" means the verified query of that library entry,
                 with `columns` picked from its result
    source       where the reference comes from
    """

    what: str
    metric: str
    grain: str | None
    start: date | None
    end: date | None
    reference: str
    source: str
    columns: tuple[str, ...] = ()


CHECKS = (
    Check("revenue per day, every day", "revenue", "day", None, None,
          "library:library_running_total", "the question library (verified)", ("day", "revenue")),
    Check("revenue per month", "revenue", "month", None, None,
          "library:revenue_month_over_month", "the question library (verified)",
          ("month", "revenue")),
    Check("orders per day, every day", "orders", "day", None, None,
          "library:daily_orders_including_days_without", "the question library (verified)",
          ("day", "orders")),
    Check("people who ever ordered", "customers", None, None, None,
          "library:share_of_people_who_ordered_again", "the question library (verified)",
          ("people",)),
    Check("late delivery rate, July and August 2018", "late_delivery_rate", "month",
          date(2018, 7, 1), date(2018, 9, 1),
          """SELECT date_trunc('month', order_delivered_customer_date)::date AS month,
       (count(*) FILTER (WHERE order_delivered_customer_date::date
                                > order_estimated_delivery_date::date))::numeric
       / count(*) AS late_delivery_rate
FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL
  AND order_delivered_customer_date >= DATE '2018-07-01'
  AND order_delivered_customer_date < DATE '2018-09-01'
GROUP BY 1 ORDER BY 1""", "the handbook's rule (decision 0006: 553 of 8,314 in August)"),
    Check("GMV of August 2018", "gmv", None, date(2018, 8, 1), date(2018, 9, 1),
          """SELECT sum(i.price) AS gmv
FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id
WHERE o.order_status <> 'canceled'
  AND o.order_purchase_timestamp >= DATE '2018-08-01'
  AND o.order_purchase_timestamp < DATE '2018-09-01'""", "the handbook's rule"),
    Check("average order value of August 2018", "average_order_value", None,
          date(2018, 8, 1), date(2018, 9, 1),
          """SELECT (SELECT sum(i.price) FROM orders AS o JOIN order_items AS i USING (order_id)
         WHERE o.order_status <> 'canceled'
           AND o.order_purchase_timestamp >= DATE '2018-08-01'
           AND o.order_purchase_timestamp < DATE '2018-09-01')
       / (SELECT count(*) FROM orders AS o
         WHERE o.order_status <> 'canceled'
           AND o.order_purchase_timestamp >= DATE '2018-08-01'
           AND o.order_purchase_timestamp < DATE '2018-09-01') AS average_order_value""",
          "the handbook's rule"),
    Check("active customers on 2018-09-01 (the 90 days up to 2018-08-31)", "active_customers",
          None, None, date(2018, 9, 1),
          """SELECT count(DISTINCT c.customer_unique_id) AS active_customers
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
WHERE o.order_status <> 'canceled'
  AND o.order_purchase_timestamp >= DATE '2018-09-01' - 90
  AND o.order_purchase_timestamp < DATE '2018-09-01'""", "the handbook's rule"),
)  # fmt: skip


def same_value(a, b, decimals: int = 6) -> bool:
    """Two values of a result are the same: numbers after rounding to `decimals` places
    (an average has many decimals, and two queries may round the last one differently),
    anything else exactly."""
    numbers = (int, float, Decimal)
    if isinstance(a, numbers) and isinstance(b, numbers) and not isinstance(a, bool):
        return round(Decimal(str(a)), decimals) == round(Decimal(str(b)), decimals)
    return a == b


def compare_rows(ours: list[tuple], theirs: list[tuple]) -> tuple[bool, str]:
    """Compare two results row by row, both sorted.

    A day without any sale has no row in the semantic layer's answer, while a library query
    with a date spine shows it with 0; and a day whose orders have no item gets a row with 0
    from the semantic layer, while a library query that joins order_items has none. So rows
    whose number is 0 are left out on both sides first, and counted in the message: a
    missing day and a day with 0 say the same thing.
    Out: (equal, a short message).
    """

    def zero(row: tuple) -> bool:
        """A row of a grouped result whose number is 0."""
        return len(row) > 1 and row[-1] == 0

    dropped = (sum(map(zero, ours)), sum(map(zero, theirs)))
    ours = [r for r in ours if not zero(r)]
    theirs = [r for r in theirs if not zero(r)]
    if len(ours) != len(theirs):
        return False, f"{len(ours)} rows against {len(theirs)}"
    for mine, other in zip(sorted(ours), sorted(theirs), strict=True):
        if len(mine) != len(other) or not all(map(same_value, mine, other)):
            return False, f"first difference: {mine} against {other}"
    extra = (
        f" (rows with 0 left out: {dropped[0]} ours, {dropped[1]} reference)"
        if any(dropped)
        else ""
    )
    return True, f"{len(ours):,} rows equal{extra}"


def reference_sql(check: Check) -> str:
    """The reference query of a check; a library entry is wrapped to pick its columns."""
    if not check.reference.startswith("library:"):
        return check.reference
    from orbit.data.question_library import load_library

    name = check.reference.split(":", 1)[1]
    entry = next(e for e in load_library() if e.name == name)
    return f"SELECT {', '.join(check.columns)} FROM (\n{entry.sql}\n) AS verified"


def run_checks(conn, layer: Layer | None = None, schema: str = SCHEMA) -> list[dict]:
    """Run every check of CHECKS on one connection.

    In:  an open connection (read only is enough), the layer, the schema of the dbt tables.
    Out: one dict per check: what, metric, source, equal, message, the first value of each
         side (for a one-number check, the number itself).
    """
    layer = layer or load_layer()
    out = []
    for check in CHECKS:
        sql = compile_sql(layer, check.metric, check.grain, (), check.start, check.end, schema)
        ours = [tuple(r) for r in conn.execute(sql).fetchall()]
        theirs = [tuple(r) for r in conn.execute(reference_sql(check)).fetchall()]
        equal, message = compare_rows(ours, theirs)
        out.append(
            {
                "what": check.what,
                "metric": check.metric,
                "source": check.source,
                "equal": equal,
                "message": message,
                "ours": ours[0][-1] if len(ours) == 1 else None,
                "theirs": theirs[0][-1] if len(theirs) == 1 else None,
            }
        )
    return out


# ---------------------------------------------------------------------------------------------
# 6. The company's key numbers, each from its one definition (the console's tab Numbers).
# ---------------------------------------------------------------------------------------------

# The numbers the tab shows, in this order, and how each is written for people.
KEY_NUMBERS = (
    "orders",
    "revenue",
    "gmv",
    "average_order_value",
    "customers",
    "active_customers",
    "delivered_orders",
    "late_delivery_rate",
)
MONEY = {"revenue", "gmv", "average_order_value"}  # reais, two decimals
RATES = {"late_delivery_rate"}  # a share, written as a percent; its change in points
SHOP_TODAY = date(2018, 9, 1)  # the shop's "today": its data end in August 2018


def shown(name: str, value) -> str:
    """A metric's value as people read it: 6.65% for a rate, 1,003,308.31 BRL for money,
    8,314 for a count, "none" for NULL."""
    if value is None:
        return "none"
    if name in RATES:
        return f"{float(value) * 100:.2f}%"
    if name in MONEY:
        return f"{float(value):,.2f} BRL"
    return f"{int(value):,}"


def change_text(name: str, now, before) -> str:
    """The change from the period before: +3.1% for an amount, +5.32 points for a rate
    (a rate going from 1.34% to 6.65% rose by 5.31 points; "+396%" would mislead)."""
    if now is None or before is None:
        return ""
    if name in RATES:
        return f"{(float(now) - float(before)) * 100:+.2f} points"
    if float(before) == 0:
        return ""
    return f"{(float(now) - float(before)) / float(before) * 100:+.1f}%"


def first_month(day: date) -> date:
    """The first day of the month of `day`."""
    return day.replace(day=1)


def scorecard(run, layer: Layer | None = None, today: date = SHOP_TODAY, schema: str = SCHEMA):
    """The key numbers of the last whole month before `today`, and of the month before it.

    In:  run: a function SQL -> rows (the console passes one that uses a READ ONLY
         connection; the tests a fake); the layer; the shop's today; the schema of the dbt
         tables.
    Out: {"today", "month": [first day, end day), "previous": [...], "source", "numbers":
         one dict per metric of KEY_NUMBERS: metric, label, description, kind, value,
         previous, shown, previous_shown, change, sql}. A cumulative metric (active
         customers) is the number on the last day of each month: its window ends there.
    Every value comes from compile_sql(): the same definition the assistant reads.
    """
    layer = layer or load_layer()
    end = first_month(today)  # 2018-09-01: the month before it is the last whole month
    month = first_month(end - timedelta(days=1))  # 2018-08-01
    previous = first_month(month - timedelta(days=1))  # 2018-07-01
    numbers = []
    for name in KEY_NUMBERS:
        metric = layer.metrics[name]
        if metric.kind == "cumulative":  # the window that ends with the month's last day
            sql_now = compile_sql(layer, name, end=end, schema=schema)
            sql_before = compile_sql(layer, name, end=month, schema=schema)
        else:  # the whole month, as a half-open range of days
            sql_now = compile_sql(layer, name, start=month, end=end, schema=schema)
            sql_before = compile_sql(layer, name, start=previous, end=month, schema=schema)
        now, before = run(sql_now)[0][0], run(sql_before)[0][0]
        numbers.append(
            {
                "metric": name,
                "label": metric.label,
                "description": metric.description,
                "kind": metric.kind,
                "value": None if now is None else float(now),
                "previous": None if before is None else float(before),
                "shown": shown(name, now),
                "previous_shown": shown(name, before),
                "change": change_text(name, now, before),
                "sql": sql_now,
            }
        )
    return {
        "today": today.isoformat(),
        "month": [month.isoformat(), end.isoformat()],
        "previous": [previous.isoformat(), month.isoformat()],
        "source": LAYER_FILE.relative_to(PROJECT).as_posix(),
        "numbers": numbers,
    }


# ---------------------------------------------------------------------------------------------
# The command line.
# ---------------------------------------------------------------------------------------------


def day(value: str) -> date:
    """A day from the command line, written 2018-08-01."""
    return date.fromisoformat(value)


def table_text(columns: list[str], rows: list[tuple]) -> str:
    """A result as aligned text: a header line, then one line per row."""
    cells = [[str(v) for v in row] for row in rows]
    widths = [max([len(c)] + [len(r[i]) for r in cells]) for i, c in enumerate(columns)]
    lines = ["  ".join(c.ljust(w) for c, w in zip(columns, widths, strict=True))]
    lines += ["  ".join(v.ljust(w) for v, w in zip(r, widths, strict=True)) for r in cells]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="the metrics of the semantic layer")
    sub.add_parser("definitions", help="the definitions the SQL assistant reads")
    sub.add_parser("check", help="every check of CHECKS against the shop's tables")
    sub.add_parser("numbers", help="the key numbers of the last whole month (tab Numbers)")
    for name in ("sql", "value"):
        one = sub.add_parser(name, help=f"the {name} of one metric")
        one.add_argument("metric")
        one.add_argument("--by", choices=GRAINS, help="the time grain (none: one number)")
        one.add_argument("--group-by", default="", help="categorical dimensions, a,b")
        one.add_argument("--from", dest="start", type=day, help="first day (included)")
        one.add_argument("--to", dest="end", type=day, help="end day (excluded)")
        one.add_argument("--parts", action="store_true", help="a ratio's two parts too")
        one.add_argument("--schema", default=SCHEMA, help="the schema of the dbt tables")
    args = parser.parse_args()
    layer = load_layer()

    if args.command == "list":
        rows = []
        for m in layer.metrics.values():
            counted_on = m.time or (
                layer.metrics[m.numerator].time if m.kind == "ratio"
                else layer.metrics[m.input_metric].time
            )  # fmt: skip
            how = {"simple": f"{m.agg}({m.expr})" + (" where ..." if m.filter else ""),
                   "ratio": f"{m.numerator} / {m.denominator}",
                   "cumulative": f"{m.input_metric} over {m.window_days} days"}[m.kind]  # fmt: skip
            rows.append((m.name, m.kind, counted_on, how, m.label))
        print(table_text(["metric", "type", "counted on", "how", "label"], rows))
        return
    if args.command == "definitions":
        for d in definitions(layer):
            print(f"- {d['term']}: {d['rule']}")
        return

    from orbit.data.shop_db import connect  # only the commands below need the database

    if args.command == "check":
        with connect(connect_timeout=5) as conn:
            conn.read_only = True  # a READ ONLY transaction: nothing can be written
            results = run_checks(conn, layer)
        for r in results:
            mark = "equal" if r["equal"] else "DIFFERENT"
            print(f"{mark:<9}  {r['what']:<62} {r['message']}  [{r['source']}]")
        bad = sum(not r["equal"] for r in results)
        print(f"{len(results) - bad} of {len(results)} checks equal")
        sys.exit(1 if bad else 0)

    if args.command == "numbers":
        with connect(connect_timeout=5) as conn:
            conn.read_only = True
            card = scorecard(lambda sql: conn.execute(sql).fetchall(), layer)
        print(f"{card['month'][0]} to {card['month'][1]} (end excluded), against the month before")
        rows = [(n["label"], n["shown"], n["previous_shown"], n["change"]) for n in card["numbers"]]
        print(table_text(["number", "this month", "month before", "change"], rows))
        return

    group_by = [g for g in args.group_by.split(",") if g]
    sql = compile_sql(
        layer, args.metric, args.by, group_by, args.start, args.end, args.schema, args.parts
    )
    if args.command == "sql":
        print(sql)
        return
    with connect(connect_timeout=5) as conn:
        conn.read_only = True
        cursor = conn.execute(sql)
        columns = [c.name for c in cursor.description]
        print(table_text(columns, cursor.fetchall()))


if __name__ == "__main__":
    main()
