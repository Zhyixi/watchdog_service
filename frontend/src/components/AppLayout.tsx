import { Layout, Menu, Typography, Button, Space } from 'antd';
import { DashboardOutlined, SettingOutlined, UnorderedListOutlined, LogoutOutlined, AlertOutlined } from '@ant-design/icons';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const { Header, Sider, Content } = Layout;

export default function AppLayout() {
  const location = useLocation();
  const { user, logout } = useAuth();
  const selected = location.pathname.startsWith('/monitors')
    ? '/monitors'
    : location.pathname.startsWith('/incidents')
      ? '/incidents'
    : location.pathname.startsWith('/settings')
      ? '/settings'
      : '/';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider breakpoint="lg" collapsedWidth={64}>
        <div style={{ color: '#fff', padding: 16, fontWeight: 700 }}>Watchdog</div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          items={[
            { key: '/', icon: <DashboardOutlined />, label: <Link to="/">Dashboard</Link> },
            { key: '/monitors', icon: <UnorderedListOutlined />, label: <Link to="/monitors">監測項目</Link> },
            { key: '/incidents', icon: <AlertOutlined />, label: <Link to="/incidents">事件紀錄</Link> },
            { key: '/settings', icon: <SettingOutlined />, label: <Link to="/settings">設定</Link> },
          ]}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', display: 'flex', justifyContent: 'space-between', paddingInline: 24 }}>
          <Typography.Title level={4} style={{ margin: 0 }}>
            Watchdog 管理後台
          </Typography.Title>
          <Space>
            <Typography.Text>{user?.username} ({user?.department})</Typography.Text>
            <Button icon={<LogoutOutlined />} onClick={logout}>
              登出
            </Button>
          </Space>
        </Header>
        <Content style={{ margin: 24 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
