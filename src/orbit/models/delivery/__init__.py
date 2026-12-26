"""delivery: the late-delivery model, which predicts whether an order will arrive late.

The first pieces (iteration 'The first prediction'):

    data.py      loads the delivered orders from the shop's database, with the label `late`
    baseline.py  the simplest prediction, "every order arrives on time", and its accuracy

From 'Look before you model':

    split.py     split_by_time(): orders bought before 1 June 2018 train, the newer ones test

From 'The first model, end to end':

    features.py  the three inputs: distance from the seller to the customer, parcel weight,
                 promised days (one query to the database and a distance helper)
    train.py     the life of the first model: train a logistic regression in a pipeline,
                 score it on the exam, save it to models/delivery/, load it, predict

From 'Linear regression in one formula':

    duration.py  the delivery time in days (purchase to delivery) and the table that the
                 linear models of phase 07 learn from

From 'The threshold is a business decision':

    threshold.py the prices of the four boxes (PRICES), the break-even formula, the cost
                 sweep and best_threshold() with a limit on calls

Later iterations make the model better.
"""
