import { useEffect, useState, useCallback, useRef, type DragEvent, type ChangeEvent } from "react";
import { useParams } from "react-router-dom";
import {
  Loader2,
  Phone,
  Mail,
  Activity,
  Pill,
  CalendarCheck,
  AlertTriangle,
  Play,
  MessageSquare,
  Upload,
  Clock,
  Bot,
  X,
  FileUp,
} from "lucide-react";
import {
  getPatientDashboard,
  triggerAgent,
  scheduleCheckin,
  uploadDocuments,
  type PatientDashboard,
  type Alert,
  type FollowUpAppointment,
  type ProgressRun,
  type CheckinLog,
} from "../lib/api";

/* ── helpers ─────────────────────────────────────────────────────────── */

function daysSince(dateStr: string | null): number | null {
  if (!dateStr) return null;
  const diff = Date.now() - new Date(dateStr).getTime();
  return Math.floor(diff / 86_400_000);
}

function fmtDate(d: string | null | undefined): string {
  if (!d) return "N/A";
  return new Date(d).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function fmtDateTime(d: string | null | undefined): string {
  if (!d) return "N/A";
  return new Date(d).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

const statusColor: Record<string, string> = {
  active: "bg-green-100 text-green-700",
  recovered: "bg-blue-100 text-blue-700",
  escalated: "bg-red-100 text-red-700",
};

const followUpColor: Record<FollowUpAppointment["status"], string> = {
  pending: "bg-yellow-100 text-yellow-700",
  scheduled: "bg-blue-100 text-blue-700",
  completed: "bg-green-100 text-green-700",
  missed: "bg-red-100 text-red-700",
};

const severityColor: Record<string, string> = {
  critical: "text-red-600",
  warning: "text-yellow-600",
  info: "text-blue-600",
};

const runStatusBadge: Record<string, string> = {
  running: "bg-blue-100 text-blue-700",
  completed: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
  awaiting_clarification: "bg-yellow-100 text-yellow-700",
};

/* ── card wrapper ────────────────────────────────────────────────────── */

function Card({
  title,
  icon,
  children,
  className = "",
}: {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`bg-white rounded-xl shadow-sm border border-gray-200 p-6 ${className}`}
    >
      <div className="flex items-center gap-2 mb-4">
        {icon}
        <h3 className="text-sm font-semibold text-slate-700">{title}</h3>
      </div>
      {children}
    </div>
  );
}

/* ── Upload modal ────────────────────────────────────────────────────── */

function UploadModal({
  patientId,
  onClose,
  onUploaded,
}: {
  patientId: string;
  onClose: () => void;
  onUploaded: () => void;
}) {
  const [files, setFiles] = useState<File[]>([]);
  const [dragOver, setDragOver] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = Array.from(e.dataTransfer.files);
    setFiles((prev) => [...prev, ...dropped]);
  };

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) setFiles((prev) => [...prev, ...Array.from(e.target.files!)]);
  };

  const handleUpload = async () => {
    if (files.length === 0) return;
    setUploading(true);
    setError("");
    try {
      await uploadDocuments(patientId, files);
      onUploaded();
      onClose();
    } catch {
      setError("Upload failed. Please try again.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg p-6 relative">
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-slate-400 hover:text-slate-600"
        >
          <X className="w-5 h-5" />
        </button>
        <h2 className="text-lg font-semibold text-slate-800 mb-4">
          Upload Document
        </h2>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
            dragOver
              ? "border-blue-400 bg-blue-50"
              : "border-slate-300 hover:border-slate-400"
          }`}
        >
          <FileUp className="w-8 h-8 mx-auto text-slate-400 mb-2" />
          <p className="text-sm text-slate-600">
            Drag and drop files here, or click to browse
          </p>
          <p className="text-xs text-slate-400 mt-1">
            PDF, PNG, JPEG, HEIC supported
          </p>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.png,.jpg,.jpeg,.heic"
            className="hidden"
            onChange={handleFileChange}
          />
        </div>

        {files.length > 0 && (
          <ul className="mt-3 space-y-1">
            {files.map((f, i) => (
              <li
                key={i}
                className="flex items-center justify-between text-sm text-slate-600 bg-slate-50 rounded px-3 py-1.5"
              >
                <span className="truncate">{f.name}</span>
                <button
                  onClick={() => setFiles((prev) => prev.filter((_, j) => j !== i))}
                  className="text-slate-400 hover:text-red-500 ml-2"
                >
                  <X className="w-4 h-4" />
                </button>
              </li>
            ))}
          </ul>
        )}

        {error && (
          <p className="mt-3 text-sm text-red-600">{error}</p>
        )}

        <div className="flex justify-end gap-3 mt-5">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm rounded-lg border border-slate-300 text-slate-600 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            onClick={handleUpload}
            disabled={files.length === 0 || uploading}
            className="px-4 py-2 text-sm rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
          >
            {uploading && <Loader2 className="w-4 h-4 animate-spin" />}
            {uploading ? "Uploading..." : "Upload"}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ── Main page ───────────────────────────────────────────────────────── */

export default function PatientDetailPage() {
  const { id: patient_id } = useParams<{ id: string }>();
  const [dashboard, setDashboard] = useState<PatientDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [triggering, setTriggering] = useState(false);
  const [scheduling, setScheduling] = useState(false);
  const [showUpload, setShowUpload] = useState(false);

  const fetchDashboard = useCallback(async () => {
    if (!patient_id) return;
    setLoading(true);
    try {
      const data = await getPatientDashboard(patient_id);
      setDashboard(data);
      setError("");
    } catch {
      setError("Failed to load patient dashboard.");
    } finally {
      setLoading(false);
    }
  }, [patient_id]);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const handleTrigger = async () => {
    if (!patient_id) return;
    setTriggering(true);
    try {
      await triggerAgent(patient_id);
      await fetchDashboard();
    } catch {
      /* silently ignore */
    } finally {
      setTriggering(false);
    }
  };

  const handleSchedule = async () => {
    if (!patient_id) return;
    setScheduling(true);
    try {
      await scheduleCheckin(patient_id);
      await fetchDashboard();
    } catch {
      /* silently ignore */
    } finally {
      setScheduling(false);
    }
  };

  /* ── loading / error states ──────────────────────────────────────── */

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  if (error || !dashboard) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-slate-500">
        <AlertTriangle className="w-10 h-10 mb-3 text-slate-400" />
        <p>{error || "Patient not found."}</p>
      </div>
    );
  }

  const { patient } = dashboard;
  const daysSinceDischarge = daysSince(patient.discharge_date);

  /* ── render ──────────────────────────────────────────────────────── */

  return (
    <div className="max-w-7xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-900">
              {patient.name}
            </h1>
            <span
              className={`text-xs font-medium px-2.5 py-0.5 rounded-full ${
                statusColor[patient.status] ?? "bg-slate-100 text-slate-600"
              }`}
            >
              {patient.status}
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-4 mt-2 text-sm text-slate-500">
            {patient.phone && (
              <span className="flex items-center gap-1">
                <Phone className="w-3.5 h-3.5" /> {patient.phone}
              </span>
            )}
            {patient.email && (
              <span className="flex items-center gap-1">
                <Mail className="w-3.5 h-3.5" /> {patient.email}
              </span>
            )}
          </div>
        </div>

        {/* Action buttons */}
        <div className="flex flex-wrap gap-2">
          <button
            onClick={handleTrigger}
            disabled={triggering}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {triggering ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Bot className="w-4 h-4" />
            )}
            Trigger Agent
          </button>
          <button
            onClick={handleSchedule}
            disabled={scheduling}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-lg border border-blue-600 text-blue-600 hover:bg-blue-50 disabled:opacity-50"
          >
            {scheduling ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Clock className="w-4 h-4" />
            )}
            Schedule Check-in
          </button>
          <button
            onClick={() => setShowUpload(true)}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50"
          >
            <Upload className="w-4 h-4" />
            Upload Document
          </button>
        </div>
      </div>

      {/* Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        {/* Overview */}
        <Card
          title="Overview"
          icon={<Activity className="w-4 h-4 text-blue-600" />}
        >
          <dl className="space-y-3 text-sm">
            <div>
              <dt className="text-slate-500">Diagnosis</dt>
              <dd className="text-slate-800 font-medium">
                {patient.diagnosis.length > 0
                  ? patient.diagnosis.join(", ")
                  : "None recorded"}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500">Discharge Date</dt>
              <dd className="text-slate-800 font-medium">
                {fmtDate(patient.discharge_date)}
                {daysSinceDischarge !== null && (
                  <span className="text-slate-400 font-normal ml-1">
                    ({daysSinceDischarge} days ago)
                  </span>
                )}
              </dd>
            </div>
            <div>
              <dt className="text-slate-500 mb-1">Recovery Progress</dt>
              <div className="flex items-center gap-3">
                <div className="flex-1 h-2.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-600 rounded-full transition-all"
                    style={{
                      width: `${dashboard.recovery_progress_percent}%`,
                    }}
                  />
                </div>
                <span className="text-xs font-semibold text-slate-700">
                  {dashboard.recovery_progress_percent}%
                </span>
              </div>
            </div>
          </dl>
        </Card>

        {/* Medications */}
        <Card
          title={`Medications (${dashboard.active_medications})`}
          icon={<Pill className="w-4 h-4 text-purple-600" />}
        >
          {patient.medications.length === 0 ? (
            <p className="text-sm text-slate-400">No medications recorded.</p>
          ) : (
            <div className="overflow-x-auto -mx-6 px-6">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-slate-500 border-b border-slate-100">
                    <th className="pb-2 font-medium">Name</th>
                    <th className="pb-2 font-medium">Dosage</th>
                    <th className="pb-2 font-medium">Frequency</th>
                  </tr>
                </thead>
                <tbody>
                  {patient.medications.map((med, i) => (
                    <tr
                      key={i}
                      className="border-b border-slate-50 last:border-0"
                    >
                      <td className="py-2 text-slate-800 font-medium">
                        {med.name}
                      </td>
                      <td className="py-2 text-slate-600">
                        {med.dosage || "-"}
                      </td>
                      <td className="py-2 text-slate-600">
                        {med.frequency || "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        {/* Follow-ups */}
        <Card
          title="Follow-ups"
          icon={<CalendarCheck className="w-4 h-4 text-green-600" />}
        >
          {patient.follow_up_appointments.length === 0 ? (
            <p className="text-sm text-slate-400">No follow-ups scheduled.</p>
          ) : (
            <ul className="space-y-2">
              {patient.follow_up_appointments.map(
                (fu: FollowUpAppointment, i: number) => (
                  <li
                    key={i}
                    className="flex items-center justify-between text-sm"
                  >
                    <div>
                      <span className="text-slate-800 font-medium">
                        {fu.specialty}
                      </span>
                      {fu.scheduled_date && (
                        <span className="text-slate-400 ml-2 text-xs">
                          {fmtDate(fu.scheduled_date)}
                        </span>
                      )}
                    </div>
                    <span
                      className={`text-xs font-medium px-2 py-0.5 rounded-full ${followUpColor[fu.status]}`}
                    >
                      {fu.status}
                    </span>
                  </li>
                )
              )}
            </ul>
          )}
        </Card>

        {/* Recent Alerts */}
        <Card
          title="Recent Alerts"
          icon={<AlertTriangle className="w-4 h-4 text-red-500" />}
        >
          {dashboard.recent_alerts.length === 0 ? (
            <p className="text-sm text-slate-400">No recent alerts.</p>
          ) : (
            <ul className="space-y-2">
              {dashboard.recent_alerts.map((alert: Alert) => (
                <li
                  key={alert.id}
                  className="flex items-start gap-2 text-sm"
                >
                  <span
                    className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${
                      alert.severity === "critical"
                        ? "bg-red-500"
                        : alert.severity === "warning"
                        ? "bg-yellow-500"
                        : "bg-blue-500"
                    }`}
                  />
                  <div className="min-w-0">
                    <p
                      className={`font-medium ${severityColor[alert.severity]}`}
                    >
                      {alert.title}
                    </p>
                    <p className="text-slate-400 text-xs">
                      {fmtDateTime(alert.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Recent Runs */}
        <Card
          title="Recent Runs"
          icon={<Play className="w-4 h-4 text-blue-600" />}
        >
          {dashboard.recent_runs.length === 0 ? (
            <p className="text-sm text-slate-400">No orchestrator runs yet.</p>
          ) : (
            <ul className="space-y-2">
              {dashboard.recent_runs.map((run: ProgressRun) => (
                <li
                  key={run.id}
                  className="flex items-center justify-between text-sm"
                >
                  <div>
                    <span className="text-slate-700 font-medium">
                      {run.trigger}
                    </span>
                    <span className="text-slate-400 ml-2 text-xs">
                      {fmtDateTime(run.created_at)}
                    </span>
                  </div>
                  <span
                    className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                      runStatusBadge[run.status] ??
                      "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {run.status === "running" ? (
                      <span className="flex items-center gap-1">
                        <Loader2 className="w-3 h-3 animate-spin" /> running
                      </span>
                    ) : (
                      run.status.replace("_", " ")
                    )}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        {/* Check-ins */}
        <Card
          title="Check-ins"
          icon={<MessageSquare className="w-4 h-4 text-teal-600" />}
        >
          {dashboard.recent_checkins.length === 0 ? (
            <p className="text-sm text-slate-400">No check-ins recorded.</p>
          ) : (
            <ul className="space-y-2">
              {dashboard.recent_checkins.map((ci: CheckinLog) => (
                <li key={ci.id} className="text-sm">
                  <div className="flex items-center gap-2">
                    <span
                      className={`text-xs font-medium px-1.5 py-0.5 rounded ${
                        ci.direction === "inbound"
                          ? "bg-teal-100 text-teal-700"
                          : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {ci.direction}
                    </span>
                    <span className="text-slate-400 text-xs">
                      {fmtDateTime(ci.timestamp)}
                    </span>
                  </div>
                  <p className="text-slate-700 mt-0.5 truncate">
                    {ci.content || "—"}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      {/* Upload modal */}
      {showUpload && patient_id && (
        <UploadModal
          patientId={patient_id}
          onClose={() => setShowUpload(false)}
          onUploaded={fetchDashboard}
        />
      )}
    </div>
  );
}
