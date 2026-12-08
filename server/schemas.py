"""Marshmallow schemas for request validation and response serialization."""

from marshmallow import (
    EXCLUDE,
    Schema,
    ValidationError,
    fields,
    pre_load,
    validate,
    validates,
    validates_schema,
)

from server.constants import (
    ALLOWED_CATEGORIES,
    MAX_DESCRIPTION_LENGTH,
    MAX_DURATION_MINUTES,
    MAX_NAME_LENGTH,
    MAX_REPS,
    MAX_SETS,
    MAX_TITLE_LENGTH,
    MIN_YEAR,
)


def _label(value):
    if not isinstance(value, str):
        return value
    return " ".join(value.split())


class BaseSchema(Schema):
    class Meta:
        ordered = True
        unknown = EXCLUDE


class WorkoutSummarySchema(BaseSchema):
    id = fields.Int(dump_only=True)
    title = fields.Str(dump_only=True)
    date = fields.Date(dump_only=True)
    description = fields.Str(dump_only=True, allow_none=True)


class ExerciseSummarySchema(BaseSchema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)
    category = fields.Str(dump_only=True)
    description = fields.Str(dump_only=True, allow_none=True)


class ExerciseWorkoutSchema(BaseSchema):
    """How an exercise appears when listed from the exercise side."""

    id = fields.Int(dump_only=True)
    workout_id = fields.Int(dump_only=True)
    sets = fields.Int(dump_only=True, allow_none=True)
    reps = fields.Int(dump_only=True, allow_none=True)
    duration = fields.Int(dump_only=True, allow_none=True)
    workout = fields.Nested(WorkoutSummarySchema, dump_only=True)


class ExerciseSchema(BaseSchema):
    id = fields.Int(dump_only=True)
    name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=MAX_NAME_LENGTH),
    )
    category = fields.Str(
        required=True,
        validate=validate.OneOf(ALLOWED_CATEGORIES),
    )
    description = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=MAX_DESCRIPTION_LENGTH),
    )
    workout_exercises = fields.Nested(ExerciseWorkoutSchema, many=True, dump_only=True)

    @pre_load
    def normalize(self, data, **_kwargs):
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        if "name" in cleaned:
            cleaned["name"] = _label(cleaned["name"])
        if isinstance(cleaned.get("category"), str):
            cleaned["category"] = _label(cleaned["category"]).lower()
        if isinstance(cleaned.get("description"), str):
            cleaned["description"] = cleaned["description"].strip() or None
        return cleaned


class WorkoutExerciseSchema(BaseSchema):
    id = fields.Int(dump_only=True)
    exercise_id = fields.Int(
        required=True,
        strict=True,
        validate=validate.Range(min=1),
    )
    sets = fields.Int(
        load_default=None,
        allow_none=True,
        strict=True,
        validate=validate.Range(min=1, max=MAX_SETS),
    )
    reps = fields.Int(
        load_default=None,
        allow_none=True,
        strict=True,
        validate=validate.Range(min=1, max=MAX_REPS),
    )
    duration = fields.Int(
        load_default=None,
        allow_none=True,
        strict=True,
        validate=validate.Range(min=1, max=MAX_DURATION_MINUTES),
    )
    exercise = fields.Nested(ExerciseSummarySchema, dump_only=True)

    @validates_schema
    def require_metric(self, data, **_kwargs):
        if data.get("sets") is None and data.get("reps") is None and data.get("duration") is None:
            raise ValidationError(
                "Provide sets, reps, or duration for this exercise."
            )


class WorkoutSchema(BaseSchema):
    id = fields.Int(dump_only=True)
    title = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=MAX_TITLE_LENGTH),
    )
    date = fields.Date(required=True)
    description = fields.Str(
        load_default=None,
        allow_none=True,
        validate=validate.Length(max=MAX_DESCRIPTION_LENGTH),
    )
    workout_exercises = fields.Nested(WorkoutExerciseSchema, many=True, dump_only=True)

    @pre_load
    def normalize(self, data, **_kwargs):
        if not isinstance(data, dict):
            return data
        cleaned = dict(data)
        if "title" in cleaned:
            cleaned["title"] = _label(cleaned["title"])
        if isinstance(cleaned.get("description"), str):
            cleaned["description"] = cleaned["description"].strip() or None
        return cleaned

    @validates("date")
    def validate_year(self, value):
        if value.year < MIN_YEAR:
            raise ValidationError(f"Date must be year {MIN_YEAR} or later.")

    @validates("title")
    def validate_title_text(self, value):
        if not any(character.isalpha() for character in value):
            raise ValidationError("Title must include at least one letter.")
