import React, { useEffect, useState } from 'react';
import { Brain, CheckCircle2, HelpCircle, RefreshCw, Search, XCircle } from 'lucide-react';
import { apiFetch } from '../api/client';
import { Badge } from '../components/ui/Badge';
import { CollapsibleSection } from '../components/ui/CollapsibleSection';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface MemoryAnalytics {
  hindsight_configured: boolean;
  hindsight_bank_id: string;
  total_retained_experiences: number;
  verified_effective_count: number;
  verified_ineffective_count: number;
  inconclusive_count: number;
  recent_memories: Array<{
    id: string;
    memory_type: string;
    content_summary: string;
    verification_status: string;
    operation_status: string;
    source_reference: string;
    retained_at: string;
  }>;
}

export function MemoryDashboardPage() {
  const [data, setData] = useState<MemoryAnalytics | null>(null);
  const [filter, setFilter] = useState<'ALL' | 'EFFECTIVE' | 'INEFFECTIVE' | 'INCONCLUSIVE'>('ALL');
  const [query, setQuery] = useState('Nordic Cold Dairy Co. cold-chain excursion corrective action');
  const [recallResult, setRecallResult] = useState<Record<string, unknown> | null>(null);
  const [reflectResult, setReflectResult] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [querying, setQuerying] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = () => {
    setLoading(true);
    apiFetch<MemoryAnalytics>('/api/memory/analytics')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAnalytics();
  }, []);

  const handleRecallReflect = async (e: React.FormEvent) => {
    e.preventDefault();
    setQuerying(true);
    setError(null);
    try {
      const [rec, ref] = await Promise.all([
        apiFetch<Record<string, unknown>>('/api/memory/recall', { method: 'POST', body: JSON.stringify({ query }) }),
        apiFetch<Record<string, unknown>>('/api/memory/reflect', { method: 'POST', body: JSON.stringify({ query }) }),
      ]);
      setRecallResult(rec);
      setReflectResult(ref);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Hindsight query failed');
    } finally {
      setQuerying(false);
    }
  };

  if (loading && !data) return <LoadingSkeleton rows={4} />;

  const filteredMemories = (data?.recent_memories || []).filter((m) => {
    if (filter === 'ALL') return true;
    return m.content_summary.toUpperCase().includes(`[${filter}]`);
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
            <Brain className="w-5 h-5 text-[#176B50]" />
            Institutional Memory Repository
          </h1>
          <p className="text-xs text-[#65736A]">
            Outcome-driven organisational memory powered by Hindsight Cloud — retaining only human-verified lessons.
          </p>
        </div>
        <button
          onClick={loadAnalytics}
          className="px-3 py-1.5 rounded-lg bg-white hover:bg-[#EDF2EB] border border-[#E1E8DF] text-xs font-medium text-[#182821] flex items-center gap-1.5 cursor-pointer self-start"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Refresh
        </button>
      </div>

      {error && <ErrorBanner message={error} />}

      {data && (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
            <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-1">
              <div className="text-xs text-[#65736A]">Retained Experiences</div>
              <div className="text-2xl font-bold font-mono text-[#182821] tabular-nums">{data.total_retained_experiences}</div>
            </div>
            <div className="bg-white border border-[#C1E2CB] rounded-lg p-4 space-y-1">
              <div className="text-xs text-[#65736A] flex items-center gap-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 text-[#23845B]" /> Verified Effective
              </div>
              <div className="text-2xl font-bold font-mono text-[#23845B] tabular-nums">{data.verified_effective_count}</div>
            </div>
            <div className="bg-white border border-[#F0C1B8] rounded-lg p-4 space-y-1">
              <div className="text-xs text-[#65736A] flex items-center gap-1.5">
                <XCircle className="w-3.5 h-3.5 text-[#D76552]" /> Verified Ineffective
              </div>
              <div className="text-2xl font-bold font-mono text-[#D76552] tabular-nums">{data.verified_ineffective_count}</div>
            </div>
            <div className="bg-white border border-[#D5DAE0] rounded-lg p-4 space-y-1">
              <div className="text-xs text-[#65736A] flex items-center gap-1.5">
                <HelpCircle className="w-3.5 h-3.5 text-[#7B8490]" /> Inconclusive
              </div>
              <div className="text-2xl font-bold font-mono text-[#7B8490] tabular-nums">{data.inconclusive_count}</div>
            </div>
          </div>

          <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
            <div className="space-y-1">
              <div className="font-semibold text-[#182821]">Organisation Memory Bank Isolation</div>
              <div className="text-[#65736A]">
                Bank ID: <span className="font-mono text-[#176B50] font-semibold">{data.hindsight_bank_id}</span> • Only human-verified outcomes are retained; unverified AI hypotheses are excluded.
              </div>
            </div>
            <Badge tone={data.hindsight_configured ? 'success' : 'warning'}>
              {data.hindsight_configured ? 'Hindsight Cloud Active' : 'Unavailable'}
            </Badge>
          </div>

          <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E1E8DF] pb-2.5">
              <h2 className="text-sm font-semibold text-[#182821]">Verified Institutional Memory Timeline</h2>
              <div className="inline-flex rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] p-0.5 text-[11px]">
                {(['ALL', 'EFFECTIVE', 'INEFFECTIVE', 'INCONCLUSIVE'] as const).map((tab) => (
                  <button
                    key={tab}
                    type="button"
                    onClick={() => setFilter(tab)}
                    className={`px-2.5 py-1 rounded-md cursor-pointer ${
                      filter === tab ? 'bg-[#EAF5D2] text-[#17372D] font-semibold' : 'text-[#65736A]'
                    }`}
                  >
                    {tab}
                  </button>
                ))}
              </div>
            </div>

            {filteredMemories.length === 0 ? (
              <EmptyState title="No retained memories in this category" description="Verify corrective-action outcomes in the Action & Audit Centre to retain new institutional lessons." />
            ) : (
              <div className="space-y-2.5">
                {filteredMemories.map((m) => (
                  <div key={m.id} className="p-3.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-1.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Badge>{m.operation_status}</Badge>
                        <Badge tone="neutral">{m.verification_status}</Badge>
                      </div>
                      <span className="font-mono text-[10px] text-[#89958B]">
                        {m.source_reference} • {new Date(m.retained_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="text-[#182821] leading-relaxed">{m.content_summary}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <CollapsibleSection
            title="Live Hindsight Recall & Reflect Explorer"
            subtitle="Query the organisation's live Hindsight Cloud memory bank directly"
            icon={<Search className="w-4 h-4 text-[#176B50]" />}
            defaultOpen
          >
            <form onSubmit={handleRecallReflect} className="space-y-3 pt-2">
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg bg-white border border-[#E1E8DF] text-xs text-[#182821]"
                  placeholder="Query institutional memory..."
                />
                <button
                  type="submit"
                  disabled={querying}
                  className="px-4 py-2 rounded-lg bg-[#176B50] hover:bg-[#125640] text-xs font-semibold text-white flex items-center justify-center gap-1.5 cursor-pointer disabled:opacity-50"
                >
                  <Search className="w-3.5 h-3.5" />
                  {querying ? 'Querying Hindsight...' : 'Recall & Reflect'}
                </button>
              </div>
              {(recallResult || reflectResult) && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <pre className="p-3 rounded-lg bg-white border border-[#E1E8DF] text-[#182821] overflow-x-auto max-h-60">
                    {JSON.stringify(recallResult, null, 2)}
                  </pre>
                  <pre className="p-3 rounded-lg bg-white border border-[#E1E8DF] text-[#182821] overflow-x-auto max-h-60">
                    {JSON.stringify(reflectResult, null, 2)}
                  </pre>
                </div>
              )}
            </form>
          </CollapsibleSection>
        </>
      )}
    </div>
  );
}
