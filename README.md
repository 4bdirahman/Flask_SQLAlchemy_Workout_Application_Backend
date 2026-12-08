# Workout Application Backend

Backend API for a workout tracker used by personal trainers. A trainer can create and view workouts, create and view reusable exercises, and add an exercise to a workout with sets, reps, or duration in minutes. The same exercise can appear in more than one workout.

The API is built with Flask, SQLAlchemy, and Marshmallow. It does not update records, and it does not remove an exercise from a workout after it has been added.

## Installation

From the project root:

```bash
pipenv install
pipenv run python -m flask --app app db upgrade
pipenv run python seed.py
```

`pipenv install` installs the pinned dependencies. `flask db upgrade` creates the SQLite database in `instance/app.db`. `python seed.py` loads example workouts, exercises, and the links between them. Running the seed again replaces that starter data.

Python 3.8.13 or newer is required. On Python 3.14 and above, `server/compat.py` supplies the `ast.Str` node that the pinned Werkzeug 2.2.2 release still uses.

## Run

From the project root:

```bash
pipenv run python -m flask --app app run --port 5555
```

The API is then available at http://127.0.0.1:5555.

Run the tests with:

```bash
pipenv run python -m unittest server.tests.test_api
```

## Endpoints

`duration` is stored in minutes. A strength exercise can send `sets` and `reps`. A timed exercise can send `duration` and leave sets and reps out. At least one of the three is required.

### Workouts

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/workouts` | List workouts, newest date first. Each workout includes its exercises with sets, reps, and duration. |
| GET | `/workouts/<id>` | View one workout and its exercises. Returns 404 when the id does not exist. |
| POST | `/workouts` | Create a workout. Body: `title`, `date` (`YYYY-MM-DD`), and optional `description`. |
| DELETE | `/workouts/<id>` | Delete a workout and its exercise links. The exercises themselves stay in the catalog. |
| POST | `/workouts/<id>/exercises` | Add an existing exercise to a workout. Body: `exercise_id`, plus `sets`, `reps`, and/or `duration`. |

Create a workout:

```json
{
  "title": "Evening Mobility",
  "date": "2026-12-08",
  "description": "Light stretch after training."
}
```

Add a strength exercise:

```json
{
  "exercise_id": 1,
  "sets": 3,
  "reps": 10
}
```

Add a timed exercise:

```json
{
  "exercise_id": 5,
  "duration": 20
}
```

### Exercises

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/exercises` | List exercises in name order. Each exercise includes the workouts that use it. |
| GET | `/exercises/<id>` | View one exercise and the workouts it belongs to. Returns 404 when the id does not exist. |
| POST | `/exercises` | Create a reusable exercise. Body: `name`, `category`, and optional `description`. |
| DELETE | `/exercises/<id>` | Delete an exercise and remove it from every workout that used it. |

Create an exercise:

```json
{
  "name": "Goblet Squat",
  "category": "strength",
  "description": "Squat holding a dumbbell at the chest."
}
```

`category` must be one of: `strength`, `cardio`, `flexibility`, `balance`, `plyometric`.

Successful creates return `201`. Validation errors return `400` with an `errors` object. Duplicate exercise names, and adding the same exercise to a workout twice, return `409`. Missing records return `404`.

## Validations

Rules are enforced in three places.

**Table constraints.** Required columns are not nullable. Foreign keys from a workout exercise back to its workout and exercise use `ON DELETE CASCADE`. Exercise names are unique regardless of letter case. A workout cannot contain the same exercise twice. Check constraints limit title, name, and description length, restrict category to the allowed list, require sets, reps, and duration to fall in a positive range when they are present, and require at least one of those three values.

**Model validations.** SQLAlchemy `@validates` checks workout title, date, and description; exercise name, category, and description; and that sets, reps, and duration are positive integers inside the same limits. A before-insert check rejects a workout exercise that has no sets, reps, or duration.

**Schema validations.** Marshmallow checks JSON types and string length, requires a workout date of year 2000 or later, requires the title to contain a letter, limits category with `OneOf`, limits numeric ranges, and rejects a link that omits sets, reps, and duration.

## Project layout

```text
app.py                 Flask entry point for flask run and flask db
seed.py                Loads example data
server/models.py       Tables, relationships, constraints, model validations
server/schemas.py      Serialization and request validation
server/routes/         Workout and exercise endpoints
server/seed_data.py    Example rows used by seed.py
server/compat.py       Keeps Werkzeug 2.2 working on Python 3.14 and newer
server/tests/          unittest suite
migrations/            Flask-Migrate revisions
```
