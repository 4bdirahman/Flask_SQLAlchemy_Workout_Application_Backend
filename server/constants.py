"""Shared limits used by database constraints, model validators, and schemas."""

ALLOWED_CATEGORIES = (
    "strength",
    "cardio",
    "flexibility",
    "balance",
    "plyometric",
)

MIN_YEAR = 2000
MAX_TITLE_LENGTH = 120
MAX_NAME_LENGTH = 80
MAX_DESCRIPTION_LENGTH = 300
MAX_SETS = 50
MAX_REPS = 500
MAX_DURATION_MINUTES = 600
