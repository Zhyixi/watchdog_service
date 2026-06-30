import { Button, Card, Form, Input, Switch, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import {
  fetchGlobalSettings,
  fetchNotificationConfigs,
  updateGlobalSettings,
  upsertNotificationConfig,
} from '../api/client';
import type { GlobalSettings, NotificationConfig } from '../types';

export default function SettingsPage() {
  const [globalForm] = Form.useForm();
  const [notifyForm] = Form.useForm();
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([fetchGlobalSettings(), fetchNotificationConfigs()])
      .then(([globalSettings, configs]) => {
        globalForm.setFieldsValue(globalSettings);
        const globalConfig = configs.find((c) => c.monitor_id == null) ?? configs[0];
        if (globalConfig) {
          notifyForm.setFieldsValue({
            ...globalConfig,
            to_emails: globalConfig.to_emails.join(', '),
            cc_emails: globalConfig.cc_emails.join(', '),
            bcc_emails: globalConfig.bcc_emails.join(', '),
          });
        }
      })
      .catch(() => message.error('載入設定失敗'))
      .finally(() => setLoading(false));
  }, [globalForm, notifyForm]);

  const saveGlobal = async (values: GlobalSettings) => {
    await updateGlobalSettings(values);
    message.success('全域設定已更新');
  };

  const saveNotify = async (values: Record<string, unknown>) => {
    const payload: Partial<NotificationConfig> = {
      monitor_id: null,
      to_emails: String(values.to_emails || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      cc_emails: String(values.cc_emails || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      bcc_emails: String(values.bcc_emails || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
      sender_email: values.sender_email as string,
      sender_password_env_key: values.sender_password_env_key as string,
    };
    await upsertNotificationConfig(payload);
    message.success('通知設定已更新');
  };

  return (
    <div>
      <Typography.Title level={3}>系統設定</Typography.Title>
      <Card title="全域排程" loading={loading} style={{ marginBottom: 16 }}>
        <Form form={globalForm} layout="vertical" onFinish={saveGlobal}>
          <Form.Item name="default_schedule_cron" label="Cron 分鐘設定" extra="例如：0,10,20,30,40,50">
            <Input />
          </Form.Item>
          <Form.Item name="global_enabled" label="全域監測開關" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Button type="primary" htmlType="submit">
            儲存全域設定
          </Button>
        </Form>
      </Card>
      <Card title="預設通知設定" loading={loading}>
        <Form form={notifyForm} layout="vertical" onFinish={saveNotify}>
          <Form.Item name="to_emails" label="To emails (逗號分隔)">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="cc_emails" label="CC emails">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="bcc_emails" label="BCC emails">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="sender_email" label="寄件者 Email">
            <Input />
          </Form.Item>
          <Form.Item name="sender_password_env_key" label="密碼環境變數名稱">
            <Input placeholder="WATCHDOG_SENDER_PASSWORD" />
          </Form.Item>
          <Button type="primary" htmlType="submit">
            儲存通知設定
          </Button>
        </Form>
      </Card>
    </div>
  );
}
