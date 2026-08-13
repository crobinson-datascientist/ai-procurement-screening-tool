"""
Shared constants for the AI Procurement Risk Screening demo.

NOTE: This is a fictional, portfolio/demonstration project inspired by a graduate
policy-analysis assignment. Agency names below are real Alabama state agencies used
for realism, but this tool, its data, and its scoring model are entirely synthetic
and are NOT affiliated with, endorsed by, or built for the State of Alabama or the
Alabama Office of Information Technology (OIT).
"""

# (name, size_tier) -- size_tier used to simulate uneven review capacity across agencies
AGENCIES = [
    ("Alabama Medicaid Agency", "large"),
    ("Alabama Department of Labor", "large"),
    ("Alabama Department of Human Resources", "large"),
    ("Alabama Department of Corrections", "large"),
    ("Alabama Department of Public Health", "large"),
    ("Alabama Department of Revenue", "medium"),
    ("Alabama State Department of Education", "medium"),
    ("Alabama Law Enforcement Agency", "medium"),
    ("Alabama Department of Transportation", "medium"),
    ("Alabama Department of Senior Services", "small"),
    ("Alabama Department of Archives and History", "small"),
    ("Alabama Ethics Commission", "small"),
    ("Alabama Department of Agriculture & Industries", "small"),
    ("Alabama Board of Pardons and Paroles", "small"),
    ("Alabama Public Service Commission", "small"),
]

PRODUCT_CATEGORIES = [
    "Chatbot / Virtual Assistant",
    "Document Summarization / GenAI Writing Tool",
    "Predictive Risk / Eligibility Scoring Tool",
    "Fraud or Anomaly Detection",
    "Recommendation / Prioritization Engine",
    "Computer Vision / Biometric Matching",
    "Analytics Dashboard with Embedded AI Features",
    "Case Management System (AI features embedded)",
    "Standard Software, No AI Disclosed",
]

# Categories that trigger the Tier 0 hard gate, per the policy design:
# any purchase touching these ALWAYS goes to full human review, regardless of ML score.
TIER0_TRIGGER_CATEGORIES = [
    "Benefits Eligibility",
    "Criminal Justice",
    "Child Welfare",
    "Biometric Data",
    "Health Data",
]

DATA_TYPES_TOUCHED = TIER0_TRIGGER_CATEGORIES + [
    "Financial / Payment Data",
    "Personally Identifiable Information (PII)",
    "Public / Non-Sensitive Data",
]

VENDORS = [
    "Northstar Civic Analytics",
    "Meridian GovTech Solutions",
    "Clearwater AI Systems",
    "Palisade Data Partners",
    "Ironbridge Public Sector",
    "Beacon Compliance Software",
    "Truegate Vendor Solutions",
    "Vantage State Systems",
    "Harborview Technologies",
    "Wayfinder Civic Software",
]

# Fixed synthetic "prior flagged incident" counts per vendor, used to
# auto-populate the intake form so a reviewer isn't relying on the submitting
# agency's memory of a vendor's track record across the whole state.
VENDOR_PRIOR_INCIDENTS = {
    "Northstar Civic Analytics": 0,
    "Meridian GovTech Solutions": 1,
    "Clearwater AI Systems": 0,
    "Palisade Data Partners": 2,
    "Ironbridge Public Sector": 0,
    "Beacon Compliance Software": 1,
    "Truegate Vendor Solutions": 3,
    "Vantage State Systems": 0,
    "Harborview Technologies": 0,
    "Wayfinder Civic Software": 1,
}

RISK_TIERS = ["Low", "Medium", "High"]

TIER0_LABEL = "Tier 0 — Mandatory Full Review"

STATUS_OPTIONS = ["Pending Review", "Approved", "Escalated", "More Info Requested"]
