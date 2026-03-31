import { useEffect, useState, useCallback } from "react";
import {
  Loader2,
  Play,
  ChevronDown,
  ChevronRight,
  Bot,
  AlertCircle,
  CheckCircle2,
  Clock,
  Zap,
} from "lucide-react";
import {
  listPatients,
  listRuns,
  triggerAgent,
  type Patient,
  type ProgressRun,
  type AgentInvocation,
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

const runStatusConfig: Record<
  string,
  { badge: string; icon: React.ReactNode }
> = {
  running: {
    badge: "bg-blue-100 text-blue-700",
    icon: <Loader2 className="w-3.5 h-3.5 animate-spin" />,
  },
  completed: {
    badge: "bg-green-100 text-green-700",
    icon: <CheckCircle2 className="w-3.5 h-3.5" />,
  },
  failed: {
    badge: "bg-red-100 text-red-700",
    icon: <AlertCircle className="w-3.5 h-3.5" />,
  },
  awaiting_clarification: {
    badge: "bg-yellow-100 text-yellow-700",
    icon: <Clock className="w-3.5 h-3.5" />,
  },
};

const agentStatusIcon: Record<string, React.ReactNode> = {
  running: <Loader2 className="w-3 h-3 animate-spin text-blue-500" />,
  success: <CheckCircle2 className="w-3 h-3 text-green-500" />,
  error: <AlertCircle className="w-3 h-3 text-red-500" />,
};

/* ── component ───────────────────────────────────────────────────────── */

export default function AgentRunsPage() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [runs, setRuns] = useState<ProgressRun[]>([]);
  const [loading, setLoading] = useState(false);
  const [patientsLoading, setPatientsLoading] = useState(true);
  const [expandedRunId, setExpandedRunId] = useState<string | null>(null);
  const [triggering, setTriggering] = useState(false);

  /* load patients */
  useEffect(() => {
    listPatients()
      .then((data) => {
        setPatients(data);
        if (data.length > 0) setSelectedPatientId(data[0].id);
      })
      .catch(() => {})
      .finally(() => setPatientsLoading(false));
  }, []);

  /* load runs */
  const fetchRuns = useCallback(async () => {
    if (!selectedPatientId) return;
    setLoading(true);
    try {
      const data = await listRuns(selectedPatientId);
      setRuns(data);
    } catch {
      setRuns([]);
    } finally {
      setLoading(false);
    }
  }, [selectedPatientId]);

  useEffect(() => {
    fetchRuns();
  }, [fetchRuns]);

  /* trigger */
  const handleTrigger = async () => {
    if (!selectedPatientId) return;
    setTriggering(true);
    try {
      await triggerAgent(selectedPatientId);
      await fetchRuns();
    } catch {
      /* ignore */
    } finally {
      setTriggering(false);
    }
  };

  /* toggle expand */
  const toggleExpand = (runId: string) => {
    setExpandedRunId((prev) => (prev === runId ? null : runId));
  };

  /* ── render ──────────────────────────────────────────────────────── */

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-indigo-100 rounded-lg">
            <Zap className="w-5 h-5 text-indigo-600" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Agent Runs</h1>
            <p className="text-sm text-slate-500">
              Orchestrator run history and status
            </p>
          </div>
        </div>

        <button
          onClick={handleTrigger}
          disabled={triggering || !selectedPatientId}
          className="inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {triggering ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Play className="w-4 h-4" />
          )}
          Trigger New Run
        </button>
      </div>

      {/* Patient selector */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4 flex items-center gap-3">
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

      {/* Runs table */}
      {loading ? (
        <div className="flex items-center justify-center h-48">
          <Loader2 className="w-7 h-7 animate-spin text-blue-600" />
        </div>
      ) : runs.length === 0 ? (
        <div className="flex flex-col items-center justify-center h-48 text-slate-400">
          <Bot className="w-10 h-10 mb-3" />
          <p className="text-sm">No agent runs found for this patient.</p>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
          {/* Table header */}
          <div className="hidden sm:grid sm:grid-cols-[auto_1fr_1fr_1fr_1fr_1fr] gap-4 px-6 py-3 bg-slate-50 border-b border-slate-200 text-xs font-medium text-slate-500 uppercase tracking-wider">
            <span className="w-6" />
            <span>Run ID</span>
            <span>Trigger</span>
            <span>Status</span>
            <span>Agents</span>
            <span>Created</span>
          </div>

          {/* Rows */}
          {runs.map((run) => {
            const expanded = expandedRunId === run.id;
            const cfg = runStatusConfig[run.status] ?? {
              badge: "bg-slate-100 text-slate-600",
              icon: null,
            };

            return (
              <div key={run.id} className="border-b border-slate-100 last:border-0">
                {/* Row */}
                <button
                  onClick={() => toggleExpand(run.id)}
                  className="w-full grid grid-cols-1 sm:grid-cols-[auto_1fr_1fr_1fr_1fr_1fr] gap-2 sm:gap-4 px-6 py-4 text-left hover:bg-slate-50 transition-colors items-center"
                >
                  <span className="hidden sm:block w-6 text-slate-400">
                    {expanded ? (
                      <ChevronDown className="w-4 h-4" />
                    ) : (
                      <ChevronRight className="w-4 h-4" />
                    )}
                  </span>

                  <span className="text-sm font-mono text-slate-700 truncate">
                    {run.run_id}
                  </span>

                  <span className="text-sm text-slate-600">
                    {run.trigger.replace(/_/g, " ")}
                  </span>

                  <span>
                    <span
                      className={`inline-flex items-center gap-1 text-xs font-medium px-2.5 py-0.5 rounded-full ${cfg.badge}`}
                    >
                      {cfg.icon}
                      {run.status.replace(/_/g, " ")}
                    </span>
                  </span>

                  <span className="text-sm text-slate-600">
                    {run.agents_invoked.length} agent
                    {run.agents_invoked.length !== 1 ? "s" : ""}
                  </span>

                  <span className="text-sm text-slate-500">
                    {fmtDateTime(run.created_at)}
                  </span>
                </button>

                {/* Expanded detail */}
                {expanded && (
                  <div className="px-6 pb-5 pt-1">
                    {run.agents_invoked.length === 0 ? (
                      <p className="text-sm text-slate-400">
                        No agent invocations recorded.
                      </p>
                    ) : (
                      <div className="bg-slate-50 rounded-lg border border-slate-200 overflow-hidden">
                        <div className="grid grid-cols-[1fr_1fr_1fr_1fr] gap-4 px-4 py-2 text-xs font-medium text-slate-500 uppercase tracking-wider border-b border-slate-200">
                          <span>Agent</span>
                          <span>Status</span>
                          <span>Started</span>
                          <span>Error</span>
                        </div>
                        {run.agents_invoked.map(
                          (inv: AgentInvocation, i: number) => (
                            <div
                              key={i}
                              className="grid grid-cols-[1fr_1fr_1fr_1fr] gap-4 px-4 py-2.5 text-sm border-b border-slate-100 last:border-0"
                            >
                              <span className="text-slate-700 font-medium">
                                {inv.agent}
                              </span>
                              <span className="flex items-center gap-1.5 text-slate-600">
                                {agentStatusIcon[inv.status]}
                                {inv.status}
                              </span>
                              <span className="text-slate-500">
                                {fmtDateTime(inv.started_at)}
                              </span>
                              <span className="text-red-600 text-xs truncate">
                                {inv.error_message || "—"}
                              </span>
                            </div>
                          )
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
