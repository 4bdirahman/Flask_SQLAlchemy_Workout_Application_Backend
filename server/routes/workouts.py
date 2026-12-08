"""Workout endpoints, including adding an exercise to a workout."""

from flask import Blueprint
from marshmallow import ValidationError
from sqlalchemy.orm import selectinload

from server.models import Exercise, Workout, WorkoutExercise, db
from server.routes.utils import commit_session, json_body
from server.schemas import WorkoutExerciseSchema, WorkoutSchema

workouts_bp = Blueprint("workouts", __name__)
workout_schema = WorkoutSchema()
workouts_schema = WorkoutSchema(many=True)
link_schema = WorkoutExerciseSchema()


def _workout_query():
    return Workout.query.options(
        selectinload(Workout.workout_exercises).selectinload(WorkoutExercise.exercise)
    )


@workouts_bp.get("/workouts")
def list_workouts():
    workouts = _workout_query().order_by(Workout.date.desc(), Workout.id.desc()).all()
    return workouts_schema.dump(workouts), 200


@workouts_bp.get("/workouts/<int:workout_id>")
def get_workout(workout_id):
    workout = _workout_query().filter_by(id=workout_id).first()
    if workout is None:
        return {"error": "Workout not found."}, 404
    return workout_schema.dump(workout), 200


@workouts_bp.post("/workouts")
def create_workout():
    payload, error = json_body()
    if error:
        return error
    try:
        data = workout_schema.load(payload)
    except ValidationError as err:
        return {"errors": err.messages}, 400
    try:
        workout = Workout(
            title=data["title"],
            date=data["date"],
            description=data.get("description"),
        )
    except ValueError as err:
        return {"error": str(err)}, 400
    db.session.add(workout)
    failed = commit_session()
    if failed:
        return failed
    return workout_schema.dump(workout), 201


@workouts_bp.delete("/workouts/<int:workout_id>")
def delete_workout(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        return {"error": "Workout not found."}, 404
    db.session.delete(workout)
    failed = commit_session()
    if failed:
        return failed
    return {"message": "Workout deleted."}, 200


@workouts_bp.post("/workouts/<int:workout_id>/exercises")
def add_exercise_to_workout(workout_id):
    workout = db.session.get(Workout, workout_id)
    if workout is None:
        return {"error": "Workout not found."}, 404

    payload, error = json_body()
    if error:
        return error
    try:
        data = link_schema.load(payload)
    except ValidationError as err:
        return {"errors": err.messages}, 400

    exercise = db.session.get(Exercise, data["exercise_id"])
    if exercise is None:
        return {"error": "Exercise not found."}, 404

    already_linked = WorkoutExercise.query.filter_by(
        workout_id=workout.id,
        exercise_id=exercise.id,
    ).first()
    if already_linked is not None:
        return {"error": "This exercise is already on the workout."}, 409

    try:
        link = WorkoutExercise(
            workout=workout,
            exercise=exercise,
            sets=data.get("sets"),
            reps=data.get("reps"),
            duration=data.get("duration"),
        )
    except ValueError as err:
        return {"error": str(err)}, 400

    db.session.add(link)
    failed = commit_session()
    if failed:
        return failed
    return link_schema.dump(link), 201
