
import { useState, useEffect } from "react";
import "./App.css";

// ==========================================
// 1. FLASK BACKEND API URL
// ==========================================

const API_URL = "http://127.0.0.1:5000/api";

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

    for (const condition of winningConditions) {

        const [a, b, c] = condition;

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
// 4. MAIN APP COMPONENT
// ==========================================

function App() {

    // Game states
    const [board, setBoard] = useState(
        Array(9).fill(null)
    );

    const [currentPlayer, setCurrentPlayer] = useState("X");

    const [playerX, setPlayerX] = useState("Player X");

    const [playerO, setPlayerO] = useState("Player O");

    const [winner, setWinner] = useState(null);

    const [gameOver, setGameOver] = useState(false);

    // Database states
    const [history, setHistory] = useState([]);

    const [loading, setLoading] = useState(false);

    const [saving, setSaving] = useState(false);

    // Message states
    const [status, setStatus] = useState("");

    const [error, setError] = useState("");

    // ==========================================
    // 5. FETCH ALL GAME HISTORY
    // ==========================================

    async function getGameHistory() {

        setLoading(true);

        setError("");

        try {

            const response = await fetch(
                `${API_URL}/games`
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Unable to load game history"
                );
            }

            // Important: Flask returns games inside data.games
            setHistory(
                Array.isArray(data.games) ? data.games : []
            );

        } catch (err) {

            setError(
                "Backend connection failed: " + err.message
            );

        } finally {

            setLoading(false);

        }
    }

    // ==========================================
    // 6. LOAD HISTORY WHEN APP OPENS
    // ==========================================

    useEffect(() => {

        getGameHistory();

    }, []);

    // ==========================================
    // 7. SAVE GAME TO POSTGRESQL
    // ==========================================

    async function saveGame(result, winningPlayer) {

        setSaving(true);

        setStatus("Saving game result...");

        setError("");

        const gameData = {

            player_x: playerX.trim(),

            player_o: playerO.trim(),

            winner: winningPlayer,

            result: result

        };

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

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Unable to save game"
                );
            }

            setStatus(
                "Game result saved successfully!"
            );

            // Refresh database history
            await getGameHistory();

        } catch (err) {

            setStatus(
                "Game finished, but saving failed."
            );

            setError(err.message);

        } finally {

            setSaving(false);

        }
    }

    // ==========================================
    // 8. HANDLE SQUARE CLICK
    // ==========================================

    async function handleSquareClick(index) {

        if (
            board[index] !== null ||
            gameOver ||
            saving
        ) {
            return;
        }

        if (
            !playerX.trim() ||
            !playerO.trim()
        ) {

            setStatus(
                "Enter both player names first."
            );

            return;
        }

        // Create new board
        const newBoard = [...board];

        newBoard[index] = currentPlayer;

        setBoard(newBoard);

        // Check winner
        const gameWinner = calculateWinner(newBoard);

        if (gameWinner) {

            const winningPlayer =
                gameWinner === "X"
                    ? playerX.trim()
                    : playerO.trim();

            setWinner(winningPlayer);

            setGameOver(true);

            setStatus(
                `${winningPlayer} wins!`
            );

            await saveGame("Win", winningPlayer);

            return;
        }

        // Check draw
        if (
            newBoard.every(
                square => square !== null
            )
        ) {

            setWinner("Draw");

            setGameOver(true);

            setStatus(
                "The game is a draw!"
            );

            await saveGame("Draw", "Draw");

            return;
        }

        // Change player
        setCurrentPlayer(
            currentPlayer === "X" ? "O" : "X"
        );
    }

    // ==========================================
    // 9. RESTART GAME
    // ==========================================

    function restartGame() {

        if (saving) return;

        setBoard(
            Array(9).fill(null)
        );

        setCurrentPlayer("X");

        setWinner(null);

        setGameOver(false);

        setStatus("");

        setError("");
    }

    // ==========================================
    // 10. DELETE GAME FROM DATABASE
    // ==========================================

    async function deleteGame(id) {

        const confirmed = window.confirm(
            "Are you sure you want to delete this game?"
        );

        if (!confirmed) return;

        setError("");

        try {

            const response = await fetch(
                `${API_URL}/delete-game/${id}`,
                {
                    method: "DELETE"
                }
            );

            const data = await response.json();

            if (!response.ok) {

                throw new Error(
                    data.error || "Unable to delete game"
                );
            }

            setStatus(
                data.message || "Game deleted successfully!"
            );

            await getGameHistory();

        } catch (err) {

            setError(err.message);

        }
    }

    // ==========================================
    // 11. RETURN UI
    // ==========================================

    return (

        <div className="app">

            {/* Header */}

            <header className="header">

                <h1>TIC-TAC-TOE</h1>
                <h1><span className="highlight">BATTLE</span></h1>

                <p>Challenge Your Friend!</p>

            </header>

            <main className="container">

                {/* Player Names */}

                <section className="player-section">

                    <div>

                        <label>Player X</label>

                        <input
                            type="text"
                            value={playerX}
                            maxLength={100}
                            onChange={(e) =>
                                setPlayerX(e.target.value)
                            }
                            disabled={board.some(Boolean)}
                            placeholder="Enter Player X name"
                        />

                    </div>

                    <div>

                        <label>Player O</label>

                        <input
                            type="text"
                            value={playerO}
                            maxLength={100}
                            onChange={(e) =>
                                setPlayerO(e.target.value)
                            }
                            disabled={board.some(Boolean)}
                            placeholder="Enter Player O name"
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

                            : `${currentPlayer === "X"
                                ? playerX
                                : playerO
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
                                                >
                                                    Delete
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






















 
