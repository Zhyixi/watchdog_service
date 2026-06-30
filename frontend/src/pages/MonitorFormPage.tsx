import { Button, Card, Form, Input, InputNumber, Select, Space, Switch, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { createMonitor, fetchMonitor, updateMonitor } from '../api/client';

function parseOptionalJson(value: unknown, fieldLabel: string) {
  const text = String(value ?? '').trim();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`${fieldLabel} 必須是合法 JSON`);
  }
}

export default function MonitorFormPage() {
  const { id } = useParams();
  const isNew = id === 'new';
  const monitorId = isNew ? null : Number(id);
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [monitorCode, setMonitorCode] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    if (!monitorId) return;
    fetchMonitor(monitorId)
      .then((monitor) => {
        setMonitorCode(monitor.code);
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
        headers: parseOptionalJson(values.headers, 'Headers'),
        body: parseOptionalJson(values.body, 'Body'),
      };
      delete payload.code;
      if (isNew) {
        await createMonitor(payload);
        message.success('已新增監測項目');
      } else if (monitorId) {
        await updateMonitor(monitorId, payload);
        message.success('已更新監測項目');
      }
      navigate('/monitors');
    } catch (error: unknown) {
      if (error instanceof Error && error.message.includes('JSON')) {
        message.error(error.message);
        return;
      }
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      message.error(detail || '儲存失敗，請確認欄位內容');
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
          notify_on_recovery: true,
          failure_threshold: 2,
          remind_interval_hours: 8,
          environment: 'prod',
        }}
      >
        <Form.Item name="name" label="名稱" rules={[{ required: true, message: '請輸入名稱' }]}>
          <Input placeholder="例如 vllm(10.110.209.16)" />
        </Form.Item>
        {!isNew && (
          <Form.Item label="系統代碼" extra="由系統自動產生，用於記錄檢查結果（不需手動填寫）">
            <Input value={monitorCode} readOnly style={{ background: '#f5f5f5' }} />
          </Form.Item>
        )}
        <Form.Item name="url" label="URL" rules={[{ required: true, message: '請輸入 URL' }]}>
          <Input placeholder="http://10.110.209.16:8080/health" />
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
        <Form.Item name="headers" label="Headers (JSON，可留空)">
          <Input.TextArea rows={3} placeholder='{"Content-Type":"application/json"}' />
        </Form.Item>
        <Form.Item name="body" label="Body (JSON, POST 用，可留空)">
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
          <Form.Item name="notify_on_recovery" label="恢復通知" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item name="failure_threshold" label="連續失敗次數">
            <InputNumber min={1} max={20} />
          </Form.Item>
          <Form.Item name="remind_interval_hours" label="異常提醒間隔(h)">
            <InputNumber min={1} max={168} />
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
