
import os
import logging

from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)

logging.basicConfig(level=logging.INFO)



frontend_urls = os.getenv(
    "FRONTEND_URL", "http://localhost:3000"
)

allowed_origins = [
    url.strip().rstrip("/")
    for url in frontend_urls.split(",")
    if url.strip()
]

# Local development URLs
allowed_origins.extend([
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
])

# Remove duplicate origins
allowed_origins = list(set(allowed_origins))

CORS(
    app,
    resources={
        r"/api/*": {
            "origins": allowed_origins,
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
        }
    },
)



def get_db_connection():

    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=10,
        )

    required_vars = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
    ]

    missing = [
        key for key in required_vars
        if not os.getenv(key)
    ]

    if missing:
        raise RuntimeError(
            "Missing database variables: " + ", ".join(missing)
        )

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        sslmode=os.getenv("DB_SSLMODE", "prefer"),
        row_factory=dict_row,
        connect_timeout=10,
    )



def create_table():

    with get_db_connection() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS games (

                id SERIAL PRIMARY KEY,

                player_x VARCHAR(100) NOT NULL,

                player_o VARCHAR(100) NOT NULL,

                winner VARCHAR(100) NOT NULL,

                result VARCHAR(20) NOT NULL
                    CHECK (result IN ('Win', 'Draw')),

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)




def validate_game_data(data):

    if not isinstance(data, dict):
        return None, "Request body must contain JSON."

    player_x = data.get("player_x")
    player_o = data.get("player_o")
    winner = data.get("winner")
    result = data.get("result")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (player_x, player_o, winner)
    ):
        return None, (
            "player_x, player_o and winner "
            "must be non-empty strings."
        )

    player_x = player_x.strip()
    player_o = player_o.strip()
    winner = winner.strip()

    if any(
        len(value) > 100
        for value in (player_x, player_o, winner)
    ):
        return None, "Names must be 100 characters or fewer."

    if result not in ("Win", "Draw"):
        return None, "Result must be Win or Draw."

    if result == "Draw" and winner != "Draw":
        return None, "Winner must be Draw for a draw game."

    if result == "Win" and winner not in (player_x, player_o):
        return None, "Winner must match one of the players."

    return {
        "player_x": player_x,
        "player_o": player_o,
        "winner": winner,
        "result": result,
    }, None




def database_error_response(action, exc):

    app.logger.exception("%s failed: %s", action, exc)

    return jsonify({
        "status": "error",
        "message": action + " failed",
        "details": str(exc) if app.debug else
            "Check the Render logs and database configuration."
    }), 500




@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "status": "success",
        "message": "XO Battle Flask backend is running.",
        "endpoints": {
            "api": "/api",
            "database_test": "/api/test-db",
            "save_game": "/api/save-game",
            "all_games": "/api/games",
        }
    }), 200




@app.route("/api", methods=["GET"])
def api_home():

    return jsonify({
        "status": "success",
        "message": "XO Battle API is working."
    }), 200




@app.route("/api/test-db", methods=["GET"])
def test_database():

    try:

        create_table()

        with get_db_connection() as con:

            db_info = con.execute("""
                SELECT
                    current_database() AS database_name,
                    current_schema() AS schema_name
            """).fetchone()

            total = con.execute("""
                SELECT COUNT(*) AS total
                FROM games
            """).fetchone()

        return jsonify({
            "status": "success",
            "message": "PostgreSQL connected successfully.",
            "database": db_info["database_name"],
            "schema": db_info["schema_name"],
            "total_games": total["total"]
        }), 200

    except Exception as exc:

        return database_error_response(
            "Database test", exc
        )




@app.route("/api/save-game", methods=["POST"])
def save_game():

    game_data, error = validate_game_data(
        request.get_json(silent=True)
    )

    if error:
        return jsonify({
            "status": "error",
            "error": error
        }), 400

    try:

        create_table()

        with get_db_connection() as con:

            game = con.execute("""
                INSERT INTO games
                (player_x, player_o, winner, result)

                VALUES (%s, %s, %s, %s)

                RETURNING *
            """, (
                game_data["player_x"],
                game_data["player_o"],
                game_data["winner"],
                game_data["result"]
            )).fetchone()

        return jsonify({
            "status": "success",
            "message": "Game saved successfully.",
            "game": game
        }), 201

    except Exception as exc:

        return database_error_response(
            "Saving game", exc
        )



@app.route("/api/games", methods=["GET"])
def get_all_games():

    try:

        create_table()

        with get_db_connection() as con:

            games = con.execute("""
                SELECT *
                FROM games
                ORDER BY created_at DESC, id DESC
            """).fetchall()

        return jsonify({
            "status": "success",
            "total_games": len(games),
            "games": games
        }), 200

    except Exception as exc:

        return database_error_response(
            "Fetching games", exc
        )




@app.route("/api/game/<int:game_id>", methods=["GET"])
def get_game(game_id):

    try:

        with get_db_connection() as con:

            game = con.execute("""
                SELECT *
                FROM games
                WHERE id = %s
            """, (game_id,)).fetchone()

        if game is None:
            return jsonify({
                "status": "error",
                "message": "Game not found."
            }), 404

        return jsonify({
            "status": "success",
            "game": game
        }), 200

    except Exception as exc:

        return database_error_response(
            "Fetching game", exc
        )




@app.route("/api/update-game/<int:game_id>", methods=["PUT"])
def update_game(game_id):

    game_data, error = validate_game_data(
        request.get_json(silent=True)
    )

    if error:
        return jsonify({
            "status": "error",
            "error": error
        }), 400

    try:

        with get_db_connection() as con:

            game = con.execute("""
                UPDATE games

                SET
                    player_x = %s,
                    player_o = %s,
                    winner = %s,
                    result = %s

                WHERE id = %s

                RETURNING *
            """, (
                game_data["player_x"],
                game_data["player_o"],
                game_data["winner"],
                game_data["result"],
                game_id
            )).fetchone()

        if game is None:
            return jsonify({
                "status": "error",
                "message": "Game not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Game updated successfully.",
            "game": game
        }), 200

    except Exception as exc:

        return database_error_response(
            "Updating game", exc
        )




@app.route("/api/delete-game/<int:game_id>", methods=["DELETE"])
def delete_game(game_id):

    try:

        with get_db_connection() as con:

            deleted = con.execute("""
                DELETE FROM games
                WHERE id = %s
                RETURNING id
            """, (game_id,)).fetchone()

        if deleted is None:
            return jsonify({
                "status": "error",
                "message": "Game not found."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Game deleted successfully.",
            "deleted_id": deleted["id"]
        }), 200

    except Exception as exc:

        return database_error_response(
            "Deleting game", exc
        )




if __name__ == "__main__":

    port = int(os.environ.get("PORT", 5000))

    print("Starting XO Battle Flask backend...")

    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
