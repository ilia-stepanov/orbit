"""The prediction service with a second code for its inputs: a lab copy, never the product.

The lab of 'One feature, two codes: training-serving skew'. It starts the real service of
'A prediction service' (src/orbit/serving/delivery_service.py: the same schemas, the same
champion, the same endpoints), with ONE change made inside this program only: the step that
turns an order into the three inputs is the hand-written second code of second_code.py, in
the variant named by the environment variable SKEW. The product file is not touched.

How to run it, from the project folder (~/orbit), in a terminal of its own:

    SKEW=miles uv run uvicorn skewed_service:app --app-dir labs/123-one-feature-two-codes --port 8120

SKEW is one of the names in VARIANTS of second_code.py ("radius 6378.137 km", "miles",
"meters", ...; quote names with spaces: SKEW="radius 6378.137 km"), or "none" for the
service's own path. --app-dir tells uvicorn in which folder to look for skewed_service.py.
Then send it the exam orders with over_http.py. Stop it with Ctrl+C.

What the program does:
    1. Reads SKEW and finds that variant's choices (a How) in VARIANTS.
    2. Replaces order_features in the service's module with the second code. score(), the
       service's one path, looks up order_features by name each time it runs, so from now on
       every request in this program goes through the second code.
    3. Builds the app with create_app(), exactly as the real service does: the champion is
       loaded at start (from the registry, or its local copy), with the zip map.

Words used below:
    environment variable  a named setting that a terminal hands to the programs it starts
    path                  the function from valid orders to the three inputs
"""

import os
import sys
from pathlib import Path

from orbit.serving import delivery_service

sys.path.insert(0, str(Path(__file__).parent))  # so that second_code imports
from second_code import VARIANTS, hand_written_features

# 1. Which variant: SKEW names it ("none" = the service's own path, for comparison).
SKEW = os.environ.get("SKEW", "miles")
CHOICES = {name: how for name, how, _ in VARIANTS}
if SKEW != "none":
    if SKEW not in CHOICES:
        raise SystemExit(f"SKEW must be 'none' or one of: {', '.join(CHOICES)}")
    how = CHOICES[SKEW]

    # 2. The second code takes the place of the training code, in this program only.
    def second_code_path(orders, zips):  # the same arguments as order_features()
        """The skewed path: the hand-written second code with the chosen variant."""
        return hand_written_features(orders, zips, how)

    delivery_service.order_features = second_code_path

# 3. The real service around it.
app = delivery_service.create_app()
