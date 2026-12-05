import numpy as np

rng = np.random.default_rng(42)

n = 1_000_000

# Generate fraud status
fraud = rng.random(n) < 0.01

# Model predictions
predicted_fraud = np.where(
    fraud,
    rng.random(n) < 0.95,
    rng.random(n) < 0.05
)

# Bayesian probability estimated from simulation
positive = predicted_fraud

estimated_probability = fraud[positive].mean()

print(f"P(Fraud | Flagged): {estimated_probability:.4%}")
