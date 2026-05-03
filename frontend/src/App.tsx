import { Routes, Route } from 'react-router-dom';
import { App as AntdApp } from 'antd';
import { Layout } from './components/layout';
import { ChatPage } from './pages/ChatPage';
import { CreationPage } from './pages/CreationPage';
import { KnowledgePage } from './pages/KnowledgePage';
import { VoicePage } from './pages/VoicePage';
import { MCPPage } from './pages/MCPPage';
import { SettingsPage } from './pages/SettingsPage';
import { ProfilePage } from './pages/ProfilePage';
import { LoginPage } from './pages/LoginPage';
import { ProtectedRoute } from './components/ProtectedRoute';

function App() {
  return (
    <AntdApp>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<ChatPage />} />
          <Route path="chat" element={<ChatPage />} />
          <Route path="creation" element={<CreationPage />} />
          <Route path="knowledge" element={<KnowledgePage />} />
          <Route path="voice" element={<VoicePage />} />
          <Route path="mcp" element={<MCPPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="profile" element={<ProfilePage />} />
        </Route>
      </Routes>
    </AntdApp>
  );
}

export default App;
