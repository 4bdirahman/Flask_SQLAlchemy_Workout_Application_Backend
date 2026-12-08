"""Shared request parsing and database error handling."""

from flask import request
from sqlalchemy.exc import IntegrityError, StatementError

from server.models import db


def json_body():
    if not request.is_json:
        return None, ({"error": "Request body must be JSON."}, 400)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, ({"error": "Request body must be a JSON object."}, 400)
    return data, None


def integrity_message(err):
    text = str(getattr(err, "orig", err)).lower()
    if "uq_exercise_name_ci" in text or (
        "unique" in text and "name" in text and "exercise" in text
    ):
        return "An exercise with that name already exists."
    if "uq_workout_exercise" in text or "workout_exercises.workout_id" in text:
        return "This exercise is already on the workout."
    if "ck_sets_range" in text:
        return "Sets must be a positive number within the allowed range."
    if "ck_reps_range" in text:
        return "Reps must be a positive number within the allowed range."
    if "ck_duration_range" in text:
        return "Duration must be a positive number of minutes within the allowed range."
    if "ck_performance_metric_present" in text:
        return "Add sets, reps, or duration when attaching an exercise to a workout."
    if "ck_exercise_category" in text:
        return "Category is not supported."
    if "ck_workout_title_length" in text:
        return "Workout title must be between 2 and 120 characters."
    if "ck_exercise_name_length" in text:
        return "Exercise name must be between 2 and 80 characters."
    if "ck_workout_description_length" in text or "ck_exercise_description_length" in text:
        return "Description must be 300 characters or fewer."
    if "foreign key" in text:
        return "The related workout or exercise does not exist."
    if "not null" in text:
        return "A required field is missing."
    return "The request violates a database constraint."


def commit_session():
    try:
        db.session.commit()
    except ValueError as err:
        db.session.rollback()
        return {"error": str(err)}, 400
    except IntegrityError as err:
        db.session.rollback()
        return {"error": integrity_message(err)}, 409
    except StatementError as err:
        db.session.rollback()
        original = getattr(err, "orig", None)
        if isinstance(original, ValueError):
            return {"error": str(original)}, 400
        return {"error": "Could not save the record."}, 400
    return None
