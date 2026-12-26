"""Tests for the shop's tables and the Olist download: no database, no Docker, no internet.

They check the parts that can go wrong before the database is ever reached: that every
table has exactly the columns of its CSV file, in the same order; that the keys make sense;
that the settings file is read right; and that a ZIP with a dangerous name is refused.
"""

import zipfile

import pytest

from orbit.data import olist
from orbit.data.shop_db import (
    SHOP_TABLES,
    check_header,
    connection_settings,
    copy_sql,
    count_csv_records,
    create_table_sql,
    csv_header,
    drop_tables_sql,
    read_env_file,
)

# The first two lines of every real CSV file (its header and its first record), copied from
# the Olist files of 2026-12-25. If the dataset ever changes its columns, update these lines
# and the tables together.
SAMPLES = {
    "olist_customers_dataset.csv": (
        '"customer_id","customer_unique_id","customer_zip_code_prefix","customer_city",'
        '"customer_state"\n'
        '"06b8999e2fba1a1fbc88172c00ba8bc7","861eff4711a542e4b93843c6dd7febb0","14409",'
        "franca,SP\n"
    ),
    "olist_geolocation_dataset.csv": (
        '"geolocation_zip_code_prefix","geolocation_lat","geolocation_lng",'
        '"geolocation_city","geolocation_state"\n'
        '"01037",-23.54562128115268,-46.63929204800168,sao paulo,SP\n'
    ),
    "olist_order_items_dataset.csv": (
        '"order_id","order_item_id","product_id","seller_id","shipping_limit_date",'
        '"price","freight_value"\n'
        '"00010242fe8c5a6d1ba2dd792cb16214",1,"4244733e06e7ecb4970a6e2683c13e61",'
        '"48436dade18ac8b2bce089ec2a041202",2017-09-19 09:45:35,58.90,13.29\n'
    ),
    "olist_order_payments_dataset.csv": (
        '"order_id","payment_sequential","payment_type","payment_installments",'
        '"payment_value"\n'
        "b81ef226f3fe1789b1e8b2acac839d17,1,credit_card,8,99.33\n"
    ),
    "olist_order_reviews_dataset.csv": (
        '"review_id","order_id","review_score","review_comment_title",'
        '"review_comment_message","review_creation_date","review_answer_timestamp"\n'
        '"7bc2406110b926393aa56f80a40eba40","73fc7af87114b39712e6da79b0a377eb",4,,,'
        "2018-01-18 00:00:00,2018-01-18 21:46:59\n"
    ),
    "olist_orders_dataset.csv": (
        '"order_id","customer_id","order_status","order_purchase_timestamp",'
        '"order_approved_at","order_delivered_carrier_date","order_delivered_customer_date",'
        '"order_estimated_delivery_date"\n'
        'e481f51cbdc54678b7cc49136f2d6af7,"9ef432eb6251297304e76186b10a928d",delivered,'
        "2017-10-02 10:56:33,2017-10-02 11:07:15,2017-10-04 19:55:00,2017-10-10 21:25:13,"
        "2017-10-18 00:00:00\n"
    ),
    "olist_products_dataset.csv": (
        '"product_id","product_category_name","product_name_lenght",'
        '"product_description_lenght","product_photos_qty","product_weight_g",'
        '"product_length_cm","product_height_cm","product_width_cm"\n'
        '"1e9e8ef04dbcff4541ed26657ea517e5",perfumaria,40,287,1,225,16,10,14\n'
    ),
    "olist_sellers_dataset.csv": (
        '"seller_id","seller_zip_code_prefix","seller_city","seller_state"\n'
        '"3442f8959a84dea7ee197c632cb2df15","13023",campinas,SP\n'
    ),
    # This file really starts with an invisible byte order mark, \ufeff.
    "product_category_name_translation.csv": (
        "\ufeffproduct_category_name,product_category_name_english\nbeleza_saude,health_beauty\n"
    ),
}

TABLES = {table.name: table for table in SHOP_TABLES}


@pytest.fixture
def csv_folder(tmp_path):
    """A folder with the nine sample CSV files, written as the real ones are (UTF-8)."""
    for name, text in SAMPLES.items():
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def test_every_download_file_has_a_table():
    # The nine files of the ZIP and the nine tables name the same files.
    assert sorted(t.csv_file for t in SHOP_TABLES) == sorted(olist.CSV_FILES)
    assert sorted(SAMPLES) == sorted(olist.CSV_FILES)


def test_tables_match_csv_headers(csv_folder):
    for table in SHOP_TABLES:
        header = csv_header(csv_folder / table.csv_file)
        check_header(table, header)  # raises if a name or the order differs
        # The sample record has one value for every column.
        assert count_csv_records(csv_folder / table.csv_file) == 1


def test_byte_order_mark_is_removed(csv_folder):
    header = csv_header(csv_folder / "product_category_name_translation.csv")
    assert header[0] == "product_category_name"  # not "\ufeffproduct_category_name"


def test_a_wrong_header_is_refused():
    orders = TABLES["orders"]
    swapped = orders.column_names[:]
    swapped[0], swapped[1] = swapped[1], swapped[0]
    with pytest.raises(ValueError, match="expects"):
        check_header(orders, swapped)


def test_records_are_counted_not_lines(tmp_path):
    # A review comment in quotes holds a line break: 3 lines, but 1 record.
    path = tmp_path / "reviews.csv"
    path.write_text('id,message\n1,"Great kettle.\nArrived early."\n', encoding="utf-8")
    assert count_csv_records(path) == 1


def test_primary_keys():
    expected = {
        "customers": ("customer_id",),
        "sellers": ("seller_id",),
        "category_translation": ("product_category_name",),
        "products": ("product_id",),
        "orders": ("order_id",),
        "order_items": ("order_id", "order_item_id"),
        "order_payments": ("order_id", "payment_sequential"),
        "order_reviews": ("review_id", "order_id"),
        "geolocation": (),  # no column is unique there
    }
    assert {t.name: t.primary_key for t in SHOP_TABLES} == expected
    for table in SHOP_TABLES:
        not_null = {c.name for c in table.columns if c.not_null}
        assert set(table.primary_key) <= not_null  # a key column can never be empty


def test_foreign_keys_point_to_earlier_tables_and_their_keys():
    seen = set()
    for table in SHOP_TABLES:
        for fk in table.foreign_keys:
            assert fk.ref_table in seen, f"{table.name} points to {fk.ref_table}, not loaded yet"
            assert fk.ref_columns == TABLES[fk.ref_table].primary_key
            assert set(fk.columns) <= set(table.column_names)
        seen.add(table.name)
    refs = {(t.name, fk.ref_table) for t in SHOP_TABLES for fk in t.foreign_keys}
    assert refs == {
        ("orders", "customers"),
        ("order_items", "orders"),
        ("order_items", "products"),
        ("order_items", "sellers"),
        ("order_payments", "orders"),
        ("order_reviews", "orders"),
    }


def test_create_table_sql():
    sql = create_table_sql(TABLES["order_items"])
    assert sql.startswith("CREATE TABLE order_items (")
    assert "    price numeric(10, 2) NOT NULL," in sql
    assert "PRIMARY KEY (order_id, order_item_id)" in sql
    assert "FOREIGN KEY (seller_id) REFERENCES sellers (seller_id)" in sql
    assert sql.endswith("\n);")
    # Zip codes are text, so "01037" keeps its leading zero.
    assert "customer_zip_code_prefix text NOT NULL" in create_table_sql(TABLES["customers"])


def test_drop_and_copy_sql():
    assert drop_tables_sql().startswith("DROP TABLE IF EXISTS customers, sellers")
    assert drop_tables_sql().endswith("CASCADE;")
    sql = copy_sql(TABLES["sellers"])
    assert sql == (
        "COPY sellers (seller_id, seller_zip_code_prefix, seller_city, seller_state) "
        "FROM STDIN WITH (FORMAT csv, HEADER true)"
    )


def test_read_env_file(tmp_path):
    path = tmp_path / ".env"
    path.write_text('# a comment\n\nPOSTGRES_USER=orbit\nPOSTGRES_PASSWORD="s3cret=x"\n')
    assert read_env_file(path) == {"POSTGRES_USER": "orbit", "POSTGRES_PASSWORD": "s3cret=x"}
    assert read_env_file(tmp_path / "missing") == {}


def test_connection_settings(tmp_path, monkeypatch):
    for name in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("ORBIT_DB_HOST", raising=False)
    path = tmp_path / ".env"
    path.write_text("POSTGRES_PASSWORD=abc\n")
    monkeypatch.setenv("ORBIT_DB_PORT", "6543")  # the shell wins over .env and the default
    assert connection_settings(path) == {
        "host": "127.0.0.1",
        "port": 6543,
        "dbname": "orbit",
        "user": "orbit",
        "password": "abc",
    }
    with pytest.raises(SystemExit, match="POSTGRES_PASSWORD"):
        connection_settings(tmp_path / "missing")


def make_zip(path, names):
    """Write a small ZIP that holds a file with each of the given names."""
    with zipfile.ZipFile(path, "w") as archive:
        for name in names:
            archive.writestr(name, "a,b\n1,2\n")
    return path


def test_safe_extract(tmp_path):
    archive = make_zip(tmp_path / "ok.zip", ["one.csv", "two.csv"])
    target = tmp_path / "out"
    olist.safe_extract(archive, target, expected=("one.csv", "two.csv"))
    assert sorted(p.name for p in target.iterdir()) == ["one.csv", "two.csv"]
    # A second unpack into the same folder is refused: we never write into an old folder.
    with pytest.raises(OSError):
        olist.safe_extract(archive, target, expected=("one.csv", "two.csv"))


@pytest.mark.parametrize("bad_name", ["../evil.csv", "sub/one.csv", "..\\evil.csv", ".bashrc"])
def test_unsafe_names_are_refused(tmp_path, bad_name):
    archive = make_zip(tmp_path / "bad.zip", ["one.csv", bad_name])
    with pytest.raises(ValueError, match="unsafe"):
        olist.safe_extract(archive, tmp_path / "out", expected=("one.csv", bad_name))
    assert not (tmp_path / "out").exists()


def test_unexpected_files_are_refused(tmp_path):
    archive = make_zip(tmp_path / "extra.zip", ["one.csv", "run_me.py"])
    with pytest.raises(ValueError, match="expected"):
        olist.safe_extract(archive, tmp_path / "out", expected=("one.csv",))
