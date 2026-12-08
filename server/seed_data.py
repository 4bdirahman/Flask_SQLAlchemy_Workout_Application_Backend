"""Starter rows for workouts, exercises, and the links between them."""

from datetime import date

from sqlalchemy import text

from server.models import Exercise, Workout, WorkoutExercise, db

EXERCISES = (
    {
        "name": "Bench Press",
        "category": "strength",
        "description": "Barbell press on a flat bench.",
    },
    {
        "name": "Back Squat",
        "category": "strength",
        "description": "Barbell squat to parallel.",
    },
    {
        "name": "Romanian Deadlift",
        "category": "strength",
        "description": "Hip hinge with a slight knee bend.",
    },
    {
        "name": "Pull Up",
        "category": "strength",
        "description": "Overhand pull from a dead hang.",
    },
    {
        "name": "Easy Run",
        "category": "cardio",
        "description": "Steady aerobic running.",
    },
    {
        "name": "Jump Rope",
        "category": "cardio",
        "description": "Steady skipping for conditioning.",
    },
    {
        "name": "Hip Flexor Stretch",
        "category": "flexibility",
        "description": "Half-kneeling hip opener.",
    },
    {
        "name": "Plank",
        "category": "strength",
        "description": "Hold a straight line from head to heels.",
    },
    {
        "name": "Single-Leg Balance",
        "category": "balance",
        "description": "Stand on one leg with the hips level.",
    },
    {
        "name": "Box Jump",
        "category": "plyometric",
        "description": "Jump onto a low box and step down.",
    },
)

WORKOUTS = (
    {
        "title": "Upper Body Strength",
        "date": date(2026, 12, 1),
        "description": "Push and pull strength session.",
    },
    {
        "title": "Lower Body Strength",
        "date": date(2026, 12, 3),
        "description": "Squat and hinge session.",
    },
    {
        "title": "Conditioning",
        "date": date(2026, 12, 5),
        "description": "Short aerobic engine work.",
    },
    {
        "title": "Mobility",
        "date": date(2026, 12, 7),
        "description": "Easy recovery session.",
    },
    {
        "title": "Full Body Strength",
        "date": date(2026, 12, 8),
        "description": "Reuses the main strength exercises.",
    },
)

# duration is minutes. Sets and reps stay empty for timed work.
LINKS = (
    {"workout": "Upper Body Strength", "exercise": "Bench Press", "sets": 4, "reps": 8},
    {"workout": "Upper Body Strength", "exercise": "Pull Up", "sets": 3, "reps": 6},
    {"workout": "Lower Body Strength", "exercise": "Back Squat", "sets": 5, "reps": 5},
    {
        "workout": "Lower Body Strength",
        "exercise": "Romanian Deadlift",
        "sets": 3,
        "reps": 8,
    },
    {"workout": "Conditioning", "exercise": "Easy Run", "duration": 30},
    {"workout": "Conditioning", "exercise": "Jump Rope", "duration": 10},
    {"workout": "Mobility", "exercise": "Hip Flexor Stretch", "duration": 8},
    {"workout": "Mobility", "exercise": "Plank", "sets": 3, "duration": 1},
    {"workout": "Mobility", "exercise": "Single-Leg Balance", "sets": 2, "reps": 30},
    {"workout": "Full Body Strength", "exercise": "Bench Press", "sets": 3, "reps": 10},
    {"workout": "Full Body Strength", "exercise": "Back Squat", "sets": 3, "reps": 8},
    {"workout": "Full Body Strength", "exercise": "Plank", "sets": 3, "duration": 1},
)


def clear_and_seed():
    """Replace existing rows with the starter data. Call inside an app context."""
    db.session.query(WorkoutExercise).delete()
    db.session.query(Workout).delete()
    db.session.query(Exercise).delete()
    db.session.commit()
    _reset_sqlite_sequences()

    exercises = {}
    for row in EXERCISES:
        exercise = Exercise(**row)
        db.session.add(exercise)
        exercises[exercise.name] = exercise

    workouts = {}
    for row in WORKOUTS:
        workout = Workout(**row)
        db.session.add(workout)
        workouts[workout.title] = workout

    db.session.flush()

    for row in LINKS:
        db.session.add(
            WorkoutExercise(
                workout=workouts[row["workout"]],
                exercise=exercises[row["exercise"]],
                sets=row.get("sets"),
                reps=row.get("reps"),
                duration=row.get("duration"),
            )
        )

    db.session.commit()
    return {
        "exercises": Exercise.query.count(),
        "workouts": Workout.query.count(),
        "workout_exercises": WorkoutExercise.query.count(),
    }


def _reset_sqlite_sequences():
    if db.engine.dialect.name != "sqlite":
        return
    connection = db.session.connection()
    found = connection.execute(
        text("SELECT name FROM sqlite_master WHERE name = 'sqlite_sequence'")
    ).fetchone()
    if found is None:
        return
    connection.execute(text("DELETE FROM sqlite_sequence"))
    db.session.commit()
