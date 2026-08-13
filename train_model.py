"""
Standalone script to (re)generate the synthetic dataset and retrain the Tier 1
scoring model. Run this after cloning the repo, or any time you want a fresh
model. The Streamlit app will also auto-train on first run if no saved model
is found, but running this directly is faster for iteration.

Usage:
    python train_model.py
"""

from src.scoring_model import train_and_save_model

if __name__ == "__main__":
    metrics = train_and_save_model()
    print(f"Trained on {metrics['n_rows']} synthetic historical rows")
    print(f"Held-out accuracy: {metrics['accuracy']:.2%}")
    print("\nTop feature importances:")
    for name, imp in list(metrics["importances"].items())[:8]:
        print(f"  {name:45s} {imp:.3f}")
    print("\nModel saved to data/model.joblib")
