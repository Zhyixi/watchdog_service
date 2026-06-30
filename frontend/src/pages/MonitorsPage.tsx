import { Button, Popconfirm, Space, Switch, Table, Tag, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { deleteMonitor, fetchMonitors, runMonitorNow, toggleMonitor } from '../api/client';
import type { Monitor } from '../types';

export default function MonitorsPage() {
  const [monitors, setMonitors] = useState<Monitor[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  const load = async () => {
    setLoading(true);
    try {
      setMonitors(await fetchMonitors());
    } catch {
      message.error('載入監測項目失敗');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div>
      <Space style={{ marginBottom: 16, width: '100%', justifyContent: 'space-between' }}>
        <Typography.Title level={3} style={{ margin: 0 }}>
          監測項目
        </Typography.Title>
        <Button type="primary" onClick={() => navigate('/monitors/new')}>
          新增項目
        </Button>
      </Space>
      <Table
        rowKey="id"
        loading={loading}
        dataSource={monitors}
        columns={[
          { title: '名稱', dataIndex: 'name', render: (name, row) => <Link to={`/monitors/${row.id}`}>{name}</Link> },
          { title: '代碼', dataIndex: 'code' },
          { title: 'URL', dataIndex: 'url', ellipsis: true },
          { title: '類型', dataIndex: 'check_type' },
          {
            title: '狀態',
            dataIndex: 'last_status',
            render: (v: boolean | null) =>
              v === true ? <Tag color="success">OK</Tag> : v === false ? <Tag color="error">FAIL</Tag> : <Tag>未知</Tag>,
          },
          {
            title: '啟用',
            dataIndex: 'is_enabled',
            render: (enabled: boolean, row) => (
              <Switch
                checked={enabled}
                onChange={async (checked) => {
                  await toggleMonitor(row.id, checked);
                  message.success(checked ? '已啟用' : '已停用');
                  load();
                }}
              />
            ),
          },
          {
            title: '操作',
            render: (_, row) => (
              <Space>
                <Button size="small" onClick={() => navigate(`/monitors/${row.id}/edit`)}>
                  編輯
                </Button>
                <Button
                  size="small"
                  onClick={async () => {
                    await runMonitorNow(row.id);
                    message.success('已觸發檢查');
                    load();
                  }}
                >
                  立即檢查
                </Button>
                <Popconfirm
                  title="確定刪除此監測項目？"
                  onConfirm={async () => {
                    await deleteMonitor(row.id);
                    message.success('已刪除');
                    load();
                  }}
                >
                  <Button size="small" danger>
                    刪除
                  </Button>
                </Popconfirm>
              </Space>
            ),
          },
        ]}
      />
    </div>
  );
}
