import { useState, useRef, useMemo } from 'react';
import { Button, Input, Upload, Dropdown, MenuProps } from 'antd';
import {
  Send,
  Paperclip,
  Image,
  X,
  FileText,
  Video,
  Zap,
  ChevronDown,
  Brain,
  Wrench,
  File,
} from 'lucide-react';
import type { UploadProps } from 'antd';
import type { Attachment, ChatMode } from '@/types';

const { TextArea } = Input;

interface ChatInputProps {
  onSend: (content: string) => void;
  loading?: boolean;
  attachments?: Attachment[];
  onAttachmentsChange?: (attachments: Attachment[]) => void;
  mode: ChatMode;
  onModeChange: (mode: ChatMode) => void;
}

export function ChatInput({
  onSend,
  loading,
  attachments = [],
  onAttachmentsChange,
  mode,
  onModeChange,
}: ChatInputProps) {
  const [content, setContent] = useState('');
  const textareaRef = useRef<any>(null);

  const handleSend = () => {
    if (!content.trim() && attachments.length === 0) return;
    onSend(content);
    setContent('');
    onAttachmentsChange?.([]);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const uploadProps: UploadProps = {
    beforeUpload: (file) => {
      let type: Attachment['type'] = 'file';

      if (file.type.startsWith('image/')) {
        type = 'image';
      } else if (file.type.startsWith('video/')) {
        type = 'video';
      } else if (file.type.startsWith('audio/')) {
        type = 'audio';
      }

      const attachment: Attachment = {
        type,
        url: URL.createObjectURL(file),
        filename: file.name,
        size: file.size,
        description: file.type,
        file,
      };

      onAttachmentsChange?.([...attachments, attachment]);
      return false;
    },
  };

  const hasAttachments = attachments.length > 0;

  const multipartType = useMemo(() => {
    if (!hasAttachments) return null;
    const types = [...new Set(attachments.map(a => a.type))];
    if (types.includes('video')) return 'video';
    if (types.includes('image')) return 'image';
    return 'document';
  }, [attachments, hasAttachments]);

  const removeAttachment = (index: number) => {
    onAttachmentsChange?.(attachments.filter((_, i) => i !== index));
  };

  const modeOptions = [
    { key: 'fast' as ChatMode, label: '极速', icon: <Zap size={18} /> },
    { key: 'deep' as ChatMode, label: '深度', icon: <Brain size={18} /> },
    { key: 'expert' as ChatMode, label: '专家', icon: <Wrench size={18} /> },
  ];

  const currentMode = modeOptions.find(m => m.key === mode) || modeOptions[0];

  const modeMenuItems: MenuProps['items'] = modeOptions.map(option => ({
    key: option.key,
    label: (
      <div className="flex items-center gap-2 px-1">
        {option.icon}
        <span className="text-sm">{option.label}</span>
      </div>
    ),
  }));

  return (
    <div className="space-y-3">
      {attachments.length > 0 && (
        <div className="flex gap-2 flex-wrap p-3 bg-slate-50 rounded-xl">
          {attachments.map((attachment, index) => (
            <div
              key={index}
              className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-2 hover:border-slate-300 transition-colors duration-200"
            >
              {attachment.type === 'image' ? (
                <Image size={16} className="text-blue-500" />
              ) : attachment.type === 'video' ? (
                <Video size={16} className="text-purple-500" />
              ) : (
                <FileText size={16} className="text-slate-500" />
              )}
              <span className="text-sm text-slate-700 truncate max-w-[180px]">
                {attachment.filename}
              </span>
              <Button
                type="text"
                size="small"
                icon={<X size={12} />}
                onClick={() => removeAttachment(index)}
                className="hover:bg-slate-100 rounded-md"
              />
            </div>
          ))}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-2xl shadow-sm hover:shadow-md hover:border-slate-300 transition-all duration-200 px-5 py-4">
        {/* 顶部：模式选择器 / 多模态指示器 */}
        {hasAttachments ? (
          <div className="flex items-center gap-1.5 -ml-1 -mt-1 mb-3">
            <span className="h-7 px-3 rounded-lg bg-purple-50 text-purple-600 text-xs font-medium flex items-center gap-1.5 border border-purple-200">
              <File size={14} />
              多模态 · {multipartType === 'image' ? '图片' : multipartType === 'video' ? '视频' : '文档'}
            </span>
          </div>
        ) : (
          <Dropdown
            menu={{
              items: modeMenuItems,
              onClick: ({ key }) => onModeChange(key as ChatMode),
              selectedKeys: [mode],
            }}
            placement="topLeft"
            styles={{ root: { minWidth: '130px' } }}
          >
            <Button
              type="text"
              icon={currentMode.icon}
              className="h-7 px-3 rounded-lg text-slate-600 hover:text-blue-600 hover:bg-blue-50 text-xs font-medium flex items-center gap-1 -ml-1 -mt-1 mb-3"
            >
              {currentMode.label}
              <ChevronDown size={12} />
            </Button>
          </Dropdown>
        )}

        {/* 输入行 */}
        <div className="flex items-end gap-3 mb-3">
          {/* 左侧：回形针附件按钮 */}
          <div className="flex-shrink-0">
            <Upload {...uploadProps} showUploadList={false}>
              <Button
                type="text"
                icon={<Paperclip size={18} />}
                className="w-10 h-10 rounded-xl flex items-center justify-center text-slate-500 hover:text-blue-600 hover:bg-blue-50 transition-all duration-200"
              />
            </Upload>
          </div>

          {/* 输入框 */}
          <div className="flex-1 min-w-0">
            <TextArea
              ref={textareaRef}
              value={content}
              onChange={(e) => setContent(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入消息..."
              autoSize={{ minRows: 1, maxRows: 4 }}
              className="resize-none border-none shadow-none focus:shadow-none text-slate-800 text-base"
              style={{
                border: 'none',
                boxShadow: 'none',
                padding: '8px 0',
              }}
            />
          </div>

          {/* 右侧：发送按钮 */}
          <div className="flex-shrink-0">
            <Button
              type="primary"
              icon={<Send size={18} className="text-white" />}
              onClick={handleSend}
              loading={loading}
              disabled={!content.trim() && attachments.length === 0}
              className="w-10 h-10 rounded-xl flex items-center justify-center shadow-sm transition-all duration-200 hover:shadow-md"
              style={{
                background: '#1677ff',
                border: 'none',
              }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
