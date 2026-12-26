"""scratch.linear: the linear models, written by hand with NumPy and checked against scikit-learn.

One module for each iteration of 'Lines and curves: linear models by hand' that writes code,
in course order. The list grows as the iterations are written.

linear_regression  the best straight line from one formula: the normal equation solved with
                   np.linalg.solve or lstsq; MSE, RMSE, condition number
                   ('Linear regression in one formula')
linear_regression_gd  the same line found by gradient descent: the gradient of the MSE,
                   standardizing and back to km and kg, the largest learning rate
                   ('Linear regression by gradient descent')
logistic_regression  the yes/no model: sigmoid, log loss with its clip, its gradient
                   Xᵀ (p − y) ÷ n, gradient descent, threshold and decision boundary
                   ('Logistic regression by hand')
regularization     a price for large weights: ridge (L2) by formula (Xᵀ X + n λ I₀) w = Xᵀ y,
                   gradient descent or coordinate descent; lasso (L1) and elastic net by
                   coordinate descent with the soft threshold; path, λ_max, AIC/BIC; logistic
                   regression with L1/L2 ('Regularization: L1 and L2')
likelihood         two ways to choose the best numbers: the likelihood of coin flips and of
                   yes/no predictions, the MLE, the Beta prior and its posterior (MAP,
                   posterior mean), bell-curve noise (least squares = MLE), and MAP with a
                   Gaussian prior = ridge with λ = σ² ÷ (n τ²) ('Likelihood and priors')
softmax            many classes: softmax with the max trick, log-sum-exp, log-softmax,
                   one-hot, the cross-entropy from the scores and its gradient
                   Xᵀ (P − Y) ÷ n, softmax regression by gradient descent
                   ('Many classes: softmax')
"""
