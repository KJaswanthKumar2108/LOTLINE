import { useEffect, useMemo, useState } from 'react';
import { GitBranch, Search } from 'lucide-react';
import { apiFetch } from '../api/client';
import { Badge } from '../components/ui/Badge';
import { ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface GraphNode {
  id: string;
  entity_type: string;
  entity_id: string;
  label: string;
  meta: Record<string, unknown>;
}

interface GraphEdge {
  id: string;
  source: string;
  target: string;
  relationship: string;
  classification: string;
  evidence_reference: string;
  provenance: string;
  created_at: string;
}

const TYPE_COLORS: Record<string, string> = {
  Supplier: '#4B7C9D',
  Ingredient: '#23845B',
  Batch: '#176B50',
  Facility: '#E9A23B',
  Incident: '#D76552',
  Investigation: '#17372D',
  CorrectiveAction: '#65736A',
  ActionOutcome: '#23845B',
};

const COLUMNS: Record<string, number> = {
  Supplier: 0,
  Ingredient: 1,
  Batch: 2,
  Facility: 3,
  Incident: 4,
  Investigation: 5,
  CorrectiveAction: 6,
  ActionOutcome: 7,
};

export function KnowledgeGraphPage() {
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [focusMode, setFocusMode] = useState<'focused' | 'all'>('focused');
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ nodes: GraphNode[]; edges: GraphEdge[] }>('/api/graph')
      .then((res) => {
        setNodes(res.nodes);
        setEdges(res.edges);
        const defaultFocus = res.nodes.find((n) => n.label === 'INC-2026-021') || res.nodes[0] || null;
        setSelectedNode(defaultFocus);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const connectedToSelected = useMemo(() => {
    if (!selectedNode) return new Set<string>();
    const set = new Set<string>([selectedNode.id]);
    edges.forEach((e) => {
      if (e.source === selectedNode.id) set.add(e.target);
      if (e.target === selectedNode.id) set.add(e.source);
    });
    const firstHop = Array.from(set);
    edges.forEach((e) => {
      if (firstHop.includes(e.source)) set.add(e.target);
      if (firstHop.includes(e.target)) set.add(e.source);
    });
    return set;
  }, [edges, selectedNode]);

  const filteredNodes = useMemo(() => {
    return nodes.filter((n) => {
      if (focusMode === 'focused' && selectedNode && !connectedToSelected.has(n.id)) return false;
      if (typeFilter && n.entity_type !== typeFilter) return false;
      if (search && !n.label.toLowerCase().includes(search.toLowerCase())) return false;
      return true;
    });
  }, [nodes, focusMode, selectedNode, connectedToSelected, typeFilter, search]);

  const positions = useMemo(() => {
    const colCounts: Record<number, number> = {};
    const pos: Record<string, { x: number; y: number }> = {};
    filteredNodes.forEach((n) => {
      const col = COLUMNS[n.entity_type] ?? 0;
      const row = colCounts[col] || 0;
      colCounts[col] = row + 1;
      pos[n.id] = { x: 85 + col * 145, y: 60 + row * 78 };
    });
    return pos;
  }, [filteredNodes]);

  const svgHeight = useMemo(() => {
    const ys = Object.values(positions).map((p) => p.y);
    return Math.max(700, (ys.length ? Math.max(...ys) : 600) + 70);
  }, [positions]);

  const visibleEdges = useMemo(() => {
    const nodeIds = new Set(filteredNodes.map((n) => n.id));
    return edges.filter((e) => nodeIds.has(e.source) && nodeIds.has(e.target));
  }, [edges, filteredNodes]);

  if (loading) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
            <GitBranch className="w-5 h-5 text-[#176B50]" />
            Knowledge Graph Explorer
          </h1>
          <p className="text-xs text-[#65736A]">
            Relationship-analysis explorer backed by PostgreSQL lineage. Select any node or edge to inspect evidence provenance.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-lg bg-white border border-[#E1E8DF] p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setFocusMode('focused')}
              className={`px-2.5 py-1 rounded-md cursor-pointer ${focusMode === 'focused' ? 'bg-[#EAF5D2] text-[#17372D] font-semibold' : 'text-[#65736A]'}`}
            >
              Focused Neighbourhood
            </button>
            <button
              type="button"
              onClick={() => setFocusMode('all')}
              className={`px-2.5 py-1 rounded-md cursor-pointer ${focusMode === 'all' ? 'bg-[#EAF5D2] text-[#17372D] font-semibold' : 'text-[#65736A]'}`}
            >
              Full Graph ({nodes.length})
            </button>
          </div>
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-[#65736A] absolute left-2.5 top-2" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search node..."
              className="pl-8 pr-3 py-1.5 rounded-lg bg-white border border-[#E1E8DF] text-xs text-[#182821]"
            />
          </div>
          <select
            aria-label="Filter entity type"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg bg-white border border-[#E1E8DF] text-xs text-[#182821]"
          >
            <option value="">All Entity Types</option>
            {Object.keys(COLUMNS).map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        </div>
      </div>

      {error && <ErrorBanner message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-9 bg-white border border-[#E1E8DF] rounded-lg p-3 overflow-x-auto">
          <svg viewBox={`0 0 1220 ${svgHeight}`} className="w-full h-auto min-w-[640px] bg-[#FAFCF8] rounded-md border border-[#E1E8DF]">
            {visibleEdges.map((e) => {
              const p1 = positions[e.source];
              const p2 = positions[e.target];
              if (!p1 || !p2) return null;
              const isSelected = selectedEdge?.id === e.id;
              const touchesSelectedNode = selectedNode && (e.source === selectedNode.id || e.target === selectedNode.id);
              return (
                <line
                  key={e.id}
                  x1={p1.x}
                  y1={p1.y}
                  x2={p2.x}
                  y2={p2.y}
                  stroke={isSelected ? '#176B50' : touchesSelectedNode ? '#4B7C9D' : '#CBD6CA'}
                  strokeWidth={isSelected || touchesSelectedNode ? 2.2 : 1.2}
                  strokeOpacity={selectedNode && !touchesSelectedNode && !isSelected ? 0.45 : 0.95}
                  strokeDasharray={e.classification === 'INFERRED' ? '4 4' : undefined}
                  className="cursor-pointer"
                  onClick={() => {
                    setSelectedEdge(e);
                  }}
                />
              );
            })}
            {filteredNodes.map((n) => {
              const p = positions[n.id];
              if (!p) return null;
              const color = TYPE_COLORS[n.entity_type] || '#7B8490';
              const isSelected = selectedNode?.id === n.id;
              return (
                <g
                  key={n.id}
                  transform={`translate(${p.x}, ${p.y})`}
                  className="cursor-pointer"
                  onClick={() => {
                    setSelectedNode(n);
                    setSelectedEdge(null);
                  }}
                >
                  <circle
                    r={isSelected ? 16 : 11}
                    fill={isSelected ? color : '#FFFFFF'}
                    stroke={color}
                    strokeWidth={isSelected ? 3 : 2}
                  />
                  <text y={25} textAnchor="middle" fill="#182821" fontSize="9.5" fontFamily="monospace" fontWeight={isSelected ? '600' : '400'}>
                    {n.label.slice(0, 18)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        <div className="lg:col-span-3 bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-4 text-xs">
          <h3 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">Provenance Inspector</h3>
          {selectedNode && (
            <div className="space-y-2 p-3 rounded-md bg-[#FAFCF8] border border-[#E1E8DF]">
              <Badge tone="info">{selectedNode.entity_type}</Badge>
              <div className="text-sm font-bold text-[#182821] break-words">{selectedNode.label}</div>
              <pre className="p-2 rounded bg-white border border-[#E1E8DF] text-[11px] text-[#65736A] overflow-x-auto">
                {JSON.stringify(selectedNode.meta, null, 2)}
              </pre>
            </div>
          )}
          {selectedEdge && (
            <div className="space-y-2 p-3 rounded-md bg-[#E7F4EB] border border-[#C1E2CB]">
              <Badge tone="success">{selectedEdge.relationship}</Badge>
              <div>Classification: <strong>{selectedEdge.classification}</strong></div>
              <div>Evidence: <span className="font-mono text-[#176B50] font-semibold">{selectedEdge.evidence_reference}</span></div>
              <div className="text-[#65736A]">Provenance: {selectedEdge.provenance}</div>
            </div>
          )}
          <div className="pt-2 border-t border-[#E1E8DF] space-y-1.5">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-[#65736A]">Entity Legend</div>
            <div className="grid grid-cols-2 gap-1.5">
              {Object.entries(TYPE_COLORS).map(([type, color]) => (
                <div key={type} className="flex items-center gap-1.5 text-[11px] text-[#182821]">
                  <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: color }} />
                  <span className="truncate">{type}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
