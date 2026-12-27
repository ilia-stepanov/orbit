"""console: Orbit's internal web page, one tab for each part of the system.

app.py   the back end ('The Orbit console'): one FastAPI program that serves the page
         of ui/console/ and answers its three tabs: the handbook assistant, the data
         assistant (trusted answers to questions about the shop's numbers) and the
         late-delivery model (the prediction service, mounted under /api/delivery)
"""
