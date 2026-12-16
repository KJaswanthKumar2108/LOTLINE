import { useEffect, useState } from 'react';
import { Truck, CheckCircle2, XCircle, ShieldAlert } from 'lucide-react';
import { apiFetch } from '../api/client';
import { Badge } from '../components/ui/Badge';
import { CollapsibleSection } from '../components/ui/CollapsibleSection';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface SupplierSummary {
  id: string;
  name: string;
  country: string;
  status: string;
  incident_count: number;
  failed_inspections: number;
  ingredient_count: number;
}

interface SupplierHistory {
  supplier: { id: string; name: string; country: string; status: string; contact_reference: string };
  evidence_methodology_note: string;
  ingredients: Array<{ id: string; name: string; material_code: string; allergen_info: string }>;
  batches: Array<{ id: string; batch_code: string; status: string; production_date: string; quantity_kg: number }>;
  inspections: Array<{ id: string; inspection_reference: string; result: string; findings: string; inspection_date: string }>;
  incidents: Array<{ id: string; incident_reference: string; title: string; severity: string; status: string }>;
  verified_outcomes: Array<{
    incident_reference: string;
    action_description: string;
    classification: string;
    evidence_reference: string;
    verification_notes: string;
  }>;
}

export function SuppliersPage() {
  const [suppliers, setSuppliers] = useState<SupplierSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [history, setHistory] = useState<SupplierHistory | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: SupplierSummary[] }>('/api/suppliers')
      .then((res) => {
        setSuppliers(res.items);
        if (res.items.length > 0) setSelectedId(res.items[0].id);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<SupplierHistory>(`/api/suppliers/${selectedId}/history`)
      .then(setHistory)
      .catch((e) => setError(e.message));
  }, [selectedId]);

  if (loading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
          <Truck className="w-5 h-5 text-[#176B50]" />
          Supplier Quality Profiles
        </h1>
        <p className="text-xs text-[#65736A]">
          Evidence-backed supplier history, quality inspections, supplied ingredients, and verified corrective-action outcomes.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      {suppliers.length === 0 ? (
        <EmptyState title="No suppliers recorded" description="Supplier records will appear here once ingested or seeded." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-4 space-y-2">
            {suppliers.map((s) => (
              <button
                key={s.id}
                onClick={() => setSelectedId(s.id)}
                className={`w-full text-left p-3.5 rounded-lg border text-xs transition-colors cursor-pointer ${
                  selectedId === s.id
                    ? 'bg-[#EAF5D2]/70 border-[#176B50]'
                    : 'bg-white border-[#E1E8DF] hover:border-[#B9C9B6]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#182821] text-sm truncate">{s.name}</span>
                  <Badge>{s.status}</Badge>
                </div>
                <div className="text-[11px] text-[#65736A] mt-1.5 flex items-center justify-between">
                  <span>
                    {s.country || 'Global'} • {s.ingredient_count} {s.ingredient_count === 1 ? 'ingredient' : 'ingredients'}
                  </span>
                  <span className="font-mono text-[#4B7C9D] font-medium tabular-nums">
                    {s.incident_count} inc • {s.failed_inspections} fail
                  </span>
                </div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-8 space-y-4">
            {history && (
              <>
                <div className="bg-white border border-[#E1E8DF] rounded-xl p-5 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <h2 className="text-lg font-bold text-[#182821]">{history.supplier.name}</h2>
                        <Badge>{history.supplier.status}</Badge>
                      </div>
                      <div className="text-xs text-[#65736A] mt-0.5">
                        {history.supplier.country} • Contact: <span className="font-mono text-[#182821]">{history.supplier.contact_reference}</span>
                      </div>
                    </div>
                  </div>
                  <div className="p-2.5 rounded-md bg-[#E7F4EB] border border-[#C1E2CB] text-[11px] text-[#17372D]">
                    {history.evidence_methodology_note}
                  </div>
                  <div className="grid grid-cols-3 gap-3 pt-1 text-xs">
                    <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg p-3">
                      <div className="text-[10px] text-[#89958B] uppercase font-medium">Recorded Incidents</div>
                      <div className="text-xl font-bold font-mono text-[#182821] tabular-nums">{history.incidents.length}</div>
                    </div>
                    <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg p-3">
                      <div className="text-[10px] text-[#89958B] uppercase font-medium">Inspections</div>
                      <div className="text-xl font-bold font-mono text-[#182821] tabular-nums">{history.inspections.length}</div>
                    </div>
                    <div className="bg-[#FAFCF8] border border-[#E1E8DF] rounded-lg p-3">
                      <div className="text-[10px] text-[#89958B] uppercase font-medium">Verified Outcomes</div>
                      <div className="text-xl font-bold font-mono text-[#176B50] tabular-nums">{history.verified_outcomes.length}</div>
                    </div>
                  </div>
                </div>

                <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
                  <h3 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">
                    Verified Corrective-Action Outcomes
                  </h3>
                  {history.verified_outcomes.length === 0 ? (
                    <div className="text-xs text-[#65736A]">No verified corrective-action outcomes recorded for this supplier yet.</div>
                  ) : (
                    <div className="space-y-2">
                      {history.verified_outcomes.map((o, idx) => (
                        <div key={idx} className="p-3 rounded-md bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono text-[#176B50] font-semibold">{o.incident_reference}</span>
                            <span className={`inline-flex items-center gap-1 font-semibold text-[11px] ${
                              o.classification === 'INEFFECTIVE' ? 'text-[#D76552]' :
                              o.classification === 'EFFECTIVE' ? 'text-[#23845B]' : 'text-[#7B8490]'
                            }`}>
                              {o.classification === 'INEFFECTIVE' ? <XCircle className="w-3.5 h-3.5" /> : <CheckCircle2 className="w-3.5 h-3.5" />}
                              {o.classification}
                            </span>
                          </div>
                          <div className="text-[#182821] font-medium">{o.action_description}</div>
                          <div className="text-[11px] text-[#65736A]">{o.verification_notes} ({o.evidence_reference})</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <CollapsibleSection
                  title="Quality Inspections & Incidents"
                  subtitle={`${history.inspections.length} inspections • ${history.incidents.length} incidents`}
                  icon={<ShieldAlert className="w-4 h-4 text-[#E9A23B]" />}
                  defaultOpen
                >
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                    <div className="space-y-2">
                      <div className="text-[11px] font-semibold text-[#65736A] uppercase">Inspections</div>
                      {history.inspections.map((insp) => (
                        <div key={insp.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[#4B7C9D] font-medium">{insp.inspection_reference}</span>
                            <Badge>{insp.result}</Badge>
                          </div>
                          <p className="text-[11px] text-[#65736A]">{insp.findings}</p>
                        </div>
                      ))}
                    </div>
                    <div className="space-y-2">
                      <div className="text-[11px] font-semibold text-[#65736A] uppercase">Incidents</div>
                      {history.incidents.map((inc) => (
                        <div key={inc.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[#176B50] font-semibold">{inc.incident_reference}</span>
                            <Badge>{inc.severity}</Badge>
                          </div>
                          <div className="text-[#182821] font-medium">{inc.title}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                </CollapsibleSection>

                <CollapsibleSection
                  title="Supplied Ingredients & Associated Batches"
                  subtitle={`${history.ingredients.length} ingredients • ${history.batches.length} batches`}
                >
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                    <div className="space-y-1.5">
                      {history.ingredients.map((i) => (
                        <div key={i.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] text-xs flex items-center justify-between">
                          <span className="font-medium text-[#182821]">{i.name}</span>
                          <span className="font-mono text-[10px] text-[#65736A]">{i.material_code}</span>
                        </div>
                      ))}
                    </div>
                    <div className="space-y-1.5">
                      {history.batches.map((b) => (
                        <div key={b.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] text-xs flex items-center justify-between">
                          <span className="font-mono text-[#176B50] font-semibold">{b.batch_code}</span>
                          <div className="flex items-center gap-2">
                            <span className="text-[11px] text-[#65736A] tabular-nums">{b.quantity_kg} kg</span>
                            <Badge>{b.status}</Badge>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </CollapsibleSection>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
