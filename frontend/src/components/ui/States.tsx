import React from 'react';
import { AlertTriangle, Inbox } from 'lucide-react';

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3 animate-pulse" aria-label="Loading content">
      <div className="h-7 w-56 bg-[#E1E8DF] rounded-md" />
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-24 bg-white border border-[#E1E8DF] rounded-lg p-4" />
        ))}
      </div>
      <div className="space-y-2">
        {Array.from({ length: rows }).map((_, idx) => (
          <div key={idx} className="h-16 bg-white border border-[#E1E8DF] rounded-lg" />
        ))}
      </div>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  icon,
  action,
}: {
  title: string;
  description: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="bg-white border border-[#E1E8DF] rounded-lg p-8 text-center space-y-2.5">
      <div className="w-10 h-10 rounded-full bg-[#EDF2EB] border border-[#E1E8DF] flex items-center justify-center mx-auto text-[#176B50]">
        {icon || <Inbox className="w-5 h-5" />}
      </div>
      <div className="text-sm font-semibold text-[#182821]">{title}</div>
      <p className="text-xs text-[#65736A] max-w-md mx-auto leading-relaxed">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="p-3.5 rounded-lg bg-[#FCEBE7] border border-[#F0C1B8] text-xs text-[#A84332] flex items-center gap-2.5">
      <AlertTriangle className="w-4 h-4 text-[#D76552] shrink-0" />
      <span>{message}</span>
    </div>
  );
}
