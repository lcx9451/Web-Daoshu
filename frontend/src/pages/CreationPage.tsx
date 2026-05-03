import { useState } from 'react';
import { Tabs, Card, Form, Input, Button, Select, Image, Empty } from 'antd';
import { Image as ImageIcon, Video, Music } from 'lucide-react';
import { useMutation } from '@tanstack/react-query';
import { apiClient } from '@/services/api';

const { TextArea } = Input;
const { Option } = Select;

export function CreationPage() {
  const [activeTab, setActiveTab] = useState('qwen-image');
  const [form] = Form.useForm();

  // ========== Results ==========
  const [imageResults, setImageResults] = useState<string[]>([]);
  const [wanImageResults, setWanImageResults] = useState<string[]>([]);
  const [videoResult, setVideoResult] = useState<string | null>(null);
  const [ttsResult, setTtsResult] = useState<string | null>(null);

  // ========== Qwen Image ==========
  const qwenImageMutation = useMutation({
    mutationFn: (data: { prompt: string; negative_prompt?: string; n?: number; size?: string }) =>
      apiClient.generateQwenImage(data),
    onSuccess: (data) => {
      if (data?.urls) setImageResults(data.urls);
    },
  });

  // ========== Wan Image ==========
  const wanImageMutation = useMutation({
    mutationFn: (data: { prompt: string; negative_prompt?: string; n?: number; size?: string }) =>
      apiClient.generateWanImage(data),
    onSuccess: (data) => {
      if (data?.urls) setWanImageResults(data.urls);
    },
  });

  // ========== Wan Video ==========
  const wanVideoMutation = useMutation({
    mutationFn: (data: { prompt: string; negative_prompt?: string; duration?: string; size?: string; camera_motion?: string; audio_url?: string }) =>
      apiClient.generateWanVideo(data),
    onSuccess: (data) => {
      if (data?.url) setVideoResult(data.url);
    },
  });

  // ========== TTS ==========
  const ttsMutation = useMutation({
    mutationFn: (data: { text: string; voice?: string }) => apiClient.generateTTS(data),
    onSuccess: (data) => {
      if (data?.url) setTtsResult(data.url);
    },
  });

  const handleGenerate = async (values: any) => {
    switch (activeTab) {
      case 'qwen-image':
        await qwenImageMutation.mutateAsync({
          prompt: values.prompt,
          negative_prompt: values.negative_prompt || undefined,
          n: values.n || 1,
          size: values.size || '1024x1024',
        });
        break;
      case 'wan-image':
        await wanImageMutation.mutateAsync({
          prompt: values.prompt,
          negative_prompt: values.negative_prompt || undefined,
          n: values.n || 1,
          size: values.size || '1024x1024',
        });
        break;
      case 'video':
        await wanVideoMutation.mutateAsync({
          prompt: values.prompt,
          negative_prompt: values.negative_prompt || undefined,
          duration: values.duration || '5',
          size: values.size || '1280x720',
          camera_motion: values.camera_motion || 'normal',
          audio_url: values.audio_url || undefined,
        });
        break;
      case 'tts':
        await ttsMutation.mutateAsync({
          text: values.text,
          voice: values.voice || 'Cherry',
        });
        break;
    }
  };

  const tabItems = [
    {
      key: 'qwen-image',
      label: (
        <span className="flex items-center gap-2">
          <ImageIcon size={16} />
          通义万相图片
        </span>
      ),
    },
    {
      key: 'wan-image',
      label: (
        <span className="flex items-center gap-2">
          <ImageIcon size={16} />
          万相图片
        </span>
      ),
    },
    {
      key: 'video',
      label: (
        <span className="flex items-center gap-2">
          <Video size={16} />
          万相视频
        </span>
      ),
    },
    {
      key: 'tts',
      label: (
        <span className="flex items-center gap-2">
          <Music size={16} />
          通义TTS
        </span>
      ),
    },
  ];

  return (
    <div className="h-full p-6 overflow-y-auto">
      <div className="max-w-6xl mx-auto">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-1">
            <Card title="创作设置" className="sticky top-0">
              <Tabs activeKey={activeTab} onChange={setActiveTab} items={tabItems} size="small" />
              <Form form={form} layout="vertical" onFinish={handleGenerate} className="mt-4">
                {(activeTab === 'qwen-image' || activeTab === 'wan-image') && (
                  <>
                    <Form.Item
                      name="prompt"
                      label="提示词"
                      rules={[{ required: true, message: '请输入提示词' }]}
                      initialValue="一个中国风美女"
                    >
                      <TextArea rows={4} placeholder="描述你想要生成的图片..." />
                    </Form.Item>
                    <Form.Item name="negative_prompt" label="反向提示词">
                      <TextArea rows={2} placeholder="不想要的元素（可选）" />
                    </Form.Item>
                    <div className="grid grid-cols-2 gap-3">
                      <Form.Item name="n" label="生成数量" initialValue={1}>
                        <Select>
                          {[1, 2, 3, 4].map((n) => (
                            <Option key={n} value={n}>{n}张</Option>
                          ))}
                        </Select>
                      </Form.Item>
                      <Form.Item name="size" label="尺寸" initialValue="1024x1024">
                        <Select>
                          <Option value="1024x1024">1024×1024</Option>
                          <Option value="768x1024">768×1024</Option>
                          <Option value="1024x768">1024×768</Option>
                          <Option value="512x512">512×512</Option>
                        </Select>
                      </Form.Item>
                    </div>
                  </>
                )}

                {activeTab === 'video' && (
                  <>
                    <Form.Item
                      name="prompt"
                      label="提示词"
                      rules={[{ required: true, message: '请输入提示词' }]}
                      initialValue="一个史诗级可爱的场景"
                    >
                      <TextArea rows={4} placeholder="描述你想要生成的视频..." />
                    </Form.Item>
                    <Form.Item name="audio_url" label="音频URL">
                      <Input placeholder="可选，视频背景音乐URL" />
                    </Form.Item>
                    <Form.Item name="negative_prompt" label="反向提示词">
                      <TextArea rows={2} placeholder="不想要的元素（可选）" />
                    </Form.Item>
                    <div className="grid grid-cols-2 gap-3">
                      <Form.Item name="duration" label="时长" initialValue="5">
                        <Select>
                          <Option value="5">5秒</Option>
                          <Option value="10">10秒</Option>
                        </Select>
                      </Form.Item>
                      <Form.Item name="size" label="尺寸" initialValue="1280x720">
                        <Select>
                          <Option value="1280x720">1280×720</Option>
                          <Option value="1920x1080">1920×1080</Option>
                        </Select>
                      </Form.Item>
                    </div>
                    <Form.Item name="camera_motion" label="镜头类型" initialValue="normal">
                      <Select>
                        <Option value="normal">普通</Option>
                        <Option value="horizontal_panning">水平平移</Option>
                        <Option value="vertical_panning">垂直平移</Option>
                        <Option value="circular">圆形</Option>
                      </Select>
                    </Form.Item>
                  </>
                )}

                {activeTab === 'tts' && (
                  <>
                    <Form.Item
                      name="text"
                      label="合成文本"
                      rules={[{ required: true, message: '请输入文本' }]}
                      initialValue="大家好，欢迎来到我的直播间！今天给大家带来一款超级好用的产品..."
                    >
                      <TextArea rows={6} placeholder="输入要合成语音的文本..." />
                    </Form.Item>
                    <Form.Item name="voice" label="音色" initialValue="Cherry">
                      <Select>
                        <Option value="Cherry">Cherry - 知性女声</Option>
                        <Option value="Sam">Sam - 磁性男声</Option>
                        <Option value="Zhiming">Zhiming - 稳重男声</Option>
                        <Option value="Zhixia">Zhixia - 温婉女声</Option>
                        <Option value="Amber">Amber - 活力女声</Option>
                      </Select>
                    </Form.Item>
                  </>
                )}

                <Form.Item>
                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={
                      qwenImageMutation.isPending ||
                      wanImageMutation.isPending ||
                      wanVideoMutation.isPending ||
                      ttsMutation.isPending
                    }
                    block
                    size="large"
                  >
                    生成
                  </Button>
                </Form.Item>
              </Form>
            </Card>
          </div>

          <div className="lg:col-span-2">
            <Card title="生成结果">
              {(activeTab === 'qwen-image' || activeTab === 'wan-image') && (
                <>
                  {(activeTab === 'qwen-image' ? imageResults : wanImageResults).length === 0 ? (
                    <Empty description="输入提示词并点击生成" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                  ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      {(activeTab === 'qwen-image' ? imageResults : wanImageResults).map((url, idx) => (
                        <Image
                          key={idx}
                          src={url}
                          alt={`生成图片 ${idx + 1}`}
                          className="w-full rounded-lg object-cover"
                          style={{ aspectRatio: '1/1' }}
                          fallback="data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMjAwIiBoZWlnaHQ9IjIwMCIgZmlsbD0iI2YzZjRmNiIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iLjNlbSIgZmlsbD0iIzliYTFhNiI+5Yqg6L295aSx6LSlPC90ZXh0Pjwvc3ZnPg=="
                        />
                      ))}
                    </div>
                  )}
                </>
              )}

              {activeTab === 'video' && (
                <>
                  {!videoResult ? (
                    <Empty description="输入提示词并点击生成视频" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                  ) : (
                    <video
                      src={videoResult}
                      controls
                      className="w-full rounded-lg"
                      style={{ maxHeight: 400 }}
                    />
                  )}
                </>
              )}

              {activeTab === 'tts' && (
                <>
                  {!ttsResult ? (
                    <Empty description="输入文本并点击合成" image={Empty.PRESENTED_IMAGE_SIMPLE} />
                  ) : (
                    <div className="space-y-2">
                      <audio src={ttsResult} controls className="w-full" />
                      <div className="text-xs text-gray-400 break-all">URL: {ttsResult}</div>
                    </div>
                  )}
                </>
              )}
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
