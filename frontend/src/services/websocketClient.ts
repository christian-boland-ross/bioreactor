const WEBSOCKET_URL =
  import.meta.env.VITE_WEBSOCKET_URL ?? 'ws://localhost:8000/ws'

export function createWebSocket(): WebSocket {
  return new WebSocket(WEBSOCKET_URL)
}