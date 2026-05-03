import { io, Socket } from 'socket.io-client';
import type { StreamingChunk } from '@/types';
import { useUserStore } from '@/stores/userStore';

interface WebSocketHandlers {
  onChunk?: (chunk: string) => void;
  onReasoning?: (step: string) => void;
  onMCPCall?: (tool: string, query: string) => void;
  onDone?: () => void;
  onError?: (error: string) => void;
}

class WebSocketClient {
  private socket: Socket | null = null;
  private handlers: WebSocketHandlers = {};

  connect(handlers: WebSocketHandlers = {}) {
    this.handlers = handlers;
    const token = useUserStore.getState().token;

    this.socket = io('http://localhost:8000', {
      path: '/ws/chat',
      query: { token },
      transports: ['websocket'],
    });

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
    });

    this.socket.on('disconnect', () => {
      console.log('WebSocket disconnected');
    });

    this.socket.on('message', (data: StreamingChunk) => {
      this.handleMessage(data);
    });

    this.socket.on('error', (error) => {
      console.error('WebSocket error:', error);
      this.handlers.onError?.(error.message || 'WebSocket error');
    });
  }

  private handleMessage(data: StreamingChunk) {
    switch (data.type) {
      case 'chunk':
        if (data.content) {
          this.handlers.onChunk?.(data.content);
        }
        break;
      case 'reasoning':
        if (data.content) {
          this.handlers.onReasoning?.(data.content);
        }
        break;
      case 'mcp_tool_call':
        if (data.tool && data.query) {
          this.handlers.onMCPCall?.(data.tool, data.query);
        }
        break;
      case 'done':
        this.handlers.onDone?.();
        break;
    }
  }

  sendMessage(content: string, options?: {
    mode?: string;
    model?: string;
    conversationId?: string;
  }) {
    if (!this.socket) {
      console.error('WebSocket not connected');
      return;
    }

    this.socket.emit('message', {
      content,
      ...options,
    });
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
    }
  }

  isConnected(): boolean {
    return this.socket?.connected || false;
  }
}

export const wsClient = new WebSocketClient();
