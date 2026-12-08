"""Create example workouts, exercises, and workout exercises.

Run from the project root after migrating:

    pipenv run python seed.py
"""

from sqlalchemy import inspect

from server.app import app
from server.models import db
from server.seed_data import clear_and_seed


def main():
    with app.app_context():
        table_names = inspect(db.engine).get_table_names()
        if "workouts" not in table_names or "exercises" not in table_names:
            raise SystemExit(
                "Database tables are missing. From the project root, run: "
                "pipenv run python -m flask --app app db upgrade"
            )
        counts = clear_and_seed()
        print(
            "Seeded {exercises} exercises, {workouts} workouts, "
            "and {workout_exercises} workout exercises.".format(**counts)
        )


if __name__ == "__main__":
    main()
