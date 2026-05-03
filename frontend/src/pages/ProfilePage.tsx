import { Card, Button, Typography, Avatar, Tag, List, Progress, Statistic, Row, Col } from 'antd';
import { 
  User, 
  LogOut, 
  Sparkles, 
  Mail, 
  Calendar, 
  Settings, 
  Shield,
  Bell,
  Palette,
  HelpCircle,
  Award,
  Zap,
  Clock,
  MessageSquare,
  Brain
} from 'lucide-react';
import { useUserStore } from '@/stores/userStore';
import { useNavigate } from 'react-router-dom';

const { Title, Text } = Typography;

export function ProfilePage() {
  const { user, logout } = useUserStore();
  const navigate = useNavigate();

  const menuItems = [
    {
      icon: <Settings size={20} />,
      title: '账号设置',
      description: '修改个人信息、绑定账号',
      color: '#3b82f6',
    },
    {
      icon: <Shield size={20} />,
      title: '安全中心',
      description: '密码、登录设备、双重验证',
      color: '#8b5cf6',
    },
    {
      icon: <Bell size={20} />,
      title: '通知设置',
      description: '消息推送、邮件提醒管理',
      color: '#f59e0b',
    },
    {
      icon: <Palette size={20} />,
      title: '主题设置',
      description: '界面外观、深色模式',
      color: '#ec4899',
    },
    {
      icon: <HelpCircle size={20} />,
      title: '帮助与反馈',
      description: '常见问题、意见建议',
      color: '#10b981',
    },
  ];

  const achievementItems = [
    {
      icon: <Award size={24} />,
      title: '初来乍到',
      desc: '完成首次对话',
      color: '#f59e0b',
      unlocked: true,
    },
    {
      icon: <MessageSquare size={24} />,
      title: '对话达人',
      desc: '完成100次对话',
      color: '#3b82f6',
      unlocked: true,
    },
    {
      icon: <Brain size={24} />,
      title: '创意大师',
      desc: '生成50份内容',
      color: '#8b5cf6',
      unlocked: false,
    },
  ];

  return (
    <div className="min-h-full p-8">
      <div className="max-w-6xl mx-auto">
        {/* 头部区域 */}
        <div className="mb-8">
          <div className="relative rounded-2xl overflow-hidden mb-6">
            {/* 背景封面 */}
            <div className="h-48 bg-gradient-to-r from-slate-700 via-slate-800 to-slate-900" />
            <div className="absolute inset-0 bg-gradient-to-t from-black/40 to-transparent" />
          </div>
          
          {/* 用户信息卡片 */}
          <div className="relative -mt-24 px-6">
            <Card className="shadow-xl border-0 rounded-2xl overflow-hidden">
              <div className="flex flex-col lg:flex-row items-start lg:items-end gap-6">
                {/* 头像 */}
                <div className="relative">
                  <Avatar 
                    size={140} 
                    icon={<User size={56} />}
                    style={{
                      background: 'linear-gradient(135deg, #3b82f6 0%, #8b5cf6 50%, #ec4899 100%)',
                      boxShadow: '0 12px 40px rgba(59, 130, 246, 0.4)',
                    }}
                    className="border-6 border-white"
                  />
                  <div className="absolute -bottom-2 -right-2 w-10 h-10 bg-green-500 rounded-full border-4 border-white flex items-center justify-center shadow-lg">
                    <Zap size={16} className="text-white fill-white" />
                  </div>
                </div>
                
                {/* 用户信息 */}
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-3 mb-3">
                    <Title level={2} className="!mb-0">{user?.username || '用户'}</Title>
                    <Tag color="blue" className="h-7 text-sm px-3 flex items-center gap-2 font-medium">
                      <Sparkles size={14} fill="currentColor" />
                      Pro会员
                    </Tag>
                    <Tag color="green" className="h-7 text-sm px-3">在线</Tag>
                  </div>
                  <div className="flex flex-wrap items-center gap-6 text-gray-500 mb-4">
                    <div className="flex items-center gap-2">
                      <Mail size={18} />
                      <span className="text-base">{user?.email || '未绑定邮箱'}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Calendar size={18} />
                      <span className="text-base">加入于 2024年1月</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Clock size={18} />
                      <span className="text-base">今日活跃 2h</span>
                    </div>
                  </div>
                  <div className="text-gray-500 text-base leading-relaxed max-w-2xl">
                    探索AI的无限可能，让创意自由飞翔。使用DaoShu AI，开启智能创作之旅。
                  </div>
                </div>
                
                {/* 操作按钮 */}
                <div className="flex flex-col sm:flex-row gap-3 w-full lg:w-auto">
                  <Button 
                    type="primary"
                    size="large"
                    className="h-11 px-8 bg-gradient-to-r from-blue-500 to-indigo-600 border-0 shadow-lg text-base font-medium"
                  >
                    编辑资料
                  </Button>
                  <Button 
                    size="large"
                    className="h-11 px-8 text-base font-medium"
                  >
                    查看主页
                  </Button>
                </div>
              </div>
            </Card>
          </div>
        </div>

        {/* 统计数据 */}
        <div className="mb-8">
          <Row gutter={[24, 24]}>
            <Col xs={24} sm={12} lg={6}>
              <Card className="shadow-md border-0 rounded-xl hover:shadow-lg transition-shadow">
                <Statistic
                  title="对话次数"
                  value={128}
                  prefix={<MessageSquare size={18} className="text-blue-500" />}
                  valueStyle={{ color: '#3b82f6' }}
                />
                <Progress percent={64} status="active" strokeColor="#3b82f6" className="mt-4" />
              </Card>
            </Col>
            <Col xs={24} sm={12} lg={6}>
              <Card className="shadow-md border-0 rounded-xl hover:shadow-lg transition-shadow">
                <Statistic
                  title="创作内容"
                  value={42}
                  prefix={<Palette size={18} className="text-purple-500" />}
                  valueStyle={{ color: '#8b5cf6' }}
                />
                <Progress percent={42} status="active" strokeColor="#8b5cf6" className="mt-4" />
              </Card>
            </Col>
            <Col xs={24} sm={12} lg={6}>
              <Card className="shadow-md border-0 rounded-xl hover:shadow-lg transition-shadow">
                <Statistic
                  title="使用天数"
                  value={36}
                  prefix={<Calendar size={18} className="text-amber-500" />}
                  valueStyle={{ color: '#f59e0b' }}
                />
                <Progress percent={36} status="active" strokeColor="#f59e0b" className="mt-4" />
              </Card>
            </Col>
            <Col xs={24} sm={12} lg={6}>
              <Card className="shadow-md border-0 rounded-xl hover:shadow-lg transition-shadow">
                <Statistic
                  title="连续签到"
                  value={7}
                  prefix={<Zap size={18} className="text-emerald-500" />}
                  valueStyle={{ color: '#10b981' }}
                />
                <Progress percent={70} status="active" strokeColor="#10b981" className="mt-4" />
              </Card>
            </Col>
          </Row>
        </div>

        {/* 内容区域 */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* 左侧：功能菜单 */}
          <div className="lg:col-span-2">
            <Card 
              title="功能设置" 
              className="shadow-md border-0 rounded-xl"
              extra={<Settings size={20} className="text-gray-400" />}
            >
              <List
                itemLayout="horizontal"
                dataSource={menuItems}
                renderItem={(item) => (
                  <List.Item 
                    className="hover:bg-gray-50 transition-colors cursor-pointer rounded-xl px-5 -mx-5 py-4"
                  >
                    <List.Item.Meta
                      avatar={
                        <div 
                          className="w-12 h-12 rounded-xl flex items-center justify-center"
                          style={{ background: `${item.color}15` }}
                        >
                          <div style={{ color: item.color }}>
                            {item.icon}
                          </div>
                        </div>
                      }
                      title={
                        <Text strong className="text-gray-800 text-lg">
                          {item.title}
                        </Text>
                      }
                      description={
                        <Text type="secondary" className="text-base mt-1">
                          {item.description}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            </Card>
          </div>
          
          {/* 右侧：成就和操作 */}
          <div className="space-y-8">
            {/* 成就卡片 */}
            <Card 
              title="我的成就" 
              className="shadow-md border-0 rounded-xl"
              extra={<Award size={20} className="text-amber-500" />}
            >
              <List
                itemLayout="horizontal"
                dataSource={achievementItems}
                renderItem={(item) => (
                  <List.Item className={item.unlocked ? '' : 'opacity-50'}>
                    <List.Item.Meta
                      avatar={
                        <div 
                          className="w-12 h-12 rounded-xl flex items-center justify-center"
                          style={{ 
                            background: item.unlocked ? `${item.color}15` : '#f3f4f6',
                          }}
                        >
                          <div style={{ color: item.unlocked ? item.color : '#9ca3af' }}>
                            {item.icon}
                          </div>
                        </div>
                      }
                      title={
                        <Text strong className={item.unlocked ? 'text-gray-800' : 'text-gray-400'}>
                          {item.title}
                        </Text>
                      }
                      description={
                        <Text type="secondary" className="text-sm">
                          {item.desc}
                        </Text>
                      }
                    />
                  </List.Item>
                )}
              />
            </Card>
            
            {/* 退出登录 */}
            <Card className="shadow-md border-0 rounded-xl">
              <Button 
                type="text" 
                danger
                block
                icon={<LogOut size={18} />}
                onClick={() => {
                  logout();
                  navigate('/login');
                }}
                className="h-14 text-lg font-medium text-red-600 hover:text-red-700 hover:bg-red-50 border border-red-100 rounded-xl"
              >
                退出登录
              </Button>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
