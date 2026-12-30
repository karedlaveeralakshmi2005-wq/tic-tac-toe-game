
import { useState, useEffect, useRef, useCallback } from "react";
import "./App.css";

// ==========================================
// 1. FLASK BACKEND API URL
// ==========================================

const configuredApiUrl =
    process.env.REACT_APP_API_URL ||
    "https://tic-tac-toe-game-o57f.onrender.com/api";

const cleanApiUrl = configuredApiUrl.replace(/\/+$/, "");

const API_URL = /\/api$/i.test(cleanApiUrl)
    ? cleanApiUrl
    : `${cleanApiUrl}/api`;

// ==========================================
// 2. WINNING COMBINATIONS
// ==========================================

const winningConditions = [
    [0, 1, 2],
    [3, 4, 5],
    [6, 7, 8],
    [0, 3, 6],
    [1, 4, 7],
    [2, 5, 8],
    [0, 4, 8],
    [2, 4, 6]
];

// ==========================================
// 3. CHECK WINNER
// ==========================================

function calculateWinner(board) {
    for (const [a, b, c] of winningConditions) {
        if (
            board[a] &&
            board[a] === board[b] &&
            board[a] === board[c]
        ) {
            return board[a];
        }
    }

    return null;
}

// ==========================================
// 4. HANDLE API RESPONSES
// ==========================================

async function handleApiResponse(response) {
    const responseText = await response.text();

    let data = {};

    try {
        data = responseText ? JSON.parse(responseText) : {};
    } catch {
        throw new Error(
            `Invalid server response. HTTP status: ${response.status}`
        );
    }

    if (!response.ok) {
        throw new Error(
            data.error ||
            data.message ||
            `Request failed. HTTP status: ${response.status}`
        );
    }

    return data;
}

// ==========================================
// 5. MAIN APP COMPONENT
// ==========================================

function App() {

    // Game states
    const [board, setBoard] = useState(Array(9).fill(null));
    const [currentPlayer, setCurrentPlayer] = useState("X");

    // Players enter their names manually
    const [playerX, setPlayerX] = useState("");
    const [playerO, setPlayerO] = useState("");

    const [winner, setWinner] = useState(null);
    const [gameOver, setGameOver] = useState(false);

    // Database states
    const [history, setHistory] = useState([]);
    const [loading, setLoading] = useState(false);
    const [saving, setSaving] = useState(false);
    const [deletingId, setDeletingId] = useState(null);

    // Message states
    const [status, setStatus] = useState("");
    const [error, setError] = useState("");

    // Prevent duplicate game submissions
    const gameFinishedRef = useRef(false);

    // Keep failed game data for retry
    const [retryGame, setRetryGame] = useState(null);

    // ==========================================
    // 6. FETCH GAME HISTORY
    // ==========================================

    const getGameHistory = useCallback(async () => {
        setLoading(true);
        setError("");

        try {
            const response = await fetch(`${API_URL}/games`);

            const data = await handleApiResponse(response);

            if (!Array.isArray(data.games)) {
                throw new Error("Invalid game history response.");
            }

            setHistory(data.games);

        } catch (err) {
            setError(
                "Unable to load game history: " + err.message
            );

        } finally {
            setLoading(false);
        }
    }, []);

    // ==========================================
    // 7. LOAD HISTORY WHEN APP OPENS
    // ==========================================

    useEffect(() => {
        getGameHistory();
    }, [getGameHistory]);

    // ==========================================
    // 8. SAVE GAME TO POSTGRESQL
    // ==========================================

    async function saveGame(gameData) {
        if (saving) return;

        setSaving(true);
        setStatus("Saving game result...");
        setError("");

        try {
            const response = await fetch(
                `${API_URL}/save-game`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(gameData)
                }
            );

            const data = await handleApiResponse(response);

            setStatus(
                data.message || "Game result saved successfully!"
            );

            setRetryGame(null);

            await getGameHistory();

        } catch (err) {
            setStatus("Game finished, but saving failed.");
            setError(err.message);

            // Keep data so the player can retry
            setRetryGame(gameData);

        } finally {
            setSaving(false);
        }
    }

    // ==========================================
    // 9. RETRY FAILED GAME SAVE
    // ==========================================

    async function retrySaveGame() {
        if (!retryGame || saving) return;

        await saveGame(retryGame);
    }

    // ==========================================
    // 10. HANDLE SQUARE CLICK
    // ==========================================

    async function handleSquareClick(index) {

        if (
            board[index] !== null ||
            gameOver ||
            saving ||
            gameFinishedRef.current
        ) {
            return;
        }

        // Read manually entered player names
        const nameX = playerX.trim();
        const nameO = playerO.trim();

        // Validate player names
        if (!nameX || !nameO) {
            setStatus(
                "Please enter both player names before playing."
            );
            return;
        }

        if (nameX.toLowerCase() === nameO.toLowerCase()) {
            setStatus(
                "Please enter different names for both players."
            );
            return;
        }

        setStatus("");
        setError("");

        // Update board
        const newBoard = [...board];
        newBoard[index] = currentPlayer;

        setBoard(newBoard);

        // Check winner
        const gameWinner = calculateWinner(newBoard);

        if (gameWinner) {

            const winningPlayer =
                gameWinner === "X" ? nameX : nameO;

            setWinner(winningPlayer);
            setGameOver(true);

            gameFinishedRef.current = true;

            setStatus(`${winningPlayer} wins!`);

            const gameData = {
                player_x: nameX,
                player_o: nameO,
                winner: winningPlayer,
                result: "Win"
            };

            await saveGame(gameData);
            return;
        }

        // Check draw
        const isDraw = newBoard.every(
            square => square !== null
        );

        if (isDraw) {

            setWinner("Draw");
            setGameOver(true);

            gameFinishedRef.current = true;

            setStatus("The game is a draw!");

            const gameData = {
                player_x: nameX,
                player_o: nameO,
                winner: "Draw",
                result: "Draw"
            };

            await saveGame(gameData);
            return;
        }

        // Switch player
        setCurrentPlayer(
            currentPlayer === "X" ? "O" : "X"
        );
    }

    // ==========================================
    // 11. RESTART GAME
    // ==========================================

    function restartGame() {

        if (saving) return;

        // Do not lose an unsaved game
        if (retryGame) {
            setStatus(
                "Please retry saving the previous game before starting a new game."
            );
            return;
        }

        setBoard(Array(9).fill(null));
        setCurrentPlayer("X");

        setWinner(null);
        setGameOver(false);

        setStatus("");
        setError("");

        // Allow the next game to be saved
        gameFinishedRef.current = false;

        // Player names remain available for the next game
    }

    // ==========================================
    // 12. DELETE GAME FROM DATABASE
    // ==========================================

    async function deleteGame(id) {

        const confirmed = window.confirm(
            "Are you sure you want to delete this game?"
        );

        if (!confirmed) return;

        setDeletingId(id);
        setError("");
        setStatus("");

        try {
            const response = await fetch(
                `${API_URL}/delete-game/${id}`,
                {
                    method: "DELETE"
                }
            );

            const data = await handleApiResponse(response);

            setStatus(
                data.message || "Game deleted successfully!"
            );

            await getGameHistory();

        } catch (err) {
            setError(
                "Unable to delete game: " + err.message
            );

        } finally {
            setDeletingId(null);
        }
    }

    // ==========================================
    // 13. RETURN UI
    // ==========================================

    return (
        <div className="app">

            {/* Header */}

            <header className="header">
                <h1>
                    TIC-TAC-TOE{" "}
                    <span className="highlight">BATTLE</span>
                </h1>

                <p>Challenge Your Friend!</p>
            </header>

            <main className="container">

                {/* Player Names */}

                <section className="player-section">

                    <div>
                        <label htmlFor="playerX">
                            Player X Name
                        </label>

                        <input
                            id="playerX"
                            type="text"
                            value={playerX}
                            maxLength={100}
                            onChange={(e) =>
                                setPlayerX(e.target.value)
                            }
                            disabled={
                                board.some(Boolean) || gameOver
                            }
                            placeholder="Enter first player's name"
                        />
                    </div>

                    <div>
                        <label htmlFor="playerO">
                            Player O Name
                        </label>

                        <input
                            id="playerO"
                            type="text"
                            value={playerO}
                            maxLength={100}
                            onChange={(e) =>
                                setPlayerO(e.target.value)
                            }
                            disabled={
                                board.some(Boolean) || gameOver
                            }
                            placeholder="Enter second player's name"
                        />
                    </div>

                </section>

                {/* Game Section */}

                <section className="game-section">

                    <h2>
                        {winner
                            ? winner === "Draw"
                                ? "It's a Draw!"
                                : `${winner} Wins!`
                            : `${
                                currentPlayer === "X"
                                    ? playerX.trim() || "Player X"
                                    : playerO.trim() || "Player O"
                            }'s Turn`
                        }
                    </h2>

                    {/* Game Board */}

                    <div className="board">

                        {board.map((square, index) => (
                            <button
                                key={index}
                                className={`square ${square || ""}`}
                                onClick={() =>
                                    handleSquareClick(index)
                                }
                                disabled={
                                    gameOver ||
                                    square !== null ||
                                    saving
                                }
                            >
                                {square}
                            </button>
                        ))}

                    </div>

                    {/* Game Actions */}

                    <div className="game-actions">

                        <button
                            className="restart-btn"
                            onClick={restartGame}
                            disabled={saving}
                        >
                            New Game
                        </button>

                        {retryGame && (
                            <button
                                className="restart-btn"
                                onClick={retrySaveGame}
                                disabled={saving}
                            >
                                {saving ? "Saving..." : "Retry Save"}
                            </button>
                        )}

                    </div>

                    {/* Status Message */}

                    {status && (
                        <p className="status">
                            {status}
                        </p>
                    )}

                    {/* Error Message */}

                    {error && (
                        <p className="error">
                            {error}
                        </p>
                    )}

                </section>

                {/* Game History */}

                <section className="history-section">

                    <div className="history-heading">

                        <h2>Game History</h2>

                        <button
                            onClick={getGameHistory}
                            disabled={loading}
                        >
                            {loading ? "Loading..." : "Refresh"}
                        </button>

                    </div>

                    {loading ? (

                        <p className="empty">
                            Loading game records...
                        </p>

                    ) : history.length === 0 ? (

                        <p className="empty">
                            No game records available.
                        </p>

                    ) : (

                        <div className="table-container">

                            <table>

                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Player X</th>
                                        <th>Player O</th>
                                        <th>Winner</th>
                                        <th>Result</th>
                                        <th>Action</th>
                                    </tr>
                                </thead>

                                <tbody>

                                    {history.map((game) => (
                                        <tr key={game.id}>

                                            <td>{game.id}</td>
                                            <td>{game.player_x}</td>
                                            <td>{game.player_o}</td>
                                            <td>{game.winner}</td>
                                            <td>{game.result}</td>

                                            <td>
                                                <button
                                                    className="delete-btn"
                                                    onClick={() =>
                                                        deleteGame(game.id)
                                                    }
                                                    disabled={
                                                        deletingId === game.id
                                                    }
                                                >
                                                    {deletingId === game.id
                                                        ? "Deleting..."
                                                        : "Delete"
                                                    }
                                                </button>
                                            </td>

                                        </tr>
                                    ))}

                                </tbody>

                            </table>

                        </div>

                    )}

                </section>

            </main>

            {/* Footer */}

            <footer>
                <p>
                    XO Battle | React + Python Flask + PostgreSQL
                </p>
            </footer>

        </div>
    );
}

export default App;
