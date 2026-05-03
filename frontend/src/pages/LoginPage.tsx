import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Form, Input, Button, Card, App, Tabs } from 'antd';
import { UserOutlined, LockOutlined, RobotOutlined, MailOutlined, ThunderboltOutlined, EyeTwoTone, EyeInvisibleTwoTone } from '@ant-design/icons';
import { apiClient } from '@/services/api';
import { useUserStore } from '@/stores/userStore';

/* ==================== 动画样式 ==================== */
const styles = `
  @keyframes gradientShift {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
  }
  @keyframes float {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    33% { transform: translateY(-10px) rotate(1deg); }
    66% { transform: translateY(5px) rotate(-1deg); }
  }
  @keyframes pulse {
    0%, 100% { opacity: 0.4; transform: scale(1); }
    50% { opacity: 0.8; transform: scale(1.05); }
  }
  @keyframes shimmer {
    0% { background-position: -200% center; }
    100% { background-position: 200% center; }
  }
  @keyframes fadeInUp {
    from { opacity: 0; transform: translateY(20px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .login-gradient-bg {
    background: linear-gradient(-45deg, #0f0c29, #1a1a4e, #24243e, #0f2027);
    background-size: 400% 400%;
    animation: gradientShift 15s ease infinite;
  }
  .login-orb {
    animation: float 6s ease-in-out infinite;
  }
  .login-orb-2 {
    animation: float 8s ease-in-out infinite reverse;
  }
  .login-orb-3 {
    animation: pulse 4s ease-in-out infinite;
  }
  .login-card {
    backdrop-filter: blur(20px) saturate(180%);
    -webkit-backdrop-filter: blur(20px) saturate(180%);
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    animation: fadeInUp 0.6s ease-out;
  }
  .login-logo-glow {
    box-shadow: 0 0 40px rgba(99, 102, 241, 0.3), 0 0 80px rgba(168, 85, 247, 0.15);
  }
  .login-title-text {
    background: linear-gradient(135deg, #818cf8 0%, #a78bfa 50%, #c084fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
  }
  .login-input-wrapper :global(.ant-input),
  .login-input-wrapper :global(.ant-input-password) {
    background: rgba(255, 255, 255, 0.05) !important;
    border: 1px solid rgba(255, 255, 255, 0.1) !important;
    color: rgba(255, 255, 255, 0.9) !important;
    border-radius: 10px !important;
    transition: all 0.3s ease !important;
  }
  .login-input-wrapper :global(.ant-input:hover),
  .login-input-wrapper :global(.ant-input-password:hover) {
    border-color: rgba(99, 102, 241, 0.5) !important;
    background: rgba(255, 255, 255, 0.08) !important;
  }
  .login-input-wrapper :global(.ant-input:focus),
  .login-input-wrapper :global(.ant-input-password:focus),
  .login-input-wrapper :global(.ant-input-focused),
  .login-input-wrapper :global(.ant-input-password-focused) {
    border-color: rgba(99, 102, 241, 0.8) !important;
    box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15) !important;
    background: rgba(255, 255, 255, 0.08) !important;
  }
  .login-input-wrapper :global(.ant-input::placeholder),
  .login-input-wrapper :global(.ant-input-password input::placeholder) {
    color: rgba(255, 255, 255, 0.3) !important;
  }
  .login-input-wrapper :global(.anticon) {
    color: rgba(255, 255, 255, 0.4) !important;
    transition: color 0.3s ease !important;
  }
  .login-input-wrapper :global(.ant-input:focus ~ .anticon),
  .login-input-wrapper :global(.ant-input-password:focus-within ~ .anticon) {
    color: rgba(129, 140, 248, 0.8) !important;
  }
  .login-submit-btn {
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #a855f7 100%) !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    letter-spacing: 0.5px !important;
    position: relative !important;
    overflow: hidden !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 20px rgba(99, 102, 241, 0.3) !important;
  }
  .login-submit-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 30px rgba(99, 102, 241, 0.4) !important;
  }
  .login-submit-btn:active {
    transform: translateY(0) !important;
  }
  .login-tabs :global(.ant-tabs-nav) {
    margin-bottom: 32px !important;
  }
  .login-tabs :global(.ant-tabs-tab) {
    color: rgba(255, 255, 255, 0.5) !important;
    font-size: 16px !important;
    font-weight: 500 !important;
    padding: 8px 24px !important;
    transition: all 0.3s ease !important;
  }
  .login-tabs :global(.ant-tabs-tab:hover) {
    color: rgba(255, 255, 255, 0.8) !important;
  }
  .login-tabs :global(.ant-tabs-tab-active) {
    color: #818cf8 !important;
  }
  .login-tabs :global(.ant-tabs-ink-bar) {
    background: linear-gradient(90deg, #6366f1, #a855f7) !important;
    height: 3px !important;
    border-radius: 3px !important;
  }
  .login-divider {
    border-color: rgba(255, 255, 255, 0.08) !important;
  }
`;

export function LoginPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<'login' | 'register'>('login');
  const { setUser, setToken } = useUserStore();
  const { message } = App.useApp();

  useEffect(() => {
    if (searchParams.get('expired') === '1') {
      message.warning('登录已过期，请重新登录');
    }
  }, []);

  const handleLogin = async (values: { email: string; password: string }) => {
    setLoading(true);
    try {
      const response = await apiClient.login(values);
      setToken(response.access_token);
      const user = await apiClient.getCurrentUser();
      setUser(user);
      message.success('登录成功，欢迎回来！');
      navigate('/chat');
    } catch (error: any) {
      message.error(error.message || '登录失败，请检查邮箱和密码');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (values: { email: string; username: string; password: string; confirmPassword: string }) => {
    if (values.password !== values.confirmPassword) {
      message.error('两次密码输入不一致');
      return;
    }
    setLoading(true);
    try {
      await apiClient.register({
        email: values.email,
        username: values.username,
        password: values.password,
      });
      message.success('注册成功，请登录');
      setActiveTab('login');
    } catch (error: any) {
      message.error(error.message || '注册失败，请稍后重试');
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <style>{styles}</style>
      <div className="min-h-screen flex items-center justify-center relative overflow-hidden login-gradient-bg">
        {/* 动态光晕 */}
        <div className="absolute inset-0 overflow-hidden">
          <div className="absolute top-[-10%] left-[-10%] w-[500px] h-[500px] bg-indigo-600/20 rounded-full blur-[120px] login-orb"></div>
          <div className="absolute bottom-[-10%] right-[-10%] w-[600px] h-[600px] bg-purple-600/15 rounded-full blur-[120px] login-orb-2"></div>
          <div className="absolute top-[30%] right-[20%] w-[300px] h-[300px] bg-cyan-500/10 rounded-full blur-[100px] login-orb-3"></div>
          <div className="absolute bottom-[20%] left-[15%] w-[250px] h-[250px] bg-violet-500/10 rounded-full blur-[80px] login-orb" style={{ animationDelay: '2s' }}></div>
        </div>

        {/* 网格背景 */}
        <div className="absolute inset-0 opacity-[0.03]" style={{
          backgroundImage: 'linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)',
          backgroundSize: '60px 60px'
        }}></div>

        {/* 主内容 */}
        <div className="relative z-10 w-full max-w-md px-6">
          <Card
            className="shadow-2xl border-0 rounded-2xl login-card"
            styles={{
              body: {
                padding: '48px 40px',
              }
            }}
          >
            {/* Logo 区域 */}
            <div className="text-center mb-10">
              <div className="relative inline-block">
                <div className="w-[72px] h-[72px] bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 rounded-2xl flex items-center justify-center mx-auto mb-5 login-logo-glow relative overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-br from-white/20 to-transparent"></div>
                  <RobotOutlined className="text-[36px] text-white relative z-10" />
                </div>
                <div className="absolute -top-1 -right-1">
                  <ThunderboltOutlined className="text-yellow-400 text-lg animate-pulse" />
                </div>
              </div>
              <h1 className="text-[28px] font-bold login-title-text mb-2 tracking-tight">
                DaoShu AI
              </h1>
              <p className="text-white/40 text-sm font-light tracking-wide">
                让 AI 成为您的得力助手
              </p>
            </div>

            {/* Tab 切换 */}
            <Tabs
              activeKey={activeTab}
              onChange={(key) => setActiveTab(key as 'login' | 'register')}
              items={[
                { key: 'login', label: '登录' },
                { key: 'register', label: '注册' },
              ]}
              centered
              className="login-tabs mb-8"
            />

            {/* 登录表单 */}
            {activeTab === 'login' && (
              <Form name="login" onFinish={handleLogin} autoComplete="off" size="large" layout="vertical">
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: '请输入邮箱地址' },
                    { type: 'email', message: '请输入有效的邮箱地址' }
                  ]}
                  className="mb-5 login-input-wrapper"
                >
                  <Input
                    prefix={<MailOutlined />}
                    placeholder="邮箱地址"
                    className="h-12"
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[{ required: true, message: '请输入密码' }]}
                  className="mb-6 login-input-wrapper"
                >
                  <Input.Password
                    prefix={<LockOutlined />}
                    placeholder="密码"
                    className="h-12"
                    iconRender={(visible) => visible ? <EyeTwoTone /> : <EyeInvisibleTwoTone />}
                  />
                </Form.Item>

                <Form.Item className="mb-0">
                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={loading}
                    block
                    size="large"
                    className="h-12 text-base login-submit-btn"
                  >
                    {loading ? '登录中...' : '登 录'}
                  </Button>
                </Form.Item>
              </Form>
            )}

            {/* 注册表单 */}
            {activeTab === 'register' && (
              <Form name="register" onFinish={handleRegister} autoComplete="off" size="large" layout="vertical">
                <Form.Item
                  name="email"
                  rules={[
                    { required: true, message: '请输入邮箱地址' },
                    { type: 'email', message: '请输入有效的邮箱地址' }
                  ]}
                  className="mb-4 login-input-wrapper"
                >
                  <Input
                    prefix={<MailOutlined />}
                    placeholder="邮箱地址"
                    className="h-12"
                  />
                </Form.Item>

                <Form.Item
                  name="username"
                  rules={[
                    { required: true, message: '请输入用户名' },
                    { min: 2, message: '用户名至少2个字符' }
                  ]}
                  className="mb-4 login-input-wrapper"
                >
                  <Input
                    prefix={<UserOutlined />}
                    placeholder="用户名"
                    className="h-12"
                  />
                </Form.Item>

                <Form.Item
                  name="password"
                  rules={[
                    { required: true, message: '请输入密码' },
                    { min: 6, message: '密码至少6个字符' }
                  ]}
                  className="mb-4 login-input-wrapper"
                >
                  <Input.Password
                    prefix={<LockOutlined />}
                    placeholder="密码（至少6个字符）"
                    className="h-12"
                    iconRender={(visible) => visible ? <EyeTwoTone /> : <EyeInvisibleTwoTone />}
                  />
                </Form.Item>

                <Form.Item
                  name="confirmPassword"
                  rules={[{ required: true, message: '请确认密码' }]}
                  className="mb-6 login-input-wrapper"
                >
                  <Input.Password
                    prefix={<LockOutlined />}
                    placeholder="确认密码"
                    className="h-12"
                    iconRender={(visible) => visible ? <EyeTwoTone /> : <EyeInvisibleTwoTone />}
                  />
                </Form.Item>

                <Form.Item className="mb-0">
                  <Button
                    type="primary"
                    htmlType="submit"
                    loading={loading}
                    block
                    size="large"
                    className="h-12 text-base login-submit-btn"
                  >
                    {loading ? '注册中...' : '注 册'}
                  </Button>
                </Form.Item>
              </Form>
            )}

            {/* 底部提示 */}
            <div className="text-center mt-8">
              <p className="text-white/20 text-xs tracking-wide">
                © 2026 DaoShu AI. All rights reserved.
              </p>
            </div>
          </Card>
        </div>
      </div>
    </>
  );
}
