import React, { useEffect, useState } from 'react';
import { FileText, Upload } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/ui/Badge';
import { EmptyState, ErrorBanner, LoadingSkeleton } from '../components/ui/States';

interface DocItem {
  id: string;
  filename: string;
  doc_category: string;
  processing_status: string;
  review_status: string;
  file_size_bytes: number;
  extracted_payload: Record<string, unknown> | null;
  validation_errors: string[];
  created_at: string;
}

export function DocumentsPage() {
  const { user } = useAuth();
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [category, setCategory] = useState('INSPECTION');
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedDoc, setSelectedDoc] = useState<DocItem | null>(null);

  const canUpload = user?.role !== 'Read-only Viewer';
  const canApprove = user?.role === 'Administrator' || user?.role === 'Quality Manager';

  const loadDocs = () => {
    setLoading(true);
    apiFetch<{ items: DocItem[] }>('/api/documents')
      .then((res) => setDocs(res.items))
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDocs();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files;
    if (!files || files.length === 0) return;
    setUploading(true);
    setError(null);
    const form = new FormData();
    Array.from(files).forEach((f) => form.append('files', f));
    form.append('doc_category', category);
    try {
      await apiFetch('/api/documents/upload', { method: 'POST', body: form });
      loadDocs();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleApproveDoc = async (id: string) => {
    await apiFetch(`/api/documents/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify({ notes: 'Approved after extraction review' }),
    });
    loadDocs();
  };

  if (loading && docs.length === 0) return <LoadingSkeleton rows={3} />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-bold text-[#182821] flex items-center gap-2 tracking-tight">
          <FileText className="w-5 h-5 text-[#176B50]" />
          Document Ingestion & Evidence Extraction
        </h1>
        <p className="text-xs text-[#65736A]">
          Upload PDF, DOCX, CSV, XLSX, or JSON food-safety records. Scanned PDFs without text layers are explicitly flagged as OCR_REQUIRED.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}

      {canUpload && (
        <div className="bg-white border border-dashed border-[#B9C9B6] rounded-xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="px-3 py-2 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-xs text-[#182821]">
              <option value="INSPECTION">Inspection Report</option>
              <option value="BATCH_RECORD">Batch / Distribution Record</option>
              <option value="COMPLAINT">Complaint / Investigation Report</option>
              <option value="EVIDENCE">Follow-up Evidence</option>
            </select>
            <label className="px-4 py-2 rounded-lg bg-[#176B50] hover:bg-[#125640] text-xs font-semibold text-white flex items-center gap-2 cursor-pointer transition-colors">
              <Upload className="w-4 h-4" />
              <span>{uploading ? 'Processing...' : 'Upload Documents'}</span>
              <input type="file" multiple accept=".pdf,.docx,.csv,.xlsx,.json" onChange={handleUpload} className="hidden" />
            </label>
          </div>
          <span className="text-[11px] text-[#65736A]">Max 15 MB per file • SHA-256 duplicate detection • Untrusted input sanitized</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-5 bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-2.5">
          <h2 className="text-sm font-semibold text-[#182821] border-b border-[#E1E8DF] pb-2">
            Ingested Documents ({docs.length})
          </h2>
          {docs.length === 0 ? (
            <EmptyState title="No documents uploaded" description="Upload a CSV, PDF, DOCX, XLSX, or JSON file above to extract structured entities." />
          ) : (
            docs.map((d) => (
              <div
                key={d.id}
                onClick={() => setSelectedDoc(d)}
                className={`p-3 rounded-lg border text-xs cursor-pointer space-y-1.5 transition-colors ${
                  selectedDoc?.id === d.id ? 'bg-[#EAF5D2]/70 border-[#176B50]' : 'bg-[#FAFCF8] border-[#E1E8DF] hover:border-[#B9C9B6]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#182821] truncate">{d.filename}</span>
                  <Badge>{d.processing_status}</Badge>
                </div>
                <div className="text-[11px] text-[#65736A]">
                  {d.doc_category} • {(d.file_size_bytes / 1024).toFixed(1)} KB • Review: {d.review_status}
                </div>
                {d.validation_errors.length > 0 && (
                  <div className="text-[11px] text-[#A84332]">{d.validation_errors.join(' ')}</div>
                )}
              </div>
            ))
          )}
        </div>

        <div className="lg:col-span-7 bg-white border border-[#E1E8DF] rounded-lg p-4 space-y-3">
          <div className="flex items-center justify-between border-b border-[#E1E8DF] pb-2">
            <h2 className="text-sm font-semibold text-[#182821]">Extracted Provenance & Entities</h2>
            {selectedDoc && canApprove && selectedDoc.review_status !== 'APPROVED' && selectedDoc.processing_status === 'EXTRACTED' && (
              <button
                onClick={() => handleApproveDoc(selectedDoc.id)}
                className="px-3 py-1.5 rounded-md bg-[#176B50] hover:bg-[#125640] text-xs font-semibold text-white cursor-pointer"
              >
                Approve Extracted Record
              </button>
            )}
          </div>
          {selectedDoc ? (
            <pre className="p-3.5 rounded-lg bg-[#FAFCF8] border border-[#E1E8DF] text-[11px] text-[#182821] overflow-x-auto max-h-96">
              {JSON.stringify(selectedDoc.extracted_payload, null, 2)}
            </pre>
          ) : (
            <EmptyState title="Select a document" description="Choose an ingested document on the left to inspect its extracted entities and provenance metadata." />
          )}
        </div>
      </div>
    </div>
  );
}
