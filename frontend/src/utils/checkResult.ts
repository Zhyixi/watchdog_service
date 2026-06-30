import { notification } from 'antd';
import type { RunCheckResult } from '../types';

export function showCheckResult(result: RunCheckResult) {
  const description = [
    result.status_code != null ? `HTTP ${result.status_code}` : null,
    result.response_time_ms != null ? `${result.response_time_ms} ms` : null,
    result.error_message,
  ]
    .filter(Boolean)
    .join(' · ');

  if (result.is_ok) {
    notification.success({
      message: `${result.monitor_name} 正常運作`,
      description: description || '服務回應正常',
      duration: 6,
    });
    return;
  }

  notification.error({
    message: `${result.monitor_name} 異常`,
    description: description || '服務無回應或狀態不符',
    duration: 8,
  });
}
