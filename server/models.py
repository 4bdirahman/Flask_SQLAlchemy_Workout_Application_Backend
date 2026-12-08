"""Workout, exercise, and workout-exercise models."""

import sqlite3
from datetime import date, datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import validates
from flask_sqlalchemy import SQLAlchemy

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

db = SQLAlchemy()

_CATEGORY_SQL = ", ".join(f"'{category}'" for category in ALLOWED_CATEGORIES)


@event.listens_for(Engine, "connect")
def enable_sqlite_foreign_keys(dbapi_connection, _connection_record):
    """SQLite leaves foreign keys off unless this pragma is set per connection."""
    if not isinstance(dbapi_connection, sqlite3.Connection):
        return
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def _clean_label(value, field_name):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be text.")
    return " ".join(value.split())


def _validate_description(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("Description must be text.")
    value = value.strip()
    if not value:
        return None
    if len(value) > MAX_DESCRIPTION_LENGTH:
        raise ValueError(
            f"Description must be {MAX_DESCRIPTION_LENGTH} characters or fewer."
        )
    return value


class Workout(db.Model):
    __tablename__ = "workouts"

    # Table constraints enforced by the database even if a write skips the API.
    __table_args__ = (
        CheckConstraint(
            f"length(trim(title)) >= 2 AND length(trim(title)) <= {MAX_TITLE_LENGTH}",
            name="ck_workout_title_length",
        ),
        CheckConstraint(
            f"description IS NULL OR length(description) <= {MAX_DESCRIPTION_LENGTH}",
            name="ck_workout_description_length",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(MAX_TITLE_LENGTH), nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(MAX_DESCRIPTION_LENGTH))

    workout_exercises = db.relationship(
        "WorkoutExercise",
        back_populates="workout",
        cascade="all, delete-orphan",
        order_by="WorkoutExercise.id",
    )

    @validates("title")
    def validate_title(self, _key, title):
        title = _clean_label(title, "Workout title")
        if len(title) < 2:
            raise ValueError("Workout title must be at least 2 characters.")
        if not any(character.isalpha() for character in title):
            raise ValueError("Workout title must include at least one letter.")
        if len(title) > MAX_TITLE_LENGTH:
            raise ValueError(
                f"Workout title must be {MAX_TITLE_LENGTH} characters or fewer."
            )
        return title

    @validates("date")
    def validate_date(self, _key, value):
        if isinstance(value, datetime):
            value = value.date()
        if isinstance(value, str):
            try:
                value = datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError as exc:
                raise ValueError("Workout date must use YYYY-MM-DD.") from exc
        if not isinstance(value, date):
            raise ValueError("Workout date must be a real date.")
        if value.year < MIN_YEAR:
            raise ValueError(f"Workout date must be year {MIN_YEAR} or later.")
        return value

    @validates("description")
    def validate_description(self, _key, description):
        return _validate_description(description)

    def __repr__(self):
        return f"<Workout id={self.id} title={self.title!r}>"


class Exercise(db.Model):
    __tablename__ = "exercises"

    __table_args__ = (
        Index("uq_exercise_name_ci", text("lower(name)"), unique=True),
        CheckConstraint(
            f"category IN ({_CATEGORY_SQL})",
            name="ck_exercise_category",
        ),
        CheckConstraint(
            f"length(trim(name)) >= 2 AND length(trim(name)) <= {MAX_NAME_LENGTH}",
            name="ck_exercise_name_length",
        ),
        CheckConstraint(
            f"description IS NULL OR length(description) <= {MAX_DESCRIPTION_LENGTH}",
            name="ck_exercise_description_length",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(MAX_NAME_LENGTH), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    description = db.Column(db.String(MAX_DESCRIPTION_LENGTH))

    workout_exercises = db.relationship(
        "WorkoutExercise",
        back_populates="exercise",
        cascade="all, delete-orphan",
        order_by="WorkoutExercise.id",
    )

    @validates("name")
    def validate_name(self, _key, name):
        name = _clean_label(name, "Exercise name")
        if len(name) < 2:
            raise ValueError("Exercise name must be at least 2 characters.")
        if len(name) > MAX_NAME_LENGTH:
            raise ValueError(
                f"Exercise name must be {MAX_NAME_LENGTH} characters or fewer."
            )
        return name

    @validates("category")
    def validate_category(self, _key, category):
        category = _clean_label(category, "Exercise category").lower()
        if category not in ALLOWED_CATEGORIES:
            allowed = ", ".join(ALLOWED_CATEGORIES)
            raise ValueError(f"Exercise category must be one of: {allowed}.")
        return category

    @validates("description")
    def validate_description(self, _key, description):
        return _validate_description(description)

    def __repr__(self):
        return f"<Exercise id={self.id} name={self.name!r}>"


class WorkoutExercise(db.Model):
    """One exercise performed inside one workout, with sets, reps, or duration."""

    __tablename__ = "workout_exercises"

    __table_args__ = (
        CheckConstraint(
            f"sets IS NULL OR (sets BETWEEN 1 AND {MAX_SETS})",
            name="ck_sets_range",
        ),
        CheckConstraint(
            f"reps IS NULL OR (reps BETWEEN 1 AND {MAX_REPS})",
            name="ck_reps_range",
        ),
        CheckConstraint(
            f"duration IS NULL OR (duration BETWEEN 1 AND {MAX_DURATION_MINUTES})",
            name="ck_duration_range",
        ),
        CheckConstraint(
            "sets IS NOT NULL OR reps IS NOT NULL OR duration IS NOT NULL",
            name="ck_performance_metric_present",
        ),
        db.UniqueConstraint(
            "workout_id",
            "exercise_id",
            name="uq_workout_exercise",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    workout_id = db.Column(
        db.Integer,
        ForeignKey("workouts.id", ondelete="CASCADE"),
        nullable=False,
    )
    exercise_id = db.Column(
        db.Integer,
        ForeignKey("exercises.id", ondelete="CASCADE"),
        nullable=False,
    )
    sets = db.Column(db.Integer)
    reps = db.Column(db.Integer)
    # Minutes. Timed work such as a run or a plank can omit sets and reps.
    duration = db.Column(db.Integer)

    workout = db.relationship("Workout", back_populates="workout_exercises")
    exercise = db.relationship("Exercise", back_populates="workout_exercises")

    @validates("sets", "reps", "duration")
    def validate_metric(self, key, value):
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{key} must be a positive integer.")
        limits = {
            "sets": MAX_SETS,
            "reps": MAX_REPS,
            "duration": MAX_DURATION_MINUTES,
        }
        if value < 1 or value > limits[key]:
            unit = " minutes" if key == "duration" else ""
            raise ValueError(f"{key} must be between 1 and {limits[key]}{unit}.")
        return value

    def __repr__(self):
        return (
            f"<WorkoutExercise workout_id={self.workout_id} "
            f"exercise_id={self.exercise_id}>"
        )


@event.listens_for(WorkoutExercise, "before_insert")
@event.listens_for(WorkoutExercise, "before_update")
def require_performance_metric(_mapper, _connection, target):
    if target.sets is None and target.reps is None and target.duration is None:
        raise ValueError(
            "Add sets, reps, or duration when attaching an exercise to a workout."
        )
