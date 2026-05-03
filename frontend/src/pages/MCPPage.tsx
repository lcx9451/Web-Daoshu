import { useState } from 'react';
import {
  Card,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Space,
  Tag,
  Empty,
  Tooltip,
  Popconfirm,
  Tabs,
  Divider,
  App,
} from 'antd';
import {
  Plus,
  Wrench,
  Server,
  Trash2,
  CheckCircle,
  PowerOff,
  Bot,
  Send,
} from 'lucide-react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { apiClient } from '@/services/api';
import type { MCPServer } from '@/types';

const { TextArea } = Input;
const { Option } = Select;

export function MCPPage() {
  const { message } = App.useApp();
  const [serverModalVisible, setServerModalVisible] = useState(false);
  const [form] = Form.useForm();
  const [output, setOutput] = useState('');
  const [agentQuery, setAgentQuery] = useState('');
  const [agentLoading, setAgentLoading] = useState(false);

  const { data: servers = [], refetch: refetchServers } = useQuery({
    queryKey: ['mcpServers'],
    queryFn: () => apiClient.getMCPServers(),
  });

  // ========== Save Server ==========
  const saveServerMutation = useMutation({
    mutationFn: (data: {
      server_name: string;
      transport: 'http' | 'sse' | 'stdio';
      url?: string;
      api_key?: string;
      extra_headers?: Record<string, string>;
    }) => apiClient.saveMCPServer(data),
    onSuccess: () => {
      refetchServers();
      setServerModalVisible(false);
      form.resetFields();
      message.success('MCP服务器配置已保存');
    },
    onError: (err: Error) => message.error(err.message),
  });

  // ========== Delete Server ==========
  const deleteServerMutation = useMutation({
    mutationFn: (serverName: string) => apiClient.deleteMCPServer(serverName),
    onSuccess: () => {
      refetchServers();
      message.success('服务器已删除');
    },
    onError: (err: Error) => message.error(err.message),
  });

  // ========== Validate Server ==========
  const validateMutation = useMutation({
    mutationFn: (data: { server_name: string; transport: string; url?: string }) =>
      apiClient.validateMCPServer(data),
    onSuccess: (data) => {
      setOutput(JSON.stringify(data, null, 2));
      message.success('验证完成');
    },
    onError: (err: Error) => {
      setOutput(`验证失败: ${err.message}`);
      message.error(err.message);
    },
  });

  // ========== Toggle Server ==========
  const toggleMutation = useMutation({
    mutationFn: (serverName: string) => apiClient.toggleMCPServer(serverName),
    onSuccess: () => {
      refetchServers();
      message.success('状态已切换');
    },
    onError: (err: Error) => message.error(err.message),
  });

  // ========== Run Agent ==========
  const handleRunAgent = async () => {
    if (!agentQuery.trim()) return;
    setAgentLoading(true);
    setOutput('');
    try {
      const result = await apiClient.runMCPAgent(agentQuery);
      setOutput(JSON.stringify(result, null, 2));
      message.success('Agent执行完成');
    } catch (err: any) {
      setOutput(`Agent执行失败: ${err.message}`);
      message.error(err.message);
    } finally {
      setAgentLoading(false);
    }
  };

  const handleAddServer = async (values: any) => {
    await saveServerMutation.mutateAsync(values);
  };

  const handleValidate = (server: MCPServer) => {
    validateMutation.mutate({
      server_name: server.serverName,
      transport: server.serverType || 'http',
      url: server.config?.url || '',
    });
  };

  return (
    <div className="h-full p-6 overflow-y-auto">
      <div className="max-w-7xl mx-auto">
        <Tabs
          defaultActiveKey="tools"
          items={[
            {
              key: 'tools',
              label: (
                <span className="flex items-center gap-2">
                  <Wrench size={16} />
                  MCP工具
                </span>
              ),
              children: (
                <div className="space-y-4">
                  <Card
                    title={
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <Server size={18} />
                          <span>MCP服务器</span>
                        </div>
                        <Button
                          type="primary"
                          icon={<Plus size={16} />}
                          onClick={() => setServerModalVisible(true)}
                        >
                          添加服务器
                        </Button>
                      </div>
                    }
                  >
                    {servers.length === 0 ? (
                      <Empty description="暂无服务器配置" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                    ) : (
                      <div className="space-y-3">
                        {servers.map((server: MCPServer) => (
                          <div
                            key={server.id}
                            className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:shadow-md transition-shadow"
                          >
                            <div className="flex items-center gap-3">
                              <div
                                className={`w-10 h-10 rounded-full flex items-center justify-center ${server.isEnabled ? 'bg-green-100' : 'bg-gray-100'
                                  }`}
                              >
                                <Server
                                  size={20}
                                  className={
                                    server.isEnabled ? 'text-green-600' : 'text-gray-400'
                                  }
                                />
                              </div>
                              <div>
                                <div className="flex items-center gap-2">
                                  <span className="font-medium">{server.serverName}</span>
                                  <Tag color={server.isEnabled ? 'green' : 'default'}>
                                    {server.isEnabled ? '已启用' : '已禁用'}
                                  </Tag>
                                  <Tag>{server.serverType || 'http'}</Tag>
                                </div>
                                <div className="text-xs text-gray-400 mt-1 space-y-0.5">
                                  {server.config?.url && <div>URL: {server.config.url}</div>}
                                  {server.config?.command && (
                                    <div>Command: {server.config.command}</div>
                                  )}
                                </div>
                              </div>
                            </div>
                            <div className="flex items-center gap-1">
                              <Tooltip title={server.isEnabled ? '停用' : '启用'}>
                                <Popconfirm
                                  title={`确定${server.isEnabled ? '停用' : '启用'
                                    }此服务器？`}
                                  onConfirm={() => toggleMutation.mutate(server.serverName)}
                                  okText="确定"
                                  cancelText="取消"
                                >
                                  <Button
                                    type="text"
                                    size="small"
                                    icon={
                                      <PowerOff
                                        size={14}
                                        className={
                                          server.isEnabled
                                            ? 'text-green-500'
                                            : 'text-gray-400'
                                        }
                                      />
                                    }
                                  />
                                </Popconfirm>
                              </Tooltip>
                              <Tooltip title="验证可用性">
                                <Button
                                  type="text"
                                  size="small"
                                  icon={<CheckCircle size={14} />}
                                  onClick={() => handleValidate(server)}
                                  loading={validateMutation.isPending}
                                />
                              </Tooltip>
                              <Popconfirm
                                title="确定删除此服务器？"
                                onConfirm={() => deleteServerMutation.mutate(server.serverName)}
                                okText="确定"
                                cancelText="取消"
                              >
                                <Tooltip title="删除">
                                  <Button type="text" size="small" danger icon={<Trash2 size={14} />} />
                                </Tooltip>
                              </Popconfirm>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </Card>

                  {servers.filter((s: MCPServer) => s.isEnabled).length > 0 && (
                    <Card title="已启用服务器的工具">
                      <div className="text-sm text-gray-500">
                        在聊天页面中选择"专家模式"可使用MCP工具。当前已启用 {servers.filter((s: MCPServer) => s.isEnabled).length} 个服务器。
                      </div>
                    </Card>
                  )}
                </div>
              ),
            },
            {
              key: 'agent',
              label: (
                <span className="flex items-center gap-2">
                  <Bot size={16} />
                  Agent运行
                </span>
              ),
              children: (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card title="运行MCP Agent">
                    <div className="space-y-4">
                      <div>
                        <label className="block text-sm text-gray-600 mb-2">输入任务描述</label>
                        <TextArea
                          value={agentQuery}
                          onChange={(e) => setAgentQuery(e.target.value)}
                          placeholder="例如：帮我搜索最新的AI新闻"
                          rows={4}
                        />
                      </div>
                      <Button
                        type="primary"
                        icon={<Send size={16} />}
                        onClick={handleRunAgent}
                        loading={agentLoading}
                        disabled={!agentQuery.trim()}
                        block
                      >
                        运行Agent
                      </Button>
                    </div>
                  </Card>
                  <Card title="执行结果">
                    <pre className="text-xs font-mono bg-gray-900 text-green-400 p-4 rounded-lg min-h-[200px] max-h-[50vh] overflow-y-auto whitespace-pre-wrap">
                      {output || '在左侧输入任务描述并点击"运行Agent"查看结果...'}
                    </pre>
                  </Card>
                </div>
              ),
            },
          ]}
        />
      </div>

      <Modal
        title="添加MCP服务器"
        open={serverModalVisible}
        onCancel={() => setServerModalVisible(false)}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleAddServer}
          initialValues={{ transport: 'http' }}
        >
          <Form.Item
            name="server_name"
            label="服务器名称"
            rules={[{ required: true, message: '请输入服务器名称' }]}
          >
            <Input placeholder="输入服务器名称" />
          </Form.Item>

          <Form.Item
            name="transport"
            label="传输类型"
            rules={[{ required: true, message: '请选择传输类型' }]}
          >
            <Select>
              <Option value="http">HTTP</Option>
              <Option value="sse">SSE</Option>
              <Option value="stdio">STDIO</Option>
            </Select>
          </Form.Item>

          <Form.Item
            noStyle
            shouldUpdate={(prev, cur) => prev.transport !== cur.transport}
          >
            {({ getFieldValue }) => {
              const transport = getFieldValue('transport');
              if (transport === 'stdio') {
                return (
                  <Form.Item
                    name="url"
                    label="命令"
                    rules={[{ required: true, message: '请输入命令' }]}
                  >
                    <Input placeholder="例如: python -m mcp_server" />
                  </Form.Item>
                );
              }
              return (
                <Form.Item
                  name="url"
                  label="URL"
                  rules={[{ required: transport !== 'stdio', message: '请输入URL' }]}
                >
                  <Input placeholder={transport === 'sse' ? 'http://localhost:8000/sse' : 'http://localhost:8000/mcp'} />
                </Form.Item>
              );
            }}
          </Form.Item>

          <Form.Item name="api_key" label="API Key">
            <Input.Password placeholder="可选" />
          </Form.Item>

          <Form.Item name="extra_headers" label="Extra Headers (JSON)">
            <TextArea
              rows={3}
              placeholder='{"X-Custom": "value"}'
              className="font-mono text-xs"
            />
          </Form.Item>

          <Form.Item className="mb-0">
            <Space className="w-full justify-end">
              <Button onClick={() => setServerModalVisible(false)}>取消</Button>
              <Button type="primary" htmlType="submit" loading={saveServerMutation.isPending}>
                保存
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
