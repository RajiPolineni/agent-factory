const BACKEND_URL = import.meta.env.VITE_BACKEND_URL;

export const createAgent = async (agentData) => {
    try {
        const response = await fetch(`${BACKEND_URL}/api/agents/create`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(agentData),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error("Failed to create agent:", error);
        throw error;
    }
};
