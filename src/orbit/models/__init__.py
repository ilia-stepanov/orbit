"""models: Orbit's machine learning models, one folder per model.

The first one (phase 'One model, end to end'):

    delivery/   the late-delivery model: will this order arrive after the promised day?

The second one (phase 'Is the model any good?', 'ROC or precision-recall?'):

    fraud/      Orbit Pay's fraud model: is this card payment a fraud?

Shared by every model (phase 'Is the model any good?'):

    leakage.py  the data checks of the leakage checklist ('Leakage: when the answer hides
                in the data')

The models for rides, recommendations, search and ads get folders of their own later.
"""
