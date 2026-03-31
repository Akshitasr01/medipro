import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post("/api/v1/auth/refresh", null, {
            params: { refresh_token: refresh },
          });
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
          original.headers.Authorization = `Bearer ${data.access_token}`;
          return api(original);
        } catch {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

// ── Types ──────────────────────────────────────────────────────────────

export interface EmergencyContact {
  name: string;
  phone: string;
  relationship: string;
}

export interface Physician {
  name: string;
  phone: string;
  facility: string;
}

export interface InsuranceInfo {
  provider: string;
  policy_number: string;
  group_number: string;
  coverage_details: Record<string, unknown>;
}

export interface Medication {
  name: string;
  dosage: string;
  frequency: string;
  start_date: string | null;
  end_date: string | null;
  prescribing_doctor: string;
}

export interface FollowUpAppointment {
  specialty: string;
  due_by: string | null;
  scheduled_date: string | null;
  provider: string | null;
  status: "pending" | "scheduled" | "completed" | "missed";
}

export interface Patient {
  id: string;
  external_id: string;
  name: string;
  phone: string;
  email: string;
  date_of_birth: string | null;
  emergency_contacts: EmergencyContact[];
  primary_physician: Physician | null;
  insurance: InsuranceInfo | null;
  discharge_date: string | null;
  diagnosis: string[];
  medications: Medication[];
  follow_up_appointments: FollowUpAppointment[];
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AlertRecipient {
  type: "patient" | "family" | "physician";
  contact: string;
  notified_at: string | null;
}

export interface Alert {
  id: string;
  patient_id: string;
  run_id: string | null;
  type: string;
  severity: "critical" | "warning" | "info";
  title: string;
  description: string;
  recipients: AlertRecipient[];
  status: "pending" | "sent" | "acknowledged" | "resolved";
  created_at: string;
  resolved_at: string | null;
  resolved_by: string | null;
}

export interface AgentInvocation {
  agent: string;
  started_at: string;
  completed_at: string | null;
  status: "running" | "success" | "error";
  error_message: string | null;
}

export interface RecoveryChecklistItem {
  item: string;
  due_date: string | null;
  completed: boolean;
  completed_date: string | null;
}

export interface ProgressRun {
  id: string;
  patient_id: string;
  run_id: string;
  trigger: string;
  status: "running" | "completed" | "failed" | "awaiting_clarification";
  state_snapshot: Record<string, unknown>;
  agents_invoked: AgentInvocation[];
  recovery_checklist: RecoveryChecklistItem[];
  created_at: string;
  updated_at: string;
}

export interface ParsedResponse {
  symptoms_reported: string[];
  pain_level: number | null;
  emotional_state: string | null;
  medication_taken: boolean | null;
  free_text: string;
}

export interface CheckinLog {
  id: string;
  patient_id: string;
  timestamp: string;
  direction: string;
  channel: string;
  message_sid: string;
  content: string;
  parsed_response: ParsedResponse | null;
  triggered_run_id: string | null;
}

export interface ProviderAvailability {
  day_of_week: string;
  start_time: string;
  end_time: string;
}

export interface Provider {
  id: string;
  name: string;
  specialty: string;
  facility: string;
  phone: string;
  email: string;
  address: string;
  city: string;
  state: string;
  zip_code: string;
  latitude: number;
  longitude: number;
  insurance_networks: string[];
  languages: string[];
  accepting_new_patients: boolean;
  average_rating: number;
  consultation_fee: number;
  availability: ProviderAvailability[];
}

export interface ScheduledJob {
  id: string;
  next_run: string;
  [key: string]: unknown;
}

export interface PatientDashboard {
  patient: Patient;
  documents_count: number;
  recent_alerts: Alert[];
  recent_runs: ProgressRun[];
  recent_checkins: CheckinLog[];
  scheduled_jobs: ScheduledJob[];
  recovery_progress_percent: number;
  active_medications: number;
}

export interface DocumentResponse {
  id: string;
  patient_id: string;
  type: string;
  file_key: string;
  file_name: string;
  mime_type: string;
  upload_timestamp: string;
  ocr_status: string;
  ocr_raw_text: string | null;
  extracted_data: {
    structured_fields: Record<string, unknown>;
    confidence_scores: Record<string, unknown>;
  } | null;
  processing_errors: string[];
}

// ── API functions ──────────────────────────────────────────────────────

export async function listPatients(params?: {
  status?: string;
  skip?: number;
  limit?: number;
}): Promise<Patient[]> {
  const { data } = await api.get("/patients", { params });
  return data;
}

export async function getPatient(patientId: string): Promise<Patient> {
  const { data } = await api.get(`/patients/${patientId}`);
  return data;
}

export async function getPatientDashboard(
  patientId: string
): Promise<PatientDashboard> {
  const { data } = await api.get(`/patients/${patientId}/dashboard`);
  return data;
}

export async function scheduleCheckin(
  patientId: string,
  hour: number = 9,
  minute: number = 0
): Promise<{ job_id: string; schedule: string }> {
  const { data } = await api.post(`/patients/${patientId}/schedule-checkin`, {
    hour,
    minute,
  });
  return data;
}

export async function listAlerts(
  patientId: string,
  params?: {
    severity?: string;
    status?: string;
    alert_type?: string;
    skip?: number;
    limit?: number;
  }
): Promise<Alert[]> {
  const { data } = await api.get(`/alerts/${patientId}`, { params });
  return data;
}

export async function acknowledgeAlert(alertId: string): Promise<Alert> {
  const { data } = await api.patch(`/alerts/${alertId}/acknowledge`);
  return data;
}

export async function resolveAlert(
  alertId: string,
  resolvedBy: string = "system"
): Promise<Alert> {
  const { data } = await api.patch(`/alerts/${alertId}/resolve`, undefined, {
    params: { resolved_by: resolvedBy },
  });
  return data;
}

export async function searchProviders(params: {
  specialty: string;
  insurance_network?: string;
  city?: string;
  max_fee?: number;
  limit?: number;
}): Promise<Provider[]> {
  const { data } = await api.get("/providers/search", { params });
  return data;
}

export async function listRuns(
  patientId: string,
  params?: { skip?: number; limit?: number }
): Promise<ProgressRun[]> {
  const { data } = await api.get(`/agents/${patientId}/runs`, { params });
  return data;
}

export async function getRun(runId: string): Promise<ProgressRun> {
  const { data } = await api.get(`/agents/runs/${runId}`);
  return data;
}

export async function triggerAgent(
  patientId: string,
  trigger: string = "manual"
): Promise<{ run_id: string; status: string }> {
  const { data } = await api.post(`/agents/${patientId}/trigger`, undefined, {
    params: { trigger },
  });
  return data;
}

export async function uploadDocuments(
  patientId: string,
  files: File[],
  docType: string = "discharge_summary"
): Promise<DocumentResponse[]> {
  const formData = new FormData();
  files.forEach((f) => formData.append("files", f));
  const { data } = await api.post(
    `/documents/${patientId}/upload`,
    formData,
    {
      headers: { "Content-Type": "multipart/form-data" },
      params: { doc_type: docType },
    }
  );
  return data;
}

export async function createPatient(
  body: Record<string, unknown>
): Promise<Patient> {
  const { data } = await api.post("/patients/", body);
  return data;
}

export async function updatePatient(
  patientId: string,
  body: Record<string, unknown>
): Promise<Patient> {
  const { data } = await api.patch(`/patients/${patientId}`, body);
  return data;
}

export async function cancelCheckin(
  patientId: string
): Promise<{ cancelled: number }> {
  const { data } = await api.delete(
    `/patients/${patientId}/schedule-checkin`
  );
  return data;
}

export async function listCheckins(
  patientId: string,
  params?: { skip?: number; limit?: number }
): Promise<CheckinLog[]> {
  const { data } = await api.get(`/patients/${patientId}/checkins`, {
    params,
  });
  return data;
}

export async function listDocuments(
  patientId: string,
  docType?: string
): Promise<DocumentResponse[]> {
  const { data } = await api.get(`/documents/${patientId}`, {
    params: { doc_type: docType },
  });
  return data;
}

export async function getDocument(
  patientId: string,
  docId: string
): Promise<DocumentResponse> {
  const { data } = await api.get(`/documents/${patientId}/${docId}`);
  return data;
}

export async function listAppointments(
  patientId: string,
  params?: { status?: string; skip?: number; limit?: number }
): Promise<unknown[]> {
  const { data } = await api.get(`/appointments/${patientId}`, { params });
  return data;
}

export async function getAppointment(
  patientId: string,
  appointmentId: string
): Promise<unknown> {
  const { data } = await api.get(
    `/appointments/${patientId}/${appointmentId}`
  );
  return data;
}

export async function cancelAppointment(
  patientId: string,
  appointmentId: string
): Promise<unknown> {
  const { data } = await api.patch(
    `/appointments/${patientId}/${appointmentId}/cancel`
  );
  return data;
}

export async function completeAppointment(
  patientId: string,
  appointmentId: string
): Promise<unknown> {
  const { data } = await api.patch(
    `/appointments/${patientId}/${appointmentId}/complete`
  );
  return data;
}

export default api;
