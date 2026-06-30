import { Alert, Button, Card, Form, Input, Select, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { fetchAuthStatus } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { user, login, enterGuestMode, authEnabled } = useAuth();
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');

  useEffect(() => {
    fetchAuthStatus()
      .then((status) => setStatusMessage(status.message))
      .catch(() => setStatusMessage('無法取得驗證狀態'));
  }, []);

  if (user) return <Navigate to="/" replace />;

  const onFinish = async (values: { username: string; password: string; plant: string }) => {
    setLoading(true);
    try {
      await login(values.username, values.password, values.plant);
      message.success('登入成功');
    } catch (error: unknown) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      message.error(detail || '登入失敗，請確認 AD 帳密');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f7fb' }}>
      <Card style={{ width: 420 }}>
        <Typography.Title level={3}>Watchdog 管理後台</Typography.Title>
        {!authEnabled && (
          <Alert
            type="warning"
            showIcon
            style={{ marginBottom: 16 }}
            message="訪客模式"
            description={statusMessage || 'LDAP 套件未安裝，可直接進入系統。'}
          />
        )}
        {authEnabled ? (
          <>
            <Typography.Paragraph type="secondary">請使用 Compal AD 帳號登入（LDAP）</Typography.Paragraph>
            <Form layout="vertical" onFinish={onFinish} initialValues={{ plant: 'TPE' }}>
              <Form.Item name="plant" label="廠區" rules={[{ required: true }]}>
                <Select
                  options={[
                    { value: 'TPE', label: 'TPE' },
                    { value: 'KS', label: 'KS' },
                    { value: 'VN', label: 'VN' },
                    { value: 'CD', label: 'CD' },
                  ]}
                />
              </Form.Item>
              <Form.Item name="username" label="AD 帳號" rules={[{ required: true }]}>
                <Input placeholder="sAMAccountName" />
              </Form.Item>
              <Form.Item name="password" label="密碼" rules={[{ required: true }]}>
                <Input.Password />
              </Form.Item>
              <Button type="primary" htmlType="submit" loading={loading} block>
                登入
              </Button>
            </Form>
          </>
        ) : (
          <Button type="primary" block onClick={enterGuestMode}>
            以訪客身份進入
          </Button>
        )}
      </Card>
    </div>
  );
}
