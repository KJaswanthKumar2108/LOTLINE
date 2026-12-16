import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Brain,
  CheckCircle2,
  Cpu,
  FileSearch,
  GitBranch,
  Play,
  Plus,
  ShieldAlert,
  Sparkles,
  X,
} from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/ui/Badge';
import { CollapsibleSection } from '../components/ui/CollapsibleSection';
import { EvidenceImage } from '../components/ui/EvidenceImage';
import { EmptyState, ErrorBanner } from '../components/ui/States';

interface IncidentItem {
  id: string;
  incident_reference: string;
  title: string;
  incident_type: string;
  severity: string;
  status: string;
  description: string;
  supplier_name: string | null;
  batch_code: string | null;
  facility_name: string | null;
}

interface Lookups {
  suppliers: Array<{ id: string; name: string }>;
  ingredients: Array<{ id: string; name: string; supplier_id: string }>;
  batches: Array<{ id: string; batch_code: string; ingredient_id: string }>;
  facilities: Array<{ id: string; name: string }>;
}

interface InvestigationDetail {
  id: string;
  incident: {
    id: string;
    incident_reference: string;
    title: string;
    incident_type: string;
    severity: string;
    description: string;
    status: string;
    supplier?: { id: string; name: string } | null;
    ingredient?: { id: string; name: string; material_code: string } | null;
    batch?: { id: string; batch_code: string; status: string } | null;
    facility?: { id: string; name: string; location: string } | null;
  };
  summary: string;
  findings: {
    llm_mode?: string;
    llm_model?: string | null;
    incident_summary?: string;
    historical_comparison?: string;
    next_investigation_steps?: string[];
    relationship_analysis?: {
      confirmed_relationships?: Array<{ relationship: string; from: string; to: string; evidence_ref: string }>;
      inferred_relationships?: Array<{ relationship: string; from: string; to: string; note: string }>;
      related_batches?: Array<{ batch_code: string; status: string; reason: string }>;
      affected_facilities?: Array<{ name: string; type: string; location: string }>;
      historical_matches?: Array<{
        incident_reference: string;
        title: string;
        match_reasons: string[];
        actions_and_outcomes: Array<{
          description: string;
          status: string;
          outcomes: Array<{ classification: string; verification_notes: string; evidence_reference: string }>;
        }>;
      }>;
    };
    hindsight_memory?: {
      bank_id: string;
      available: boolean;
      recall_status: string;
      recall_error?: string;
      recalled_memories: Array<{ text: string; type?: string; document_id?: string }>;
      reflect_status: string;
      reflection_text: string;
    };
  };
  execution_state: string;
  hindsight_status: string;
  duration_ms: number | null;
  agent_timeline: Array<{ timestamp: string; step: string; agent: string; status: string; detail: string }>;
  missing_evidence: string[];
  evidence: Array<{
    id: string;
    evidence_type: string;
    source_reference: string;
    summary: string;
    provenance: string;
    confidence_classification: string;
  }>;
  hypotheses: Array<{
    id: string;
    hypothesis_text: string;
    supporting_evidence_refs: string[];
    status: string;
    confidence_note: string;
  }>;
  corrective_actions: Array<{
    id: string;
    description: string;
    rationale: string;
    supporting_evidence_refs: string[];
    relevant_historical_cases: string[];
    expected_verification_evidence: string;
    limitations: string;
    status: string;
    proposed_by?: string;
  }>;
}

const FIVE_AGENTS = [
  'EvidenceIntelligenceAgent',
  'RelationshipIntelligenceAgent',
  'MemoryLearningAgent',
  'InvestigationAgent',
  'CorrectiveActionAgent',
];

export function InvestigationWorkspacePage() {
  const [searchParams] = useSearchParams();
  const { user } = useAuth();
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState<string>(searchParams.get('incident') || '');
  const [detail, setDetail] = useState<InvestigationDetail | null>(null);
  const [lookups, setLookups] = useState<Lookups | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showNewModal, setShowNewModal] = useState(false);

  const [newTitle, setNewTitle] = useState('');
  const [newType, setNewType] = useState('COLD_CHAIN_EXCURSION');
  const [newSeverity, setNewSeverity] = useState('HIGH');
  const [newDesc, setNewDesc] = useState('');
  const [newSupId, setNewSupId] = useState('');
  const [newIngId, setNewIngId] = useState('');
  const [newBatchId, setNewBatchId] = useState('');
  const [newFacId, setNewFacId] = useState('');

  const canInvestigate = user?.role !== 'Read-only Viewer';

  const loadIncidents = async () => {
    const res = await apiFetch<{ items: IncidentItem[] }>('/api/incidents');
    setIncidents(res.items);
    if (!selectedIncidentId && res.items.length > 0) {
      const preferred = res.items.find((i) => i.incident_reference === 'INC-2026-021') || res.items[0];
      setSelectedIncidentId(preferred.id);
    }
  };

  useEffect(() => {
    loadIncidents().catch((e) => setError(e.message));
    apiFetch<Lookups>('/api/incidents/lookups').then(setLookups).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedIncidentId) return;
    setError(null);
    apiFetch<{ investigations: Array<{ id: string }> }>(`/api/incidents/${selectedIncidentId}`)
      .then((res) => {
        if (res.investigations.length > 0) {
          return apiFetch<InvestigationDetail>(`/api/investigations/${res.investigations[0].id}`);
        }
        setDetail(null);
        return null;
      })
      .then((invDetail) => {
        if (invDetail) setDetail(invDetail);
      })
      .catch((e) => setError(e.message));
  }, [selectedIncidentId]);

  const handleRunInvestigation = async () => {
    if (!selectedIncidentId) return;
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch<{ investigation_id: string }>(`/api/incidents/${selectedIncidentId}/investigate`, {
        method: 'POST',
      });
      const full = await apiFetch<InvestigationDetail>(`/api/investigations/${res.investigation_id}`);
      setDetail(full);
      await loadIncidents();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Investigation failed');
    } finally {
      setRunning(false);
    }
  };

  const handleCreateIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiFetch<IncidentItem>('/api/incidents', {
        method: 'POST',
        body: JSON.stringify({
          title: newTitle,
          incident_type: newType,
          severity: newSeverity,
          description: newDesc,
          supplier_id: newSupId || null,
          ingredient_id: newIngId || null,
          batch_id: newBatchId || null,
          facility_id: newFacId || null,
        }),
      });
      setShowNewModal(false);
      setNewTitle('');
      setNewDesc('');
      await loadIncidents();
      setSelectedIncidentId(created.id);
      setDetail(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create incident');
    }
  };

  const selectedInc = incidents.find((i) => i.id === selectedIncidentId);
  const rel = detail?.findings?.relationship_analysis;
  const hm = detail?.findings?.hindsight_memory;
  const primaryAction = detail?.corrective_actions?.[0];
  const historicalMatches = rel?.historical_matches || [];
  const hasIneffectiveHistory = historicalMatches.some((m) =>
    m.actions_and_outcomes.some((ao) => ao.outcomes.some((o) => o.classification === 'INEFFECTIVE'))
  );

  return (
    <div className="space-y-5">
      {/* Dossier Toolbar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#182821] tracking-tight">Investigation Dossier</h1>
          <p className="text-xs text-[#65736A]">
            Five-agent evidence synthesis • Hindsight institutional memory • Human-governed corrective actions
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Select incident"
            value={selectedIncidentId}
            onChange={(e) => setSelectedIncidentId(e.target.value)}
            className="px-3 py-2 rounded-lg bg-white border border-[#E1E8DF] text-xs text-[#182821] max-w-sm focus:outline-none focus:border-[#176B50]"
          >
            {incidents.map((i) => (
              <option key={i.id} value={i.id}>
                {i.incident_reference} — {i.title}
              </option>
            ))}
          </select>
          {canInvestigate && (
            <>
              <button
                type="button"
                onClick={() => setShowNewModal(true)}
                className="px-3 py-2 rounded-lg bg-white hover:bg-[#EDF2EB] border border-[#E1E8DF] text-xs font-medium text-[#182821] flex items-center gap-1.5 cursor-pointer transition-colors"
              >
                <Plus className="w-3.5 h-3.5" /> New Incident
              </button>
              <button
                type="button"
                onClick={handleRunInvestigation}
                disabled={running || !selectedIncidentId}
                className="px-4 py-2 rounded-lg bg-[#176B50] hover:bg-[#125640] text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer disabled:opacity-50 transition-colors"
              >
                <Play className="w-3.5 h-3.5" />
                {running ? 'Orchestrating 5 Agents...' : detail ? 'Re-Run Investigation' : 'Run Investigation'}
              </button>
            </>
          )}
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      {showNewModal && (
        <form onSubmit={handleCreateIncident} className="bg-white border border-[#176B50]/35 rounded-xl p-5 space-y-3.5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#182821]">Report New Food-Safety Incident</h2>
            <button type="button" onClick={() => setShowNewModal(false)} className="text-[#65736A] hover:text-[#182821] cursor-pointer">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <input
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="Concise incident title"
              required
              className="px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]"
            />
            <select value={newType} onChange={(e) => setNewType(e.target.value)} className="px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
              <option value="COLD_CHAIN_EXCURSION">COLD_CHAIN_EXCURSION</option>
              <option value="SUPPLIER_QUALITY">SUPPLIER_QUALITY</option>
              <option value="MICROBIOLOGICAL_CHECK">MICROBIOLOGICAL_CHECK</option>
              <option value="FOREIGN_MATERIAL">FOREIGN_MATERIAL</option>
              <option value="MOISTURE_DEVIATION">MOISTURE_DEVIATION</option>
            </select>
            <select value={newSeverity} onChange={(e) => setNewSeverity(e.target.value)} className="px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
              <option value="CRITICAL">CRITICAL</option>
              <option value="HIGH">HIGH</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="LOW">LOW</option>
            </select>
          </div>
          {lookups && (
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
              <select value={newSupId} onChange={(e) => setNewSupId(e.target.value)} className="px-2.5 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
                <option value="">Select Supplier</option>
                {lookups.suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
              <select value={newIngId} onChange={(e) => setNewIngId(e.target.value)} className="px-2.5 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
                <option value="">Select Ingredient</option>
                {lookups.ingredients.map((i) => <option key={i.id} value={i.id}>{i.name}</option>)}
              </select>
              <select value={newBatchId} onChange={(e) => setNewBatchId(e.target.value)} className="px-2.5 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
                <option value="">Select Batch</option>
                {lookups.batches.map((b) => <option key={b.id} value={b.id}>{b.batch_code}</option>)}
              </select>
              <select value={newFacId} onChange={(e) => setNewFacId(e.target.value)} className="px-2.5 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
                <option value="">Select Facility</option>
                {lookups.facilities.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </div>
          )}
          <textarea
            value={newDesc}
            onChange={(e) => setNewDesc(e.target.value)}
            placeholder="Describe observed findings, temperature readings, inspection results..."
            rows={3}
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]"
          />
          <button type="submit" className="px-4 py-2 rounded-lg bg-[#176B50] hover:bg-[#125640] text-xs font-semibold text-white cursor-pointer">
            Create Incident Record
          </button>
        </form>
      )}

      {/* Executive Incident Header */}
      {selectedInc && (
        <div className="bg-white border border-[#E1E8DF] rounded-xl p-4 md:p-5 grid grid-cols-1 lg:grid-cols-12 gap-5 items-center">
          <div className="lg:col-span-8 space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-xs font-bold text-[#176B50]">{selectedInc.incident_reference}</span>
              <Badge>{selectedInc.severity}</Badge>
              <Badge tone="neutral">{selectedInc.incident_type}</Badge>
              <Badge tone="info">{selectedInc.status}</Badge>
              {detail && (
                <Badge tone={detail.findings?.llm_mode === 'groq' ? 'lime' : 'warning'}>
                  {detail.findings?.llm_mode === 'groq'
                    ? `Live Groq: ${detail.findings.llm_model || 'active'}`
                    : 'Deterministic Fallback'}
                </Badge>
              )}
            </div>
            <h2 className="text-lg md:text-xl font-bold text-[#182821]">{selectedInc.title}</h2>
            <p className="text-xs text-[#65736A] leading-relaxed">{selectedInc.description}</p>
            <div className="grid grid-cols-3 gap-3 pt-1 text-xs">
              <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg px-3 py-2">
                <div className="text-[10px] text-[#89958B] uppercase font-medium">Supplier</div>
                <div className="font-medium text-[#182821] truncate">{selectedInc.supplier_name || 'Unlinked'}</div>
              </div>
              <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg px-3 py-2">
                <div className="text-[10px] text-[#89958B] uppercase font-medium">Batch</div>
                <div className="font-mono font-semibold text-[#176B50] truncate">{selectedInc.batch_code || 'Unlinked'}</div>
              </div>
              <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg px-3 py-2">
                <div className="text-[10px] text-[#89958B] uppercase font-medium">Facility</div>
                <div className="font-medium text-[#182821] truncate">{selectedInc.facility_name || 'Unlinked'}</div>
              </div>
            </div>
          </div>
          <div className="lg:col-span-4">
            <EvidenceImage incidentType={selectedInc.incident_type} variant="hero" showCaption />
          </div>
        </div>
      )}

      {/* Calm Five-Agent Pipeline */}
      <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="text-xs font-semibold text-[#182821] flex items-center gap-2">
            <Cpu className="w-4 h-4 text-[#176B50]" />
            Five-Agent Orchestration Pipeline
          </div>
          {detail && (
            <span className="text-[11px] font-mono text-[#65736A] tabular-nums">
              State: <strong className="text-[#182821]">{detail.execution_state}</strong> • {detail.duration_ms ?? 0} ms
            </span>
          )}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
          {FIVE_AGENTS.map((agentName, idx) => {
            const stepData = detail?.agent_timeline?.find((s) => s.agent === agentName);
            const isRunningNow = running && !stepData;
            const status = stepData?.status || (isRunningNow ? 'RUNNING' : 'IDLE');
            return (
              <div
                key={agentName}
                className={`p-3 rounded-lg border text-xs space-y-1 ${
                  status === 'COMPLETED'
                    ? 'bg-[#E7F4EB]/70 border-[#C1E2CB]'
                    : status === 'UNAVAILABLE'
                    ? 'bg-[#FFF3DB] border-[#F0D39A]'
                    : isRunningNow
                    ? 'bg-[#E9F1F7] border-[#C3D8E6]'
                    : 'bg-[#FAFCF8] border-[#E1E8DF]'
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="font-mono text-[10px] text-[#89958B]">0{idx + 1}</span>
                  <Badge>{status}</Badge>
                </div>
                <div className="font-semibold text-[#182821] text-[11px] truncate" title={agentName}>
                  {agentName.replace('Agent', '')}
                </div>
                <div className="text-[11px] text-[#65736A] line-clamp-2 leading-snug">
                  {stepData?.detail || 'Awaiting orchestrator invocation.'}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {!detail ? (
        <EmptyState
          icon={<Sparkles className="w-5 h-5 text-[#176B50]" />}
          title="Ready to orchestrate investigation"
          description="Click Run Investigation to invoke the five specialist agents, query Hindsight Cloud institutional memory, and generate an evidence-grounded recommendation."
          action={
            canInvestigate && (
              <button
                type="button"
                onClick={handleRunInvestigation}
                disabled={running}
                className="px-4 py-2 rounded-lg bg-[#176B50] hover:bg-[#125640] text-white text-xs font-semibold cursor-pointer"
              >
                {running ? 'Running...' : 'Run Investigation Now'}
              </button>
            )
          }
        />
      ) : (
        <div className="space-y-4">
          {/* 1. Executive Finding */}
          <div className="bg-white border border-[#E1E8DF] rounded-lg p-5 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-semibold text-[#182821]">1. Executive Finding</h3>
              {hasIneffectiveHistory && (
                <Badge tone="critical">Prior Ineffective Intervention Detected</Badge>
              )}
            </div>
            <p className="text-sm text-[#182821] leading-relaxed">
              {detail.findings?.incident_summary || detail.summary}
            </p>
            {detail.findings?.historical_comparison && (
              <p className="text-xs text-[#65736A] leading-relaxed border-l-2 border-[#176B50] pl-3">
                {detail.findings.historical_comparison}
              </p>
            )}
          </div>

          {/* 2. Historical Memory & 3. Recommended Corrective Action */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white border border-[#C1E2CB] rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-[#182821] flex items-center gap-2">
                  <Brain className="w-4 h-4 text-[#176B50]" />
                  2. Historical Memory (Hindsight)
                </h3>
                <Badge tone={hm?.available ? 'success' : 'warning'}>
                  {hm?.available ? 'Live Hindsight Connected' : hm?.recall_status || 'UNAVAILABLE'}
                </Badge>
              </div>

              {!hm?.available && (
                <div className="p-2.5 rounded-md bg-[#FFF3DB] border border-[#F0D39A] text-[11px] text-[#945D12]">
                  {hm?.recall_error || 'Hindsight Cloud unavailable; showing PostgreSQL historical records only.'}
                </div>
              )}

              {hm?.reflection_text && (
                <div className="p-3 rounded-md bg-[#E7F4EB]/60 border border-[#C1E2CB] text-xs text-[#182821] space-y-1">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-[#176B50]">Hindsight Reflection Synthesis</div>
                  <p className="whitespace-pre-wrap leading-relaxed line-clamp-6">{hm.reflection_text}</p>
                </div>
              )}

              {historicalMatches.length > 0 && (
                <div className="space-y-2">
                  <div className="text-[11px] font-medium text-[#65736A]">Matched Historical Incidents ({historicalMatches.length})</div>
                  {historicalMatches.slice(0, 3).map((hmItem) => (
                    <div key={hmItem.incident_reference} className="p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-1.5">
                      <div className="flex items-center justify-between">
                        <span className="font-mono font-semibold text-[#176B50]">{hmItem.incident_reference}</span>
                        <span className="text-[10px] text-[#65736A]">{hmItem.match_reasons.join(', ')}</span>
                      </div>
                      <div className="font-medium text-[#182821]">{hmItem.title}</div>
                      {hmItem.actions_and_outcomes.map((ao, i) => (
                        <div key={i} className="pl-2.5 border-l-2 border-[#E1E8DF] text-[11px] space-y-1">
                          <div className="text-[#65736A]">{ao.description}</div>
                          {ao.outcomes.map((o, j) => (
                            <div key={j} className={o.classification === 'INEFFECTIVE' ? 'text-[#D76552] font-semibold' : 'text-[#23845B] font-semibold'}>
                              {o.classification}: {o.verification_notes} ({o.evidence_reference})
                            </div>
                          ))}
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-[#182821] flex items-center gap-2">
                  <ShieldAlert className="w-4 h-4 text-[#176B50]" />
                  3. Recommended Corrective Action
                </h3>
                {primaryAction && <Badge>{primaryAction.status}</Badge>}
              </div>

              {primaryAction ? (
                <div className="p-3.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-2.5">
                  <p className="text-sm font-semibold text-[#182821] leading-snug">{primaryAction.description}</p>
                  <p className="text-[#65736A] leading-relaxed">
                    <strong className="text-[#182821]">Rationale:</strong> {primaryAction.rationale}
                  </p>
                  <div className="text-[11px] text-[#65736A]">
                    <strong className="text-[#182821]">Expected Verification:</strong> {primaryAction.expected_verification_evidence}
                  </div>
                  <div className="p-2 rounded bg-[#FFF3DB] border border-[#F0D39A] text-[11px] text-[#945D12]">
                    <strong>Human Approval Mandatory:</strong> {primaryAction.limitations}
                  </div>
                  <div className="pt-1">
                    <Link
                      to="/actions"
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-md bg-[#176B50] hover:bg-[#125640] text-white text-xs font-semibold transition-colors"
                    >
                      <span>Review & Approve in Action Centre</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-[#65736A]">No corrective actions proposed yet.</div>
              )}
            </div>
          </div>

          <CollapsibleSection
            title="4. Relationship Intelligence"
            subtitle="Confirmed supply-chain lineage vs. inferred cross-batch associations"
            icon={<GitBranch className="w-4 h-4 text-[#4B7C9D]" />}
            badge={
              <Badge tone="info">
                {(rel?.confirmed_relationships?.length || 0)} confirmed • {(rel?.inferred_relationships?.length || 0)} inferred
              </Badge>
            }
          >
            <div className="space-y-2 pt-2">
              {(rel?.confirmed_relationships || []).map((r, i) => (
                <div key={i} className="text-xs p-2.5 rounded-md bg-white border border-[#C1E2CB] flex items-center justify-between gap-2">
                  <span>
                    <Badge tone="success" className="mr-2">CONFIRMED</Badge>
                    {r.from} → {r.relationship} → {r.to}
                  </span>
                  <span className="font-mono text-[10px] text-[#65736A]">{r.evidence_ref}</span>
                </div>
              ))}
              {(rel?.inferred_relationships || []).map((r, i) => (
                <div key={i} className="text-xs p-2.5 rounded-md bg-white border border-[#F0D39A] space-y-1">
                  <div>
                    <Badge tone="warning" className="mr-2">INFERRED</Badge>
                    {r.from} → {r.relationship} → {r.to}
                  </div>
                  <div className="text-[11px] text-[#65736A]">{r.note}</div>
                </div>
              ))}
            </div>
          </CollapsibleSection>

          <CollapsibleSection
            title="5. Evidence, Provenance & Unverified Hypotheses"
            subtitle="Detailed structured records, Hindsight memories, root-cause hypotheses, and evidence gaps"
            icon={<FileSearch className="w-4 h-4 text-[#176B50]" />}
            badge={
              <Badge tone="neutral">
                {detail.evidence.length} evidence • {detail.hypotheses.length} hypotheses • {detail.missing_evidence.length} gaps
              </Badge>
            }
          >
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 pt-2">
              <div className="space-y-2">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#176B50] flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Confirmed Evidence Records ({detail.evidence.length})
                </div>
                <div className="max-h-64 overflow-y-auto space-y-1.5 pr-1">
                  {detail.evidence.map((ev) => (
                    <div key={ev.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] text-xs">
                      <div className="flex items-center justify-between text-[10px] text-[#65736A]">
                        <span className="font-mono text-[#176B50] font-semibold">{ev.source_reference}</span>
                        <Badge>{ev.confidence_classification}</Badge>
                      </div>
                      <div className="text-[#182821] mt-1">{ev.summary}</div>
                      <div className="text-[10px] text-[#89958B] mt-0.5">Provenance: {ev.provenance}</div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <div className="space-y-2">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#7B8490]">
                    Unverified Root-Cause Hypotheses
                  </div>
                  {detail.hypotheses.map((h) => (
                    <div key={h.id} className="p-2.5 rounded-md bg-[#EEF0F2] border border-[#D5DAE0] text-xs space-y-1">
                      <div className="flex items-center justify-between">
                        <Badge>{h.status}</Badge>
                        <span className="text-[10px] font-mono text-[#65736A]">{h.supporting_evidence_refs.join(', ')}</span>
                      </div>
                      <p className="text-[#182821]">{h.hypothesis_text}</p>
                      <p className="text-[11px] text-[#65736A]">{h.confidence_note}</p>
                    </div>
                  ))}
                </div>

                {detail.missing_evidence.length > 0 && (
                  <div className="space-y-1">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-[#D76552] flex items-center gap-1">
                      <AlertCircle className="w-3.5 h-3.5" /> Missing Evidence Gaps
                    </div>
                    <ul className="list-disc list-inside text-xs text-[#65736A] space-y-0.5">
                      {detail.missing_evidence.map((m, i) => <li key={i}>{m}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </CollapsibleSection>
        </div>
      )}
    </div>
  );
}
