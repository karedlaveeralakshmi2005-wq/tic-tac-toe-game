<<<<<<< HEAD
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
import os

# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                FRONTEND_URL,
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
        }
    },
)

REQUIRED_DB_VARS = [
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
]


# =====================================================
# 2. DATABASE CONNECTION
# =====================================================

def get_db_connection():
    missing = [key for key in REQUIRED_DB_VARS if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing .env variables: " + ", ".join(missing)
        )

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row,
        connect_timeout=5,
    )


# =====================================================
# 3. CREATE TABLE
# =====================================================

def create_table():
    with get_db_connection() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS games (
                id SERIAL PRIMARY KEY,
                player_x VARCHAR(100) NOT NULL,
                player_o VARCHAR(100) NOT NULL,
                winner VARCHAR(100) NOT NULL,
                result VARCHAR(20) NOT NULL
                    CHECK (result IN ('Win', 'Draw')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


# =====================================================
# 4. COMMON HELPERS
# =====================================================

def validate_game_data(data):
    if not isinstance(data, dict):
        return None, "Send a JSON object in the request body."

    player_x = data.get("player_x")
    player_o = data.get("player_o")
    winner = data.get("winner")
    result = data.get("result")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (player_x, player_o, winner)
    ):
        return None, "player_x, player_o and winner must be non-empty strings."

    player_x = player_x.strip()
    player_o = player_o.strip()
    winner = winner.strip()

    if any(len(value) > 100 for value in (player_x, player_o, winner)):
        return None, "Player names and winner must be 100 characters or fewer."

    if result not in ("Win", "Draw"):
        return None, "result must be either 'Win' or 'Draw'."

    if result == "Draw" and winner != "Draw":
        return None, "For a draw, winner must be 'Draw'."

    if result == "Win" and winner not in (player_x, player_o):
        return None, "For a win, winner must match player_x or player_o."

    return {
        "player_x": player_x,
        "player_o": player_o,
        "winner": winner,
        "result": result,
    }, None


def database_error_response(action, exc):
    app.logger.exception("%s failed", action)
    # Detailed message is useful during local development.
    return jsonify({
        "status": "error",
        "message": action + " failed",
        "details": str(exc),
    }), 500


# =====================================================
# 5. HOME / SERVER HEALTH
# =====================================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "message": "XO Battle Flask backend is running.",
        "api": "/api/test-db",
    }), 200


# =====================================================
# 6. DATABASE TEST
# =====================================================

@app.route("/api/test-db", methods=["GET"])
def test_database():
    try:
        with get_db_connection() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS games (
                    id SERIAL PRIMARY KEY,
                    player_x VARCHAR(100) NOT NULL,
                    player_o VARCHAR(100) NOT NULL,
                    winner VARCHAR(100) NOT NULL,
                    result VARCHAR(20) NOT NULL
                        CHECK (result IN ('Win', 'Draw')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            db_info = con.execute(
                """
                SELECT
                    current_database() AS database_name,
                    current_schema() AS schema_name
                """
            ).fetchone()

            total = con.execute(
                "SELECT COUNT(*) AS total FROM games"
            ).fetchone()

        return jsonify({
            "status": "success",
            "database": db_info["database_name"],
            "schema": db_info["schema_name"],
            "total_games": total["total"],
        }), 200

    except Exception as exc:
        return database_error_response("Database test", exc)


# =====================================================
# 7. SAVE GAME
# =====================================================

@app.route("/api/save-game", methods=["POST"])
def save_game():
    game_data, error = validate_game_data(request.get_json(silent=True))
    if error:
        return jsonify({"status": "error", "error": error}), 400

    try:
        with get_db_connection() as con:
            game = con.execute(
                """
                INSERT INTO games (player_x, player_o, winner, result)
                VALUES (%s, %s, %s, %s)
                RETURNING *
                """,
                (
                    game_data["player_x"],
                    game_data["player_o"],
                    game_data["winner"],
                    game_data["result"],
                ),
            ).fetchone()

        return jsonify({
            "status": "success",
            "message": "Game saved successfully.",
            "game": game,
        }), 201

    except Exception as exc:
        return database_error_response("Saving game", exc)


# =====================================================
# 8. GET ALL GAMES
# =====================================================

@app.route("/api/games", methods=["GET"])
def get_all_games():
    try:
        with get_db_connection() as con:
            games = con.execute(
                "SELECT * FROM games ORDER BY created_at DESC, id DESC"
            ).fetchall()

        return jsonify({
            "status": "success",
            "total_games": len(games),
            "games": games,
        }), 200

    except Exception as exc:
        return database_error_response("Fetching games", exc)


# =====================================================
# 9. GET ONE GAME
# =====================================================

@app.route("/api/game/<int:game_id>", methods=["GET"])
def get_game(game_id):
    try:
        with get_db_connection() as con:
            game = con.execute(
                "SELECT * FROM games WHERE id = %s",
                (game_id,),
            ).fetchone()

        if game is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({"status": "success", "game": game}), 200

    except Exception as exc:
        return database_error_response("Fetching game", exc)


# =====================================================
# 10. UPDATE GAME
# =====================================================

@app.route("/api/update-game/<int:game_id>", methods=["PUT"])
def update_game(game_id):
    game_data, error = validate_game_data(request.get_json(silent=True))
    if error:
        return jsonify({"status": "error", "error": error}), 400

    try:
        with get_db_connection() as con:
            game = con.execute(
                """
                UPDATE games
                SET player_x = %s,
                    player_o = %s,
                    winner = %s,
                    result = %s
                WHERE id = %s
                RETURNING *
                """,
                (
                    game_data["player_x"],
                    game_data["player_o"],
                    game_data["winner"],
                    game_data["result"],
                    game_id,
                ),
            ).fetchone()

        if game is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Game updated successfully.",
            "game": game,
        }), 200

    except Exception as exc:
        return database_error_response("Updating game", exc)


# =====================================================
# 11. DELETE GAME
# =====================================================

@app.route("/api/delete-game/<int:game_id>", methods=["DELETE"])
def delete_game(game_id):
    try:
        with get_db_connection() as con:
            deleted = con.execute(
                "DELETE FROM games WHERE id = %s RETURNING id",
                (game_id,),
            ).fetchone()

        if deleted is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Game deleted successfully.",
            "deleted_id": deleted["id"],
        }), 200

    except Exception as exc:
        return database_error_response("Deleting game", exc)


# =====================================================
# 12. START SERVER
# =====================================================

if __name__ == "__main__":
    print("\nStarting XO Battle Flask backend...")

    # Do not prevent Flask from starting if PostgreSQL is temporarily
    # unavailable. The /api/test-db endpoint will show the DB error.
    try:
        create_table()
        print("PostgreSQL connected. Games table is ready.")
    except Exception as exc:
        print("WARNING: PostgreSQL is not connected yet.")
        print("Database startup check:", str(exc))
        print("Flask will start so you can inspect /api/test-db.")

    print("Flask server: http://127.0.0.1:5000")
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False,
    )
=======
from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row
import os

# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                FRONTEND_URL,
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:3000",
                "http://127.0.0.1:3000",
            ]
        }
    },
)

REQUIRED_DB_VARS = [
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
]


# =====================================================
# 2. DATABASE CONNECTION
# =====================================================

def get_db_connection():
    missing = [key for key in REQUIRED_DB_VARS if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Missing .env variables: " + ", ".join(missing)
        )

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row,
        connect_timeout=5,
    )


# =====================================================
# 3. CREATE TABLE
# =====================================================

def create_table():
    with get_db_connection() as con:
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS games (
                id SERIAL PRIMARY KEY,
                player_x VARCHAR(100) NOT NULL,
                player_o VARCHAR(100) NOT NULL,
                winner VARCHAR(100) NOT NULL,
                result VARCHAR(20) NOT NULL
                    CHECK (result IN ('Win', 'Draw')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


# =====================================================
# 4. COMMON HELPERS
# =====================================================

def validate_game_data(data):
    if not isinstance(data, dict):
        return None, "Send a JSON object in the request body."

    player_x = data.get("player_x")
    player_o = data.get("player_o")
    winner = data.get("winner")
    result = data.get("result")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (player_x, player_o, winner)
    ):
        return None, "player_x, player_o and winner must be non-empty strings."

    player_x = player_x.strip()
    player_o = player_o.strip()
    winner = winner.strip()

    if any(len(value) > 100 for value in (player_x, player_o, winner)):
        return None, "Player names and winner must be 100 characters or fewer."

    if result not in ("Win", "Draw"):
        return None, "result must be either 'Win' or 'Draw'."

    if result == "Draw" and winner != "Draw":
        return None, "For a draw, winner must be 'Draw'."

    if result == "Win" and winner not in (player_x, player_o):
        return None, "For a win, winner must match player_x or player_o."

    return {
        "player_x": player_x,
        "player_o": player_o,
        "winner": winner,
        "result": result,
    }, None


def database_error_response(action, exc):
    app.logger.exception("%s failed", action)
    # Detailed message is useful during local development.
    return jsonify({
        "status": "error",
        "message": action + " failed",
        "details": str(exc),
    }), 500


# =====================================================
# 5. HOME / SERVER HEALTH
# =====================================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "success",
        "message": "XO Battle Flask backend is running.",
        "api": "/api/test-db",
    }), 200


# =====================================================
# 6. DATABASE TEST
# =====================================================

@app.route("/api/test-db", methods=["GET"])
def test_database():
    try:
        with get_db_connection() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS games (
                    id SERIAL PRIMARY KEY,
                    player_x VARCHAR(100) NOT NULL,
                    player_o VARCHAR(100) NOT NULL,
                    winner VARCHAR(100) NOT NULL,
                    result VARCHAR(20) NOT NULL
                        CHECK (result IN ('Win', 'Draw')),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            db_info = con.execute(
                """
                SELECT
                    current_database() AS database_name,
                    current_schema() AS schema_name
                """
            ).fetchone()

            total = con.execute(
                "SELECT COUNT(*) AS total FROM games"
            ).fetchone()

        return jsonify({
            "status": "success",
            "database": db_info["database_name"],
            "schema": db_info["schema_name"],
            "total_games": total["total"],
        }), 200

    except Exception as exc:
        return database_error_response("Database test", exc)


# =====================================================
# 7. SAVE GAME
# =====================================================

@app.route("/api/save-game", methods=["POST"])
def save_game():
    game_data, error = validate_game_data(request.get_json(silent=True))
    if error:
        return jsonify({"status": "error", "error": error}), 400

    try:
        with get_db_connection() as con:
            game = con.execute(
                """
                INSERT INTO games (player_x, player_o, winner, result)
                VALUES (%s, %s, %s, %s)
                RETURNING *
                """,
                (
                    game_data["player_x"],
                    game_data["player_o"],
                    game_data["winner"],
                    game_data["result"],
                ),
            ).fetchone()

        return jsonify({
            "status": "success",
            "message": "Game saved successfully.",
            "game": game,
        }), 201

    except Exception as exc:
        return database_error_response("Saving game", exc)


# =====================================================
# 8. GET ALL GAMES
# =====================================================

@app.route("/api/games", methods=["GET"])
def get_all_games():
    try:
        with get_db_connection() as con:
            games = con.execute(
                "SELECT * FROM games ORDER BY created_at DESC, id DESC"
            ).fetchall()

        return jsonify({
            "status": "success",
            "total_games": len(games),
            "games": games,
        }), 200

    except Exception as exc:
        return database_error_response("Fetching games", exc)


# =====================================================
# 9. GET ONE GAME
# =====================================================

@app.route("/api/game/<int:game_id>", methods=["GET"])
def get_game(game_id):
    try:
        with get_db_connection() as con:
            game = con.execute(
                "SELECT * FROM games WHERE id = %s",
                (game_id,),
            ).fetchone()

        if game is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({"status": "success", "game": game}), 200

    except Exception as exc:
        return database_error_response("Fetching game", exc)


# =====================================================
# 10. UPDATE GAME
# =====================================================

@app.route("/api/update-game/<int:game_id>", methods=["PUT"])
def update_game(game_id):
    game_data, error = validate_game_data(request.get_json(silent=True))
    if error:
        return jsonify({"status": "error", "error": error}), 400

    try:
        with get_db_connection() as con:
            game = con.execute(
                """
                UPDATE games
                SET player_x = %s,
                    player_o = %s,
                    winner = %s,
                    result = %s
                WHERE id = %s
                RETURNING *
                """,
                (
                    game_data["player_x"],
                    game_data["player_o"],
                    game_data["winner"],
                    game_data["result"],
                    game_id,
                ),
            ).fetchone()

        if game is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Game updated successfully.",
            "game": game,
        }), 200

    except Exception as exc:
        return database_error_response("Updating game", exc)


# =====================================================
# 11. DELETE GAME
# =====================================================

@app.route("/api/delete-game/<int:game_id>", methods=["DELETE"])
def delete_game(game_id):
    try:
        with get_db_connection() as con:
            deleted = con.execute(
                "DELETE FROM games WHERE id = %s RETURNING id",
                (game_id,),
            ).fetchone()

        if deleted is None:
            return jsonify({"status": "error", "error": "Game not found."}), 404

        return jsonify({
            "status": "success",
            "message": "Game deleted successfully.",
            "deleted_id": deleted["id"],
        }), 200

    except Exception as exc:
        return database_error_response("Deleting game", exc)


# =====================================================
# 12. START SERVER
# =====================================================

if __name__ == "__main__":
    print("\nStarting XO Battle Flask backend...")

    # Do not prevent Flask from starting if PostgreSQL is temporarily
    # unavailable. The /api/test-db endpoint will show the DB error.
    try:
        create_table()
        print("PostgreSQL connected. Games table is ready.")
    except Exception as exc:
        print("WARNING: PostgreSQL is not connected yet.")
        print("Database startup check:", str(exc))
        print("Flask will start so you can inspect /api/test-db.")

    print("Flask server: http://127.0.0.1:5000")
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False,
    )
>>>>>>> d6078db3f86ae1d1c8e56cc2e11aa502330ab392
