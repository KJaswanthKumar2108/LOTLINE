import { useEffect, useState } from 'react';
import { ArrowRight, Package, Thermometer } from 'lucide-react';
import { apiFetch } from '../api/client';
import { Badge } from '../components/ui/Badge';
import { CollapsibleSection } from '../components/ui/CollapsibleSection';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface BatchSummary {
  id: string;
  batch_code: string;
  status: string;
  quantity_kg: number;
  ingredient_name: string | null;
  supplier_name: string | null;
  production_facility: string | null;
}

interface BatchTrace {
  batch: { id: string; batch_code: string; status: string; quantity_kg: number; production_date: string };
  ingredient: { name: string; material_code: string; allergen_info: string } | null;
  supplier: { name: string; country: string; status: string } | null;
  production_facility: { name: string; location: string } | null;
  shipments: Array<{
    id: string;
    route_reference: string;
    carrier_name: string;
    source_facility: string | null;
    destination_facility: string | null;
    status: string;
  }>;
  inspections: Array<{ id: string; inspection_reference: string; result: string; findings: string; inspector_name: string }>;
  temperature_events: Array<{ id: string; recorded_c: number; threshold_max_c: number; excursion_detected: boolean; sensor_reference: string; recorded_at: string }>;
  incidents: Array<{ id: string; incident_reference: string; title: string; severity: string; status: string }>;
}

export function BatchesPage() {
  const [batches, setBatches] = useState<BatchSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string>('');
  const [trace, setTrace] = useState<BatchTrace | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: BatchSummary[] }>('/api/batches')
      .then((res) => {
        setBatches(res.items);
        if (res.items.length > 0) {
          const pref = res.items.find((b) => b.batch_code === 'BATCH-NCD-409') || res.items[0];
          setSelectedId(pref.id);
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<BatchTrace>(`/api/batches/${selectedId}/trace`)
      .then(setTrace)
      .catch((e) => setError(e.message));
  }, [selectedId]);

  if (loading) return <LoadingSkeleton rows={4} />;

  const destinations = Array.from(new Set((trace?.shipments || []).map((s) => s.destination_facility).filter(Boolean)));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
          <Package className="w-5 h-5 text-[#176B50]" />
          Batch Intelligence & Traceability
        </h1>
        <p className="text-xs text-[#65736A]">
          End-to-end supply-chain lineage from supplier origin through production, distribution, and cold-chain telemetry.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      {batches.length === 0 ? (
        <EmptyState title="No batches recorded" description="Production batches will appear here once ingested or seeded." />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-4 space-y-2 max-h-[680px] overflow-y-auto pr-1">
            {batches.map((b) => (
              <button
                key={b.id}
                onClick={() => setSelectedId(b.id)}
                className={`w-full text-left p-3.5 rounded-lg border text-xs transition-colors cursor-pointer ${
                  selectedId === b.id
                    ? 'bg-[#EAF5D2]/70 border-[#176B50]'
                    : 'bg-white border-[#E1E8DF] hover:border-[#B9C9B6]'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono font-bold text-[#176B50] text-sm">{b.batch_code}</span>
                  <Badge>{b.status}</Badge>
                </div>
                <div className="text-[11px] text-[#65736A] mt-1">
                  {b.ingredient_name || 'N/A'} • {b.supplier_name || 'N/A'}
                </div>
              </button>
            ))}
          </div>

          <div className="lg:col-span-8 space-y-4">
            {trace && (
              <>
                <div className="bg-white border border-[#E1E8DF] rounded-xl p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2.5">
                      <span className="font-mono text-lg font-bold text-[#182821]">{trace.batch.batch_code}</span>
                      <Badge>{trace.batch.status}</Badge>
                      <span className="text-xs text-[#65736A] font-mono tabular-nums">{trace.batch.quantity_kg} kg</span>
                    </div>
                    <Badge tone="success">Confirmed Lineage</Badge>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-5 gap-2 items-stretch">
                    {[
                      { step: 'Supplier', val: trace.supplier?.name || 'N/A', sub: trace.supplier?.country || '' },
                      { step: 'Ingredient', val: trace.ingredient?.name || 'N/A', sub: trace.ingredient?.material_code || '' },
                      { step: 'Batch', val: trace.batch.batch_code, sub: trace.batch.status },
                      { step: 'Production', val: trace.production_facility?.name || 'N/A', sub: trace.production_facility?.location || '' },
                      { step: 'Distribution', val: destinations[0] || 'In Facility', sub: destinations.length > 1 ? `+${destinations.length - 1} more` : 'Destination' },
                    ].map((node, idx) => (
                      <div key={node.step} className="relative flex items-center gap-1.5">
                        <div className="flex-1 p-2.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs min-w-0">
                          <div className="text-[10px] uppercase tracking-wider text-[#176B50] font-semibold">{node.step}</div>
                          <div className="font-medium text-[#182821] truncate mt-0.5" title={node.val}>{node.val}</div>
                          <div className="text-[10px] text-[#65736A] font-mono truncate">{node.sub}</div>
                        </div>
                        {idx < 4 && <ArrowRight className="w-3.5 h-3.5 text-[#89958B] shrink-0 hidden sm:block" />}
                      </div>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-2.5">
                    <h3 className="text-sm font-semibold text-[#182821] flex items-center gap-2 border-b border-[#E1E8DF] pb-2">
                      <Thermometer className="w-4 h-4 text-[#E9A23B]" /> Cold-Chain Telemetry
                    </h3>
                    {trace.temperature_events.length === 0 ? (
                      <div className="text-xs text-[#65736A]">No temperature events recorded.</div>
                    ) : (
                      trace.temperature_events.map((t) => (
                        <div key={t.id} className="p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF] text-xs flex items-center justify-between">
                          <div>
                            <div className="font-mono text-[#182821] font-medium">{t.sensor_reference}</div>
                            <div className="text-[11px] text-[#65736A]">Limit ≤ {t.threshold_max_c}°C</div>
                          </div>
                          <Badge tone={t.excursion_detected ? 'critical' : 'success'} mono>
                            {t.recorded_c}°C {t.excursion_detected ? 'EXCURSION' : 'OK'}
                          </Badge>
                        </div>
                      ))
                    )}
                  </div>

                  <div className="bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-2.5">
                    <h3 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">
                      Related Incidents ({trace.incidents.length})
                    </h3>
                    {trace.incidents.length === 0 ? (
                      <div className="text-xs text-[#65736A]">No incidents linked to this batch.</div>
                    ) : (
                      trace.incidents.map((inc) => (
                        <div key={inc.id} className="p-2.5 rounded-md bg-[#FAFCF8] border border-[#E1E8DF] text-xs space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[#176B50] font-semibold">{inc.incident_reference}</span>
                            <Badge>{inc.severity}</Badge>
                          </div>
                          <div className="text-[#182821] font-medium">{inc.title}</div>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <CollapsibleSection
                  title="Distribution Shipments & QA Inspections"
                  subtitle={`${trace.shipments.length} shipments • ${trace.inspections.length} inspections`}
                >
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 text-xs">
                    <div className="space-y-2">
                      {trace.shipments.map((s) => (
                        <div key={s.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF]">
                          <div className="font-mono text-[#176B50] font-semibold">{s.route_reference}</div>
                          <div className="text-[#182821]">{s.source_facility} → {s.destination_facility}</div>
                          <div className="text-[11px] text-[#65736A]">{s.carrier_name} • {s.status}</div>
                        </div>
                      ))}
                    </div>
                    <div className="space-y-2">
                      {trace.inspections.map((insp) => (
                        <div key={insp.id} className="p-2.5 rounded-md bg-white border border-[#E1E8DF] space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[#4B7C9D] font-medium">{insp.inspection_reference}</span>
                            <Badge>{insp.result}</Badge>
                          </div>
                          <div className="text-[#65736A] text-[11px]">{insp.findings}</div>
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
