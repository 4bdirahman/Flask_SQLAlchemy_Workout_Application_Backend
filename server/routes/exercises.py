"""Exercise endpoints. Exercises can be reused on many workouts."""

from flask import Blueprint
from marshmallow import ValidationError
from sqlalchemy.orm import selectinload

from server.models import Exercise, WorkoutExercise, db
from server.routes.utils import commit_session, json_body
from server.schemas import ExerciseSchema

exercises_bp = Blueprint("exercises", __name__)
exercise_schema = ExerciseSchema()
exercises_schema = ExerciseSchema(many=True)


def _exercise_query():
    return Exercise.query.options(
        selectinload(Exercise.workout_exercises).selectinload(WorkoutExercise.workout)
    )


@exercises_bp.get("/exercises")
def list_exercises():
    exercises = _exercise_query().order_by(Exercise.name.asc()).all()
    return exercises_schema.dump(exercises), 200


@exercises_bp.get("/exercises/<int:exercise_id>")
def get_exercise(exercise_id):
    exercise = _exercise_query().filter_by(id=exercise_id).first()
    if exercise is None:
        return {"error": "Exercise not found."}, 404
    return exercise_schema.dump(exercise), 200


@exercises_bp.post("/exercises")
def create_exercise():
    payload, error = json_body()
    if error:
        return error
    try:
        data = exercise_schema.load(payload)
    except ValidationError as err:
        return {"errors": err.messages}, 400

    existing = Exercise.query.filter(
        db.func.lower(Exercise.name) == data["name"].lower()
    ).first()
    if existing is not None:
        return {"error": "An exercise with that name already exists."}, 409

    try:
        exercise = Exercise(
            name=data["name"],
            category=data["category"],
            description=data.get("description"),
        )
    except ValueError as err:
        return {"error": str(err)}, 400

    db.session.add(exercise)
    failed = commit_session()
    if failed:
        return failed
    return exercise_schema.dump(exercise), 201


@exercises_bp.delete("/exercises/<int:exercise_id>")
def delete_exercise(exercise_id):
    exercise = db.session.get(Exercise, exercise_id)
    if exercise is None:
        return {"error": "Exercise not found."}, 404
    db.session.delete(exercise)
    failed = commit_session()
    if failed:
        return failed
    return {"message": "Exercise deleted."}, 200
