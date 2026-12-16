import React, { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Activity,
  Brain,
  CheckSquare,
  ChevronRight,
  Database,
  FileText,
  GitBranch,
  LogOut,
  Menu,
  Package,
  RotateCcw,
  Search,
  Truck,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../api/client';
import { Badge } from './ui/Badge';
import { LotlineLogo } from './ui/LotlineLogo';

const navGroups = [
  {
    label: 'Command',
    items: [
      { to: '/', label: 'Operational Overview', icon: Activity },
      { to: '/investigations', label: 'Investigation Workspace', icon: Search },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/suppliers', label: 'Supplier Intelligence', icon: Truck },
      { to: '/batches', label: 'Batch Intelligence', icon: Package },
      { to: '/graph', label: 'Knowledge Graph', icon: GitBranch },
    ],
  },
  {
    label: 'Memory & Governance',
    items: [
      { to: '/memory', label: 'Institutional Memory', icon: Brain },
      { to: '/actions', label: 'Action & Audit Centre', icon: CheckSquare },
      { to: '/documents', label: 'Document Ingestion', icon: FileText },
    ],
  },
];

const ROUTE_TITLES: Record<string, { section: string; title: string }> = {
  '/': { section: 'Command', title: 'Operational Overview' },
  '/investigations': { section: 'Command', title: 'Investigation Workspace' },
  '/suppliers': { section: 'Intelligence', title: 'Supplier Intelligence' },
  '/batches': { section: 'Intelligence', title: 'Batch Intelligence' },
  '/graph': { section: 'Intelligence', title: 'Knowledge Graph Explorer' },
  '/memory': { section: 'Memory & Governance', title: 'Institutional Memory' },
  '/actions': { section: 'Memory & Governance', title: 'Action & Audit Centre' },
  '/documents': { section: 'Memory & Governance', title: 'Document Ingestion' },
};

export function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [resetMsg, setResetMsg] = useState<string | null>(null);

  const canReset = user?.role === 'Administrator' || user?.role === 'Quality Manager';
  const currentMeta = ROUTE_TITLES[location.pathname] || { section: 'LOTLINE', title: 'Workspace' };

  const handleResetDemo = async () => {
    if (!window.confirm('Restore the original synthetic demo dataset? Non-demo records will be preserved.')) {
      return;
    }
    setResetting(true);
    setResetMsg(null);
    try {
      await apiFetch('/api/demo/reset', { method: 'POST' });
      setResetMsg('Demo dataset restored');
      window.location.reload();
    } catch (err) {
      setResetMsg(err instanceof Error ? err.message : 'Reset failed');
    } finally {
      setResetting(false);
    }
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[#17372D] text-white">
      <div className="px-4 py-4 border-b border-[#254D3F] flex items-center justify-between">
        <LotlineLogo variant="dark" />
        <button
          type="button"
          onClick={() => setMobileOpen(false)}
          className="md:hidden text-[#9FB2A7] hover:text-white p-1"
          aria-label="Close navigation"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <div className="px-3 py-2 bg-[#10291F] border-b border-[#254D3F] text-[11px] text-[#EAF5D2] flex items-center justify-between gap-2">
        <span className="flex items-center gap-1.5 font-medium">
          <Database className="w-3.5 h-3.5 text-[#C9F36A] shrink-0" />
          Synthetic Demo Mode
        </span>
        {canReset && (
          <button
            onClick={handleResetDemo}
            disabled={resetting}
            title="Restore original synthetic demo dataset"
            className="px-2 py-0.5 rounded bg-[#17372D] hover:bg-[#1E4639] border border-[#2E5D4C] text-[#C9F36A] flex items-center gap-1 text-[10px] font-medium cursor-pointer transition-colors"
          >
            <RotateCcw className={`w-3 h-3 ${resetting ? 'animate-spin' : ''}`} />
            {resetting ? 'Resetting' : 'Reset'}
          </button>
        )}
      </div>
      {resetMsg && <div className="px-3 py-1.5 text-[11px] text-[#17372D] bg-[#EAF5D2]">{resetMsg}</div>}

      <nav className="flex-1 px-2.5 py-3.5 space-y-4 overflow-y-auto" aria-label="Main navigation">
        {navGroups.map((group) => (
          <div key={group.label} className="space-y-1">
            <div className="px-2.5 text-[10px] font-semibold uppercase tracking-wider text-[#89A598]">
              {group.label}
            </div>
            {group.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-2.5 px-2.5 py-2 rounded-md text-xs font-medium transition-colors border-l-[3px] ${
                      isActive
                        ? 'bg-[#10291F] text-white border-[#C9F36A] font-semibold'
                        : 'text-[#D3DFD8] hover:bg-[#1E4639] hover:text-white border-transparent'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-[#C9F36A]' : 'text-[#9FB2A7]'}`} />
                      <span className="truncate">{item.label}</span>
                    </>
                  )}
                </NavLink>
              );
            })}
          </div>
        ))}
      </nav>

      <div className="p-3 border-t border-[#254D3F] space-y-2.5 bg-[#10291F]">
        <div className="space-y-1">
          <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
          <div className="text-[11px] text-[#9FB2A7] truncate">{user?.organisation_name}</div>
          <Badge tone="lime" className="mt-1">{user?.role}</Badge>
        </div>
        <button
          onClick={logout}
          className="w-full flex items-center justify-center gap-2 px-3 py-1.5 rounded-md text-xs font-medium text-white hover:bg-[#1E4639] bg-[#17372D] border border-[#254D3F] cursor-pointer transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#F6F8F3] text-[#182821]">
      <aside className="hidden md:block w-64 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="w-64 h-full">{sidebarContent}</div>
          <div className="flex-1 bg-black/40" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-13 px-4 md:px-6 bg-[#FAFCF8]/95 backdrop-blur-sm border-b border-[#E1E8DF] flex items-center justify-between gap-4">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="md:hidden p-1.5 rounded-md bg-white border border-[#E1E8DF] text-[#182821]"
              aria-label="Open navigation"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div className="flex items-center gap-1.5 text-xs text-[#65736A] truncate">
              <span className="hidden sm:inline">{currentMeta.section}</span>
              <ChevronRight className="hidden sm:inline w-3.5 h-3.5 text-[#89958B]" />
              <span className="font-semibold text-[#182821] truncate">{currentMeta.title}</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-white border border-[#E1E8DF] text-[11px] font-medium text-[#182821]">
              <span className="w-2 h-2 rounded-full bg-[#176B50]" />
              {user?.organisation_name}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 md:p-6 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
