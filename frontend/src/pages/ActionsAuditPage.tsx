import React, { useEffect, useState } from 'react';
import { ArrowRight, CheckSquare, ShieldCheck, X } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/ui/Badge';
import { CollapsibleSection } from '../components/ui/CollapsibleSection';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface ActionItem {
  id: string;
  incident_reference: string | null;
  incident_title: string | null;
  description: string;
  rationale: string;
  supporting_evidence_refs: string[];
  expected_verification_evidence: string;
  limitations: string;
  status: string;
  proposed_by: string;
  outcomes: Array<{
    classification: string;
    evidence_reference: string;
    verification_notes: string;
  }>;
}

interface AuditItem {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown>;
  created_at: string;
}

export function ActionsAuditPage() {
  const { user } = useAuth();
  const [actions, setActions] = useState<ActionItem[]>([]);
  const [audits, setAudits] = useState<AuditItem[]>([]);
  const [stageTab, setStageTab] = useState<'ALL' | 'PROPOSED' | 'APPROVED' | 'PENDING_VERIFICATION' | 'VERIFIED'>('ALL');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const [execTargetId, setExecTargetId] = useState<string | null>(null);
  const [execNotes, setExecNotes] = useState('');
  const [execRef, setExecRef] = useState('');

  const [verifyTarget, setVerifyTarget] = useState<{ id: string; classification: 'EFFECTIVE' | 'INEFFECTIVE' | 'INCONCLUSIVE' } | null>(null);
  const [verifyRef, setVerifyRef] = useState('');
  const [verifyNotes, setVerifyNotes] = useState('');

  const canApprove = user?.role === 'Administrator' || user?.role === 'Quality Manager';
  const canExecute = user?.role !== 'Read-only Viewer';

  const loadAll = async () => {
    setLoading(true);
    try {
      const [aRes, audRes] = await Promise.all([
        apiFetch<{ items: ActionItem[] }>('/api/actions'),
        apiFetch<{ items: AuditItem[] }>('/api/audit?limit=40'),
      ]);
      setActions(aRes.items);
      setAudits(audRes.items);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load actions');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleApprove = async (id: string, decision: 'APPROVED' | 'REJECTED') => {
    if (!window.confirm(`Confirm ${decision} for this corrective action?`)) return;
    setError(null);
    setStatusMsg(null);
    setSubmitting(true);
    try {
      await apiFetch(`/api/actions/${id}/approve`, {
        method: 'POST',
        body: JSON.stringify({ decision, notes: `${decision} via Action & Audit Centre` }),
      });
      setStatusMsg(`Action ${decision.toLowerCase()} successfully.`);
      await loadAll();
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Approval failed');
    } finally {
      setSubmitting(false);
    }
  };

  const submitExecution = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!execTargetId) return;
    setError(null);
    setSubmitting(true);
    try {
      await apiFetch(`/api/actions/${execTargetId}/execute`, {
        method: 'POST',
        body: JSON.stringify({ execution_notes: execNotes, follow_up_evidence_ref: execRef }),
      });
      setExecTargetId(null);
      setExecNotes('');
      setExecRef('');
      setStatusMsg('Execution recorded; awaiting human outcome verification.');
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Execution recording failed');
    } finally {
      setSubmitting(false);
    }
  };

  const submitOutcome = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!verifyTarget) return;
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiFetch<{ hindsight_operation_status: string }>(`/api/actions/${verifyTarget.id}/outcome`, {
        method: 'POST',
        body: JSON.stringify({
          classification: verifyTarget.classification,
          evidence_reference: verifyRef,
          verification_notes: verifyNotes,
        }),
      });
      setVerifyTarget(null);
      setVerifyRef('');
      setVerifyNotes('');
      setStatusMsg(`Outcome verified as ${verifyTarget.classification}. Hindsight status: ${res.hindsight_operation_status}`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Outcome verification failed');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && actions.length === 0) return <LoadingSkeleton rows={4} />;

  const filteredActions = actions.filter((a) => {
    if (stageTab === 'ALL') return true;
    if (stageTab === 'VERIFIED') return ['EFFECTIVE', 'INEFFECTIVE', 'INCONCLUSIVE'].includes(a.status);
    return a.status === stageTab;
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
            <CheckSquare className="w-5 h-5 text-[#176B50]" />
            Action & Audit Centre
          </h1>
          <p className="text-xs text-[#65736A]">
            Human-in-the-loop compliance lifecycle: Proposed → Approved → Executed → Verified (retains verified lessons in Hindsight).
          </p>
        </div>
        <div className="hidden sm:flex items-center gap-1.5 text-[11px] text-[#65736A] bg-white border border-[#E1E8DF] rounded-lg px-3 py-1.5">
          <span className="text-[#945D12] font-semibold">Proposed</span>
          <ArrowRight className="w-3 h-3" />
          <span className="text-[#4B7C9D] font-semibold">Approved</span>
          <ArrowRight className="w-3 h-3" />
          <span className="text-[#182821] font-semibold">Executed</span>
          <ArrowRight className="w-3 h-3" />
          <span className="text-[#23845B] font-semibold">Verified</span>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}
      {statusMsg && (
        <div className="p-3 rounded-lg bg-[#E7F4EB] border border-[#C1E2CB] text-xs text-[#1D6B4A] font-medium">
          {statusMsg}
        </div>
      )}

      {execTargetId && (
        <form onSubmit={submitExecution} className="bg-white border border-[#4B7C9D]/40 rounded-xl p-4 space-y-3 text-xs shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#182821]">Record Corrective Action Execution</h3>
            <button type="button" onClick={() => setExecTargetId(null)} className="text-[#65736A] hover:text-[#182821] cursor-pointer">
              <X className="w-4 h-4" />
            </button>
          </div>
          <textarea
            value={execNotes}
            onChange={(e) => setExecNotes(e.target.value)}
            placeholder="Describe what was physically executed..."
            rows={2}
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-[#182821]"
          />
          <input
            value={execRef}
            onChange={(e) => setExecRef(e.target.value)}
            placeholder="Follow-up evidence reference (e.g. DOCK-AUDIT-2026-11)"
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-[#182821] font-mono"
          />
          <button type="submit" disabled={submitting} className="px-4 py-1.5 rounded-lg bg-[#4B7C9D] hover:bg-[#3A637E] text-white font-semibold cursor-pointer disabled:opacity-50">
            {submitting ? 'Saving...' : 'Submit Execution Record'}
          </button>
        </form>
      )}

      {verifyTarget && (
        <form onSubmit={submitOutcome} className="bg-white border border-[#176B50]/40 rounded-xl p-4 space-y-3 text-xs shadow-sm">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-[#182821] flex items-center gap-2">
              Verify Outcome — <Badge>{verifyTarget.classification}</Badge>
            </h3>
            <button type="button" onClick={() => setVerifyTarget(null)} className="text-[#65736A] hover:text-[#182821] cursor-pointer">
              <X className="w-4 h-4" />
            </button>
          </div>
          <input
            value={verifyRef}
            onChange={(e) => setVerifyRef(e.target.value)}
            placeholder="Verification evidence reference (e.g. LAB-VERIFY-2026-102)"
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-[#182821] font-mono"
          />
          <textarea
            value={verifyNotes}
            onChange={(e) => setVerifyNotes(e.target.value)}
            placeholder="Explain why this intervention was EFFECTIVE, INEFFECTIVE, or INCONCLUSIVE (retained in Hindsight)..."
            rows={2}
            required
            className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-[#182821]"
          />
          <button type="submit" disabled={submitting} className="px-4 py-1.5 rounded-lg bg-[#176B50] hover:bg-[#125640] text-white font-semibold cursor-pointer disabled:opacity-50">
            {submitting ? 'Retaining in Hindsight...' : 'Confirm & Retain Outcome'}
          </button>
        </form>
      )}

      <div className="flex flex-wrap gap-1.5">
        {([
          { id: 'ALL', label: `All (${actions.length})` },
          { id: 'PROPOSED', label: 'Needs Approval' },
          { id: 'APPROVED', label: 'Awaiting Execution' },
          { id: 'PENDING_VERIFICATION', label: 'Awaiting Verification' },
          { id: 'VERIFIED', label: 'Verified Outcomes' },
        ] as const).map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setStageTab(tab.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border cursor-pointer transition-colors ${
              stageTab === tab.id
                ? 'bg-[#176B50] text-white border-[#176B50]'
                : 'bg-white text-[#65736A] border-[#E1E8DF] hover:bg-[#FAFCF8]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {filteredActions.length === 0 ? (
        <EmptyState title="No actions in this lifecycle stage" description="Select another lifecycle filter or run an investigation to generate new recommendations." />
      ) : (
        <div className="space-y-3">
          {filteredActions.map((a) => (
            <div key={a.id} className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-2.5 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono font-bold text-[#176B50]">{a.incident_reference || 'N/A'}</span>
                  <span className="font-semibold text-[#182821]">{a.incident_title}</span>
                </div>
                <Badge>{a.status}</Badge>
              </div>
              <p className="text-sm text-[#182821] font-medium">{a.description}</p>
              <p className="text-[#65736A] leading-relaxed">{a.rationale}</p>
              {a.supporting_evidence_refs.length > 0 && (
                <div className="text-[11px] text-[#65736A]">
                  Evidence: <span className="font-mono text-[#182821]">{a.supporting_evidence_refs.join(', ')}</span>
                </div>
              )}

              <div className="flex flex-wrap gap-2 pt-1.5">
                {a.status === 'PROPOSED' && canApprove && (
                  <>
                    <button disabled={submitting} onClick={() => handleApprove(a.id, 'APPROVED')} className="px-3 py-1.5 rounded-md bg-[#176B50] hover:bg-[#125640] text-white font-semibold cursor-pointer disabled:opacity-50">
                      Approve
                    </button>
                    <button disabled={submitting} onClick={() => handleApprove(a.id, 'REJECTED')} className="px-3 py-1.5 rounded-md bg-[#FCEBE7] hover:bg-[#F7DBD4] text-[#A84332] border border-[#F0C1B8] font-medium cursor-pointer disabled:opacity-50">
                      Reject
                    </button>
                  </>
                )}
                {a.status === 'APPROVED' && canExecute && (
                  <button
                    onClick={() => { setExecTargetId(a.id); setExecNotes(''); setExecRef(''); }}
                    className="px-3 py-1.5 rounded-md bg-[#4B7C9D] hover:bg-[#3A637E] text-white font-semibold cursor-pointer"
                  >
                    Record Execution
                  </button>
                )}
                {(a.status === 'PENDING_VERIFICATION' || a.status === 'APPROVED') && canApprove && (
                  <>
                    <button onClick={() => { setVerifyTarget({ id: a.id, classification: 'EFFECTIVE' }); setVerifyRef(''); setVerifyNotes(''); }} className="px-3 py-1.5 rounded-md bg-[#E7F4EB] hover:bg-[#D5ECDC] text-[#1D6B4A] border border-[#C1E2CB] font-medium cursor-pointer">
                      Verify EFFECTIVE
                    </button>
                    <button onClick={() => { setVerifyTarget({ id: a.id, classification: 'INEFFECTIVE' }); setVerifyRef(''); setVerifyNotes(''); }} className="px-3 py-1.5 rounded-md bg-[#FCEBE7] hover:bg-[#F7DBD4] text-[#A84332] border border-[#F0C1B8] font-medium cursor-pointer">
                      Verify INEFFECTIVE
                    </button>
                    <button onClick={() => { setVerifyTarget({ id: a.id, classification: 'INCONCLUSIVE' }); setVerifyRef(''); setVerifyNotes(''); }} className="px-3 py-1.5 rounded-md bg-[#EEF0F2] hover:bg-[#E1E5E9] text-[#555E68] border border-[#D5DAE0] font-medium cursor-pointer">
                      Verify INCONCLUSIVE
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <CollapsibleSection
        title="Immutable Audit Trail"
        subtitle={`${audits.length} recent security & operational events`}
        icon={<ShieldCheck className="w-4 h-4 text-[#176B50]" />}
      >
        <div className="max-h-72 overflow-y-auto divide-y divide-[#E1E8DF] text-xs pt-2">
          {audits.map((log) => (
            <div key={log.id} className="py-2 flex items-center justify-between gap-4">
              <div>
                <span className="font-mono font-semibold text-[#176B50]">{log.action}</span>
                <span className="ml-2 text-[#65736A]">{log.entity_type} ({log.entity_id.slice(0, 8)})</span>
              </div>
              <span className="text-[11px] text-[#89958B] tabular-nums">{new Date(log.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </CollapsibleSection>
    </div>
  );
}
