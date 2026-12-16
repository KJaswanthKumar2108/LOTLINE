import React from 'react';

type Tone = 'success' | 'warning' | 'critical' | 'info' | 'neutral' | 'lime';

const TONE_CLASSES: Record<Tone, string> = {
  success: 'bg-[#E7F4EB] text-[#1D6B4A] border-[#C1E2CB]',
  warning: 'bg-[#FFF3DB] text-[#945D12] border-[#F0D39A]',
  critical: 'bg-[#FCEBE7] text-[#A84332] border-[#F0C1B8]',
  info: 'bg-[#E9F1F7] text-[#335C78] border-[#C3D8E6]',
  neutral: 'bg-[#EEF0F2] text-[#555E68] border-[#D5DAE0]',
  lime: 'bg-[#EAF5D2] text-[#17372D] border-[#C9E38E]',
};

export function toneForStatus(status?: string | null): Tone {
  const s = (status || '').toUpperCase();
  if (['CRITICAL', 'FAIL', 'FAILED', 'INEFFECTIVE', 'REJECTED', 'QUARANTINED'].includes(s)) return 'critical';
  if (['HIGH', 'ON_HOLD', 'WATCHLIST', 'PENDING_VERIFICATION', 'PROPOSED', 'CONDITIONAL', 'OCR_REQUIRED'].includes(s)) return 'warning';
  if (['INCONCLUSIVE', 'HYPOTHESIS_ONLY', 'UNVERIFIED'].includes(s)) return 'neutral';
  if (['EFFECTIVE', 'PASS', 'APPROVED', 'RELEASED', 'CONFIRMED', 'COMPLETED', 'RETAIN_COMPLETED', 'RESOLVED'].includes(s)) return 'success';
  if (['INFERRED', 'INVESTIGATING', 'REVIEW_READY', 'EXECUTED', 'ACTIVE'].includes(s)) return 'info';
  return 'neutral';
}

export function Badge({
  children,
  tone,
  mono = false,
  className = '',
}: {
  children: React.ReactNode;
  tone?: Tone;
  mono?: boolean;
  className?: string;
}) {
  const resolved = tone || toneForStatus(typeof children === 'string' ? children : '');
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-[11px] font-medium border ${TONE_CLASSES[resolved]} ${
        mono ? 'font-mono' : ''
      } ${className}`}
    >
      {children}
    </span>
  );
}
