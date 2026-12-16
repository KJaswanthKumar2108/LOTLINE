import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { LoginPage } from './pages/LoginPage';
import { OverviewPage } from './pages/OverviewPage';
import { InvestigationWorkspacePage } from './pages/InvestigationWorkspacePage';
import { SuppliersPage } from './pages/SuppliersPage';
import { BatchesPage } from './pages/BatchesPage';
import { KnowledgeGraphPage } from './pages/KnowledgeGraphPage';
import { MemoryDashboardPage } from './pages/MemoryDashboardPage';
import { ActionsAuditPage } from './pages/ActionsAuditPage';
import { DocumentsPage } from './pages/DocumentsPage';

function ProtectedApp() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#F6F8F3] flex items-center justify-center text-sm text-[#65736A]">
        Loading LOTLINE...
      </div>
    );
  }
  if (!user) {
    return <LoginPage />;
  }
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/investigations" element={<InvestigationWorkspacePage />} />
        <Route path="/suppliers" element={<SuppliersPage />} />
        <Route path="/batches" element={<BatchesPage />} />
        <Route path="/graph" element={<KnowledgeGraphPage />} />
        <Route path="/memory" element={<MemoryDashboardPage />} />
        <Route path="/actions" element={<ActionsAuditPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <ProtectedApp />
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
