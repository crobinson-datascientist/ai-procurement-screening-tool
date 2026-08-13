"""
Tiny keyword-based heuristic for scoring how complete a vendor's
self-description of testing/data practices is.

This is intentionally simple (no embeddings, no LLM call) so the demo has no
external API dependency and runs instantly. A production version would very
likely use a real NLP classifier or an LLM-assisted review -- this heuristic
exists to make the "vendor documentation completeness" feature interactive
in the demo, not to be a rigorous text-quality model.
"""

KEY_TERMS = [
    "training data",
    "bias",
    "accuracy",
    "testing",
    "human review",
    "human oversight",
    "data source",
    "third-party",
    "audit",
    "false positive",
    "false negative",
    "validation",
    "monitoring",
    "personally identifiable",
    "retention",
    "opt-out",
]


def completeness_score(text: str) -> int:
    """Returns a 0-100 score. Baseline reflects text length (a vendor that
    writes three words gets no benefit of the doubt); the rest comes from
    coverage of substantive terms a real risk reviewer would look for."""
    if not text or not text.strip():
        return 5

    text_lower = text.lower()
    length_score = min(len(text.strip()) / 6, 40)  # up to 40 pts for substance/length
    term_hits = sum(1 for term in KEY_TERMS if term in text_lower)
    term_score = min(term_hits * 10, 60)  # up to 60 pts for covering real substance

    return int(min(length_score + term_score, 100))
