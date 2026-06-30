import { Button, Card, Descriptions, Space, Table, Tag, Typography, message } from 'antd';
import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts';
import dayjs from 'dayjs';
import { fetchMonitor, fetchMonitorHistory, runMonitorNow } from '../api/client';
import type { CheckLog, Monitor } from '../types';
import { showCheckResult } from '../utils/checkResult';

export default function MonitorDetailPage() {
  const { id } = useParams();
  const monitorId = Number(id);
  const [monitor, setMonitor] = useState<Monitor | null>(null);
  const [logs, setLogs] = useState<CheckLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);

  const load = useCallback(async () => {
    if (!monitorId) return;
    setLoading(true);
    try {
      const [m, history] = await Promise.all([fetchMonitor(monitorId), fetchMonitorHistory(monitorId, 24)]);
      setMonitor(m);
      setLogs(history.items);
    } catch {
      message.error('載入詳情失敗');
    } finally {
      setLoading(false);
    }
  }, [monitorId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleRunNow = async () => {
    if (!monitor) return;
    setChecking(true);
    try {
      const result = await runMonitorNow(monitor.id);
      showCheckResult(result);
      setMonitor({
        ...monitor,
        last_status: result.is_ok,
        last_checked_at: result.checked_at,
      });
      setLogs((prev) => [
        {
          id: Date.now(),
          monitor_id: monitor.id,
          checked_at: result.checked_at,
          is_ok: result.is_ok,
          response_time_ms: result.response_time_ms,
          status_code: result.status_code,
          error_message: result.error_message,
        },
        ...prev,
      ]);
    } catch {
      message.error('立即檢查失敗');
    } finally {
      setChecking(false);
    }
  };

  const chartData = [...logs]
    .reverse()
    .map((log) => ({
      time: dayjs(log.checked_at).format('HH:mm'),
      ok: log.is_ok ? 1 : 0,
      response_time_ms: log.response_time_ms ?? 0,
    }));

  return (
    <div>
      <Space style={{ width: '100%', justifyContent: 'space-between', marginBottom: 16 }}>
        <Typography.Title level={3} style={{ margin: 0 }}>
          <Link to="/monitors">監測項目</Link> / {monitor?.name}
        </Typography.Title>
        <Button type="primary" loading={checking} onClick={handleRunNow}>
          立即檢查
        </Button>
      </Space>
      <Card loading={loading} style={{ marginBottom: 16 }}>
        {monitor && (
          <Descriptions column={2} bordered size="small">
            <Descriptions.Item label="代碼">{monitor.code}</Descriptions.Item>
            <Descriptions.Item label="URL">{monitor.url}</Descriptions.Item>
            <Descriptions.Item label="類型">{monitor.check_type}</Descriptions.Item>
            <Descriptions.Item label="最新狀態">
              {monitor.last_status === true ? (
                <Tag color="success">OK · 正常運作</Tag>
              ) : monitor.last_status === false ? (
                <Tag color="error">FAIL · 異常</Tag>
              ) : (
                <Tag>未知</Tag>
              )}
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
