"""Project entry point.

`flask run` and `flask db` discover this file from the project root.
"""

import server.compat  # noqa: F401

from server.app import app

if __name__ == "__main__":
    app.run(port=5555, debug=True)
