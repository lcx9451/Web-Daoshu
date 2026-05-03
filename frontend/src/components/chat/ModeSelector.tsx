import { Radio, Tooltip } from 'antd';
import type { ChatMode } from '@/types';
import type { ReactNode } from 'react';

interface ModeOption {
  value: ChatMode;
  label: string;
  icon: ReactNode;
}

interface ModeSelectorProps {
  value: ChatMode;
  onChange: (mode: ChatMode) => void;
  options: ModeOption[];
}

export function ModeSelector({ value, onChange, options }: ModeSelectorProps) {
  const modeDescriptions: Record<ChatMode, string> = {
    fast: '快速响应，适合简单问题',
    deep: '深度思考，显示推理过程',
    expert: '专家模式，可调用MCP工具',
  };

  return (
    <Radio.Group
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="w-full"
    >
      <div className="space-y-2">
        {options.map((option) => (
          <Tooltip key={option.value} title={modeDescriptions[option.value]} placement="right">
            <Radio.Button
              value={option.value}
              className="w-full flex items-center justify-start gap-2"
            >
              <span className="flex items-center gap-2">
                {option.icon}
                <span>{option.label}</span>
              </span>
            </Radio.Button>
          </Tooltip>
        ))}
      </div>
    </Radio.Group>
  );
}
