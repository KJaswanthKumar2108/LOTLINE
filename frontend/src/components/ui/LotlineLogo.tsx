export function LotlineLogo({
  variant = 'dark',
}: {
  variant?: 'dark' | 'light';
}) {
  const isDarkBg = variant === 'dark';
  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${
          isDarkBg ? 'bg-[#10291F] border border-[#254D3F]' : 'bg-[#17372D]'
        }`}
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path
            d="M4 17L9.5 11.5L14 15L20 7"
            stroke="#C9F36A"
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="4" cy="17" r="2.2" fill="#FFFFFF" />
          <circle cx="9.5" cy="11.5" r="2.2" fill="#FFFFFF" />
          <circle cx="14" cy="15" r="2.2" fill="#FFFFFF" />
          <circle cx="20" cy="7" r="2.5" fill="#C9F36A" />
        </svg>
      </div>
      <div>
        <div
          className={`font-bold tracking-wider text-sm leading-none ${
            isDarkBg ? 'text-white' : 'text-[#17372D]'
          }`}
        >
          LOTLINE
        </div>
        <div
          className={`text-[11px] mt-0.5 ${
            isDarkBg ? 'text-[#9FB2A7]' : 'text-[#65736A]'
          }`}
        >
          Food-Safety Intelligence
        </div>
      </div>
    </div>
  );
}
