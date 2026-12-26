"""scratch.metrics: measuring how good a model is, written by hand and checked against the libraries.

One module for each iteration that writes one, in course order. The list grows as the
iterations are written.

bootstrap  how sure a score is: standard error, confidence intervals, the bootstrap, the
           paired comparison of two versions, sample sizes, pass@k and pass^k
           ('Is the difference real?')
classification
           the four boxes of a yes/no model (TP, FP, FN, TN), the confusion matrix,
           precision, recall, specificity, accuracy, F1 and F-beta, and per-class scores
           with macro, micro and weighted averages ('Precision and recall')
roc        the ROC curve and ROC-AUC: the walk down the sorted scores, the area by
           trapezoids, by ranks (Mann-Whitney U) and by all pairs, one operating point,
           and the bootstrap range of the AUC ('ROC-AUC by hand')
pr         the precision-recall curve and average precision: the walk of roc with precision
           instead of the false positive rate, AP = sum of (R_k - R_(k-1)) x P_k, the trapezoid
           area for comparison, and the operating point for a recall target
           ('ROC or precision-recall?')
calibration
           whether a probability keeps its promise: the reliability table (bins of equal width
           or equal count), ECE and MCE, the Brier score and its three parts, Platt scaling and
           isotonic regression with pool-adjacent-violators ('Is 70% really 70%? Calibration')
"""
