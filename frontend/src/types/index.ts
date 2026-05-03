export type ChatMode = 'fast' | 'deep' | 'expert';

export interface LoginRequest {
    email: string;
    password: string;
}

export interface TokenResponse {
    access_token: string;
    token_type: string;
}

export interface User {
    id: string;
    email: string;
    username: string;
    is_active: boolean;
    is_superuser: boolean;
    created_at: string;
    updated_at: string;
    // 为了兼容性，也保留驼峰命名
    isActive?: boolean;
    isSuperuser?: boolean;
    createdAt?: string;
    updatedAt?: string;
}

export interface Conversation {
    id: string;
    title: string;
    model: string;
    mode: ChatMode;
    knowledgeBaseId?: string;
    isPinned: boolean;
    isArchived: boolean;
    createdAt: string;
    updatedAt: string;
}

export interface Chat {
    id: number;
    title: string;
    mode: ChatMode;
    modelName?: string;
    knowledgeBaseId?: number;
    isPinned: boolean;
    isArchived: boolean;
    messageCount: number;
    promptTokens: number;
    completionTokens: number;
    createdAt: string;
    updatedAt: string;
}

export interface Message {
    id: string | number;
    conversationId?: string;
    chatId?: number;
    role: 'user' | 'assistant' | 'system' | 'tool';
    content: string;
    attachments?: Attachment[];
    promptTokens?: number;
    completionTokens?: number;
    finishReason?: string;
    reasoningSteps?: Array<any>;
    mcpToolCalls?: Array<any>;
    citations?: Array<any>;
    createdAt: string;
    updatedAt: string;
}

export interface Attachment {
    type: 'image' | 'video' | 'audio' | 'file';
    url: string;
    description?: string;
    filename?: string;
    size?: number;
    file?: File;
}

export interface MCPToolCall {
    tool: string;
    query: string;
    result?: any;
}

export interface Citation {
    title: string;
    content: string;
    score: number;
    source: string;
}

export interface KnowledgeBase {
    id: number;
    name: string;
    description?: string;
    isPublic: boolean;
    documentCount: number;
    createdAt: string;
    updatedAt: string;
}

export interface Document {
    id: number;
    knowledgeBaseId?: number;
    filename: string;
    originalFilename?: string;
    fileSize: number;
    fileType: string;
    fileUrl?: string;
    chunkCount: number;
    isProcessed: boolean;
    processingStatus: string;
    splitStrategy?: string;
    createdAt: string;
}

export interface SearchResult {
    content: string;
    documentName?: string;
    documentId?: number;
    chunkIndex?: number;
    relevanceScore: number;
    metadata?: Record<string, any>;
}

export interface SearchResponse {
    query: string;
    totalResults: number;
    results: SearchResult[];
}

export interface SplitPreviewResult {
    strategy: string;
    totalChunks: number;
    chunks: { index: number; content: string; length: number }[];
    avgLength: number;
}

export interface SplitPreviewResponse {
    filename: string;
    totalTextLength: number;
    strategies: Record<string, SplitPreviewResult>;
}

export interface MCPTool {
    name: string;
    description: string;
    parameters: Record<string, any>;
}

export interface MCPServer {
    id: string;
    serverName: string;
    serverType: 'http' | 'sse' | 'stdio';
    config: Record<string, any>;
    isEnabled: boolean;
    createdAt: string;
    updatedAt: string;
}

export interface Creation {
    id: string;
    type: 'image' | 'video' | 'audio' | 'text';
    prompt: string;
    resultUrl?: string;
    style?: string;
    parameters: Record<string, any>;
    status: 'generating' | 'completed' | 'failed';
    metadata?: Record<string, any>;
    createdAt: string;
}

export interface ModelConfig {
    modelProvider: string;
    modelName: string;
    modelBaseUrl: string;
    modelApiKey?: string;
    modelTemperature: number;
}

export interface ChatRequest {
    query: string;
    mode: ChatMode;
    user_id?: string;
    thread_id?: string;
    chat_id?: number;
    knowledge_base_id?: number;
}

export interface ChatResponse {
    id: string;
    model: string;
    mode: ChatMode;
    choices: {
        index: number;
        message: {
            role: string;
            content: string;
        };
        finishReason: string;
    }[];
    usage: {
        promptTokens: number;
        completionTokens: number;
        totalTokens: number;
    };
    reasoningSteps?: string[];
    mcpToolCalls?: MCPToolCall[];
}

export interface StreamingChunk {
    type: 'content' | 'reasoning' | 'tool' | 'error' | 'done';
    content?: string;
    chat_id?: number;
    message_id?: number;
}

export interface ApiResponse<T> {
    code: number;
    message: string;
    data: T;
}
