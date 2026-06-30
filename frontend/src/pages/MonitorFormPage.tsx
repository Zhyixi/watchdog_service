import { Button, Card, Form, Input, InputNumber, Select, Space, Switch, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { createMonitor, fetchMonitor, updateMonitor } from '../api/client';

export default function MonitorFormPage() {
  const { id } = useParams();
  const isNew = id === 'new';
  const monitorId = isNew ? null : Number(id);
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    if (!monitorId) return;
    fetchMonitor(monitorId)
      .then((monitor) => {
        form.setFieldsValue({
          ...monitor,
          headers: monitor.headers ? JSON.stringify(monitor.headers, null, 2) : '',
          body: monitor.body ? JSON.stringify(monitor.body, null, 2) : '',
        });
      })
      .catch(() => message.error('載入監測項目失敗'));
  }, [monitorId, form]);

  const onFinish = async (values: Record<string, unknown>) => {
    setLoading(true);
    try {
      const payload = {
        ...values,
        headers: values.headers ? JSON.parse(String(values.headers)) : null,
        body: values.body ? JSON.parse(String(values.body)) : null,
      };
      if (isNew) {
        await createMonitor(payload);
        message.success('已新增');
      } else if (monitorId) {
        await updateMonitor(monitorId, payload);
        message.success('已更新');
      }
      navigate('/monitors');
    } catch (error: unknown) {
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      message.error(detail || '儲存失敗，請確認 JSON 格式');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card>
      <Typography.Title level={3}>{isNew ? '新增監測項目' : '編輯監測項目'}</Typography.Title>
      <Form
        form={form}
        layout="vertical"
        onFinish={onFinish}
        initialValues={{
          check_type: 'http_get',
          method: 'GET',
          timeout_sec: 5,
          expected_status: 200,
          is_enabled: true,
          notify_on_failure: true,
          notify_cooldown_min: 30,
          environment: 'prod',
        }}
      >
        <Form.Item name="name" label="名稱" rules={[{ required: true }]}>
          <Input />
        </Form.Item>
        <Form.Item name="code" label="代碼" rules={[{ required: true }]}>
          <Input disabled={!isNew} />
        </Form.Item>
        <Form.Item name="url" label="URL" rules={[{ required: true }]}>
          <Input />
        </Form.Item>
        <Space wrap style={{ width: '100%' }}>
          <Form.Item name="check_type" label="檢查類型" rules={[{ required: true }]}>
            <Select
              style={{ width: 180 }}
              options={[
                { value: 'http_get', label: 'HTTP GET' },
                { value: 'http_post_json', label: 'HTTP POST JSON' },
              ]}
            />
          </Form.Item>
          <Form.Item name="method" label="Method">
            <Input style={{ width: 120 }} />
          </Form.Item>
          <Form.Item name="timeout_sec" label="Timeout (秒)">
            <InputNumber min={1} max={120} />
          </Form.Item>
          <Form.Item name="expected_status" label="預期狀態碼">
            <InputNumber min={100} max={599} />
          </Form.Item>
          <Form.Item name="environment" label="環境">
            <Input style={{ width: 120 }} />
          </Form.Item>
        </Space>
        <Form.Item name="headers" label="Headers (JSON)">
          <Input.TextArea rows={3} placeholder='{"Content-Type":"application/json"}' />
        </Form.Item>
        <Form.Item name="body" label="Body (JSON, POST 用)">
          <Input.TextArea rows={5} />
        </Form.Item>
        <Form.Item name="description" label="描述">
          <Input.TextArea rows={2} />
        </Form.Item>
        <Space>
          <Form.Item name="is_enabled" label="啟用" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item name="notify_on_failure" label="失敗通知" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item name="notify_cooldown_min" label="通知冷卻 (分)">
            <InputNumber min={0} max={1440} />
          </Form.Item>
        </Space>
        <Space>
          <Button type="primary" htmlType="submit" loading={loading}>
            儲存
          </Button>
          <Button onClick={() => navigate('/monitors')}>取消</Button>
        </Space>
      </Form>
    </Card>
  );
}
