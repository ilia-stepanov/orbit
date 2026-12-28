"""scratch.tree: decision trees, random forests and gradient boosting, written by hand.

One module for each iteration that writes one, in course order, each checked against
scikit-learn in the tests. The list grows as the iterations are written.

split      the best question of a tree: Gini impurity, entropy and variance, information
           gain, the best threshold of one column by sorting once with running counts,
           missing values tried on both sides (as scikit-learn), the best split over all
           columns, and the slow way for checking ('A decision tree: the best question')
tree       a whole tree grown by recursion from split's best question, for classes and for
           numbers: the four brakes of scikit-learn, predict and predict_proba, a text
           drawing, and cost-complexity pruning (the weakest link, the alpha path), stored
           as arrays in preorder ('Grow the tree, then stop it')
forest     many trees that vote: each on a bootstrap sample with a random few columns at
           every question, averaged; out-of-bag predictions and score, one seed per tree,
           growing in processes; for classes and numbers ('A forest of random trees')
boosting   gradient boosting: small regression trees fit one after another to the negative
           gradient of the loss (squared error, absolute error, log loss with Newton leaves
           and probabilities), shrunk by the learning rate; row sampling, early stopping on
           validation rows, staged predictions, and the staircase of each input for stumps
           ('Boosting on stumps', 'Gradient boosting for any loss')
"""
