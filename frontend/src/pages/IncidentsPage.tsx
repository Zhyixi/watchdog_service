import { Card, Select, Table, Tag, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fetchIncidents } from '../api/client';
import type { Incident } from '../types';

export default function IncidentsPage() {
  const [items, setItems] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState<string | undefined>('open');

  const load = async (nextStatus?: string) => {
    setLoading(true);
    try {
      const data = await fetchIncidents(nextStatus ? { status: nextStatus } : undefined);
      setItems(data.items);
    } catch {
      message.error('載入事件紀錄失敗');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(status);
  }, [status]);

  return (
    <div>
      <Typography.Title level={3}>事件紀錄</Typography.Title>
      <Card>
        <Select
          style={{ width: 180, marginBottom: 16 }}
          value={status}
          onChange={setStatus}
          options={[
            { value: 'open', label: '進行中' },
            { value: 'resolved', label: '已恢復' },
            { value: '', label: '全部' },
          ]}
        />
        <Table
          rowKey="id"
          loading={loading}
          dataSource={items}
          columns={[
            { title: 'ID', dataIndex: 'id', width: 70 },
            {
              title: '監測項目',
              dataIndex: 'monitor_name',
              render: (name, row) => <Link to={`/monitors/${row.monitor_id}`}>{name}</Link>,
            },
            {
              title: '狀態',
              dataIndex: 'status',
              render: (v: string) =>
                v === 'open' ? <Tag color="error">進行中</Tag> : <Tag color="success">已恢復</Tag>,
            },
            { title: '開始時間', dataIndex: 'started_at' },
            { title: '結束時間', dataIndex: 'resolved_at', render: (v) => v || '-' },
            { title: '持續(分)', dataIndex: 'duration_minutes' },
            { title: '失敗次數', dataIndex: 'failure_count' },
            { title: '通知次數', dataIndex: 'owner_notifications_sent' },
            {
              title: '已升級',
              dataIndex: 'escalation_sent',
              render: (v: boolean) => (v ? <Tag color="orange">是</Tag> : <Tag>否</Tag>),
            },
            { title: '最後錯誤', dataIndex: 'last_error', ellipsis: true },
          ]}
        />
      </Card>
    </div>
  );
}
