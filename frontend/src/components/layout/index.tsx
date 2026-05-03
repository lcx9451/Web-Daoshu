import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Layout as AntLayout, Menu, Button, Avatar } from 'antd';
import {
  MessageSquare,
  Image,
  BookOpen,
  Settings,
  Plus,
  Wrench,
  User,
  Sparkles,
  Mic,
  Grid3X3,
  ChevronRight,
} from 'lucide-react';
import { useState } from 'react';
import { useUserStore } from '@/stores/userStore';
import { ConversationList } from '@/components/chat/ConversationList';
import { useChat } from '@/hooks/useChat';

const { Header, Sider, Content } = AntLayout;

export function Layout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useUserStore();
  const [collapsed, setCollapsed] = useState(false);
  const { createNewChat } = useChat();

  const menuItems = [
    {
      key: '/chat',
      icon: <MessageSquare size={18} strokeWidth={1.75} />,
      label: '智能对话',
    },
    {
      key: '/creation',
      icon: <Image size={18} strokeWidth={1.75} />,
      label: 'AI创作',
    },
    {
      key: '/knowledge',
      icon: <BookOpen size={18} strokeWidth={1.75} />,
      label: '知识库',
    },
    {
      key: '/voice',
      icon: <Mic size={18} strokeWidth={1.75} />,
      label: '语音通话',
    },
    {
      key: '/mcp',
      icon: <Wrench size={18} strokeWidth={1.75} />,
      label: 'MCP工具',
    },
    {
      key: '/settings',
      icon: <Settings size={18} strokeWidth={1.75} />,
      label: '系统设置',
    },
  ];

  const getSelectedKeys = () => {
    const path = location.pathname;
    if (path === '/' || path.startsWith('/chat')) return ['/chat'];
    return [path];
  };

  const handleNewChat = async () => {
    await createNewChat('新对话');
    navigate('/chat');
  };

  return (
    <AntLayout className="h-screen">
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        theme="light"
        className="border-r-0"
        width={280}
        style={{
          background: '#ffffff',
          borderRight: '1px solid #e2e8f0',
        }}
        trigger={null}
      >
        <div className="flex flex-col h-full">
          {/* 顶部：Logo + 新建对话 */}
          <div className="border-b border-slate-100 bg-white flex-shrink-0">
            {/* Logo区域 */}
            <div className="flex items-center justify-between px-3 h-14">
              <div className="flex items-center gap-3">
                <div className="w-8 h-8 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-lg flex items-center justify-center shadow-sm">
                  <Sparkles size={16} className="text-white" />
                </div>
                {!collapsed && (
                  <span className="text-base font-semibold text-slate-900">
                    DaoShu AI
                  </span>
                )}
              </div>
              <div
                onClick={() => setCollapsed(!collapsed)}
                className="h-8 w-8 flex items-center justify-center rounded-lg hover:bg-slate-100 cursor-pointer text-slate-600 hover:text-slate-900"
              >
                {collapsed ? <ChevronRight size={16} /> : <ChevronRight size={16} className="rotate-180" />}
              </div>
            </div>

            {/* 新建对话按钮 */}
            {!collapsed && (
              <div className="px-3 pb-3">
                <Button
                  type="primary"
                  block
                  icon={<Plus size={16} strokeWidth={1.75} />}
                  onClick={handleNewChat}
                  size="large"
                  className="h-10 font-medium"
                  style={{
                    background: '#2563eb',
                    border: 'none',
                  }}
                >
                  新建对话
                </Button>
              </div>
            )}
          </div>

          {/* 菜单区域 */}
          <div className="border-b border-slate-100 flex-shrink-0">
            <Menu
              mode="inline"
              selectedKeys={getSelectedKeys()}
              items={menuItems}
              onClick={({ key }) => navigate(key)}
              className="border-0 px-2 py-3"
              style={{ background: 'transparent' }}
              styles={{
                item: {
                  margin: '2px 0',
                  borderRadius: '8px',
                  height: '36px',
                  lineHeight: '36px',
                  padding: '0 12px',
                },
                itemIcon: {
                  color: '#6b7280',
                  marginRight: '10px',
                  fontSize: '16px',
                  width: '18px',
                  textAlign: 'center',
                },
              }}
            />
          </div>

          {/* 历史对话标题 */}
          {!collapsed && (
            <div className="flex items-center justify-between px-4 py-3 flex-shrink-0">
              <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                历史对话
              </span>
            </div>
          )}

          {/* 历史对话列表 */}
          <div className="flex-1 overflow-y-auto px-2 min-h-0">
            {!collapsed && <ConversationList />}
          </div>

          {/* 底部：个人中心 */}
          <div className="border-t border-slate-100 bg-white flex-shrink-0 mt-auto">
            <Button
              type="text"
              block
              onClick={() => navigate('/profile')}
              className="flex items-center gap-3 h-12 px-4 rounded-none hover:bg-gray-50 transition-colors"
            >
              <Avatar
                size={32}
                icon={<User size={16} />}
                style={{
                  background: 'linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%)',
                }}
              />
              {!collapsed && (
                <div className="flex flex-col items-start text-left flex-1 min-w-0">
                  <div className="text-sm font-medium text-gray-800 truncate">
                    {user?.username || '用户'}
                  </div>
                </div>
              )}
              {!collapsed && (
                <Grid3X3 size={14} className="text-gray-400" />
              )}
            </Button>
          </div>
        </div>
      </Sider>

      <AntLayout style={{ background: 'rgb(248, 250, 252)' }}>
        <Header className="flex items-center justify-between bg-white px-6 border-b border-slate-100 h-14"
          style={{
            boxShadow: '0 1px 2px rgba(0,0,0,0.02)',
          }}
        >
          <div className="flex items-center gap-3">
            <h1 className="text-base font-semibold text-slate-800">
              {location.pathname === '/profile' ? '个人中心' : (menuItems.find(item => item.key === getSelectedKeys()[0])?.label || '智能对话')}
            </h1>
          </div>
        </Header>

        <Content className="overflow-auto">
          <Outlet />
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
