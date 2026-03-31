import { useEffect, useState, useCallback } from "react";
import {
  Loader2,
  AlertTriangle,
  CheckCircle2,
  Eye,
  Filter,
  Bell,
} from "lucide-react";
import {
  listPatients,
  listAlerts,
  acknowledgeAlert,
  resolveAlert,
  type Patient,
  type Alert,
} from "../lib/api";

/* ── helpers ─────────────────────────────────────────────────────────── */

function fmtDateTime(d: string | null | undefined): string {
  if (!d) return "N/A";
  return new Date(d).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

const severityDot: Record<string, string> = {
  critical: "bg-red-500",
  warning: "bg-yellow-500",
  info: "bg-blue-500",
};

const severityBorder: Record<string, string> = {
  critical: "border-l-4 border-l-red-500",
  warning: "border-l-4 border-l-yellow-400",
  info: "border-l-4 border-l-blue-400",
};

const typeBadge: Record<string, string> = {
  red_flag: "bg-red-100 text-red-700",
  drug_interaction: "bg-purple-100 text-purple-700",
  missed_medication: "bg-orange-100 text-orange-700",
  billing_issue: "bg-yellow-100 text-yellow-700",
  appointment_reminder: "bg-blue-100 text-blue-700",
};

const statusBadge: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-700",
  sent: "bg-blue-100 text-blue-700",
  acknowledged: "bg-slate-100 text-slate-600",
  resolved: "bg-green-100 text-green-700",
};

/* ── component ───────────────────────────────────────────────────────── */

export default function AlertsPage() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(false);
  const [patientsLoading, setPatientsLoading] = useState(true);

  const [severityFilter, setSeverityFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  /* fetch patients for selector */
  useEffect(() => {
    listPatients()
      .then((data) => {
        setPatients(data);
        if (data.length > 0) setSelectedPatientId(data[0].id);
      })
      .catch(() => {})
      .finally(() => setPatientsLoading(false));
  }, []);

  /* fetch alerts for selected patient */
  const fetchAlerts = useCallback(async () => {
    if (!selectedPatientId) return;
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (severityFilter !== "all") params.severity = severityFilter;
      if (statusFilter !== "all") params.status = statusFilter;
      const data = await listAlerts(selectedPatientId, params);
      setAlerts(data);
    } catch {
      setAlerts([]);
    } finally {
      setLoading(false);
    }
  }, [selectedPatientId, severityFilter, statusFilter]);

  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);

  /* actions */
  const handleAcknowledge = async (alertId: string) => {
    try {
      await acknowledgeAlert(alertId);
      await fetchAlerts();
    } catch {
      /* ignore */
    }
  };

  const handleResolve = async (alertId: string) => {
    try {
      await resolveAlert(alertId);
      await fetchAlerts();
    } catch {
      /* ignore */
    }
  };

  /* sort: critical first */
  const sorted = [...alerts].sort((a, b) => {
    const order: Record<string, number> = { critical: 0, warning: 1, info: 2 };
    return (order[a.severity] ?? 3) - (order[b.severity] ?? 3);
  });

  /* ── render ──────────────────────────────────────────────────────── */

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-red-100 rounded-lg">
          <Bell className="w-5 h-5 text-red-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Alerts</h1>
          <p className="text-sm text-slate-500">
            Monitor and manage patient alerts
          </p>
        </div>
      </div>

      {/* Filters bar */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 flex flex-wrap items-center gap-4">
        {/* Patient selector */}
        <div className="flex items-center gap-2">
          <label className="text-sm font-medium text-slate-600">Patient</label>
          {patientsLoading ? (
            <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
          ) : (
            <select
              value={selectedPatientId}
              onChange={(e) => setSelectedPatientId(e.target.value)}
              className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {patients.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="h-6 w-px bg-slate-200" />

        {/* Severity */}
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400" />
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="all">All Severities</option>
            <option value="critical">Critical</option>
            <option value="warning">Warning</option>
            <option value="info">Info</option>
          </select>
        </div>

        {/* Status */}
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="text-sm border border-slate-300 rounded-lg px-3 py-1.5 text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="all">All Statuses</option>
          <option value="pending">Pending</option>
          <option value="acknowledged">Acknowledged</option>
          <option value="resolved">Resolved</option>
        </select>
      </div>

      {/* Content */}
      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-7 h-7 animate-spin text-blue-600" />
        </div>
      ) : sorted.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 text-slate-400">
          <AlertTriangle className="w-10 h-10 mb-3" />
          <p className="text-sm">No alerts found.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {sorted.map((alert) => (
            <div
              key={alert.id}
              className={`bg-white rounded-xl shadow-sm border border-gray-200 p-5 ${
                severityBorder[alert.severity] ?? ""
              }`}
            >
              <div className="flex items-start gap-3">
                {/* Severity dot */}
                <span
                  className={`mt-1 w-2.5 h-2.5 rounded-full shrink-0 ${
                    severityDot[alert.severity] ?? "bg-slate-400"
                  }`}
                />

                <div className="flex-1 min-w-0">
                  {/* Title row */}
                  <div className="flex items-center flex-wrap gap-2">
                    <h3 className="text-sm font-semibold text-slate-800">
                      {alert.title}
                    </h3>
                    <span
                      className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${
                        typeBadge[alert.type] ?? "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {alert.type.replace(/_/g, " ")}
                    </span>
                    <span
                      className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${
                        statusBadge[alert.status] ??
                        "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {alert.status}
                    </span>
                  </div>

                  {/* Description */}
                  <p className="text-sm text-slate-600 mt-1">
                    {alert.description}
                  </p>

                  {/* Timestamp */}
                  <p className="text-xs text-slate-400 mt-2">
                    {fmtDateTime(alert.created_at)}
                  </p>
                </div>

                {/* Actions */}
                {alert.status !== "resolved" && (
                  <div className="flex gap-2 shrink-0">
                    {alert.status === "pending" && (
                      <button
                        onClick={() => handleAcknowledge(alert.id)}
                        title="Acknowledge"
                        className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:bg-slate-50 hover:text-blue-600"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                    )}
                    <button
                      onClick={() => handleResolve(alert.id)}
                      title="Resolve"
                      className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:bg-green-50 hover:text-green-600"
                    >
                      <CheckCircle2 className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
