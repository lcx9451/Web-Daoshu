import { useRef, useEffect } from 'react';
import { Layout as AntLayout } from 'antd';
import { Sparkles } from 'lucide-react';
import { ChatMessage } from '@/components/chat/ChatMessage';
import { ChatInput } from '@/components/chat/ChatInput';
import { useChat } from '@/hooks/useChat';
import { useChatStore } from '@/stores/chatStore';

const { Content } = AntLayout;

export function ChatPage() {
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { messages, isLoading, sendMessage } = useChat();
  const {
    mode,
    setMode,
    attachments,
    setAttachments,
  } = useChatStore();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (content: string) => {
    if (!content.trim() && attachments.length === 0) return;
    await sendMessage(content);
  };

  return (
    <AntLayout className="h-full">
      <Content className="flex flex-col" style={{ background: 'rgb(248, 250, 252)' }}>
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-20 h-20 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-2xl flex items-center justify-center mb-6 shadow-lg">
                <Sparkles size={40} className="text-white" />
              </div>

              <h2 className="text-2xl font-semibold text-slate-900 mb-2">
                开始与 DaoShu AI 对话
              </h2>
              <p className="text-slate-500 mb-8 max-w-sm text-sm leading-relaxed">
                选择合适的模式，我可以帮你回答问题、编写代码、分析数据等。
              </p>
            </div>
          ) : (
            <div className="max-w-4xl mx-auto">
              {messages.map((message, index) => (
                <ChatMessage
                  key={message.id}
                  message={message}
                  isLoading={isLoading && index === messages.length - 1 && message.role === 'assistant'}
                  mode={mode}
                />
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        <div className="border-t border-slate-200 p-5"
          style={{
            background: 'rgb(248, 250, 252)',
          }}
        >
          <div className="max-w-4xl mx-auto">
            <ChatInput
              onSend={handleSend}
              loading={isLoading}
              attachments={attachments}
              onAttachmentsChange={setAttachments}
              mode={mode}
              onModeChange={setMode}
            />
          </div>
        </div>
      </Content>
    </AntLayout>
  );
}
