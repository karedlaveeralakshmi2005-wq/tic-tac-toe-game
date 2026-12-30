const API_URL = process.env.REACT_APP_API_URL;

// Save completed game
export async function saveGame(playerX, playerO, winner, result) {
    try {
        const response = await fetch(
            `${API_URL}/api/save-game`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    player_x: playerX,
                    player_o: playerO,
                    winner: winner,
                    result: result
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || data.message);
        }

        console.log("Game saved successfully!", data);

        return data;

    } catch (error) {
        console.error("Database error:", error);
        throw error;
    }
}

// Get all game records
export async function getAllGames() {
    const response = await fetch(`${API_URL}/api/games`);

    if (!response.ok) {
        throw new Error("Unable to fetch games");
    }

    return await response.json();
}