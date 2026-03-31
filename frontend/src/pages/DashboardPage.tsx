import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Users,
  Bell,
  Bot,
  Building2,
  Eye,
  AlertTriangle,
  Info,
  AlertCircle,
} from "lucide-react";
import api, { type Patient, type Alert } from "../lib/api";

interface StatCard {
  label: string;
  value: number | string;
  icon: React.ReactNode;
  color: string;
  bg: string;
}

function SkeletonCard() {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 animate-pulse">
      <div className="flex items-center gap-4">
        <div className="w-12 h-12 rounded-lg bg-slate-200" />
        <div className="flex-1">
          <div className="h-3 w-20 bg-slate-200 rounded mb-2" />
          <div className="h-6 w-12 bg-slate-200 rounded" />
        </div>
      </div>
    </div>
  );
}

function SkeletonTable() {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-slate-200 animate-pulse">
      <div className="p-6 border-b border-slate-100">
        <div className="h-5 w-36 bg-slate-200 rounded" />
      </div>
      <div className="p-6 space-y-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="flex gap-4">
            <div className="h-4 flex-1 bg-slate-100 rounded" />
            <div className="h-4 w-24 bg-slate-100 rounded" />
            <div className="h-4 w-20 bg-slate-100 rounded" />
          </div>
        ))}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [providerCount, setProviderCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [patientsRes] = await Promise.all([
          api.get<Patient[]>("/patients/"),
        ]);
        setPatients(patientsRes.data);

        // Fetch alerts for first patient if available
        if (patientsRes.data.length > 0) {
          try {
            const alertsRes = await api.get<Alert[]>(
              `/alerts/${patientsRes.data[0].id}`
            );
            setAlerts(alertsRes.data);
          } catch {
            // alerts endpoint may not have data yet
          }
        }

        // Fetch provider count
        try {
          const provRes = await api.get("/providers/search", {
            params: { specialty: "General" },
          });
          setProviderCount(provRes.data.length);
        } catch {
          // providers may not be seeded
        }
      } catch {
        // handle gracefully
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const activeAlerts = alerts.filter(
    (a) => a.status === "pending" || a.status === "sent"
  );

  const stats: StatCard[] = [
    {
      label: "Total Patients",
      value: patients.length,
      icon: <Users className="w-6 h-6" />,
      color: "text-blue-600",
      bg: "bg-blue-50",
    },
    {
      label: "Active Alerts",
      value: activeAlerts.length,
      icon: <Bell className="w-6 h-6" />,
      color: "text-red-600",
      bg: "bg-red-50",
    },
    {
      label: "Scheduled Runs",
      value: 0,
      icon: <Bot className="w-6 h-6" />,
      color: "text-green-600",
      bg: "bg-green-50",
    },
    {
      label: "Providers",
      value: providerCount,
      icon: <Building2 className="w-6 h-6" />,
      color: "text-purple-600",
      bg: "bg-purple-50",
    },
  ];

  const severityBadge = (severity: string) => {
    const map: Record<string, string> = {
      critical: "bg-red-100 text-red-700",
      warning: "bg-yellow-100 text-yellow-700",
      info: "bg-blue-100 text-blue-700",
    };
    return map[severity] ?? "bg-slate-100 text-slate-700";
  };

  const severityIcon = (severity: string) => {
    if (severity === "critical")
      return <AlertCircle className="w-4 h-4 text-red-500" />;
    if (severity === "warning")
      return <AlertTriangle className="w-4 h-4 text-yellow-500" />;
    return <Info className="w-4 h-4 text-blue-500" />;
  };

  if (loading) {
    return (
      <div className="p-6 space-y-6">
        <div>
          <div className="h-7 w-48 bg-slate-200 rounded animate-pulse mb-1" />
          <div className="h-4 w-64 bg-slate-100 rounded animate-pulse" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
        <SkeletonTable />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
        <p className="text-slate-500 text-sm mt-1">
          Overview of patients, alerts, and system status.
        </p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((s) => (
          <div
            key={s.label}
            className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 hover:shadow-md transition-shadow"
          >
            <div className="flex items-center gap-4">
              <div
                className={`w-12 h-12 rounded-lg ${s.bg} ${s.color} flex items-center justify-center`}
              >
                {s.icon}
              </div>
              <div>
                <p className="text-xs font-medium text-slate-500 uppercase tracking-wide">
                  {s.label}
                </p>
                <p className="text-2xl font-bold text-slate-900">{s.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Patients */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-900">
            Recent Patients
          </h2>
          <button
            onClick={() => navigate("/patients")}
            className="text-sm text-blue-600 hover:text-blue-700 font-medium cursor-pointer"
          >
            View all
          </button>
        </div>
        {patients.length === 0 ? (
          <div className="p-12 text-center text-slate-400">
            No patients found. Add your first patient to get started.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 text-left">
                  <th className="px-6 py-3 font-medium text-slate-500">Name</th>
                  <th className="px-6 py-3 font-medium text-slate-500">
                    Phone
                  </th>
                  <th className="px-6 py-3 font-medium text-slate-500">
                    Status
                  </th>
                  <th className="px-6 py-3 font-medium text-slate-500">
                    Diagnosis
                  </th>
                  <th className="px-6 py-3 font-medium text-slate-500">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {patients.slice(0, 5).map((p) => (
                  <tr
                    key={p.id}
                    className="hover:bg-slate-50 transition-colors"
                  >
                    <td className="px-6 py-4 font-medium text-slate-900">
                      {p.name}
                    </td>
                    <td className="px-6 py-4 text-slate-600">{p.phone}</td>
                    <td className="px-6 py-4">
                      <StatusBadge status={p.status} />
                    </td>
                    <td className="px-6 py-4 text-slate-600">
                      {p.diagnosis.length > 0
                        ? p.diagnosis.slice(0, 2).join(", ")
                        : "-"}
                    </td>
                    <td className="px-6 py-4">
                      <button
                        onClick={() => navigate(`/patients/${p.id}`)}
                        className="inline-flex items-center gap-1 text-blue-600 hover:text-blue-700 font-medium text-xs cursor-pointer"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Recent Alerts */}
      <div className="bg-white rounded-xl shadow-sm border border-slate-200">
        <div className="px-6 py-4 border-b border-slate-100">
          <h2 className="text-lg font-semibold text-slate-900">
            Recent Alerts
          </h2>
        </div>
        {alerts.length === 0 ? (
          <div className="p-12 text-center text-slate-400">
            No alerts to display.
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {alerts.slice(0, 5).map((a) => (
              <div
                key={a.id}
                className="px-6 py-4 flex items-center gap-4 hover:bg-slate-50 transition-colors"
              >
                {severityIcon(a.severity)}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-900 truncate">
                    {a.title}
                  </p>
                  <p className="text-xs text-slate-500">
                    {a.type.replace(/_/g, " ")} &middot;{" "}
                    {new Date(a.created_at).toLocaleDateString()}
                  </p>
                </div>
                <span
                  className={`text-xs font-medium px-2.5 py-1 rounded-full ${severityBadge(a.severity)}`}
                >
                  {a.severity}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    active: "bg-green-100 text-green-700",
    recovered: "bg-blue-100 text-blue-700",
    escalated: "bg-red-100 text-red-700",
  };
  return (
    <span
      className={`text-xs font-medium px-2.5 py-1 rounded-full ${map[status] ?? "bg-slate-100 text-slate-700"}`}
    >
      {status}
    </span>
  );
}
