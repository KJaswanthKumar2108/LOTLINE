import React, { useState } from 'react';
import { ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { LotlineLogo } from '../components/ui/LotlineLogo';

const DEMO_ACCOUNTS = [
  { email: 'qm@verdantvalley.demo', role: 'Quality Manager', name: 'Vikram Menon (Approvals & Outcomes)' },
  { email: 'investigator@verdantvalley.demo', role: 'Investigator', name: 'Priya Sharma (Investigations & Uploads)' },
  { email: 'admin@verdantvalley.demo', role: 'Administrator', name: 'Ananya Rao (Full Admin)' },
  { email: 'viewer@verdantvalley.demo', role: 'Read-only Viewer', name: 'Rohan Kapoor (Read-only)' },
];

export function LoginPage() {
  const { login } = useAuth();
  const showDemoHelpers = import.meta.env.DEV || import.meta.env.VITE_DEMO_MODE === 'true';
  const [email, setEmail] = useState(showDemoHelpers ? 'qm@verdantvalley.demo' : '');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#F6F8F3] flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white border border-[#E1E8DF] rounded-xl p-6 shadow-sm space-y-6">
        <div className="flex items-center justify-between">
          <LotlineLogo variant="light" />
          <span className="px-2 py-0.5 rounded bg-[#EAF5D2] text-[#17372D] text-[10px] font-semibold border border-[#C9E38E]">
            Enterprise QA
          </span>
        </div>

        <p className="text-xs text-[#182821] leading-relaxed border-l-2 border-[#176B50] pl-3">
          Every incident remembered. Every batch traceable. Every future decision better informed.
        </p>

        {error && (
          <div className="p-3 rounded-lg bg-[#FCEBE7] border border-[#F0C1B8] text-xs text-[#A84332]">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-[#182821] mb-1">Work Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-sm text-[#182821] focus:outline-none focus:border-[#176B50]"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-[#182821] mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-sm text-[#182821] focus:outline-none focus:border-[#176B50]"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full py-2.5 px-4 rounded-lg bg-[#176B50] hover:bg-[#125640] text-white text-sm font-semibold flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 transition-colors"
          >
            <span>{submitting ? 'Authenticating...' : 'Sign In to Workspace'}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        {showDemoHelpers && (
          <div className="pt-4 border-t border-[#E1E8DF] space-y-2">
            <div className="text-[11px] font-semibold text-[#65736A] uppercase tracking-wider">
              Synthetic Demo Accounts (Verdant Valley Foods Ltd.)
            </div>
            <div className="grid grid-cols-1 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => setEmail(acc.email)}
                  className="text-left px-3 py-1.5 rounded-lg bg-[#FAFCF8] hover:bg-[#EDF2EB] border border-[#E1E8DF] text-xs flex items-center justify-between cursor-pointer transition-colors"
                >
                  <span className="text-[#182821] font-medium">{acc.name}</span>
                  <span className="text-[10px] font-mono text-[#176B50] font-semibold">{acc.role}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
