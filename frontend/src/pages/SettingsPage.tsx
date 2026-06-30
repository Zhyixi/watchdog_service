import { Button, Card, Divider, Form, Input, InputNumber, Switch, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import {
  fetchGlobalSettings,
  fetchNotificationConfigs,
  updateGlobalSettings,
  upsertNotificationConfig,
} from '../api/client';
import type { GlobalSettings, NotificationConfig } from '../types';

function splitEmails(value: unknown) {
  return String(value || '')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

function emailsToText(value?: string[]) {
  return (value || []).join(', ');
}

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
            to_emails: emailsToText(globalConfig.to_emails),
            cc_emails: emailsToText(globalConfig.cc_emails),
            bcc_emails: emailsToText(globalConfig.bcc_emails),
            escalation_to_emails: emailsToText(globalConfig.escalation_to_emails),
            escalation_cc_emails: emailsToText(globalConfig.escalation_cc_emails),
            escalation_bcc_emails: emailsToText(globalConfig.escalation_bcc_emails),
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
      to_emails: splitEmails(values.to_emails),
      cc_emails: splitEmails(values.cc_emails),
      bcc_emails: splitEmails(values.bcc_emails),
      escalation_enabled: Boolean(values.escalation_enabled),
      escalation_after_minutes: Number(values.escalation_after_minutes || 60),
      escalation_to_emails: splitEmails(values.escalation_to_emails),
      escalation_cc_emails: splitEmails(values.escalation_cc_emails),
      escalation_bcc_emails: splitEmails(values.escalation_bcc_emails),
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
      <Card title="全域通知設定（預設 Owners）" loading={loading}>
        <Form
          form={notifyForm}
          layout="vertical"
          onFinish={saveNotify}
          initialValues={{ escalation_after_minutes: 60, escalation_enabled: false }}
        >
          <Typography.Title level={5}>Level 1 Owners</Typography.Title>
          <Form.Item name="to_emails" label="Owners To (逗號分隔)">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="cc_emails" label="Owners CC">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="bcc_emails" label="Owners BCC">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Divider />
          <Typography.Title level={5}>Level 2 升級通知（可選）</Typography.Title>
          <Form.Item name="escalation_enabled" label="啟用升級通知" valuePropName="checked">
            <Switch />
          </Form.Item>
          <Form.Item name="escalation_after_minutes" label="異常持續幾分鐘後升級">
            <InputNumber min={1} max={10080} addonAfter="分鐘" />
          </Form.Item>
          <Form.Item name="escalation_to_emails" label="升級 To (逗號分隔，可留空)">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="escalation_cc_emails" label="升級 CC">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="escalation_bcc_emails" label="升級 BCC">
            <Input.TextArea rows={2} />
          </Form.Item>
          <Divider />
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
