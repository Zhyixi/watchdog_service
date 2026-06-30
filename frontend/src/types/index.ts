export interface UserInfo {
  employeeId: string;
  department: string;
  username: string;
  plant: string;
}

export interface AuthStatus {
  enabled: boolean;
  ldap_available: boolean;
  jwt_available: boolean;
  mode: string;
  message: string;
}

export interface Monitor {
  id: number;
  name: string;
  code: string;
  check_type: 'http_get' | 'http_post_json';
  url: string;
  method: string;
  headers?: Record<string, unknown> | null;
  body?: Record<string, unknown> | null;
  timeout_sec: number;
  expected_status: number;
  is_enabled: boolean;
  notify_on_failure: boolean;
  notify_cooldown_min: number;
  schedule_cron?: string | null;
  environment: string;
  description?: string | null;
  last_status?: boolean | null;
  last_checked_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface CheckLog {
  id: number;
  monitor_id: number;
  checked_at: string;
  is_ok: boolean;
  response_time_ms?: number | null;
  error_message?: string | null;
  status_code?: number | null;
}

export interface DashboardData {
  global_enabled: boolean;
  default_schedule_cron: string;
  monitors: Array<{
    id: number;
    name: string;
    code: string;
    is_enabled: boolean;
    last_status?: boolean | null;
    last_checked_at?: string | null;
    uptime_24h?: number | null;
  }>;
  total_monitors: number;
  enabled_monitors: number;
  healthy_monitors: number;
  unhealthy_monitors: number;
}

export interface GlobalSettings {
  default_schedule_cron: string;
  global_enabled: boolean;
}

export interface NotificationConfig {
  id: number;
  monitor_id?: number | null;
  to_emails: string[];
  cc_emails: string[];
  bcc_emails: string[];
  sender_email?: string | null;
  sender_password_env_key: string;
  slack_webhook_url?: string | null;
}
