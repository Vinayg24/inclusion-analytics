export type RoleName = "admin" | "viewer";

export interface Tenant {
  id: string;
  name: string;
  domain: string;
  created_at: string;
}

export interface User {
  id: string;
  email: string;
  role: RoleName;
  tenant_id: string;
  is_active: boolean;
  created_at: string;
  permissions?: Record<string, boolean>;
  tenant?: Tenant;
}

export type DatasetStatus = "pending" | "processing" | "completed" | "ready" | "failed";

export interface RowError {
  row: number;
  column: string;
  message: string;
}

export interface ErrorReport {
  errors: RowError[];
  message?: string;
  dataset_id?: string;
  error_count?: number;
}

export interface Dataset {
  id: string;
  tenant_id: string;
  filename: string;
  uploaded_by: string | null;
  uploaded_at: string;
  status: DatasetStatus;
  row_count: number | null;
  error_report: ErrorReport | null;
  retention_until?: string | null;
  purged_at?: string | null;
}

export interface DatasetListResponse {
  items: Dataset[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface Employee {
  id: string;
  tenant_id: string;
  dataset_id: string;
  employee_id: string;
  department: string | null;
  gender: string | null;
  ethnicity: string | null;
  tenure: number | null;
  job_level: string | null;
  salary: number | null;
  promoted_flag: boolean | null;
  attrited_flag: boolean | null;
  hire_date: string | null;
}
