import { useState } from 'react';
import { Camera } from 'lucide-react';
import { getIncidentVisual } from '../../utils/demoImagery';

export function EvidenceImage({
  incidentType,
  variant = 'thumbnail',
  showCaption = false,
  className = '',
}: {
  incidentType?: string | null;
  variant?: 'thumbnail' | 'hero';
  showCaption?: boolean;
  className?: string;
}) {
  const [failed, setFailed] = useState(false);
  const visual = getIncidentVisual(incidentType);

  if (variant === 'thumbnail') {
    return (
      <div
        className={`relative w-20 h-14 rounded-md overflow-hidden bg-[#EDF2EB] border border-[#E1E8DF] shrink-0 ${className}`}
        title={visual.label}
      >
        {!failed ? (
          <img
            src={visual.src}
            alt={visual.alt}
            onError={() => setFailed(true)}
            className="w-full h-full object-cover"
            loading="lazy"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center text-[#89958B]">
            <Camera className="w-4 h-4" />
          </div>
        )}
        <span className="absolute bottom-0.5 right-0.5 px-1 rounded bg-[#FFF3DB]/95 text-[8px] font-semibold text-[#945D12] border border-[#F0D39A]">
          Demo
        </span>
      </div>
    );
  }

  return (
    <div className={`rounded-lg overflow-hidden bg-[#FAFCF8] border border-[#E1E8DF] ${className}`}>
      <div className="relative aspect-[16/9] w-full bg-[#EDF2EB]">
        {!failed ? (
          <img
            src={visual.src}
            alt={visual.alt}
            onError={() => setFailed(true)}
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center text-[#89958B] gap-1.5">
            <Camera className="w-6 h-6" />
            <span className="text-xs">{visual.category}</span>
          </div>
        )}
        <div className="absolute inset-x-0 bottom-0 bg-[#10291F]/85 px-2.5 py-1.5 flex items-center justify-between gap-2">
          <span className="text-[10px] font-medium text-[#EAF5D2]">
            {visual.label}
          </span>
          <span className="text-[10px] text-[#E1E8DF] font-mono">{visual.category}</span>
        </div>
      </div>
      {showCaption && (
        <div className="px-3 py-2 text-[11px] text-[#65736A] border-t border-[#E1E8DF]">
          {visual.caption}
        </div>
      )}
    </div>
  );
}
