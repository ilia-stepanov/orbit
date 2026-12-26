"""fraud: Orbit Pay's fraud model, which predicts whether a card payment is a fraud.

Orbit Pay handles card payments, and only about one payment in six hundred is a fraud. The
public "Credit Card Fraud Detection" set of the Machine Learning Group of ULB (Université
Libre de Bruxelles) and Worldline plays this part: 284,807 card payments of European
cardholders over two days of September 2013, 492 of them frauds.

The first pieces (iteration 'ROC or precision-recall?'):

    data.py      load_payments() reads the downloaded file, with the label `Class` as 0/1;
                 split_by_time() keeps the first 40 hours for training and the last 8 hours
                 as the exam; describe() counts payments and frauds
    model.py     the plain model: StandardScaler + scikit-learn's LogisticRegression, and
                 fraud_probability() for its scores

From 'Rare classes':

    imbalance.py balanced_weights() (scikit-learn's class_weight="balanced" by hand),
                 undersample() (every fraud and a seeded share of the legitimate payments),
                 correct_prior() and weight_beta() (the prior-shift correction that maps the
                 probabilities of a weighted or resampled model back to the real share)

Later iterations of the phase ('Rare classes', 'Is 70% really 70%? Calibration') reuse the
loader, the split and the plain model.
"""
