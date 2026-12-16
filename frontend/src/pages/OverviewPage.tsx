import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Clock,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { Badge } from '../components/ui/Badge';
import { EvidenceImage } from '../components/ui/EvidenceImage';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface OverviewData {
  summary_counts: {
    active_incidents: number;
    total_incidents: number;
    open_investigations: number;
    pending_actions: number;
    total_batches: number;
    retained_memories: number;
  };
  active_incidents: Array<{
    id: string;
    incident_reference: string;
    title: string;
    incident_type: string;
    severity: string;
    status: string;
    supplier_name: string | null;
    batch_code: string | null;
    facility_name: string | null;
    reported_at: string;
  }>;
  supplier_indicators: Array<{
    id: string;
    name: string;
    status: string;
    country: string;
    incident_count: number;
  }>;
  batch_status_overview: Record<string, number>;
  facility_insights: Array<{
    id: string;
    name: string;
    facility_type: string;
    location: string;
    incident_count: number;
  }>;
  recurring_patterns: Array<{ incident_type: string; count: number }>;
  recent_verified_outcomes: Array<{
    id: string;
    classification: string;
    evidence_reference: string;
    verification_notes: string;
    verified_at: string;
  }>;
  hindsight_configured: boolean;
}

export function OverviewPage() {
  const [data, setData] = useState<OverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [facilityFilter, setFacilityFilter] = useState('');
  const [supplierFilter, setSupplierFilter] = useState('');

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (facilityFilter) params.set('facility_id', facilityFilter);
    if (supplierFilter) params.set('supplier_id', supplierFilter);
    apiFetch<OverviewData>(`/api/dashboard/overview?${params.toString()}`)
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [facilityFilter, supplierFilter]);

  if (loading && !data) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorBanner message={error} />;
  if (!data) return null;

  const c = data.summary_counts;
  const highPriority = data.active_incidents.filter((i) => i.severity === 'CRITICAL' || i.severity === 'HIGH');
  const topPattern = data.recurring_patterns[0];
  const maxPatternCount = Math.max(...data.recurring_patterns.map((p) => p.count), 1);

  return (
    <div className="space-y-6">
      {/* Executive Operations Header */}
      <div className="bg-white border border-[#E1E8DF] rounded-xl p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-[#176B50]">
              Food-Safety Operations Briefing
            </span>
            <Badge tone={data.hindsight_configured ? 'success' : 'warning'}>
              Hindsight Memory: {data.hindsight_configured ? 'Connected' : 'Unavailable'}
            </Badge>
          </div>
          <h1 className="text-xl md:text-2xl font-bold text-[#182821] tracking-tight">
            Operational Food-Safety Intelligence
          </h1>
          <p className="text-xs text-[#65736A] max-w-2xl leading-relaxed">
            LOTLINE remembers what happened, connects supply-chain evidence, learns from verified outcomes, and informs every future food-safety decision.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <select
            aria-label="Filter by facility"
            value={facilityFilter}
            onChange={(e) => setFacilityFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821] focus:outline-none focus:border-[#176B50]"
          >
            <option value="">All Facilities</option>
            {data.facility_insights.map((f) => (
              <option key={f.id} value={f.id}>{f.name}</option>
            ))}
          </select>
          <select
            aria-label="Filter by supplier"
            value={supplierFilter}
            onChange={(e) => setSupplierFilter(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821] focus:outline-none focus:border-[#176B50]"
          >
            <option value="">All Suppliers</option>
            {data.supplier_indicators.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* 4 Restrained KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-[#65736A]">
            <span>Active Incidents</span>
            <AlertTriangle className="w-4 h-4 text-[#D76552]" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-[#182821] tabular-nums">{c.active_incidents}</span>
            <span className="text-[11px] text-[#A84332] font-medium">{highPriority.length} high/critical</span>
          </div>
        </div>

        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-[#65736A]">
            <span>Open Investigations</span>
            <Clock className="w-4 h-4 text-[#E9A23B]" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-[#182821] tabular-nums">{c.open_investigations}</span>
            <span className="text-[11px] text-[#65736A]">5-agent review</span>
          </div>
        </div>

        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-[#65736A]">
            <span>Pending Approvals</span>
            <ShieldCheck className="w-4 h-4 text-[#4B7C9D]" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-[#182821] tabular-nums">{c.pending_actions}</span>
            <span className="text-[11px] text-[#65736A]">Human sign-off</span>
          </div>
        </div>

        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-1.5">
          <div className="flex items-center justify-between text-xs text-[#65736A]">
            <span>Verified Lessons</span>
            <Brain className="w-4 h-4 text-[#176B50]" />
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-[#176B50] tabular-nums">{c.retained_memories}</span>
            <span className="text-[11px] text-[#23845B] font-medium">Retained in Hindsight</span>
          </div>
        </div>
      </div>

      {/* Attention Priority Banner */}
      <div className="bg-[#EAF5D2] border border-[#C9E38E] rounded-lg px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="text-xs text-[#182821] leading-relaxed">
          <strong className="text-[#17372D]">Attention Priority:</strong>{' '}
          {highPriority.length > 0
            ? `${highPriority[0].incident_reference} (${highPriority[0].title}) is ${highPriority[0].severity} severity.`
            : 'No critical open incidents.'}{' '}
          {topPattern ? `Most frequent pattern: ${topPattern.incident_type} (${topPattern.count} recorded).` : ''}
        </div>
        <Link
          to="/investigations"
          className="px-3.5 py-1.5 rounded-md bg-[#176B50] hover:bg-[#125640] text-white text-xs font-semibold inline-flex items-center gap-1.5 shrink-0 transition-colors"
        >
          <span>Open Investigation Workspace</span>
          <ArrowRight className="w-3.5 h-3.5" />
        </Link>
      </div>

      {/* Main Executive Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between border-b border-[#E1E8DF] pb-2.5">
            <h2 className="text-sm font-semibold text-[#182821] flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-[#D76552]" />
              Quality Incidents Requiring Attention
            </h2>
            <span className="text-[11px] text-[#65736A] tabular-nums">{data.active_incidents.length} active</span>
          </div>

          {data.active_incidents.length === 0 ? (
            <EmptyState
              title="No active incidents match these filters"
              description="Clear the facility or supplier filter to inspect all operational incidents."
            />
          ) : (
            <div className="space-y-2.5">
              {data.active_incidents.map((inc) => (
                <div
                  key={inc.id}
                  className="p-3 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] hover:border-[#B9C9B6] transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="flex items-start gap-3 min-w-0">
                    <EvidenceImage incidentType={inc.incident_type} variant="thumbnail" />
                    <div className="min-w-0 space-y-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs font-semibold text-[#176B50]">{inc.incident_reference}</span>
                        <Badge>{inc.severity}</Badge>
                        <Badge tone="neutral">{inc.status}</Badge>
                      </div>
                      <div className="text-sm font-semibold text-[#182821] truncate">{inc.title}</div>
                      <div className="text-[11px] text-[#65736A] truncate">
                        {inc.supplier_name || 'Unknown Supplier'} • Batch{' '}
                        <span className="font-mono text-[#182821]">{inc.batch_code || 'N/A'}</span> •{' '}
                        {inc.facility_name || 'N/A'}
                      </div>
                    </div>
                  </div>
                  <Link
                    to={`/investigations?incident=${inc.id}`}
                    className="px-3 py-1.5 rounded-md bg-white hover:bg-[#E7F4EB] border border-[#E1E8DF] text-[#176B50] text-xs font-semibold shrink-0 text-center transition-colors"
                  >
                    Investigate →
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-5">
          <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
            <h2 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">
              Recurring Incident Patterns
            </h2>
            <div className="space-y-2.5">
              {data.recurring_patterns.map((p, idx) => {
                const pct = Math.round((p.count / maxPatternCount) * 100);
                return (
                  <div key={p.incident_type} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-mono text-[#182821] text-[11px]">{p.incident_type}</span>
                      <span className="font-mono font-semibold text-[#176B50] tabular-nums">{p.count}</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-[#EDF2EB] overflow-hidden">
                      <div
                        className={`h-full rounded-full ${idx === 0 ? 'bg-[#176B50]' : 'bg-[#4B7C9D]'}`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
            <div className="flex items-center justify-between border-b border-[#E1E8DF] pb-2">
              <h2 className="text-sm font-semibold text-[#182821]">Newly Learned Outcomes</h2>
              <Link to="/memory" className="text-[11px] font-medium text-[#176B50] hover:underline">
                Memory Explorer →
              </Link>
            </div>
            <div className="space-y-2">
              {data.recent_verified_outcomes.slice(0, 4).map((out) => (
                <div key={out.id} className="p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className={`inline-flex items-center gap-1 font-semibold ${
                      out.classification === 'EFFECTIVE' ? 'text-[#23845B]' :
                      out.classification === 'INEFFECTIVE' ? 'text-[#D76552]' : 'text-[#945D12]'
                    }`}>
                      {out.classification === 'INEFFECTIVE' ? <XCircle className="w-3.5 h-3.5" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                      {out.classification}
                    </span>
                    <span className="font-mono text-[10px] text-[#89958B] truncate">{out.evidence_reference}</span>
                  </div>
                  <p className="text-[#65736A] text-[11px] leading-snug line-clamp-2">{out.verification_notes}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Supplier & Facility Signals */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between border-b border-[#E1E8DF] pb-2">
            <h2 className="text-sm font-semibold text-[#182821]">Supplier Signals (Observed Counts)</h2>
            <Link to="/suppliers" className="text-[11px] font-medium text-[#176B50] hover:underline">All Suppliers →</Link>
          </div>
          <div className="space-y-2">
            {data.supplier_indicators.map((s) => (
              <div key={s.id} className="flex items-center justify-between text-xs p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF]">
                <div className="min-w-0">
                  <span className="font-medium text-[#182821]">{s.name}</span>
                  <span className="ml-2 text-[#65736A]">{s.country}</span>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Badge>{s.status}</Badge>
                  <span className="font-mono text-[#4B7C9D] font-medium tabular-nums">{s.incident_count} inc</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
          <h2 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">
            Facility Operational Footprint
          </h2>
          <div className="space-y-2">
            {data.facility_insights.map((f) => (
              <div key={f.id} className="flex items-center justify-between text-xs p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF]">
                <div>
                  <div className="font-medium text-[#182821]">{f.name}</div>
                  <div className="text-[11px] text-[#65736A]">{f.facility_type} • {f.location}</div>
                </div>
                <span className="font-mono text-[#4B7C9D] font-medium tabular-nums">
                  {f.incident_count} {f.incident_count === 1 ? 'incident' : 'incidents'}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
