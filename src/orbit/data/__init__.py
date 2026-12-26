"""data: the code that brings data into Orbit and loads it where it belongs.

The first pieces (iteration 'Meet the data: load the shop into Postgres'):

    olist.py    downloads the shop's orders (the Olist dataset) and unpacks them safely
    shop_db.py  the shop's tables in PostgreSQL, and the loader that fills them

Checks after every load and the simulator that replays events come here later.
"""
