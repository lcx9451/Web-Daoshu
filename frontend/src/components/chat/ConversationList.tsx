import { Button, Popconfirm, Tooltip, Spin } from 'antd';
import { MessageSquare, Trash2, Pin } from 'lucide-react';
import type { Chat } from '@/types';
import { useChatStore } from '@/stores/chatStore';
import { useChat } from '@/hooks/useChat';
import dayjs from 'dayjs';

export function ConversationList() {
  const { currentChat, setCurrentChat } = useChatStore();
  const { chats, isLoadingChats, loadChatMessages, deleteChat, pinChat } = useChat();

  const handleSelect = async (chat: Chat) => {
    setCurrentChat(chat);
    await loadChatMessages(chat.id);
  };

  const handleDelete = async (chatId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    await deleteChat(chatId);
  };

  const handlePin = async (chatId: number, isPinned: boolean, e: React.MouseEvent) => {
    e.stopPropagation();
    await pinChat(chatId, !isPinned);
  };

  // 排序：置顶优先，更新时间倒序
  const sortedChats = [...chats].sort((a, b) => {
    if (a.isPinned && !b.isPinned) return -1;
    if (!a.isPinned && b.isPinned) return 1;
    return new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime();
  });

  if (isLoadingChats) {
    return (
      <div className="h-full flex items-center justify-center py-8">
        <Spin size="small" />
      </div>
    );
  }

  if (sortedChats.length === 0) {
    return (
      <div className="h-full flex flex-col items-center justify-center text-center py-8">
        <div className="w-12 h-12 bg-slate-100 rounded-xl flex items-center justify-center mb-3">
          <MessageSquare size={20} className="text-slate-400" />
        </div>
        <span className="text-sm text-slate-400">暂无对话</span>
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto">
      {sortedChats.map((chat) => (
        <div
          key={chat.id}
          className={`cursor-pointer px-3 py-2.5 mx-2 my-1 rounded-lg flex items-center justify-between group transition-colors duration-150 ${
            currentChat?.id === chat.id
              ? 'bg-blue-50 border border-blue-200'
              : 'hover:bg-gray-50 border border-transparent'
          }`}
          onClick={() => handleSelect(chat)}
        >
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <div className="w-8 h-8 bg-gray-100 rounded-lg flex items-center justify-center flex-shrink-0">
              <MessageSquare size={15} className="text-gray-500" />
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-medium truncate">
                  {chat.title}
                </span>
                {chat.isPinned && <Pin size={12} className="text-yellow-500 flex-shrink-0" />}
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-gray-400">
                  {dayjs(chat.updatedAt).format('MM-DD HH:mm')}
                </span>
                {chat.messageCount > 0 && (
                  <span className="text-xs text-gray-300">
                    {chat.messageCount}条消息
                  </span>
                )}
              </div>
            </div>
          </div>
          
          {/* 操作按钮 */}
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <Tooltip title={chat.isPinned ? '取消置顶' : '置顶'}>
              <Button
                type="text"
                size="small"
                icon={<Pin size={14} className={chat.isPinned ? 'text-yellow-500' : 'text-slate-400'} />}
                className="hover:bg-slate-100 rounded-md"
                onClick={(e) => handlePin(chat.id, chat.isPinned, e)}
              />
            </Tooltip>
            <Popconfirm
              title="确定删除这个对话？"
              description="删除后将无法恢复"
              onConfirm={(e) => handleDelete(chat.id, e as any)}
              okText="确定"
              cancelText="取消"
            >
              <Button
                type="text"
                size="small"
                icon={<Trash2 size={14} />}
                className="text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-md"
                onClick={(e) => e.stopPropagation()}
              />
            </Popconfirm>
          </div>
        </div>
      ))}
    </div>
  );
}
