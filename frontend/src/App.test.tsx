import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import App from './App';

describe('LOTLINE Frontend', () => {
  const store: Record<string, string> = {};
  beforeEach(() => {
    for (const k of Object.keys(store)) delete store[k];
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v; },
      removeItem: (k: string) => { delete store[k]; },
      clear: () => { for (const k of Object.keys(store)) delete store[k]; },
    });
    vi.restoreAllMocks();
  });

  it('renders login screen with synthetic demo accounts when unauthenticated', () => {
    render(<App />);
    expect(screen.getByText('LOTLINE')).toBeInTheDocument();
    expect(screen.getByText('Sign In to Workspace')).toBeInTheDocument();
    expect(screen.getByText(/Vikram Menon/i)).toBeInTheDocument();
  });

  it('renders operational overview when authenticated', async () => {
    localStorage.setItem('lotline_token', 'fake-jwt-token');
    vi.spyOn(globalThis, 'fetch').mockImplementation((input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('/api/auth/me')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: 'u1',
              email: 'qm@verdantvalley.demo',
              full_name: 'Vikram Menon',
              role: 'Quality Manager',
              organisation_id: 'org1',
              organisation_name: 'Verdant Valley Foods Ltd. [DEMO]',
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes('/api/dashboard/overview')) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              summary_counts: {
                active_incidents: 3,
                total_incidents: 10,
                open_investigations: 1,
                pending_actions: 2,
                total_batches: 10,
                retained_memories: 2,
              },
              active_incidents: [],
              supplier_indicators: [],
              batch_status_overview: {},
              facility_insights: [],
              recurring_patterns: [],
              recent_verified_outcomes: [],
              hindsight_configured: false,
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response(JSON.stringify({ items: [] }), { status: 200 }));
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('Operational Food-Safety Intelligence')).toBeInTheDocument();
    });
    expect(screen.getByText('Synthetic Demo Mode')).toBeInTheDocument();
    expect(screen.getByText('Investigation Workspace')).toBeInTheDocument();
    expect(screen.getByText('Attention Priority:')).toBeInTheDocument();
  });
});
