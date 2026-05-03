import { Avatar, Tooltip, Button } from 'antd';
import { User, Bot, Copy, Check, FileText, Image as ImageIcon, Sparkles, Zap, Brain, Target, Video, File } from 'lucide-react';
import { useState, useMemo } from 'react';
import type { Message } from '@/types';
import dayjs from 'dayjs';
import { clsx } from 'clsx';

interface ChatMessageProps {
  message: Message;
  isLoading?: boolean;
  mode?: 'fast' | 'deep' | 'expert';
  multimodalType?: 'image' | 'video' | 'document' | null;
}

const modeConfig = {
  fast: { label: '极速', color: '#10b981', icon: <Zap size={14} /> },
  deep: { label: '深度思考', color: '#f59e0b', icon: <Brain size={14} /> },
  expert: { label: '专家', color: '#8b5cf6', icon: <Target size={14} /> },
};

const multimodalConfig = {
  image: { label: '图片理解', color: '#8b5cf6', icon: <ImageIcon size={14} /> },
  video: { label: '视频分析', color: '#a855f7', icon: <Video size={14} /> },
  document: { label: '文档问答', color: '#6366f1', icon: <File size={14} /> },
};

const MarkdownRenderer = ({ content, isUser }: { content: string; isUser: boolean }) => {
  return (
    <div
      className="whitespace-pre-wrap break-words leading-relaxed"
      style={{ color: isUser ? 'white' : '#475569' }}
    >
      {content}
    </div>
  );
};

export function ChatMessage({ message, isLoading, mode, multimodalType }: ChatMessageProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';
  const isStreaming = isLoading && message.role === 'assistant' && !message.content;

  // 基于消息本身的附件判断是否为多模态
  const messageMultimodalType = useMemo(() => {
    if (!message.attachments || message.attachments.length === 0) return null;
    const types = message.attachments.map(a => a.type);
    if (types.includes('video')) return 'video';
    if (types.includes('image')) return 'image';
    return 'document';
  }, [message.attachments]);

  const isMultimodal = !!messageMultimodalType;

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (error) {
      console.error('Copy failed:', error);
    }
  };

  return (
    <div className={clsx('flex gap-5 my-2', isUser ? 'justify-end' : 'justify-start')}>
      {!isUser && (
        <div className="flex flex-col items-center gap-2">
          <Avatar
            size={44}
            className="flex items-center justify-center shadow-md"
            style={{ background: 'linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)' }}
            icon={<Bot size={22} className="text-white" />}
          />
        </div>
      )}

      <div className={clsx('flex flex-col max-w-[75%]', isUser ? 'items-end order-1' : 'items-start')}>
        {!isUser && (isMultimodal ? (
          <div className="flex items-center gap-1.5 mb-1.5 px-1" style={{ color: multimodalConfig[messageMultimodalType!].color }}>
            {multimodalConfig[messageMultimodalType!].icon}
            <span className="text-xs font-medium">{multimodalConfig[messageMultimodalType!].label}</span>
          </div>
        ) : mode ? (
          <div className="flex items-center gap-1.5 mb-1.5 px-1 text-slate-500">
            {modeConfig[mode].icon}
            <span className="text-xs font-medium">{modeConfig[mode].label}</span>
          </div>
        ) : null)}

        <div className={clsx(
          'rounded-2xl px-6 py-4 shadow-sm',
          isUser ? 'bg-gradient-to-r from-blue-600 to-purple-600 text-white shadow-blue-200' : 'bg-white text-slate-800 border border-slate-200'
        )}>
          {isStreaming ? (
            <div className="flex items-center gap-2 py-2">
              <div className="w-2.5 h-2.5 bg-slate-400 rounded-full animate-bounce" />
              <div className="w-2.5 h-2.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.15s' }} />
              <div className="w-2.5 h-2.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.3s' }} />
              <span className="text-slate-500 text-sm ml-2">正在思考...</span>
            </div>
          ) : message.content && !isStreaming ? (
            isLoading ? (
              <div className="whitespace-pre-wrap break-words leading-relaxed">{message.content}</div>
            ) : (
              <MarkdownRenderer content={message.content} isUser={isUser} />
            )
          ) : null}

          {message.attachments && message.attachments.length > 0 && (
            <div className="mt-4 flex gap-3 flex-wrap">
              {message.attachments.map((attachment, index) => (
                <div key={index} className={clsx('flex items-center gap-2 rounded-xl px-4 py-3', isUser ? 'bg-blue-500/30' : 'bg-slate-50 border border-slate-200')}>
                  {attachment.type === 'image' ? <ImageIcon size={18} /> : <FileText size={18} />}
                  <span className="text-sm truncate max-w-[180px]">{attachment.filename || attachment.type}</span>
                </div>
              ))}
            </div>
          )}

          {message.reasoningSteps && message.reasoningSteps.length > 0 && (
            <div className="mt-4 pt-4" style={{ borderTop: isUser ? '1px solid rgba(255,255,255,0.2)' : '1px solid #e2e8f0' }}>
              <div className="text-xs font-medium mb-3 flex items-center gap-2" style={{ color: isUser ? 'rgba(255,255,255,0.9)' : '#64748b' }}>
                <Sparkles size={14} />
                推理过程
              </div>
              <div className="space-y-2">
                {message.reasoningSteps.map((step, index) => {
                  // 处理 step 可能是对象或字符串的情况
                  let stepText: string;
                  if (typeof step === 'object' && step !== null) {
                    stepText = step.text || JSON.stringify(step);
                  } else {
                    stepText = String(step);
                  }
                  return (
                    <div key={index} className="text-xs px-3 py-2 rounded-lg" style={{
                      background: isUser ? 'rgba(255,255,255,0.1)' : '#f1f5f9',
                      color: isUser ? 'rgba(255,255,255,0.95)' : '#334155',
                    }}>
                      {stepText}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between mt-3 px-1 w-full">
          <span className="text-xs text-slate-400 font-medium">
            {dayjs(message.createdAt).format('HH:mm')}
          </span>
          {!isUser && !isLoading && (
            <Tooltip title={copied ? '已复制' : '复制'}>
              <Button type="text" size="small" icon={copied ? <Check size={16} className="text-green-500" /> : <Copy size={16} className="text-slate-400" />} onClick={handleCopy} className="hover:bg-slate-100 rounded-lg h-8 w-8" />
            </Tooltip>
          )}
        </div>
      </div>

      {isUser && (
        <div className="flex flex-col items-center gap-2">
          <Avatar size={44} className="flex items-center justify-center shadow-md" style={{ background: 'linear-gradient(135deg, #64748b 0%, #334155 100%)' }} icon={<User size={22} className="text-white" />} />
        </div>
      )}
    </div>
  );
}
