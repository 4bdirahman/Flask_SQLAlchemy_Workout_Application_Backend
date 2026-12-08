"""Tests for endpoints, serialization, and the three validation layers."""

import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from server.app import create_app
from server.config import Config
from server.models import Exercise, Workout, WorkoutExercise, db
from server.seed_data import clear_and_seed


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        database_uri = "sqlite:///" + Path(self.db_path).as_posix()

        class TestConfig(Config):
            TESTING = True
            SQLALCHEMY_DATABASE_URI = database_uri

        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        os.close(self.db_fd)
        try:
            os.remove(self.db_path)
        except PermissionError:
            pass

    def create_exercise(self, name="Push Up", category="strength", **extra):
        payload = {"name": name, "category": category, **extra}
        response = self.client.post("/exercises", json=payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def create_workout(self, title="Push Day", day="2026-12-08", **extra):
        payload = {"title": title, "date": day, **extra}
        response = self.client.post("/workouts", json=payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def test_index_lists_endpoints(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertIn("GET /workouts", body["endpoints"])
        self.assertIn("POST /workouts/<id>/exercises", body["endpoints"])

    def test_unknown_route_is_json(self):
        response = self.client.get("/missing")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error"], "Resource not found.")

    def test_update_is_not_supported(self):
        workout = self.create_workout()
        response = self.client.patch(f"/workouts/{workout['id']}", json={"title": "New"})
        self.assertEqual(response.status_code, 405)

    def test_create_and_list_workout_with_nested_exercise(self):
        exercise = self.create_exercise(name="Push Up", category="STRENGTH")
        workout = self.create_workout(title="  Morning Push  ", description="  Short session  ")
        self.assertEqual(workout["title"], "Morning Push")
        self.assertEqual(workout["description"], "Short session")
        self.assertEqual(exercise["category"], "strength")

        linked = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 3, "reps": 12},
        )
        self.assertEqual(linked.status_code, 201, linked.get_json())
        self.assertEqual(linked.get_json()["exercise"]["name"], "Push Up")

        fetched = self.client.get(f"/workouts/{workout['id']}")
        body = fetched.get_json()
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(body["workout_exercises"][0]["sets"], 3)
        self.assertEqual(body["workout_exercises"][0]["reps"], 12)
        self.assertIsNone(body["workout_exercises"][0]["duration"])
        self.assertEqual(body["workout_exercises"][0]["exercise"]["name"], "Push Up")

        exercise_view = self.client.get(f"/exercises/{exercise['id']}")
        self.assertEqual(exercise_view.get_json()["workout_exercises"][0]["workout"]["title"], "Morning Push")

    def test_duration_only_exercise_can_be_added(self):
        exercise = self.create_exercise(name="Easy Run", category="cardio")
        workout = self.create_workout(title="Conditioning")
        response = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "duration": 25},
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        self.assertEqual(response.get_json()["duration"], 25)
        self.assertIsNone(response.get_json()["sets"])

    def test_schema_rejects_invalid_workout_and_exercise(self):
        short_title = self.client.post("/workouts", json={"title": "A", "date": "2026-12-08"})
        self.assertEqual(short_title.status_code, 400)
        self.assertIn("title", short_title.get_json()["errors"])

        numbers_only = self.client.post(
            "/workouts", json={"title": "1234", "date": "2026-12-08"}
        )
        self.assertEqual(numbers_only.status_code, 400)

        old_date = self.client.post(
            "/workouts", json={"title": "Leg Day", "date": "1999-05-01"}
        )
        self.assertEqual(old_date.status_code, 400)
        self.assertIn("date", old_date.get_json()["errors"])

        bad_date = self.client.post(
            "/workouts", json={"title": "Leg Day", "date": "12/08/2026"}
        )
        self.assertEqual(bad_date.status_code, 400)

        bad_category = self.client.post(
            "/exercises", json={"name": "Dance Cardio", "category": "dance"}
        )
        self.assertEqual(bad_category.status_code, 400)
        self.assertIn("category", bad_category.get_json()["errors"])

        missing_metric = self.client.post("/exercises", json={"name": "Plank", "category": "strength"})
        exercise_id = missing_metric.get_json()["id"]
        workout = self.create_workout()
        rejected = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise_id},
        )
        self.assertEqual(rejected.status_code, 400)

        zero_sets = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise_id, "sets": 0, "reps": 10},
        )
        self.assertEqual(zero_sets.status_code, 400)

        string_sets = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise_id, "sets": "3", "reps": 10},
        )
        self.assertEqual(string_sets.status_code, 400)

        not_json = self.client.post(
            "/workouts", data="title=Leg Day", content_type="text/plain"
        )
        self.assertEqual(not_json.status_code, 400)

    def test_duplicate_exercise_name_and_duplicate_link(self):
        self.create_exercise(name="Bench Press")
        duplicate = self.client.post(
            "/exercises", json={"name": "bench press", "category": "strength"}
        )
        self.assertEqual(duplicate.status_code, 409)

        exercise = self.create_exercise(name="Pull Up")
        workout = self.create_workout(title="Upper Body")
        first = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 3, "reps": 5},
        )
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 2, "reps": 8},
        )
        self.assertEqual(second.status_code, 409)

    def test_missing_records_return_404(self):
        self.assertEqual(self.client.get("/workouts/99").status_code, 404)
        self.assertEqual(self.client.get("/exercises/99").status_code, 404)
        missing_workout = self.client.post(
            "/workouts/99/exercises",
            json={"exercise_id": 1, "sets": 3, "reps": 8},
        )
        self.assertEqual(missing_workout.status_code, 404)

        exercise = self.create_exercise()
        workout = self.create_workout()
        missing_exercise = self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": 999, "duration": 10},
        )
        self.assertEqual(missing_exercise.status_code, 404)
        self.assertEqual(exercise["name"], "Push Up")

    def test_delete_workout_keeps_the_exercise(self):
        exercise = self.create_exercise(name="Back Squat")
        workout = self.create_workout(title="Leg Day")
        other = self.create_workout(title="Full Body", day="2026-12-09")
        self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 5, "reps": 5},
        )
        self.client.post(
            f"/workouts/{other['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 3, "reps": 8},
        )

        deleted = self.client.delete(f"/workouts/{workout['id']}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/workouts/{workout['id']}").status_code, 404)

        remaining = self.client.get(f"/exercises/{exercise['id']}").get_json()
        self.assertEqual(len(remaining["workout_exercises"]), 1)
        self.assertEqual(remaining["workout_exercises"][0]["workout"]["title"], "Full Body")

    def test_delete_exercise_removes_it_from_workouts(self):
        exercise = self.create_exercise(name="Pull Up")
        workout = self.create_workout(title="Upper Body")
        self.client.post(
            f"/workouts/{workout['id']}/exercises",
            json={"exercise_id": exercise["id"], "sets": 3, "reps": 6},
        )
        deleted = self.client.delete(f"/exercises/{exercise['id']}")
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/exercises/{exercise['id']}").status_code, 404)
        workout_body = self.client.get(f"/workouts/{workout['id']}").get_json()
        self.assertEqual(workout_body["workout_exercises"], [])

    def test_model_validators_reject_bad_values(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                Workout(title="1", date=date(2026, 12, 8))
            with self.assertRaises(ValueError):
                Workout(title="Leg Day", date=date(1990, 1, 1))
            with self.assertRaises(ValueError):
                Exercise(name="X", category="strength")
            with self.assertRaises(ValueError):
                Exercise(name="Dance", category="dance")
            with self.assertRaises(ValueError):
                WorkoutExercise(sets=True, reps=10, duration=None)

    def test_database_check_constraint_rejects_zero_sets(self):
        exercise = self.create_exercise()
        workout = self.create_workout()
        with self.app.app_context():
            with self.assertRaises(IntegrityError):
                db.session.execute(
                    text(
                        "INSERT INTO workout_exercises "
                        "(workout_id, exercise_id, sets, reps, duration) "
                        "VALUES (:workout_id, :exercise_id, 0, 10, NULL)"
                    ),
                    {"workout_id": workout["id"], "exercise_id": exercise["id"]},
                )
                db.session.commit()
            db.session.rollback()

    def test_seed_creates_every_model_and_reuses_exercises(self):
        with self.app.app_context():
            first = clear_and_seed()
            second = clear_and_seed()
            self.assertEqual(first, {"exercises": 10, "workouts": 5, "workout_exercises": 12})
            self.assertEqual(second, first)
            bench = Exercise.query.filter_by(name="Bench Press").one()
            self.assertEqual(len(bench.workout_exercises), 2)
            box_jump = Exercise.query.filter_by(name="Box Jump").one()
            self.assertEqual(box_jump.workout_exercises, [])
            run = WorkoutExercise.query.join(Exercise).filter(Exercise.name == "Easy Run").one()
            self.assertEqual(run.duration, 30)
            self.assertIsNone(run.sets)
            self.assertIsNone(run.reps)


if __name__ == "__main__":
    unittest.main()
