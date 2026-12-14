export interface AuditLogItem {
  id: string;
  tenant_id: string;
  user_id: string | null;
  user_email: string | null;
  action: string;
  resource: string | null;
  timestamp: string;
  ip_address: string | null;
  ip_masked: boolean;
  request_id: string | null;
  user_agent: string | null;
  outcome: "success" | "denied" | "error";
  details: Record<string, unknown> | null;
}

export const FIXTURE_AUDIT_LOG_ITEMS: AuditLogItem[] = [
  {
    id: "e4b2d1c0-7819-4fa2-bf41-47120db82419",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: "c2026272-3f23-491b-8414-52036e2145f4",
    user_email: "admin@demo.com",
    action: "USER_LOGIN",
    resource: "auth/login",
    timestamp: "2026-11-16T18:30:00Z",
    ip_address: "192.168.1.***",
    ip_masked: true,
    request_id: "req_8a7d2b1f",
    user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    outcome: "success",
    details: {
      auth_method: "password",
      role: "admin",
    },
  },
  {
    id: "f5c3e2d1-8920-5ab3-cf52-58231ec93520",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: "c2026272-3f23-491b-8414-52036e2145f4",
    user_email: "admin@demo.com",
    action: "DATASET_UPLOAD",
    resource: "datasets/upload",
    timestamp: "2026-11-16T17:45:12Z",
    ip_address: "192.168.1.***",
    ip_masked: true,
    request_id: "req_3f9e1c4a",
    user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    outcome: "success",
    details: {
      filename: "demo_university_hr_data.csv",
      row_count: 1500,
      status: "completed",
    },
  },
  {
    id: "a1d4b7c8-9031-6bc4-de63-69342fd04631",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: "c2026272-3f23-491b-8414-52036e2145f4",
    user_email: "admin@demo.com",
    action: "ML_EXPLANATION_VIEWED",
    resource: "ml/explain/EMP_0042",
    timestamp: "2026-11-16T16:20:05Z",
    ip_address: "192.168.1.***",
    ip_masked: true,
    request_id: "req_5b2d7e8f",
    user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    outcome: "success",
    details: {
      employee_ref: "EMP_0042",
      model_version: "1.0.0",
    },
  },
  {
    id: "b2e5c8d9-0142-7cd5-ef74-70453ae15742",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: "11fc7d73-c5b3-4a00-aea4-369e1babffe6",
    user_email: "viewer@demo.com",
    action: "ALERT_ACKNOWLEDGED",
    resource: "alerts/8b1d4f2a-5301-49cf-9391-72993a401b5a",
    timestamp: "2026-11-16T15:10:44Z",
    ip_address: "10.0.4.***",
    ip_masked: true,
    request_id: "req_9c1a4e2d",
    user_agent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
    outcome: "success",
    details: {
      alert_id: "8b1d4f2a-5301-49cf-9391-72993a401b5a",
      action: "acknowledged",
    },
  },
  {
    id: "c3f6d9e0-1253-8de6-f085-81564bf26853",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: null,
    user_email: "unknown@external.org",
    action: "USER_LOGIN_FAILED",
    resource: "auth/login",
    timestamp: "2026-11-16T14:05:19Z",
    ip_address: "203.0.113.***",
    ip_masked: true,
    request_id: "req_2d8f3b7c",
    user_agent: "Python-urllib/3.12",
    outcome: "denied",
    details: {
      reason: "invalid_credentials",
    },
  },
  {
    id: "d4a7e0f1-2364-9ef7-0196-92675c037964",
    tenant_id: "b1fd9fc1-b794-4469-a634-01442ce95042",
    user_id: "c2026272-3f23-491b-8414-52036e2145f4",
    user_email: "admin@demo.com",
    action: "EXPORT_METRICS",
    resource: "export/metrics.csv",
    timestamp: "2026-11-16T13:40:02Z",
    ip_address: "192.168.1.***",
    ip_masked: true,
    request_id: "req_7a4e9b1c",
    user_agent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    outcome: "success",
    details: {
      format: "csv",
      dimension: "gender",
    },
  },
];

