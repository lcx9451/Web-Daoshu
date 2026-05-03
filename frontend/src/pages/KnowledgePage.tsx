import { useState, useRef, useCallback } from 'react';
import {
  Card,
  Button,
  Upload,
  Space,
  Modal,
  Form,
  Input,
  Select,
  Empty,
  Tooltip,
  Popconfirm,
  Tag,
  Tabs,
  App,
  InputNumber,
  Divider,
  Badge,
  Spin,
  Progress,
  Avatar,
  Typography,
  Collapse,
  Switch,
  Drawer,
  Dropdown,
} from 'antd';
import {
  Plus,
  Upload as UploadIcon,
  FileText,
  Trash2,
  BookOpen,
  MessageSquare,
  Eye,
  Rocket,
  FileCheck,
  Loader2,
  AlertCircle,
  Send,
  Sparkles,
  FolderOpen,
  Edit3,
  MoreVertical,
  Copy,
  Clock,
  Globe,
  Lock,
  Search as SearchIcon,
  ChevronRight,
  X,
  RefreshCw,
  FileSpreadsheet,
  FileCode,
  FileCode2,
} from 'lucide-react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/services/api';
import type { KnowledgeBase, Document, SplitPreviewResult } from '@/types';

const SearchInput = Input.Search;
const TextArea = Input.TextArea;
const { Option } = Select;
const { Paragraph, Text, Title } = Typography;
const { Panel } = Collapse;

const SPLIT_STRATEGIES = [
  { value: 'recursive', label: '递归分割' },
  { value: 'fixed_size', label: '固定大小' },
  { value: 'paragraph', label: '段落分割' },
  { value: 'sentence', label: '句子分割' },
  { value: 'semantic', label: '语义分割' },
];

const getFileIcon = (fileType: string) => {
  const type = fileType?.toLowerCase() || '';
  if (type.includes('pdf')) return <FileText size={18} className="text-red-500" />;
  if (type.includes('word') || type.includes('doc')) return <FileText size={18} className="text-blue-500" />;
  if (type.includes('excel') || type.includes('csv')) return <FileSpreadsheet size={18} className="text-green-500" />;
  if (type.includes('code') || type.includes('json') || type.includes('html')) return <FileCode size={18} className="text-purple-500" />;
  if (type.includes('md')) return <FileCode2 size={18} className="text-orange-500" />;
  return <FileText size={18} className="text-gray-400" />;
};

const formatFileSize = (bytes: number): string => {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
};

const formatDate = (dateStr: string): string => {
  if (!dateStr) return '-';
  const date = new Date(dateStr);
  return date.toLocaleDateString('zh-CN', { year: 'numeric', month: 'short', day: 'numeric' });
};

const StatusIcon = ({ status }: { status: string }) => {
  switch (status) {
    case 'completed':
    case 'processed':
      return <FileCheck size={16} className="text-green-500" />;
    case 'processing':
      return <Loader2 size={16} className="text-blue-500 animate-spin" />;
    case 'failed':
    case 'error':
      return <AlertCircle size={16} className="text-red-500" />;
    default:
      return <Clock size={16} className="text-gray-400" />;
  }
};

const StatusBadge = ({ status, processingStatus }: { status?: string; processingStatus?: string }) => {
  const st = processingStatus || status || '';
  const config: Record<string, { color: string; text: string }> = {
    completed: { color: 'success', text: '已完成' },
    processed: { color: 'success', text: '已处理' },
    processing: { color: 'processing', text: '处理中' },
    failed: { color: 'error', text: '失败' },
    error: { color: 'error', text: '错误' },
    uploading: { color: 'default', text: '上传中' },
    pending: { color: 'default', text: '待处理' },
  };
  const { color, text } = config[st] || { color: 'default', text: st || '未知' };
  return <Tag color={color} icon={<StatusIcon status={st} />}>{text}</Tag>;
};

export function KnowledgePage() {
  const [selectedKbId, setSelectedKbId] = useState<number | null>(null);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [editKbModalVisible, setEditKbModalVisible] = useState(false);
  const [editKbData, setEditKbData] = useState<KnowledgeBase | null>(null);
  const [kbSearch, setKbSearch] = useState('');
  const [form] = Form.useForm();
  const [editForm] = Form.useForm();
  const queryClient = useQueryClient();
  const { message } = App.useApp();

  const { data: knowledgeBases = [], isLoading: kbLoading } = useQuery({
    queryKey: ['knowledgeBases'],
    queryFn: async () => {
      const result = await apiClient.getKnowledgeBases();
      return Array.isArray(result) ? result : [];
    },
  });

  const filteredKnowledgeBases = knowledgeBases.filter(kb =>
    kb.name.toLowerCase().includes(kbSearch.toLowerCase())
  );

  const selectedKb = knowledgeBases.find(kb => kb.id === selectedKbId);

  const { data: documents = [], isLoading: docLoading } = useQuery({
    queryKey: ['documents', selectedKbId],
    queryFn: async () => {
      if (!selectedKbId) return [];
      return await apiClient.getKnowledgeBaseDocuments(selectedKbId);
    },
    enabled: !!selectedKbId,
  });

  const completedDocs = documents.filter(d => d.isProcessed || d.processingStatus === 'completed').length;

  const createKbMutation = useMutation({
    mutationFn: (data: { name: string; description?: string; isPublic?: boolean }) => apiClient.createKnowledgeBase(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledgeBases'] });
      setCreateModalVisible(false);
      form.resetFields();
      message.success('知识库创建成功');
    },
    onError: (err: Error) => message.error(err.message || '创建失败'),
  });

  const updateKbMutation = useMutation({
    mutationFn: ({ kbId, data }: { kbId: number; data: { name?: string; description?: string; isPublic?: boolean } }) =>
      apiClient.updateKnowledgeBase(kbId, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledgeBases'] });
      setEditKbModalVisible(false);
      editForm.resetFields();
      message.success('知识库更新成功');
    },
    onError: (err: Error) => message.error(err.message || '更新失败'),
  });

  const deleteKbMutation = useMutation({
    mutationFn: (kbId: number) => apiClient.deleteKnowledgeBase(kbId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledgeBases'] });
      if (selectedKbId) setSelectedKbId(null);
      message.success('知识库已删除');
    },
    onError: (err: Error) => message.error(err.message || '删除失败'),
  });

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadPreviewVisible, setUploadPreviewVisible] = useState(false);
  const [splitPreviewData, setSplitPreviewData] = useState<Record<string, SplitPreviewResult> | null>(null);
  const [selectedStrategy, setSelectedStrategy] = useState('recursive');
  const [chunkSize, setChunkSize] = useState(1000);
  const [chunkOverlap, setChunkOverlap] = useState(200);

  const uploadMutation = useMutation({
    mutationFn: async ({ file, kbId, strategy, cSize, cOverlap }: {
      file: File; kbId: number; strategy: string; cSize: number; cOverlap: number;
    }) => {
      return apiClient.uploadDocument(kbId, file, {
        split_strategy: strategy,
        chunk_size: cSize,
        chunk_overlap: cOverlap,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', selectedKbId] });
      setUploadFile(null);
      message.success('文档上传成功');
    },
    onError: (err: Error) => message.error(err.message || '上传失败'),
  });

  const previewSplitMutation = useMutation({
    mutationFn: (file: File) => apiClient.previewSplit(file),
    onSuccess: (data) => {
      if (data && data.strategies) {
        setSplitPreviewData(data.strategies);
        setUploadPreviewVisible(true);
      }
    },
    onError: (err: Error) => message.error(err.message || '预览失败'),
  });

  const deleteDocMutation = useMutation({
    mutationFn: (docId: number) => apiClient.deleteDocument(docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', selectedKbId] });
      message.success('文档已删除');
    },
    onError: (err: Error) => message.error(err.message || '删除失败'),
  });

  const reprocessDocMutation = useMutation({
    mutationFn: (docId: number) => apiClient.reprocessDocument(docId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents', selectedKbId] });
      message.success('文档重新处理中');
    },
    onError: (err: Error) => message.error(err.message || '重新处理失败'),
  });

  // Chat states
  const [chatQuestion, setChatQuestion] = useState('');
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'user' | 'assistant'; content: string; sources?: any[] }>>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatTopK, setChatTopK] = useState(5);
  const [chatTemperature, setChatTemperature] = useState(0.7);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const handleKnowledgeChat = useCallback(async () => {
    if (!selectedKbId || !chatQuestion.trim()) return;
    const question = chatQuestion;
    setChatMessages(prev => [...prev, { role: 'user', content: question }]);
    setChatQuestion('');
    setChatLoading(true);

    try {
      const assistantMsg = { role: 'assistant' as const, content: '', sources: undefined as any[] | undefined };
      setChatMessages(prev => [...prev, assistantMsg]);

      // 使用局部变量累积内容，避免 React 状态更新问题
      let fullContent = '';

      await apiClient.knowledgeChat(
        {
          knowledge_base_id: selectedKbId,
          query: question,
          top_k: chatTopK,
          temperature: chatTemperature,
        },
        (data) => {
          if (data.type === 'content' && typeof data.content === 'string') {
            fullContent += data.content;
            setChatMessages(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              if (last && last.role === 'assistant') {
                last.content = fullContent;
              }
              return updated;
            });
          } else if (data.type === 'sources') {
            setChatMessages(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              if (last && last.role === 'assistant') {
                last.sources = data.sources;
              }
              return updated;
            });
          } else if (data.type === 'error') {
            setChatMessages(prev => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              if (last && last.role === 'assistant') {
                last.content = fullContent + '\n\n❌ 错误: ' + data.content;
              }
              return updated;
            });
          }
          chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
        }
      );
    } catch (err: any) {
      message.error(err.message);
      setChatMessages(prev => {
        const updated = [...prev];
        const last = updated[updated.length - 1];
        if (last && last.role === 'assistant') {
          last.content += '\n\n❌ 请求失败: ' + err.message;
        }
        return updated;
      });
    } finally {
      setChatLoading(false);
    }
  }, [selectedKbId, chatQuestion, chatTopK, chatTemperature]);

  return (
    <div className="h-full bg-gradient-to-br from-slate-50 via-blue-50/30 to-indigo-50/30 overflow-hidden">
      <div className="h-full flex flex-col">
        {/* Header */}
        <div className="bg-white/80 backdrop-blur-md border-b border-gray-200/50 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
              <BookOpen size={20} className="text-white" />
            </div>
            <div>
              <Title level={4} className="!mb-0 !text-gray-800">知识库</Title>
              <Text className="text-gray-400 text-xs">管理文档、构建知识体系、智能问答</Text>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex-1 overflow-hidden">
          <Tabs
            defaultActiveKey="manage"
            className="h-full flex flex-col px-4 pt-2"
            tabBarStyle={{ marginBottom: 0, borderBottom: '1px solid #f0f0f0' }}
            items={[
              {
                key: 'manage',
                label: (
                  <span className="flex items-center gap-2 px-1">
                    <FolderOpen size={16} />
                    知识库管理
                  </span>
                ),
                children: (
                  <div className="flex h-[calc(100vh-180px)] gap-4 overflow-hidden">
                    {/* Left: KB List */}
                    <div className="w-72 xl:w-80 flex-shrink-0 flex flex-col pt-2">
                      {/* Create Button */}
                      <Button
                        type="primary"
                        block
                        size="large"
                        icon={<Plus size={16} />}
                        onClick={() => setCreateModalVisible(true)}
                        className="rounded-xl bg-gradient-to-r from-blue-500 to-indigo-600 border-0 shadow-lg shadow-blue-500/20 h-11 mb-3"
                      >
                        新建知识库
                      </Button>

                      {/* Search */}
                      <SearchInput
                        placeholder="搜索知识库..."
                        value={kbSearch}
                        onChange={e => setKbSearch(e.target.value)}
                        allowClear
                        className="rounded-xl mb-3"
                      />

                      {/* KB List */}
                      <div className="flex-1 overflow-y-auto space-y-2 pr-1">
                        {kbLoading ? (
                          <div className="flex items-center justify-center py-12">
                            <Spin size="large" />
                          </div>
                        ) : filteredKnowledgeBases.length === 0 ? (
                          <div className="text-center py-12">
                            <FolderOpen size={40} className="mx-auto text-gray-300 mb-3" />
                            <p className="text-gray-400 text-sm">
                              {kbSearch ? '未找到匹配的知识库' : '暂无知识库'}
                            </p>
                            {!kbSearch && (
                              <p className="text-gray-300 text-xs mt-1">点击"新建知识库"开始创建</p>
                            )}
                          </div>
                        ) : (
                          filteredKnowledgeBases.map(kb => (
                            <div
                              key={kb.id}
                              className={`group relative rounded-xl p-3 cursor-pointer transition-all duration-200 ${selectedKbId === kb.id
                                ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-500/25'
                                : 'bg-white hover:bg-gray-50 border border-gray-100 hover:border-blue-200 hover:shadow-md'
                                }`}
                              onClick={() => setSelectedKbId(kb.id)}
                            >
                              <div className="flex items-start gap-3">
                                <div className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 mt-0.5 ${selectedKbId === kb.id ? 'bg-white/20' : 'bg-blue-50'
                                  }`}>
                                  <BookOpen size={16} className={selectedKbId === kb.id ? 'text-white' : 'text-blue-500'} />
                                </div>
                                <div className="flex-1 min-w-0">
                                  <div className="flex items-center justify-between">
                                    <div className={`text-sm font-semibold truncate ${selectedKbId === kb.id ? 'text-white' : 'text-gray-800'}`}>
                                      {kb.name}
                                    </div>
                                    {selectedKbId === kb.id && (
                                      <Dropdown
                                        menu={{
                                          items: [
                                            {
                                              key: 'edit',
                                              label: '编辑',
                                              icon: <Edit3 size={14} />,
                                              onClick: (e) => {
                                                e.domEvent.stopPropagation();
                                                setEditKbData(kb);
                                                editForm.setFieldsValue({ name: kb.name, description: kb.description, isPublic: kb.isPublic });
                                                setEditKbModalVisible(true);
                                              }
                                            },
                                            {
                                              key: 'delete',
                                              label: <span className="text-red-500">删除</span>,
                                              icon: <Trash2 size={14} className="text-red-500" />,
                                              danger: true,
                                              onClick: (e) => {
                                                e.domEvent.stopPropagation();
                                                Modal.confirm({
                                                  title: '确认删除',
                                                  content: `确定要删除知识库"${kb.name}"吗？此操作不可撤销。`,
                                                  okText: '确定删除',
                                                  okType: 'danger',
                                                  cancelText: '取消',
                                                  onOk: () => deleteKbMutation.mutate(kb.id),
                                                });
                                              }
                                            }
                                          ]
                                        }}
                                        trigger={['click']}
                                      >
                                        <Button
                                          type="text"
                                          size="small"
                                          icon={<MoreVertical size={14} />}
                                          className={selectedKbId === kb.id ? 'text-white hover:text-white hover:bg-white/20' : 'text-gray-400 hover:text-gray-600'}
                                          onClick={(e) => e.stopPropagation()}
                                        />
                                      </Dropdown>
                                    )}
                                  </div>
                                  <div className={`text-xs mt-1 truncate ${selectedKbId === kb.id ? 'text-blue-100' : 'text-gray-400'}`}>
                                    {kb.documentCount || 0} 个文档 · {formatDate(kb.createdAt)}
                                  </div>
                                </div>
                              </div>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    {/* Right: Content Area */}
                    <div className="flex-1 overflow-y-auto">
                      {!selectedKb ? (
                        <div className="flex items-center justify-center h-full">
                          <div className="text-center">
                            <div className="w-24 h-24 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-3xl flex items-center justify-center mx-auto mb-6">
                              <FolderOpen size={40} className="text-blue-400" />
                            </div>
                            <Title level={3} className="!mb-2 !text-gray-700">选择一个知识库</Title>
                            <Text className="text-gray-400">从左侧列表选择一个知识库，或创建新的知识库开始使用</Text>
                          </div>
                        </div>
                      ) : (
                        <div className="space-y-4">
                          {/* KB Info Card */}
                          <Card className="border-0 shadow-sm bg-gradient-to-r from-blue-500 to-indigo-600 text-white overflow-hidden">
                            <div className="absolute top-0 right-0 w-64 h-64 bg-white/5 rounded-full -translate-y-1/2 translate-x-1/4" />
                            <div className="absolute bottom-0 left-1/3 w-48 h-48 bg-white/5 rounded-full translate-y-1/2" />
                            <div className="relative flex items-start justify-between">
                              <div className="flex items-start gap-4">
                                <Avatar size={56} className="bg-white/20 backdrop-blur-sm border-2 border-white/30">
                                  <BookOpen size={28} />
                                </Avatar>
                                <div>
                                  <Title level={3} className="!mb-1 !text-white">{selectedKb.name}</Title>
                                  <Paragraph className="!mb-2 !text-blue-100">
                                    {selectedKb.description || '暂无描述'}
                                  </Paragraph>
                                  <Space size="large">
                                    <div className="flex items-center gap-1.5 text-blue-100">
                                      {selectedKb.isPublic ? <Globe size={14} /> : <Lock size={14} />}
                                      <span className="text-sm">{selectedKb.isPublic ? '公开' : '私有'}</span>
                                    </div>
                                    <div className="flex items-center gap-1.5 text-blue-100">
                                      <Clock size={14} />
                                      <span className="text-sm">创建于 {formatDate(selectedKb.createdAt)}</span>
                                    </div>
                                  </Space>
                                </div>
                              </div>
                              <div className="flex items-center gap-8">
                                <div className="text-center">
                                  <div className="text-3xl font-bold">{selectedKb.documentCount}</div>
                                  <div className="text-blue-100 text-xs mt-1">总文档</div>
                                </div>
                                <div className="w-px h-12 bg-white/20" />
                                <div className="text-center">
                                  <div className="text-3xl font-bold">{completedDocs}</div>
                                  <div className="text-blue-100 text-xs mt-1">已完成</div>
                                </div>
                              </div>
                            </div>
                          </Card>

                          {/* Upload Section */}
                          <Card
                            title={
                              <div className="flex items-center gap-2">
                                <div className="w-8 h-8 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-lg flex items-center justify-center">
                                  <UploadIcon size={16} className="text-blue-600" />
                                </div>
                                <span className="font-semibold">上传文档</span>
                              </div>
                            }
                            className="border-0 shadow-sm"
                          >
                            <div className="space-y-4">
                              <div className="flex flex-wrap gap-4 items-end">
                                <div>
                                  <label className="block text-xs text-gray-500 mb-1.5 font-medium">分割策略</label>
                                  <Select value={selectedStrategy} onChange={setSelectedStrategy} style={{ width: 130 }}>
                                    {SPLIT_STRATEGIES.map(s => (
                                      <Option key={s.value} value={s.value}>{s.label}</Option>
                                    ))}
                                  </Select>
                                </div>
                                <div>
                                  <label className="block text-xs text-gray-500 mb-1.5 font-medium">块大小</label>
                                  <InputNumber min={100} max={5000} value={chunkSize} onChange={v => setChunkSize(v || 1000)} style={{ width: 90 }} />
                                </div>
                                <div>
                                  <label className="block text-xs text-gray-500 mb-1.5 font-medium">重叠</label>
                                  <InputNumber min={0} max={1000} value={chunkOverlap} onChange={v => setChunkOverlap(v || 200)} style={{ width: 90 }} />
                                </div>
                                <Upload
                                  beforeUpload={(file) => {
                                    setUploadFile(file);
                                    return false;
                                  }}
                                  showUploadList={false}
                                  accept=".pdf,.docx,.doc,.txt,.csv,.json,.html,.md,.xlsx,.xls"
                                >
                                  <Button icon={<UploadIcon size={15} />} className="rounded-lg">
                                    {uploadFile ? uploadFile.name : '选择文件'}
                                  </Button>
                                </Upload>
                                <Button
                                  icon={<Eye size={15} />}
                                  onClick={() => uploadFile && previewSplitMutation.mutate(uploadFile)}
                                  loading={previewSplitMutation.isPending}
                                  disabled={!uploadFile}
                                >
                                  预览分割
                                </Button>
                                <Button
                                  type="primary"
                                  icon={<Rocket size={15} />}
                                  onClick={() => {
                                    if (!uploadFile) return message.warning('请先选择文件');
                                    uploadMutation.mutate({
                                      file: uploadFile,
                                      kbId: selectedKb.id,
                                      strategy: selectedStrategy,
                                      cSize: chunkSize,
                                      cOverlap: chunkOverlap,
                                    });
                                  }}
                                  loading={uploadMutation.isPending}
                                  disabled={!uploadFile}
                                  className="bg-gradient-to-r from-blue-500 to-indigo-600 border-0"
                                >
                                  上传
                                </Button>
                              </div>
                            </div>
                          </Card>

                          {/* Document List */}
                          <Card
                            title={
                              <div className="flex items-center gap-2">
                                <div className="w-8 h-8 bg-gradient-to-br from-emerald-100 to-green-100 rounded-lg flex items-center justify-center">
                                  <FileText size={16} className="text-emerald-600" />
                                </div>
                                <span className="font-semibold">文档列表</span>
                                <Badge count={documents.length} style={{ backgroundColor: '#10b981' }} />
                              </div>
                            }
                            className="border-0 shadow-sm"
                          >
                            {docLoading ? (
                              <div className="flex items-center justify-center py-12">
                                <Spin />
                              </div>
                            ) : documents.length === 0 ? (
                              <div className="text-center py-12">
                                <FileText size={40} className="mx-auto text-gray-300 mb-3" />
                                <p className="text-gray-400 text-sm">暂无文档</p>
                              </div>
                            ) : (
                              <div className="space-y-2">
                                {documents.map(doc => (
                                  <div
                                    key={doc.id}
                                    className="group flex items-center gap-4 p-4 rounded-xl bg-gray-50/80 hover:bg-white hover:shadow-md border border-transparent hover:border-gray-100 transition-all"
                                  >
                                    <div className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${doc.isProcessed || doc.processingStatus === 'completed'
                                      ? 'bg-green-50'
                                      : doc.processingStatus === 'processing'
                                        ? 'bg-blue-50'
                                        : doc.processingStatus === 'failed' || doc.processingStatus === 'error'
                                          ? 'bg-red-50'
                                          : 'bg-gray-50'
                                      }`}>
                                      {getFileIcon(doc.fileType)}
                                    </div>
                                    <div className="flex-1 min-w-0">
                                      <div className="flex items-center gap-2 mb-1">
                                        <Text className="text-sm font-medium truncate" title={doc.originalFilename || doc.filename}>
                                          {doc.originalFilename || doc.filename}
                                        </Text>
                                        <StatusBadge status={doc.processingStatus} />
                                      </div>
                                      <div className="flex items-center gap-3 text-xs text-gray-400">
                                        <span>{formatFileSize(doc.fileSize)}</span>
                                        <span>·</span>
                                        <span>{doc.chunkCount || 0} 个分块</span>
                                        {doc.splitStrategy && (
                                          <>
                                            <span>·</span>
                                            <Tag className="!text-[10px] !py-0 !px-1.5 !m-0" color="blue">
                                              {SPLIT_STRATEGIES.find(s => s.value === doc.splitStrategy)?.label || doc.splitStrategy}
                                            </Tag>
                                          </>
                                        )}
                                      </div>
                                    </div>
                                    <Space size="small" className="opacity-0 group-hover:opacity-100 transition-opacity">
                                      {(doc.processingStatus === 'failed' || doc.processingStatus === 'error') && (
                                        <Tooltip title="重新处理">
                                          <Button
                                            type="text"
                                            size="small"
                                            icon={<RefreshCw size={14} />}
                                            onClick={() => reprocessDocMutation.mutate(doc.id)}
                                          />
                                        </Tooltip>
                                      )}
                                      <Popconfirm
                                        title="确定删除此文档？"
                                        onConfirm={() => deleteDocMutation.mutate(doc.id)}
                                        okText="确定"
                                        cancelText="取消"
                                      >
                                        <Tooltip title="删除">
                                          <Button type="text" size="small" danger icon={<Trash2 size={14} />} />
                                        </Tooltip>
                                      </Popconfirm>
                                    </Space>
                                  </div>
                                ))}
                              </div>
                            )}
                          </Card>
                        </div>
                      )}
                    </div>
                  </div>
                ),
              },
              {
                key: 'chat',
                label: (
                  <span className="flex items-center gap-2 px-1">
                    <MessageSquare size={16} />
                    知识库问答
                  </span>
                ),
                children: (
                  <div className="flex h-[calc(100vh-180px)] gap-4">
                    {/* Settings */}
                    <div className="w-64 flex-shrink-0">
                      <Card className="border-0 shadow-sm" title={
                        <div className="flex items-center gap-2">
                          <Sparkles size={16} className="text-indigo-500" />
                          <span className="font-semibold">问答设置</span>
                        </div>
                      }>
                        <div className="space-y-4">
                          <div>
                            <label className="block text-xs text-gray-500 mb-1.5 font-medium">知识库</label>
                            <Select
                              value={selectedKbId}
                              onChange={setSelectedKbId}
                              style={{ width: '100%' }}
                              placeholder="选择知识库"
                            >
                              {knowledgeBases.map(kb => (
                                <Option key={kb.id} value={kb.id}>{kb.name}</Option>
                              ))}
                            </Select>
                          </div>
                          <Divider className="my-3" />
                          <div>
                            <label className="block text-xs text-gray-500 mb-1.5 font-medium">Top-K</label>
                            <InputNumber min={1} max={20} value={chatTopK} onChange={v => setChatTopK(v || 5)} style={{ width: '100%' }} />
                          </div>
                          <div>
                            <label className="block text-xs text-gray-500 mb-1.5 font-medium">Temperature</label>
                            <InputNumber min={0} max={2} step={0.1} value={chatTemperature} onChange={v => setChatTemperature(v || 0.7)} style={{ width: '100%' }} />
                          </div>
                        </div>
                      </Card>
                    </div>

                    {/* Chat Area */}
                    <div className="flex-1 flex flex-col">
                      <Card
                        className="border-0 shadow-sm flex-1 overflow-hidden"
                        styles={{ body: { padding: 0, display: 'flex', flexDirection: 'column', height: '100%' } }}
                      >
                        <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-gradient-to-b from-slate-50/50 to-white">
                          {chatMessages.length === 0 ? (
                            <div className="flex items-center justify-center h-full">
                              <div className="text-center">
                                <div className="w-16 h-16 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
                                  <Sparkles size={28} className="text-blue-500" />
                                </div>
                                <Title level={4} className="!mb-2 !text-gray-700">开始智能问答</Title>
                                <Text className="text-gray-400">选择一个知识库，输入问题开始对话</Text>
                              </div>
                            </div>
                          ) : (
                            chatMessages.map((msg, idx) => (
                              <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                                {msg.role === 'assistant' && (
                                  <Avatar size={36} className="bg-gradient-to-br from-blue-500 to-indigo-600 mr-3 mt-1 shrink-0">
                                    <Sparkles size={18} />
                                  </Avatar>
                                )}
                                <div className={`max-w-[70%] rounded-2xl px-5 py-3 ${msg.role === 'user'
                                  ? 'bg-gradient-to-r from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-500/20'
                                  : 'bg-white text-gray-700 shadow-sm border border-gray-100'
                                  }`}>
                                  <div className="whitespace-pre-wrap text-sm leading-relaxed">
                                    {msg.content || (chatLoading && idx === chatMessages.length - 1 ? (
                                      <span className="flex items-center gap-2">
                                        <Loader2 size={14} className="animate-spin" />
                                        思考中...
                                      </span>
                                    ) : '')}
                                  </div>
                                  {msg.sources && msg.sources.length > 0 && (
                                    <div className="mt-3 pt-3 border-t border-gray-200">
                                      <div className="text-xs text-gray-400 mb-2 font-medium">参考来源</div>
                                      <div className="space-y-1.5">
                                        {msg.sources.map((s: any, si: number) => (
                                          <div key={si} className="flex items-center gap-2 text-xs">
                                            <Tag color="blue" className="!text-[10px] !py-0 !px-1.5 !m-0">
                                              {(s.relevance_score || s.score || 0).toFixed(2)}
                                            </Tag>
                                            <span className="text-gray-500 truncate">{s.document_name || '未知'}</span>
                                          </div>
                                        ))}
                                      </div>
                                    </div>
                                  )}
                                </div>
                                {msg.role === 'user' && (
                                  <Avatar size={36} className="bg-gradient-to-br from-gray-600 to-gray-700 ml-3 mt-1 shrink-0">
                                    <span className="text-xs font-medium">我</span>
                                  </Avatar>
                                )}
                              </div>
                            ))
                          )}
                          <div ref={chatEndRef} />
                        </div>

                        <div className="border-t border-gray-100 p-4 bg-white">
                          <div className="flex gap-3">
                            <TextArea
                              value={chatQuestion}
                              onChange={e => setChatQuestion(e.target.value)}
                              onKeyDown={e => {
                                if (e.key === 'Enter' && !e.shiftKey) {
                                  e.preventDefault();
                                  handleKnowledgeChat();
                                }
                              }}
                              placeholder="输入问题，按 Enter 发送..."
                              autoSize={{ minRows: 1, maxRows: 4 }}
                              className="flex-1"
                            />
                            <Button
                              type="primary"
                              icon={chatLoading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
                              onClick={handleKnowledgeChat}
                              loading={chatLoading}
                              disabled={!selectedKbId || !chatQuestion.trim()}
                              className="rounded-xl bg-gradient-to-r from-blue-500 to-indigo-600 border-0 px-6"
                            >
                              发送
                            </Button>
                          </div>
                        </div>
                      </Card>
                    </div>
                  </div>
                ),
              },
            ]}
          />
        </div>
      </div>

      {/* Create KB Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-lg flex items-center justify-center">
              <Plus size={16} className="text-blue-600" />
            </div>
            <span className="font-semibold">创建知识库</span>
          </div>
        }
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        footer={null}
        width={480}
      >
        <Form form={form} layout="vertical" onFinish={values => createKbMutation.mutate(values)} className="mt-4">
          <Form.Item name="name" label="知识库名称" rules={[{ required: true, message: '请输入名称' }]}>
            <Input placeholder="请输入知识库名称" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <TextArea rows={3} placeholder="请输入描述（可选）" />
          </Form.Item>
          <Form.Item name="isPublic" label="可见性" valuePropName="checked" initialValue={false}>
            <Switch checkedChildren="公开" unCheckedChildren="私有" />
          </Form.Item>
          <Form.Item className="mb-0 flex justify-end gap-2">
            <Button onClick={() => setCreateModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit" loading={createKbMutation.isPending} className="bg-gradient-to-r from-blue-500 to-indigo-600 border-0">
              创建
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* Edit KB Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-gradient-to-br from-blue-100 to-indigo-100 rounded-lg flex items-center justify-center">
              <Edit3 size={16} className="text-blue-600" />
            </div>
            <span className="font-semibold">编辑知识库</span>
          </div>
        }
        open={editKbModalVisible}
        onCancel={() => setEditKbModalVisible(false)}
        footer={null}
        width={480}
      >
        <Form form={editForm} layout="vertical" onFinish={values => updateKbMutation.mutate({ kbId: editKbData?.id || 0, data: values })} className="mt-4">
          <Form.Item name="name" label="知识库名称" rules={[{ required: true, message: '请输入名称' }]}>
            <Input placeholder="请输入知识库名称" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <TextArea rows={3} placeholder="请输入描述（可选）" />
          </Form.Item>
          <Form.Item name="isPublic" label="可见性" valuePropName="checked">
            <Switch checkedChildren="公开" unCheckedChildren="私有" />
          </Form.Item>
          <Form.Item className="mb-0 flex justify-end gap-2">
            <Button onClick={() => setEditKbModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit" loading={updateKbMutation.isPending} className="bg-gradient-to-r from-blue-500 to-indigo-600 border-0">
              保存
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* Split Preview Modal */}
      <Modal
        title={
          <div className="flex items-center gap-2">
            <Sparkles size={18} className="text-blue-500" />
            <span className="font-semibold">分割预览</span>
          </div>
        }
        open={uploadPreviewVisible}
        onCancel={() => setUploadPreviewVisible(false)}
        footer={null}
        width={800}
      >
        {splitPreviewData && Object.entries(splitPreviewData).map(([key, strategy]) => (
          <div key={key} className="mb-4">
            <div className="flex items-center justify-between mb-3 p-3 bg-gray-50 rounded-lg">
              <span className="font-medium text-gray-700">
                {SPLIT_STRATEGIES.find(s => s.value === key)?.label || key}
              </span>
              <Space>
                <Tag color="blue">{strategy.totalChunks} 个分块</Tag>
                <Tag>{strategy.avgLength} 字符/块</Tag>
              </Space>
            </div>
            <Collapse defaultActiveKey={[]} items={strategy.chunks.slice(0, 10).map((chunk, i) => ({
              key: String(i),
              label: (
                <div className="flex items-center justify-between w-full pr-4">
                  <span>分块 {i + 1}</span>
                  <Tag className="!m-0">{chunk.length} 字符</Tag>
                </div>
              ),
              children: (
                <div className="bg-gray-50 rounded-lg p-3 max-h-40 overflow-y-auto">
                  <pre className="text-xs text-gray-600 whitespace-pre-wrap font-mono">
                    {chunk.content}
                  </pre>
                </div>
              ),
            }))} />
            {(strategy.chunks.length > 10) && (
              <div className="text-xs text-gray-400 text-center mt-2">
                仅展示前 10 个分块，共 {strategy.chunks.length} 个
              </div>
            )}
          </div>
        ))}
      </Modal>
    </div>
  );
}
