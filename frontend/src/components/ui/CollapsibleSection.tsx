import React, { useState } from 'react';
import { ChevronDown, ChevronRight } from 'lucide-react';

export function CollapsibleSection({
  title,
  subtitle,
  badge,
  icon,
  defaultOpen = false,
  children,
}: {
  title: string;
  subtitle?: string;
  badge?: React.ReactNode;
  icon?: React.ReactNode;
  defaultOpen?: boolean;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="bg-white border border-[#E1E8DF] rounded-lg overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="w-full px-4 py-3.5 flex items-center justify-between gap-3 text-left hover:bg-[#FAFCF8] transition-colors cursor-pointer"
      >
        <div className="flex items-center gap-2.5 min-w-0">
          {icon && <span className="shrink-0 text-[#176B50]">{icon}</span>}
          <div className="min-w-0">
            <div className="text-sm font-semibold text-[#182821] flex items-center gap-2 flex-wrap">
              <span>{title}</span>
              {badge}
            </div>
            {subtitle && <div className="text-xs text-[#65736A] truncate mt-0.5">{subtitle}</div>}
          </div>
        </div>
        <span className="text-[#65736A] shrink-0">
          {open ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
        </span>
      </button>
      {open && <div className="px-4 pb-4 pt-2 border-t border-[#E1E8DF] bg-[#FAFCF8]">{children}</div>}
    </div>
  );
}
