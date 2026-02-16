/**
 * Cloud Gaming WebSocket Service
 * Handles real-time stream stats and session updates.
 */

export class StreamSocket {
    constructor(sessionId, onMessage, onError) {
        this.sessionId = sessionId;
        this.onMessage = onMessage;
        this.onError = onError;
        this.socket = null;
        this.reconnectAttempts = 0;
        this.maxReconnects = 5;
    }

    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        const url = `${protocol}//${host}/api/sessions/ws/${this.sessionId}`;

        console.log(`[WS] Connecting to ${url}...`);
        this.socket = new WebSocket(url);

        this.socket.onopen = () => {
            console.log('[WS] Connected successfully');
            this.reconnectAttempts = 0;
        };

        this.socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.onMessage(data);
            } catch (err) {
                console.error('[WS] Error parsing message:', err);
            }
        };

        this.socket.onerror = (error) => {
            console.error('[WS] Socket error:', error);
            if (this.onError) this.onError(error);
        };

        this.socket.onclose = (event) => {
            console.log('[WS] Connection closed:', event.code);
            if (!event.wasClean && this.reconnectAttempts < this.maxReconnects) {
                this.reconnect();
            }
        };
    }

    reconnect() {
        this.reconnectAttempts++;
        const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 10000);
        console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})...`);
        setTimeout(() => this.connect(), delay);
    }

    disconnect() {
        if (this.socket) {
            this.socket.close(1000, "Clean closure requested");
            this.socket = null;
        }
    }
}
