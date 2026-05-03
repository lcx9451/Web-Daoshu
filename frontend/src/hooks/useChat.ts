import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useChatStore } from '@/stores/chatStore';
import { apiClient } from '@/services/api';
import type { Message, Chat } from '@/types';
import { useState, useCallback } from 'react';

export function useChat() {
  const queryClient = useQueryClient();
  const {
    messages,
    mode,
    currentChat,
    attachments,
    selectedKnowledgeBaseId,
    selectedMCPTools,
    addMessage,
    updateLastMessage,
    setIsLoading,
    setStreamingContent,
    clearChat,
    setCurrentChat,
    setMessages,
  } = useChatStore();

  const [isStreaming, setIsStreaming] = useState(false);

  // 获取聊天会话列表
  const { data: chats = [], isLoading: isLoadingChats } = useQuery({
    queryKey: ['chats'],
    queryFn: () => apiClient.getChats({ limit: 100 }),
  });

  // 删除会话
  const deleteChatMutation = useMutation({
    mutationFn: (chatId: number) => apiClient.deleteChat(chatId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] });
      if (currentChat?.id === undefined) {
        clearChat();
        setCurrentChat(null);
      }
    },
  });

  // 更新会话
  const updateChatMutation = useMutation({
    mutationFn: ({ chatId, data }: { chatId: number; data: { title?: string; isPinned?: boolean; isArchived?: boolean } }) =>
      apiClient.updateChat(chatId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chats'] });
    },
  });

  const sendMessage = useCallback(
    async (content: string) => {
      if (!content.trim() && attachments.length === 0) return;

      // 如果没有当前会话，先创建一个
      let chatId = currentChat?.id;
      if (!chatId) {
        try {
          const newChat = await apiClient.createChat({
            title: content.slice(0, 30) + (content.length > 30 ? '...' : ''),
            mode,
          });
          chatId = newChat.id;
          setCurrentChat(newChat);
          // 刷新会话列表
          queryClient.invalidateQueries({ queryKey: ['chats'] });
        } catch (error) {
          console.error('创建会话失败:', error);
          return;
        }
      }

      const userMessage: Message = {
        id: `user_${Date.now()}`,
        chatId,
        role: 'user',
        content,
        attachments: [...attachments],
        createdAt: new Date().toISOString(),
      };

      addMessage(userMessage);
      setIsLoading(true);
      setIsStreaming(true);
      setStreamingContent('');

      const assistantMessage: Message = {
        id: `assistant_${Date.now() + 1}`,
        chatId,
        role: 'assistant',
        content: '',
        attachments: attachments.length > 0 ? [...attachments] : undefined,
        reasoningSteps: [],
        mcpToolCalls: [],
        createdAt: new Date().toISOString(),
      };

      addMessage(assistantMessage);

      const onStreamMessage = (data: { type: string; content?: string; chat_id?: number; message_id?: number }) => {
        if (data.type === 'content' && data.content) {
          updateLastMessage(data.content);
        } else if (data.type === 'error') {
          updateLastMessage(`\n\n错误: ${data.content}`);
        }
        if (data.content && !data.type) {
          updateLastMessage(data.content);
        }
      };

      try {
        const hasAttachments = attachments.length > 0;

        if (hasAttachments) {
          const types = attachments.map(a => a.type);
          let multimodalType: 'image' | 'video' | 'document' = 'document';
          if (types.some(t => t === 'video')) multimodalType = 'video';
          else if (types.some(t => t === 'image')) multimodalType = 'image';

          const fileAttachment = attachments.find(a => a.file);
          if (!fileAttachment?.file) {
            throw new Error('无法获取上传的文件');
          }

          await apiClient.streamMultimodal(
            {
              type: multimodalType,
              query: content,
              user_id: 'default_user',
              thread_id: `chat_${chatId}`,
              file: fileAttachment.file,
            },
            onStreamMessage
          );
        } else {
          await apiClient.streamChat(
            {
              query: content,
              mode,
              user_id: 'default_user',
              thread_id: `chat_${chatId}`,
              chat_id: chatId,
            },
            onStreamMessage
          );
        }
      } catch (error) {
        console.error('[Chat] Error:', error);
        updateLastMessage(`\n\n请求失败: ${error instanceof Error ? error.message : '未知错误'}`);
      } finally {
        setIsLoading(false);
        setIsStreaming(false);
      }
    },
    [
      currentChat,
      mode,
      attachments,
      selectedMCPTools,
      selectedKnowledgeBaseId,
      addMessage,
      updateLastMessage,
      setIsLoading,
      setIsStreaming,
      setStreamingContent,
      setCurrentChat,
      queryClient,
    ]
  );

  const loadChatMessages = useCallback(
    async (chatId: number) => {
      try {
        clearChat();
        const { chat, messages: chatMessages } = await apiClient.getChat(chatId);
        
        // 打印后端返回的原始数据
        console.log('[Chat History] 后端返回的原始数据:', { chat, messages: chatMessages });
        
        setCurrentChat(chat);
        
        // 转换消息格式 - 确保字段类型正确
        const formattedMessages: Message[] = chatMessages.map((msg: any) => {
          // 打印每条消息的原始字段
          console.log('[Chat History] 消息原始字段:', {
            id: msg.id,
            role: msg.role,
            content: msg.content,
            reasoning_steps: msg.reasoning_steps,
            mcp_tool_calls: msg.mcp_tool_calls,
            citations: msg.citations,
          });
          // 直接使用后端返回的原始数据，不做转换
          const reasoningSteps = msg.reasoning_steps;
          const mcpToolCalls = msg.mcp_tool_calls;
          const citations = msg.citations;
          
          return {
            id: msg.id,
            chatId: msg.chat_id,
            role: msg.role as 'user' | 'assistant' | 'system' | 'tool',
            content: msg.content,
            attachments: msg.attachments,
            promptTokens: msg.prompt_tokens || 0,
            completionTokens: msg.completion_tokens || 0,
            finishReason: msg.finish_reason,
            reasoningSteps,
            mcpToolCalls,
            citations,
            createdAt: msg.created_at,
            updatedAt: msg.updated_at,
          };
        });
        
        setMessages(formattedMessages);
      } catch (error) {
        console.error('加载聊天消息失败:', error);
      }
    },
    [clearChat, setCurrentChat, setMessages]
  );

  const createNewChat = useCallback(
    async (title: string = '新对话') => {
      clearChat();
      setCurrentChat(null);
      return { id: Date.now(), title } as Chat;
    },
    [clearChat, setCurrentChat]
  );

  const deleteChat = useCallback(
    async (chatId: number) => {
      await deleteChatMutation.mutateAsync(chatId);
      if (currentChat?.id === chatId) {
        clearChat();
        setCurrentChat(null);
      }
    },
    [deleteChatMutation, currentChat, clearChat, setCurrentChat]
  );

  const pinChat = useCallback(
    async (chatId: number, isPinned: boolean) => {
      await updateChatMutation.mutateAsync({ chatId, data: { isPinned } });
    },
    [updateChatMutation]
  );

  return {
    messages,
    chats,
    currentChat,
    isLoading: isStreaming,
    isStreaming,
    isLoadingChats,
    sendMessage,
    loadChatMessages,
    createNewChat,
    deleteChat,
    pinChat,
  };
}
