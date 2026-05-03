import { create } from 'zustand';
import type { ChatMode, Message, Chat, Attachment, MCPToolCall } from '@/types';

interface ChatState {
  currentChat: Chat | null;
  messages: Message[];
  mode: ChatMode;
  model: string;
  isLoading: boolean;
  streamingContent: string;
  reasoningSteps: string[];
  mcpToolCalls: MCPToolCall[];
  attachments: Attachment[];
  selectedKnowledgeBaseId: string | null;
  selectedMCPTools: string[];

  setCurrentChat: (chat: Chat | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  updateLastMessage: (content: string) => void;
  setMode: (mode: ChatMode) => void;
  setModel: (model: string) => void;
  setIsLoading: (loading: boolean) => void;
  setStreamingContent: (content: string) => void;
  addStreamingContent: (chunk: string) => void;
  addReasoningStep: (step: string) => void;
  addMCPToolCall: (call: MCPToolCall) => void;
  setAttachments: (attachments: Attachment[]) => void;
  addAttachment: (attachment: Attachment) => void;
  removeAttachment: (index: number) => void;
  setSelectedKnowledgeBaseId: (id: string | null) => void;
  setSelectedMCPTools: (tools: string[]) => void;
  toggleMCPTool: (tool: string) => void;
  clearChat: () => void;
}

export const useChatStore = create<ChatState>((set) => ({
  currentChat: null,
  messages: [],
  mode: 'fast',
  model: 'qwen-max',
  isLoading: false,
  streamingContent: '',
  reasoningSteps: [],
  mcpToolCalls: [],
  attachments: [],
  selectedKnowledgeBaseId: null,
  selectedMCPTools: [],

  setCurrentChat: (chat) => set({ currentChat: chat }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  updateLastMessage: (content) =>
    set((state) => {
      if (state.messages.length === 0) return state;
      const lastMessage = state.messages[state.messages.length - 1];
      if (lastMessage.role !== 'assistant') return state;
      return {
        messages: [...state.messages.slice(0, -1), { ...lastMessage, content: lastMessage.content + content }],
      };
    }),
  setMode: (mode) =>
    set(() => ({
      mode,
      messages: [],
      streamingContent: '',
      reasoningSteps: [],
      mcpToolCalls: [],
      attachments: [],
      currentChat: null,
    })),
  setModel: (model) => set({ model }),
  setIsLoading: (loading) => set({ isLoading: loading }),
  setStreamingContent: (content) => set({ streamingContent: content }),
  addStreamingContent: (chunk) =>
    set((state) => ({ streamingContent: state.streamingContent + chunk })),
  addReasoningStep: (step) =>
    set((state) => ({ reasoningSteps: [...state.reasoningSteps, step] })),
  addMCPToolCall: (call) =>
    set((state) => ({ mcpToolCalls: [...state.mcpToolCalls, call] })),
  setAttachments: (attachments) => set({ attachments }),
  addAttachment: (attachment) =>
    set((state) => ({ attachments: [...state.attachments, attachment] })),
  removeAttachment: (index) =>
    set((state) => ({
      attachments: state.attachments.filter((_, i) => i !== index),
    })),
  setSelectedKnowledgeBaseId: (id) => set({ selectedKnowledgeBaseId: id }),
  setSelectedMCPTools: (tools) => set({ selectedMCPTools: tools }),
  toggleMCPTool: (tool) =>
    set((state) => ({
      selectedMCPTools: state.selectedMCPTools.includes(tool)
        ? state.selectedMCPTools.filter((t) => t !== tool)
        : [...state.selectedMCPTools, tool],
    })),
  clearChat: () =>
    set({
      messages: [],
      streamingContent: '',
      reasoningSteps: [],
      mcpToolCalls: [],
      attachments: [],
    }),
}));
