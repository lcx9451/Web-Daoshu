import { useState, useEffect } from 'react';
import {
  Card,
  Form,
  Input,
  Select,
  Button,
  Divider,
  Tabs,
  Switch,
  App,
  Spin,
} from 'antd';
import {
  User,
  Palette,
  Database,
  Gauge,
  Cloud,
  Brain,
  Mail,
  AudioLines,
  Sliders,
  Save,
  Server,
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/services/api';
import { useUserStore, useSettingStore } from '@/stores';

const { Option } = Select;

const maskKeyInput = (key?: string) => {
  if (!key || key.includes('*')) return key;
  return key.slice(0, 3) + '*'.repeat(Math.max(key.length - 3, 0));
};

function ConfigCard({ title, icon, children, loading }: {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  loading?: boolean;
}) {
  return (
    <Spin spinning={!!loading}>
      <Card
        title={<div className="flex items-center gap-2">{icon}<span>{title}</span></div>}
        className="mb-4"
      >
        {children}
      </Card>
    </Spin>
  );
}

function useConfigForm<T extends Record<string, any>>(queryKey: string, queryFn: () => Promise<T>, updateFn: (values: any) => Promise<any>, successMsg: string) {
  const [form] = Form.useForm();
  const { message } = App.useApp();
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: [queryKey],
    queryFn,
  });

  const mutation = useMutation({
    mutationFn: (values: any) => updateFn(values),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: [queryKey] });
      message.success(successMsg);
    },
    onError: (err: Error) => message.error(err.message),
  });

  useEffect(() => {
    if (data) {
      form.setFieldsValue(data);
    }
  }, [data, form]);

  return { form, data, isLoading, mutation };
}

function DatabaseConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'dbConfig',
    () => apiClient.getDatabaseConfig(),
    (values) => apiClient.updateDatabaseConfig(values),
    '数据库配置已保存'
  );

  return (
    <ConfigCard title="数据库配置" icon={<Database size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="database_url" label="数据库连接字符串">
          <Input placeholder="postgresql+asyncpg://..." />
        </Form.Item>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="database_pool_size" label="连接池大小">
            <Input type="number" />
          </Form.Item>
          <Form.Item name="database_max_overflow" label="最大溢出数">
            <Input type="number" />
          </Form.Item>
        </div>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function RedisConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'redisConfig',
    () => apiClient.getRedisConfig(),
    (values) => apiClient.updateRedisConfig(values),
    'Redis配置已保存'
  );

  return (
    <ConfigCard title="Redis配置" icon={<Server size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="redis_url" label="Redis连接字符串">
          <Input placeholder="redis://localhost:6379/0" />
        </Form.Item>
        <Form.Item name="redis_pool_size" label="连接池大小">
          <Input type="number" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function RateLimitConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'rateLimitConfig',
    () => apiClient.getRateLimitConfig(),
    (values) => apiClient.updateRateLimitConfig(values),
    '限流配置已保存'
  );

  return (
    <ConfigCard title="请求限流" icon={<Gauge size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="rate_limit_enabled" label="启用限流" valuePropName="checked">
          <Switch />
        </Form.Item>
        <Form.Item name="rate_limit_per_minute" label="每分钟最大请求数">
          <Input type="number" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function EmailConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'emailConfig',
    () => apiClient.getEmailConfig(),
    (values) => apiClient.updateEmailConfig(values),
    '邮箱配置已保存'
  );

  return (
    <ConfigCard title="邮箱配置" icon={<Mail size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="smtp_host" label="SMTP服务器">
            <Input placeholder="smtp.gmail.com" />
          </Form.Item>
          <Form.Item name="smtp_port" label="端口">
            <Input type="number" placeholder="587" />
          </Form.Item>
        </div>
        <Form.Item name="smtp_user" label="用户名">
          <Input placeholder="your-email@gmail.com" />
        </Form.Item>
        <Form.Item name="smtp_password" label="密码">
          <Input.Password placeholder="******" />
        </Form.Item>
        <Form.Item name="email_from" label="发件人地址">
          <Input placeholder="no-reply@your-domain.com" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function AIAdvancedConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'aiAdvancedConfig',
    () => apiClient.getAIAdvancedConfig(),
    (values) => apiClient.updateAIAdvancedConfig(values),
    'AI高级配置已保存'
  );

  return (
    <ConfigCard title="AI高级配置" icon={<Sliders size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="ai_timeout_seconds" label="超时时间(秒)">
            <Input type="number" />
          </Form.Item>
          <Form.Item name="ai_max_retries" label="最大重试次数">
            <Input type="number" />
          </Form.Item>
        </div>
        <Form.Item name="ai_fallback_model" label="降级模型">
          <Input placeholder="qwen-plus-2025-07-28" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function MultimodalConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'multimodalConfig',
    () => apiClient.getMultimodalConfig(),
    (values) => apiClient.updateMultimodalConfig(values),
    '多模态配置已保存'
  );

  return (
    <ConfigCard title="多模态模型配置" icon={<Brain size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="qwen_images_base_url" label="API基础地址">
          <Input placeholder="https://dashscope.aliyuncs.com/api/v1" />
        </Form.Item>
        <Form.Item name="qwen_api_key" label="API密钥">
          <Input.Password />
        </Form.Item>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="llm_model" label="LLM模型">
            <Input placeholder="qwen2.5-72b-instruct" />
          </Form.Item>
          <Form.Item name="deep_model" label="深度思考模型">
            <Input placeholder="kimi-k2-thinking" />
          </Form.Item>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="expert_model" label="专家模型">
            <Input placeholder="kimi-k2-thinking" />
          </Form.Item>
          <Form.Item name="img_model" label="图像模型">
            <Input placeholder="qwen-vl-plus" />
          </Form.Item>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="vl_model" label="视觉语言模型">
            <Input placeholder="qwen-vl-max-latest" />
          </Form.Item>
          <Form.Item name="qwen_images_model" label="通义图像模型">
            <Input placeholder="qwen-image-plus" />
          </Form.Item>
        </div>
        <div className="grid grid-cols-2 gap-4">
          <Form.Item name="wan_images_model" label="万相图像模型">
            <Input placeholder="wan2.6-t2i" />
          </Form.Item>
          <Form.Item name="wan_videos_model" label="万相视频模型">
            <Input placeholder="wan2.5-t2v-preview" />
          </Form.Item>
        </div>
        <Form.Item name="qwen_tts_model" label="语音合成模型">
          <Input placeholder="qwen3-tts-flash" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function EmbeddingConfig() {
  const { form, data, isLoading, mutation } = useConfigForm(
    'embeddingConfig',
    () => apiClient.getEmbeddingConfig(),
    (values) => apiClient.updateEmbeddingConfig(values),
    '向量模型配置已保存'
  );

  return (
    <ConfigCard title="向量模型配置" icon={<Database size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="embedding_provider" label="服务提供商">
          <Select>
            <Option value="dashscope">DashScope</Option>
            <Option value="openai">OpenAI</Option>
          </Select>
        </Form.Item>
        <Form.Item name="embedding_model" label="模型名称">
          <Input placeholder="text-embedding-v4" />
        </Form.Item>
        <Form.Item name="embedding_api_key" label="API密钥">
          <Input.Password placeholder={maskKeyInput(data?.embedding_api_key)} />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function SearchConfig() {
  const { form, data, isLoading, mutation } = useConfigForm(
    'searchConfig',
    () => apiClient.getSearchConfig(),
    (values) => apiClient.updateSearchConfig(values),
    '搜索配置已保存'
  );

  return (
    <ConfigCard title="搜索工具配置" icon={<Gauge size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="qianfan_api_key" label="千帆API密钥">
          <Input.Password placeholder={maskKeyInput(data?.qianfan_api_key)} />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function OSSConfig() {
  const { form, data, isLoading, mutation } = useConfigForm(
    'ossConfig',
    () => apiClient.getOSSConfig(),
    (values) => apiClient.updateOSSConfig(values),
    'OSS配置已保存'
  );

  return (
    <ConfigCard title="OSS存储配置" icon={<Cloud size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="oss_endpoint" label="Endpoint">
          <Input placeholder="https://oss-cn-beijing.aliyuncs.com" />
        </Form.Item>
        <Form.Item name="oss_access_key_id" label="AccessKey ID">
          <Input placeholder={maskKeyInput(data?.oss_access_key_id)} />
        </Form.Item>
        <Form.Item name="oss_access_key_secret" label="AccessKey Secret">
          <Input.Password placeholder={maskKeyInput(data?.oss_access_key_secret)} />
        </Form.Item>
        <Form.Item name="oss_bucket_name" label="Bucket名称">
          <Input placeholder="python-ai-6" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function VectorStoreConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'vectorStoreConfig',
    () => apiClient.getVectorStoreConfig(),
    (values) => apiClient.updateVectorStoreConfig(values),
    '向量存储配置已保存'
  );

  return (
    <ConfigCard title="向量存储配置" icon={<Database size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="vector_store" label="存储类型">
          <Select>
            <Option value="chroma">Chroma</Option>
            <Option value="milvus">Milvus</Option>
          </Select>
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

function VoiceConfig() {
  const { form, isLoading, mutation } = useConfigForm(
    'voiceConfig',
    () => apiClient.getVoiceConfig(),
    (values) => apiClient.updateVoiceConfig(values),
    '语音配置已保存'
  );

  return (
    <ConfigCard title="语音配置" icon={<AudioLines size={18} />} loading={isLoading}>
      <Form form={form} layout="vertical" onFinish={(values) => mutation.mutate(values)}>
        <Form.Item name="voice_tts_model" label="语音合成模型">
          <Input placeholder="qwen3-tts-flash" />
        </Form.Item>
        <Button type="primary" icon={<Save size={14} />} htmlType="submit" loading={mutation.isPending}>
          保存配置
        </Button>
      </Form>
    </ConfigCard>
  );
}

export function SettingsPage() {
  const user = useUserStore((state) => state.user);
  const {
    theme,
    defaultMode,
    defaultModel,
    showReasoning,
    showMCPCalls,
    setTheme,
    setDefaultMode,
    setDefaultModel,
    setShowReasoning,
    setShowMCPCalls,
  } = useSettingStore();

  const themeOptions = [
    { value: 'light', label: '浅色' },
    { value: 'dark', label: '深色' },
    { value: 'auto', label: '自动' },
  ];

  const modeOptions = [
    { value: 'fast', label: '极速模式' },
    { value: 'deep', label: '深度思考' },
    { value: 'expert', label: '专家模式' },
  ];

  const items = [
    {
      key: 'profile',
      label: <span><User size={14} className="mr-1" />个人信息</span>,
      children: (
        <Card>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-sm text-gray-500">用户名</label>
              <div className="text-base font-medium">{user?.username}</div>
            </div>
            <div>
              <label className="text-sm text-gray-500">邮箱</label>
              <div className="text-base font-medium">{user?.email}</div>
            </div>
          </div>
        </Card>
      ),
    },
    {
      key: 'interface',
      label: <span><Palette size={14} className="mr-1" />界面设置</span>,
      children: (
        <Card>
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-gray-500 mb-2">主题</label>
                <Select value={theme} onChange={setTheme} options={themeOptions} className="w-full" />
              </div>
              <div>
                <label className="block text-sm text-gray-500 mb-2">默认对话模式</label>
                <Select value={defaultMode} onChange={setDefaultMode} options={modeOptions} className="w-full" />
              </div>
            </div>
            <Divider className="my-4" />
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-medium">显示推理过程</div>
                  <div className="text-sm text-gray-500">在推理模式下显示思考过程</div>
                </div>
                <Switch checked={showReasoning} onChange={setShowReasoning} />
              </div>
              <div className="flex items-center justify-between">
                <div>
                  <div className="font-medium">显示MCP工具调用</div>
                  <div className="text-sm text-gray-500">在专家模式下显示工具调用过程</div>
                </div>
                <Switch checked={showMCPCalls} onChange={setShowMCPCalls} />
              </div>
            </div>
          </div>
        </Card>
      ),
    },
    {
      key: 'database',
      label: <span><Database size={14} className="mr-1" />数据库</span>,
      children: <DatabaseConfig />,
    },
    {
      key: 'redis',
      label: <span><Server size={14} className="mr-1" />Redis</span>,
      children: <RedisConfig />,
    },
    {
      key: 'rateLimit',
      label: <span><Gauge size={14} className="mr-1" />限流</span>,
      children: <RateLimitConfig />,
    },
    {
      key: 'aiAdvanced',
      label: <span><Sliders size={14} className="mr-1" />AI高级</span>,
      children: <AIAdvancedConfig />,
    },
    {
      key: 'multimodal',
      label: <span><Brain size={14} className="mr-1" />多模态</span>,
      children: <MultimodalConfig />,
    },
    {
      key: 'embedding',
      label: <span><Database size={14} className="mr-1" />向量模型</span>,
      children: <EmbeddingConfig />,
    },
    {
      key: 'vectorStore',
      label: <span><Database size={14} className="mr-1" />向量存储</span>,
      children: <VectorStoreConfig />,
    },
    {
      key: 'search',
      label: <span><Gauge size={14} className="mr-1" />搜索</span>,
      children: <SearchConfig />,
    },
    {
      key: 'email',
      label: <span><Mail size={14} className="mr-1" />邮箱</span>,
      children: <EmailConfig />,
    },
    {
      key: 'oss',
      label: <span><Cloud size={14} className="mr-1" />OSS</span>,
      children: <OSSConfig />,
    },
    {
      key: 'voice',
      label: <span><AudioLines size={14} className="mr-1" />语音</span>,
      children: <VoiceConfig />,
    },
  ];

  return (
    <div className="h-full p-6 overflow-y-auto">
      <div className="max-w-4xl mx-auto">
        <Tabs defaultActiveKey="profile" items={items} type="card" />
      </div>
    </div>
  );
}
