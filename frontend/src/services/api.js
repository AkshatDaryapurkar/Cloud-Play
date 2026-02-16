/**
 * Cloud Gaming API Service
 * Handles all network requests to the FastAPI backend.
 */

const API_BASE_URL = '/api';

const fetchConfig = () => {
    const token = localStorage.getItem('token');
    return {
        headers: {
            'Content-Type': 'application/json',
            ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        },
    };
};

export const api = {
    // Authentication
    auth: {
        login: async (username, password) => {
            const response = await fetch(`${API_BASE_URL}/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password }),
            });
            if (!response.ok) throw new Error('Login failed');
            const data = await response.json();
            localStorage.setItem('token', data.access_token);
            localStorage.setItem('user', JSON.stringify(data));
            return data;
        },
        register: async (username, email, password) => {
            const response = await fetch(`${API_BASE_URL}/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, email, password }),
            });
            if (!response.ok) throw new Error('Registration failed');
            return response.json();
        },
        getProfile: async () => {
            const response = await fetch(`${API_BASE_URL}/auth/profile`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch profile');
            return response.json();
        },
        logout: () => {
            localStorage.removeItem('token');
            localStorage.removeItem('user');
        },
    },

    // Games Library
    games: {
        list: async (params = {}) => {
            const query = new URLSearchParams(params).toString();
            const response = await fetch(`${API_BASE_URL}/games?${query}`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch games');
            return response.json();
        },
        get: async (id) => {
            const response = await fetch(`${API_BASE_URL}/games/${id}`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch game details');
            return response.json();
        },
        getGenres: async () => {
            const response = await fetch(`${API_BASE_URL}/games/genres`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch genres');
            return response.json();
        }
    },

    // Sessions
    sessions: {
        start: async (gameId, quality = 'high') => {
            const response = await fetch(`${API_BASE_URL}/sessions/start`, {
                method: 'POST',
                ...fetchConfig(),
                body: JSON.stringify({ game_id: gameId, quality }),
            });
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to start session');
            }
            return response.json();
        },
        stop: async (sessionId) => {
            const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/stop`, {
                method: 'POST',
                ...fetchConfig(),
            });
            if (!response.ok) throw new Error('Failed to stop session');
            return response.json();
        },
        getStatus: async (sessionId) => {
            const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/status`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch session status');
            return response.json();
        },
        getStats: async (sessionId) => {
            const response = await fetch(`${API_BASE_URL}/sessions/${sessionId}/stats`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch session stats');
            return response.json();
        },
        getHistory: async () => {
            const response = await fetch(`${API_BASE_URL}/sessions`, fetchConfig());
            if (!response.ok) throw new Error('Failed to fetch session history');
            return response.json();
        }
    },

    // Admin
    admin: {
        getStats: async () => {
            const response = await fetch(`${API_BASE_URL}/admin/stats`, fetchConfig());
            if (!response.ok) throw new Error('Admin stats access denied');
            return response.json();
        }
    }
};
