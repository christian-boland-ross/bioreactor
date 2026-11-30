const WEBSOCKET_URL = 'ws://localhost:8000/ws'

let socket: WebSocket | null = null

export function getWebSocket(): WebSocket {
  if (!socket || socket.readyState === WebSocket.CLOSED) {
    socket = new WebSocket(WEBSOCKET_URL)
  }

  return socket
}