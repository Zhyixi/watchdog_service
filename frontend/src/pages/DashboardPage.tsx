import { Card, Col, Row, Statistic, Table, Tag, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { fetchDashboard } from '../api/client';
import type { DashboardData } from '../types';

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      setData(await fetchDashboard());
    } catch {
      message.error('載入 Dashboard 失敗');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 60000);
    return () => clearInterval(timer);
  }, []);

  return (
    <div>
      <Typography.Title level={3}>Dashboard</Typography.Title>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}><Card><Statistic title="總監測項目" value={data?.total_monitors ?? 0} loading={loading} /></Card></Col>
        <Col span={6}><Card><Statistic title="已啟用" value={data?.enabled_monitors ?? 0} loading={loading} /></Card></Col>
        <Col span={6}><Card><Statistic title="健康" value={data?.healthy_monitors ?? 0} valueStyle={{ color: '#3f8600' }} loading={loading} /></Card></Col>
        <Col span={6}><Card><Statistic title="異常" value={data?.unhealthy_monitors ?? 0} valueStyle={{ color: '#cf1322' }} loading={loading} /></Card></Col>
      </Row>
      <Card title="監測狀態總覽">
        <Table
          rowKey="id"
          loading={loading}
          dataSource={data?.monitors ?? []}
          pagination={false}
          columns={[
            { title: '名稱', dataIndex: 'name', render: (name, row) => <Link to={`/monitors/${row.id}`}>{name}</Link> },
            { title: '代碼', dataIndex: 'code' },
            {
              title: '啟用',
              dataIndex: 'is_enabled',
              render: (v: boolean) => (v ? <Tag color="blue">ON</Tag> : <Tag>OFF</Tag>),
            },
            {
              title: '最新狀態',
              dataIndex: 'last_status',
              render: (v: boolean | null) =>
                v === true ? <Tag color="success">OK</Tag> : v === false ? <Tag color="error">FAIL</Tag> : <Tag>未知</Tag>,
            },
            { title: '24h 可用率', dataIndex: 'uptime_24h', render: (v) => (v != null ? `${v}%` : '-') },
            { title: '上次檢查', dataIndex: 'last_checked_at' },
          ]}
        />
      </Card>
    </div>
  );
}
