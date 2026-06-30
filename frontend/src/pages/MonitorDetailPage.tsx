import { Card, Descriptions, Table, Tag, Typography, message } from 'antd';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import dayjs from 'dayjs';
import { fetchMonitor, fetchMonitorHistory } from '../api/client';
import type { CheckLog, Monitor } from '../types';

export default function MonitorDetailPage() {
  const { id } = useParams();
  const monitorId = Number(id);
  const [monitor, setMonitor] = useState<Monitor | null>(null);
  const [logs, setLogs] = useState<CheckLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!monitorId) return;
    Promise.all([fetchMonitor(monitorId), fetchMonitorHistory(monitorId, 24)])
      .then(([m, history]) => {
        setMonitor(m);
        setLogs(history.items);
      })
      .catch(() => message.error('載入詳情失敗'))
      .finally(() => setLoading(false));
  }, [monitorId]);

  const chartData = [...logs]
    .reverse()
    .map((log) => ({
      time: dayjs(log.checked_at).format('HH:mm'),
      ok: log.is_ok ? 1 : 0,
      response_time_ms: log.response_time_ms ?? 0,
    }));

  return (
    <div>
      <Typography.Title level={3}>
        <Link to="/monitors">監測項目</Link> / {monitor?.name}
      </Typography.Title>
      <Card loading={loading} style={{ marginBottom: 16 }}>
        {monitor && (
          <Descriptions column={2} bordered size="small">
            <Descriptions.Item label="代碼">{monitor.code}</Descriptions.Item>
            <Descriptions.Item label="URL">{monitor.url}</Descriptions.Item>
            <Descriptions.Item label="類型">{monitor.check_type}</Descriptions.Item>
            <Descriptions.Item label="最新狀態">
              {monitor.last_status === true ? <Tag color="success">OK</Tag> : monitor.last_status === false ? <Tag color="error">FAIL</Tag> : <Tag>未知</Tag>}
            </Descriptions.Item>
            <Descriptions.Item label="上次檢查">{monitor.last_checked_at}</Descriptions.Item>
            <Descriptions.Item label="啟用">{monitor.is_enabled ? '是' : '否'}</Descriptions.Item>
          </Descriptions>
        )}
      </Card>
      <Card title="24 小時可用趨勢" style={{ marginBottom: 16 }}>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" />
            <YAxis domain={[0, 1]} ticks={[0, 1]} />
            <Tooltip />
            <Line type="stepAfter" dataKey="ok" stroke="#52c41a" dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </Card>
      <Card title="檢查紀錄">
        <Table
          rowKey="id"
          dataSource={logs}
          pagination={{ pageSize: 20 }}
          columns={[
            { title: '時間', dataIndex: 'checked_at' },
            {
              title: '結果',
              dataIndex: 'is_ok',
              render: (v: boolean) => (v ? <Tag color="success">OK</Tag> : <Tag color="error">FAIL</Tag>),
            },
            { title: '回應時間 (ms)', dataIndex: 'response_time_ms' },
            { title: 'HTTP', dataIndex: 'status_code' },
            { title: '錯誤', dataIndex: 'error_message', ellipsis: true },
          ]}
        />
      </Card>
    </div>
  );
}
