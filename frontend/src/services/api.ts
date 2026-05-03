import type {
  User,
  LoginRequest,
  TokenResponse,
  KnowledgeBase,
  Document,
  MCPServer,
  Creation,
  ModelConfig,
  Chat,
  Message,
  ChatMode,
} from '@/types';
import { useUserStore } from '@/stores/userStore';

const API_BASE_URL = '/api/v1';

function handleAuthError(response: Response) {
  if (response.status === 401 || response.status === 403) {
    useUserStore.getState().logout();
    setTimeout(() => {
      window.location.href = '/login?expired=1';
    }, 100);
    throw new AuthError('令牌已失效，请重新登录');
  }
}

class AuthError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'AuthError';
  }
}

/**
 * 通用 SSE 流解析函数
 * 按行分割处理，避免正则解析 JSON 时因内容中的特殊字符导致截断或重复
 */
async function parseSSEStream<T>(
  reader: ReadableStreamDefaultReader<Uint8Array>,
  onMessage: (data: T) => void
): Promise<void> {
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // 按行分割处理 SSE 数据
    const lines = buffer.split('\n');
    // 保留最后一行（可能不完整）
    buffer = lines.pop() || '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith('data:')) {
        const jsonStr = trimmed.slice(5).trim();
        if (jsonStr === '[DONE]') continue;
        try {
          onMessage(JSON.parse(jsonStr));
        } catch { /* ignore invalid json */ }
      }
    }
  }

  // 处理剩余的 buffer
  if (buffer.trim()) {
    const lines = buffer.split('\n');
    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith('data:')) {
        const jsonStr = trimmed.slice(5).trim();
        if (jsonStr === '[DONE]') continue;
        try {
          onMessage(JSON.parse(jsonStr));
        } catch { /* ignore invalid json */ }
      }
    }
  }
}

class ApiClient {
  private getAuthHeader(): Record<string, string> {
    const headers: Record<string, string> = {};
    const token = useUserStore.getState().token;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  }

  private getHeaders(): Record<string, string> {
    return {
      'Content-Type': 'application/json',
      ...this.getAuthHeader(),
    };
  }

  private async request<T>(
    url: string,
    options: RequestInit = {}
  ): Promise<T> {
    const response = await fetch(`${API_BASE_URL}${url}`, {
      ...options,
      headers: {
        ...this.getHeaders(),
        ...options.headers,
      },
    });

    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();

    // Backend uses { code: 200, message: "...", data: {...} } pattern
    // Check for error code even on HTTP 200
    if (result && typeof result === 'object' && 'code' in result && result.code !== 200) {
      const errorMsg = result.message || result.detail || `Error code: ${result.code}`;
      throw new Error(errorMsg);
    }

    if (result && typeof result === 'object' && 'data' in result) {
      return result.data as T;
    }
    return result as T;
  }

  async requestRaw(url: string, options: RequestInit = {}): Promise<Response> {
    const response = await fetch(`${API_BASE_URL}${url}`, {
      ...options,
      headers: {
        ...this.getHeaders(),
        ...options.headers,
      },
    });
    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }
    return response;
  }

  async requestFormData(url: string, formData: FormData): Promise<Response> {
    const headers: Record<string, string> = {};
    const token = useUserStore.getState().token;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}${url}`, {
      method: 'POST',
      headers,
      body: formData,
    });
    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }
    return response;
  }

  // ========== Auth ==========
  async login(data: LoginRequest): Promise<TokenResponse> {
    return this.request<TokenResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async register(data: { email: string; username: string; password: string }): Promise<User> {
    return this.request<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getCurrentUser(): Promise<User> {
    return this.request<User>('/auth/me');
  }

  // ========== Users ==========
  async getUsers(params?: { skip?: number; limit?: number }): Promise<User[]> {
    const query = params ? `?skip=${params.skip || 0}&limit=${params.limit || 10}` : '';
    return this.request<User[]>(`/users${query}`);
  }

  // ========== Chat (SSE Stream) ==========
  async streamChat(
    data: {
      query: string;
      mode: ChatMode;
      user_id?: string;
      thread_id?: string;
      chat_id?: number;
      knowledge_base_id?: number;
    },
    onMessage: (data: { type: string; content?: string; chat_id?: number; message_id?: number }) => void
  ): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/chat/stream-chat`, {
      method: 'POST',
      headers: {
        ...this.getHeaders(),
        'Accept': 'text/event-stream',
        'Cache-Control': 'no-cache',
      },
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) return;

    await parseSSEStream(reader, onMessage);
  }

  // ========== Chat History ==========
  async getChats(params?: { skip?: number; limit?: number; includeArchived?: boolean }): Promise<Chat[]> {
    const searchParams = new URLSearchParams();
    if (params?.skip !== undefined) searchParams.append('skip', String(params.skip));
    if (params?.limit !== undefined) searchParams.append('limit', String(params.limit));
    if (params?.includeArchived !== undefined) searchParams.append('include_archived', String(params.includeArchived));
    
    const query = searchParams.toString() ? `?${searchParams.toString()}` : '';
    return this.request<Chat[]>(`/chat-history/chats${query}`);
  }

  async getChat(chatId: number): Promise<{ chat: Chat; messages: Message[] }> {
    const response = await this.request<any>(`/chat-history/chats/${chatId}`);
    // 后端返回的数据结构是 ChatDetailResponse，包含 messages 字段
    const chatData = response || {};
    
    // 提取聊天基本信息
    const chat: Chat = {
      id: chatData.id,
      title: chatData.title || '新对话',
      mode: chatData.mode || 'fast',
      modelName: chatData.model_name,
      knowledgeBaseId: chatData.knowledge_base_id,
      isPinned: chatData.is_pinned || false,
      isArchived: chatData.is_archived || false,
      messageCount: chatData.message_count || 0,
      promptTokens: chatData.prompt_tokens || 0,
      completionTokens: chatData.completion_tokens || 0,
      createdAt: chatData.created_at || '',
      updatedAt: chatData.updated_at || '',
    };
    
    // 提取消息列表
    const messages: Message[] = (chatData.messages || []).map((msg: any) => ({
      id: msg.id,
      chatId: msg.chat_id,
      role: msg.role,
      content: msg.content,
      attachments: msg.attachments,
      promptTokens: msg.prompt_tokens,
      completionTokens: msg.completion_tokens,
      finishReason: msg.finish_reason,
      reasoningSteps: msg.reasoning_steps,
      mcpToolCalls: msg.mcp_tool_calls,
      citations: msg.citations,
      createdAt: msg.created_at,
      updatedAt: msg.updated_at,
    }));
    
    return { chat, messages };
  }

  async createChat(data: { title?: string; mode: ChatMode; modelName?: string; knowledgeBaseId?: number }): Promise<Chat> {
    return this.request<Chat>('/chat-history/chats', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateChat(chatId: number, data: { title?: string; isPinned?: boolean; isArchived?: boolean; modelName?: string }): Promise<Chat> {
    return this.request<Chat>(`/chat-history/chats/${chatId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteChat(chatId: number): Promise<void> {
    return this.request<void>(`/chat-history/chats/${chatId}`, {
      method: 'DELETE',
    });
  }

  async getMessages(chatId: number): Promise<Message[]> {
    return this.request<Message[]>(`/chat-history/chats/${chatId}/messages`);
  }

  async deleteChats(chatIds: number[]): Promise<{ deletedCount: number }> {
    const searchParams = new URLSearchParams();
    chatIds.forEach(id => searchParams.append('chat_ids', String(id)));
    
    return this.request<{ deletedCount: number }>(`/chat-history/chats?${searchParams.toString()}`, {
      method: 'DELETE',
    });
  }

  async archiveAllChats(): Promise<{ archivedCount: number }> {
    return this.request<{ archivedCount: number }>('/chat-history/chats/archive-all', {
      method: 'POST',
    });
  }

  // ========== Multimodal Chat (FormData SSE Stream) ==========
  async streamMultimodal(
    data: {
      type: 'image' | 'video' | 'document';
      query: string;
      user_id?: string;
      thread_id?: string;
      file: File;
    },
    onMessage: (data: { type: string; content?: string }) => void
  ): Promise<void> {
    const formData = new FormData();
    formData.append('type', data.type);
    formData.append('query', data.query);
    formData.append('user_id', data.user_id || 'default_user');
    formData.append('thread_id', data.thread_id || 'default_thread');
    formData.append('file', data.file);

    const response = await fetch(`${API_BASE_URL}/multimodal/stream-multimodal`, {
      method: 'POST',
      headers: {
        ...this.getAuthHeader(),
        'Accept': 'text/event-stream',
        'Cache-Control': 'no-cache',
      },
      body: formData,
    });

    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) return;

    await parseSSEStream(reader, onMessage);
  }

  // ========== Knowledge Bases ==========
  async getKnowledgeBases(): Promise<KnowledgeBase[]> {
    const result = await this.request<any>('/knowledge/bases');
    let kbList: any[] = [];
    if (result && result.knowledge_bases) {
      kbList = result.knowledge_bases;
    } else if (Array.isArray(result)) {
      kbList = result;
    }
    return kbList.map((kb: any) => ({
      id: kb.id,
      name: kb.name,
      description: kb.description,
      documentCount: kb.document_count || 0,
      isPublic: kb.is_public,
      createdAt: kb.created_at || '',
      updatedAt: kb.updated_at || '',
    }));
  }

  async createKnowledgeBase(data: {
    name: string;
    description?: string;
    isPublic?: boolean;
  }): Promise<KnowledgeBase> {
    return this.request<KnowledgeBase>('/knowledge/bases', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async updateKnowledgeBase(kbId: number, data: {
    name?: string;
    description?: string;
    isPublic?: boolean;
  }): Promise<KnowledgeBase> {
    return this.request<KnowledgeBase>(`/knowledge/bases/${kbId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async deleteKnowledgeBase(kbId: number): Promise<void> {
    return this.request<void>(`/knowledge/bases/${kbId}`, {
      method: 'DELETE',
    });
  }

  async getKnowledgeBaseDetail(kbId: number): Promise<any> {
    return this.request<any>(`/knowledge/bases/${kbId}`);
  }

  // Document Management
  async getKnowledgeBaseDocuments(kbId: number): Promise<Document[]> {
    const result = await this.request<any>(`/knowledge/documents?knowledge_base_id=${kbId}`);
    if (result && result.documents) {
      return result.documents.map((doc: any) => ({
        id: doc.id,
        knowledgeBaseId: kbId,
        filename: doc.filename,
        originalFilename: doc.original_filename || doc.filename,
        fileSize: doc.file_size || 0,
        fileType: doc.file_type || '',
        fileUrl: doc.file_url,
        chunkCount: doc.chunk_count || 0,
        isProcessed: doc.is_processed,
        processingStatus: doc.processing_status || '',
        splitStrategy: doc.split_strategy,
        createdAt: doc.created_at || '',
      }));
    }
    if (Array.isArray(result)) {
      return result.map((doc: any) => ({
        id: doc.id,
        filename: doc.filename,
        originalFilename: doc.original_filename || doc.filename,
        fileSize: doc.file_size || 0,
        fileType: doc.file_type || '',
        fileUrl: doc.file_url,
        chunkCount: doc.chunk_count || 0,
        isProcessed: doc.is_processed,
        processingStatus: doc.processing_status || '',
        splitStrategy: doc.split_strategy,
        createdAt: doc.created_at || '',
      }));
    }
    return [];
  }

  async uploadDocument(kbId: number, file: File, splitConfig?: {
    split_strategy?: string;
    chunk_size?: number;
    chunk_overlap?: number;
  }): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('knowledge_base_id', String(kbId));
    if (splitConfig) {
      if (splitConfig.split_strategy) formData.append('split_strategy', splitConfig.split_strategy);
      if (splitConfig.chunk_size) formData.append('chunk_size', String(splitConfig.chunk_size));
      if (splitConfig.chunk_overlap) formData.append('chunk_overlap', String(splitConfig.chunk_overlap));
    }

    const headers: Record<string, string> = {};
    const token = useUserStore.getState().token;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}/knowledge/documents/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });
    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }

    const result = await response.json();
    if (result && typeof result === 'object' && 'data' in result) {
      return result.data;
    }
    return result;
  }

  async deleteDocument(docId: number): Promise<void> {
    return this.request<void>(`/knowledge/documents/${docId}`, {
      method: 'DELETE',
    });
  }

  async reprocessDocument(docId: number): Promise<any> {
    return this.request<any>(`/knowledge/documents/${docId}/reprocess`, {
      method: 'POST',
    });
  }

  async getDocumentDetail(docId: number): Promise<any> {
    return this.request<any>(`/knowledge/documents/${docId}`);
  }

  async previewSplit(file: File): Promise<any> {
    const formData = new FormData();
    formData.append('file', file);

    const headers: Record<string, string> = {};
    const token = useUserStore.getState().token;
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}/knowledge/documents/preview-split`, {
      method: 'POST',
      headers,
      body: formData,
    });
    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }
    const result = await response.json();
    if (result && typeof result === 'object' && 'data' in result) {
      return result.data;
    }
    return result;
  }

  // Vector Search
  async vectorSearch(kbId: number, query: string, topK: number = 5): Promise<any> {
    return this.request<any>('/knowledge/search', {
      method: 'POST',
      body: JSON.stringify({ knowledge_base_id: kbId, query, top_k: topK }),
    });
  }

  // Knowledge Chat (SSE Stream)
  async knowledgeChat(
    data: {
      knowledge_base_id: number;
      query: string;
      top_k?: number;
      temperature?: number;
    },
    onMessage: (data: { type: string; content?: string; sources?: any[] }) => void
  ): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/knowledge/chat`, {
      method: 'POST',
      headers: this.getHeaders(),
      body: JSON.stringify(data),
    });

    if (!response.ok) {
      handleAuthError(response);
      const error = await response.json().catch(() => ({ message: 'Unknown error' }));
      throw new Error(error.message || error.detail || `HTTP ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) return;

    await parseSSEStream(reader, onMessage);
  }

  // Debug
  async getVectorStoreStatus(kbId: string): Promise<any> {
    return this.request<any>(`/knowledge/debug/vector-store/${kbId}`);
  }

  // ========== MCP ==========
  async getMCPServers(): Promise<MCPServer[]> {
    const result = await this.request<any>('/mcp/list');
    let serverList: any[] = [];
    if (result && result.servers) {
      serverList = result.servers;
    } else if (Array.isArray(result)) {
      serverList = result;
    }
    return serverList.map((s: any) => ({
      id: String(s.id ?? s.server_name),
      serverName: s.server_name,
      serverType: (s.transport || 'http') as MCPServer['serverType'],
      config: {
        url: s.url,
      },
      isEnabled: !!s.is_active,
      createdAt: s.created_at || '',
      updatedAt: s.updated_at || '',
    }));
  }

  async saveMCPServer(data: {
    server_name: string;
    transport: 'http' | 'sse' | 'stdio';
    url?: string;
    api_key?: string;
    extra_headers?: Record<string, string>;
  }): Promise<MCPServer> {
    return this.request<MCPServer>('/mcp/save', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async deleteMCPServer(serverName: string): Promise<void> {
    return this.request<void>(`/mcp/delete?server_name=${encodeURIComponent(serverName)}`, {
      method: 'DELETE',
    });
  }

  async toggleMCPServer(serverName: string): Promise<MCPServer> {
    const result = await this.request<any>(`/mcp/toggle/${encodeURIComponent(serverName)}`, {
      method: 'PUT',
    });
    if (result && result.data) {
      const s = result.data;
      return {
        id: String(s.id || s.server_name),
        serverName: s.server_name,
        serverType: (s.transport || 'http') as MCPServer['serverType'],
        config: {},
        isEnabled: !!s.is_active,
        createdAt: s.created_at || '',
        updatedAt: s.updated_at || '',
      };
    }
    return {
      id: String(result?.server_name || serverName),
      serverName: result?.server_name || serverName,
      serverType: (result?.transport || 'http') as MCPServer['serverType'],
      config: {},
      isEnabled: !!result?.is_active,
      createdAt: result?.created_at || '',
      updatedAt: result?.updated_at || '',
    };
  }

  async validateMCPServer(data: {
    server_name: string;
    transport: string;
    url: string;
    api_key?: string;
    extra_headers?: Record<string, string>;
  }): Promise<any> {
    return this.request<any>('/mcp/validate', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async runMCPAgent(query: string): Promise<any> {
    return this.request<any>('/mcp/agent/run', {
      method: 'POST',
      body: JSON.stringify({ user_query: query }),
    });
  }

  // ========== Creation ==========
  async generateQwenImage(data: {
    prompt: string;
    negative_prompt?: string;
    n?: number;
    size?: string;
  }): Promise<{ urls: string[] }> {
    return this.request<{ urls: string[] }>('/creation/qwen-image', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async generateWanImage(data: {
    prompt: string;
    negative_prompt?: string;
    n?: number;
    size?: string;
  }): Promise<{ urls: string[] }> {
    return this.request<{ urls: string[] }>('/creation/wan-image', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async generateWanVideo(data: {
    prompt: string;
    negative_prompt?: string;
    duration?: string;
    size?: string;
    camera_motion?: string;
    audio_url?: string;
  }): Promise<{ url: string }> {
    return this.request<{ url: string }>('/creation/wan-video', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async generateTTS(data: {
    text: string;
    voice?: string;
  }): Promise<{ url: string }> {
    return this.request<{ url: string }>('/creation/qwen-tts', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getCreations(): Promise<Creation[]> {
    return this.request<Creation[]>('/creation');
  }

  // ========== Config ==========
  async getModelConfig(): Promise<ModelConfig> {
    return this.request<ModelConfig>('/config/model');
  }

  async updateModelConfig(data: Partial<ModelConfig>): Promise<ModelConfig> {
    return this.request<ModelConfig>('/config/model', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getSearchConfig(): Promise<any> {
    return this.request<any>('/config/search');
  }

  async updateSearchConfig(data: any): Promise<any> {
    return this.request<any>('/config/search', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getMultimodalConfig(): Promise<any> {
    return this.request<any>('/config/multimodal');
  }

  async updateMultimodalConfig(data: any): Promise<any> {
    return this.request<any>('/config/multimodal', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getEmbeddingConfig(): Promise<any> {
    return this.request<any>('/config/embedding');
  }

  async updateEmbeddingConfig(data: any): Promise<any> {
    return this.request<any>('/config/embedding', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getEmailConfig(): Promise<any> {
    return this.request<any>('/config/email');
  }

  async updateEmailConfig(data: any): Promise<any> {
    return this.request<any>('/config/email', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getAIAdvancedConfig(): Promise<any> {
    return this.request<any>('/config/ai_advanced');
  }

  async updateAIAdvancedConfig(data: any): Promise<any> {
    return this.request<any>('/config/ai_advanced', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getDatabaseConfig(): Promise<any> {
    return this.request<any>('/config/database');
  }

  async updateDatabaseConfig(data: any): Promise<any> {
    return this.request<any>('/config/database', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getRedisConfig(): Promise<any> {
    return this.request<any>('/config/redis');
  }

  async updateRedisConfig(data: any): Promise<any> {
    return this.request<any>('/config/redis', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getRateLimitConfig(): Promise<any> {
    return this.request<any>('/config/rate_limit');
  }

  async updateRateLimitConfig(data: any): Promise<any> {
    return this.request<any>('/config/rate_limit', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getOSSConfig(): Promise<any> {
    return this.request<any>('/config/oss');
  }

  async updateOSSConfig(data: any): Promise<any> {
    return this.request<any>('/config/oss', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getVectorStoreConfig(): Promise<any> {
    return this.request<any>('/config/vector_store');
  }

  async updateVectorStoreConfig(data: any): Promise<any> {
    return this.request<any>('/config/vector_store', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async getVoiceConfig(): Promise<any> {
    return this.request<any>('/config/voice');
  }

  async updateVoiceConfig(data: any): Promise<any> {
    return this.request<any>('/config/voice', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }
}

export const apiClient = new ApiClient();
