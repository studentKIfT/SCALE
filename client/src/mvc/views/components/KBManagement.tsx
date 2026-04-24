import { useState, useEffect } from 'react';
import { kbApi, type KBDocument } from '../../../api/kbApi';
import { filesApi } from '../../../api/filesApi';

type KBManagementProps = {
  onBack: () => void;
};

export const KBManagement = ({ onBack }: KBManagementProps) => {
  const [documents, setDocuments] = useState<KBDocument[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [syncing, setSyncing] = useState(false);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      setLoading(true);
      const response = await kbApi.listDocuments();
      setDocuments(response.documents);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!uploadFile) return;

    try {
      setLoading(true);
      setError(null);
      await filesApi.uploadKBDocument(uploadFile);
      setUploadFile(null);
      await loadDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (documentId: string) => {
    if (!confirm('Are you sure you want to delete this document?')) return;

    try {
      setLoading(true);
      await kbApi.deleteDocument(documentId);
      await loadDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSync = async () => {
    try {
      setSyncing(true);
      setError(null);
      const result = await kbApi.syncKB();
      alert(`Sync completed!\nIngested: ${result.ingested}\nFailed: ${result.failed}\nRemoved: ${result.deprecated_removed}`);
      await loadDocuments();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sync failed');
    } finally {
      setSyncing(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ACTIVE':
        return 'text-green-400';
      case 'PENDING':
        return 'text-yellow-400';
      case 'ERROR':
        return 'text-red-400';
      case 'DEPRECATED':
        return 'text-gray-400';
      default:
        return 'text-[var(--slate-400)]';
    }
  };

  return (
    <div className="flex h-full flex-col bg-[var(--slate-900)]/40 p-6">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-[var(--slate-100)]">Knowledge Base Management</h2>
          <p className="text-sm text-[var(--slate-400)]">Upload and manage documents for AI training</p>
        </div>
        <button
          type="button"
          onClick={onBack}
          className="rounded-lg border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-2 text-sm font-semibold text-[var(--slate-200)] hover:bg-[var(--slate-800)]"
        >
          Back
        </button>
      </div>

      {error && (
        <div className="mb-4 rounded-xl bg-red-500/10 border border-red-500/20 p-4 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Upload Section */}
      <div className="mb-6 rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-850)]/60 p-6">
        <h3 className="mb-4 text-lg font-semibold text-[var(--slate-100)]">Upload Document</h3>
        <div className="flex gap-3">
          <input
            type="file"
            accept=".pdf,.md,.txt"
            onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
            className="flex-1 rounded-xl border border-[var(--slate-700)] bg-[var(--slate-900)] px-4 py-2 text-sm text-[var(--slate-200)]"
          />
          <button
            type="button"
            onClick={handleUpload}
            disabled={!uploadFile || loading}
            className="rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-6 py-2 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] disabled:opacity-50"
          >
            Upload
          </button>
          <button
            type="button"
            onClick={handleSync}
            disabled={syncing || loading}
            className="rounded-xl border border-[var(--violet-500)] bg-transparent px-6 py-2 text-sm font-semibold text-[var(--violet-400)] hover:bg-[var(--violet-500)]/10 disabled:opacity-50"
          >
            {syncing ? 'Syncing...' : 'Sync KB'}
          </button>
        </div>
        <p className="mt-2 text-xs text-[var(--slate-500)]">
          Supported formats: PDF, Markdown (.md), Text (.txt)
        </p>
      </div>

      {/* Documents List */}
      <div className="flex-1 overflow-auto rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-850)]/60">
        <table className="w-full">
          <thead className="sticky top-0 bg-[var(--slate-800)] text-left text-xs font-semibold text-[var(--slate-300)]">
            <tr>
              <th className="px-6 py-3">Name</th>
              <th className="px-6 py-3">Type</th>
              <th className="px-6 py-3">Status</th>
              <th className="px-6 py-3">Uploaded By</th>
              <th className="px-6 py-3">Created</th>
              <th className="px-6 py-3">Actions</th>
            </tr>
          </thead>
          <tbody className="text-sm text-[var(--slate-200)]">
            {loading && documents.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-6 py-12 text-center text-[var(--slate-500)]">
                  Loading documents...
                </td>
              </tr>
            ) : documents.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-6 py-12 text-center text-[var(--slate-500)]">
                  No documents uploaded yet
                </td>
              </tr>
            ) : (
              documents.map((doc) => (
                <tr key={doc.document_id} className="border-t border-[var(--slate-800)] hover:bg-[var(--slate-800)]/40">
                  <td className="px-6 py-4 font-medium">{doc.name}</td>
                  <td className="px-6 py-4">{doc.source_type}</td>
                  <td className={`px-6 py-4 font-semibold ${getStatusColor(doc.status)}`}>
                    {doc.status}
                  </td>
                  <td className="px-6 py-4">{doc.uploaded_by}</td>
                  <td className="px-6 py-4 text-xs text-[var(--slate-400)]">
                    {new Date(doc.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-6 py-4">
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.document_id)}
                      className="text-xs font-semibold text-red-400 hover:text-red-300"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
