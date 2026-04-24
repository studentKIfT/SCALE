import { useState, useEffect, useRef } from 'react';
import { kbApi, type KBDocument } from '../../../api/kbApi';
import { filesApi } from '../../../api/filesApi';
import { ConfirmModal } from '../../../components/common/ConfirmModal';

type RAGManagementProps = {
  onBack?: () => void;
};

export const RAGManagement = ({ onBack: _onBack }: RAGManagementProps) => {
  const [documents, setDocuments] = useState<KBDocument[]>([]);
  const [selectedDocs, setSelectedDocs] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState('');
  const [copiedFields, setCopiedFields] = useState<Set<string>>(new Set());
  const [uploadFiles, setUploadFiles] = useState<FileList | null>(null);
  const timeoutsRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [showSyncModal, setShowSyncModal] = useState(false);
  const [syncResult, setSyncResult] = useState<{
    job_id: string;
    ingested: number;
    failed: number;
    deprecated_removed: number;
    errors: Array<{ document_id: string; error: string }>;
  } | null>(null);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    try {
      setLoading(true);
      setError('');
      const response = await kbApi.listDocuments();
      setDocuments(response.documents);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to load documents';
      setError(errorMsg);
      console.error('Load documents error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async () => {
    if (!uploadFiles || uploadFiles.length === 0) return;

    try {
      setUploading(true);
      setError('');

      const uploadPromises = Array.from(uploadFiles).map(file =>
        filesApi.uploadKBDocument(file)
      );

      await Promise.all(uploadPromises);
      setUploadFiles(null);
      // Reset file input
      const fileInput = document.getElementById('file-upload') as HTMLInputElement;
      if (fileInput) fileInput.value = '';
      
      await loadDocuments();
    } catch (err: any) {
      const status = err?.response?.status;
      let errorMsg: string;
      if (status === 409) {
        errorMsg = 'This document already exists in the knowledge base.';
      } else if (status === 400) {
        errorMsg = 'Invalid file. Only PDF, MD, and TXT files are supported.';
      } else if (status === 413) {
        errorMsg = 'File is too large to upload.';
      } else if (status === 403) {
        errorMsg = 'You do not have permission to upload files.';
      } else {
        errorMsg = 'Failed to upload documents. Please try again.';
      }
      setError(errorMsg);
      console.error('Upload documents error:', err);
    } finally {
      setUploading(false);
    }
  };

  const handleSelectAll = () => {
    if (selectedDocs.size === documents.length) {
      setSelectedDocs(new Set());
    } else {
      setSelectedDocs(new Set(documents.map(doc => doc.document_id)));
    }
  };

  const handleSelectDoc = (docId: string) => {
    const newSelected = new Set(selectedDocs);
    if (newSelected.has(docId)) {
      newSelected.delete(docId);
    } else {
      newSelected.add(docId);
    }
    setSelectedDocs(newSelected);
  };

  const handleDeleteConfirm = async () => {
    try {
      setLoading(true);
      setError('');
      
      // Delete each selected document
      const deletePromises = Array.from(selectedDocs).map(docId =>
        kbApi.deleteDocument(docId)
      );
      
      await Promise.all(deletePromises);
      
      setShowDeleteModal(false);
      setSelectedDocs(new Set());
      await loadDocuments();
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to delete documents';
      setError(errorMsg);
      console.error('Delete documents error:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSyncConfirm = async () => {
    try {
      setSyncing(true);
      setError('');
      const result = await kbApi.syncKB();
      setSyncResult(result);
      setShowSyncModal(false);
      await loadDocuments();
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to sync knowledge base';
      setError(errorMsg);
      console.error('Sync KB error:', err);
    } finally {
      setSyncing(false);
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const day = String(date.getDate()).padStart(2, '0');
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const year = String(date.getFullYear()).slice(-2);
    const hours = String(date.getHours()).padStart(2, '0');
    const minutes = String(date.getMinutes()).padStart(2, '0');
    return `${day}.${month}.${year} ${hours}:${minutes}`;
  };

  const handleDownload = async (documentId: string, fileName: string) => {
    try {
      const blob = await filesApi.downloadKBDocument(documentId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = fileName;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to download file';
      setError(errorMsg);
      console.error('Download error:', err);
    }
  };

  const handleCopyToClipboard = async (text: string, docId: string, fieldType: string) => {
    try {
      await navigator.clipboard.writeText(text);
      const fieldKey = `${docId}-${fieldType}`;
      
      // Clear existing timeout for this field
      const existingTimeout = timeoutsRef.current.get(fieldKey);
      if (existingTimeout) {
        clearTimeout(existingTimeout);
      }
      
      // Add to copied fields
      setCopiedFields(prev => new Set(prev).add(fieldKey));
      
      // Set new timeout
      const timeoutId = setTimeout(() => {
        setCopiedFields(prev => {
          const newSet = new Set(prev);
          newSet.delete(fieldKey);
          return newSet;
        });
        timeoutsRef.current.delete(fieldKey);
      }, 1000);
      
      timeoutsRef.current.set(fieldKey, timeoutId);
    } catch (err) {
      console.error('Copy to clipboard failed:', err);
      setError('Failed to copy to clipboard');
    }
  };

  const getStatusColor = (status: string) => {
    switch (status.toLowerCase()) {
      case 'active':
        return 'text-green-400 bg-green-500/10 border-green-500/30';
      case 'pending':
        return 'text-yellow-400 bg-yellow-500/10 border-yellow-500/30';
      case 'deprecated':
        return 'text-red-400 bg-red-500/10 border-red-500/30';
      default:
        return 'text-slate-400 bg-slate-500/10 border-slate-500/30';
    }
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden p-6">
      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div>
            <h2 className="text-2xl font-bold text-[var(--slate-100)]">Knowledge Base Management</h2>
            <p className="text-sm text-[var(--slate-400)]">
              Upload and manage documents for retrieval-augmented generation
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {selectedDocs.size > 0 && (
            <button
              type="button"
              onClick={() => setShowDeleteModal(true)}
              disabled={loading}
              className="rounded-xl border border-red-500/50 bg-red-500/10 px-4 py-2 text-sm font-semibold text-red-400 hover:bg-red-500/20 disabled:opacity-50"
            >
              Delete Selected ({selectedDocs.size})
            </button>
          )}
          <button
            type="button"
            onClick={() => setShowSyncModal(true)}
            disabled={syncing || loading}
            className="rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] disabled:opacity-50"
          >
            {syncing ? 'Syncing...' : 'Sync Database'}
          </button>
        </div>
      </div>

      {/* Error message */}
      {error && (
        <div className="mb-4 rounded-lg border border-red-500/50 bg-red-500/10 px-4 py-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Sync result modal */}
      {syncResult && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-sm rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)] p-7 shadow-2xl">
            {/* Icon + title */}
            <div className="mb-5 flex flex-col items-center gap-3">
              <div className="flex h-14 w-14 items-center justify-center rounded-full bg-green-500/15 border border-green-500/30">
                <svg className="h-7 w-7 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold text-[var(--slate-100)]">Synchronization complete</h3>
            </div>

            {/* Stats */}
            <div className="mb-5 space-y-3">
              <div className="flex items-center justify-between rounded-xl border border-green-500/20 bg-green-500/10 px-4 py-3">
                <span className="text-sm text-[var(--slate-300)]">Successfully added</span>
                <span className="text-xl font-bold text-green-400">{syncResult.ingested}</span>
              </div>
              <div className={`flex items-center justify-between rounded-xl border px-4 py-3 ${syncResult.failed > 0 ? 'border-red-500/20 bg-red-500/10' : 'border-[var(--slate-700)] bg-[var(--slate-800)]/50'}`}>
                <span className="text-sm text-[var(--slate-300)]">Failed to load</span>
                <span className={`text-xl font-bold ${syncResult.failed > 0 ? 'text-red-400' : 'text-[var(--slate-500)]'}`}>{syncResult.failed}</span>
              </div>
            </div>

            {/* Error details */}
            {syncResult.errors.length > 0 && (
              <div className="mb-5 max-h-32 overflow-y-auto rounded-xl border border-red-500/20 bg-red-500/5 p-3">
                <p className="mb-2 text-xs font-semibold text-red-400">Error details</p>
                {syncResult.errors.map((err, idx) => (
                  <p key={idx} className="text-xs text-red-300/70 leading-relaxed">
                    {err.document_id}: {err.error}
                  </p>
                ))}
              </div>
            )}

            <button
              type="button"
              onClick={() => setSyncResult(null)}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] py-2.5 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)]"
            >
              Done
            </button>
          </div>
        </div>
      )}

      {/* Upload Section */}
      <div className="mb-6 rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)]/60 p-5">
        <h3 className="mb-3 text-sm font-semibold text-[var(--slate-100)]">Upload Documents</h3>
        <div className="flex gap-3">
          <div className="flex-1">
            <input
              id="file-upload"
              type="file"
              accept=".pdf,.md,.txt"
              multiple
              onChange={(e) => setUploadFiles(e.target.files)}
              className="w-full rounded-lg border border-[var(--slate-700)] bg-[var(--slate-900)] px-4 py-2 text-sm text-[var(--slate-200)] file:mr-4 file:rounded file:border-0 file:bg-[var(--violet-500)] file:px-3 file:py-1 file:text-sm file:font-semibold file:text-white hover:file:bg-[var(--violet-600)]"
            />
            <p className="mt-1.5 text-xs text-[var(--slate-500)]">
              {uploadFiles && uploadFiles.length > 0 
                ? `${uploadFiles.length} file${uploadFiles.length > 1 ? 's' : ''} selected`
                : 'Supported: PDF, Markdown (.md), Text (.txt). Multiple files allowed.'}
            </p>
          </div>
          <button
            type="button"
            onClick={handleUpload}
            disabled={!uploadFiles || uploadFiles.length === 0 || uploading}
            className="rounded-lg bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-6 py-2 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {uploading ? 'Uploading...' : 'Upload'}
          </button>
        </div>
      </div>

      {/* Documents table */}
      <div className="flex-1 overflow-x-auto overflow-y-auto rounded-xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60">
        {loading && documents.length === 0 ? (
          <div className="flex h-64 items-center justify-center text-[var(--slate-400)]">
            Loading documents...
          </div>
        ) : documents.length === 0 ? (
          <div className="flex h-64 flex-col items-center justify-center text-[var(--slate-400)]">
            <svg className="mb-3 h-12 w-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            <p className="text-sm">No documents in knowledge base</p>
          </div>
        ) : (
          <table className="w-full table-fixed">
            <thead className="border-b border-[var(--slate-700)] bg-[var(--slate-850)]">
              <tr>
                <th className="w-12 px-4 py-3 text-left">
                  <input
                    type="checkbox"
                    checked={selectedDocs.size === documents.length && documents.length > 0}
                    onChange={handleSelectAll}
                    className="h-4 w-4 rounded border-[var(--slate-600)] bg-[var(--slate-800)] text-[var(--violet-500)]"
                  />
                </th>
                <th className="w-1/3 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Name</th>
                <th className="w-24 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Status</th>
                <th className="w-28 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Source</th>
                <th className="w-32 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Uploaded By</th>
                <th className="w-32 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Created</th>
                <th className="w-24 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Actions</th>
              </tr>
            </thead>
            <tbody>
              {documents.map((doc) => (
                <tr
                  key={doc.document_id}
                  className="border-b border-[var(--slate-800)] hover:bg-[var(--slate-850)]/50"
                >
                  <td className="px-4 py-3">
                    <input
                      type="checkbox"
                      checked={selectedDocs.has(doc.document_id)}
                      onChange={() => handleSelectDoc(doc.document_id)}
                      className="h-4 w-4 rounded border-[var(--slate-600)] bg-[var(--slate-800)] text-[var(--violet-500)]"
                    />
                  </td>
                  <td className="px-4 py-3" title={`${doc.name}\n${doc.storage_uri}`}>
                    <button
                      type="button"
                      onClick={() => handleDownload(doc.document_id, doc.name)}
                      className="w-full text-left"
                    >
                      <div className="truncate text-sm font-medium text-[var(--violet-400)] hover:text-[var(--violet-300)] hover:underline cursor-pointer">
                        {doc.name}
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCopyToClipboard(doc.storage_uri, doc.document_id, 'storage_uri')}
                      className="w-full text-left"
                      title="Click to copy storage URI"
                    >
                      {copiedFields.has(`${doc.document_id}-storage_uri`) ? (
                        <div className="text-xs text-green-400 font-medium">
                          ✓ Copied!
                        </div>
                      ) : (
                        <div className="truncate text-xs text-[var(--slate-500)] hover:text-[var(--slate-400)] cursor-pointer">
                          {doc.storage_uri}
                        </div>
                      )}
                    </button>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`inline-block rounded-full border px-2 py-1 text-xs font-semibold ${getStatusColor(doc.status)}`}>
                      {doc.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-[var(--slate-400)]" title={doc.source_type}>
                    <div className="truncate">{doc.source_type}</div>
                  </td>
                  <td className="px-4 py-3" title={`Click to copy: ${doc.uploaded_by}`}>
                    <button
                      type="button"
                      onClick={() => handleCopyToClipboard(doc.uploaded_by, doc.document_id, 'uploaded_by')}
                      className="w-full text-left"
                    >
                      {copiedFields.has(`${doc.document_id}-uploaded_by`) ? (
                        <div className="text-sm text-green-400 font-medium">
                          ✓ Copied!
                        </div>
                      ) : (
                        <div className="truncate text-sm text-[var(--slate-400)] hover:text-[var(--slate-300)] cursor-pointer">
                          {doc.uploaded_by}
                        </div>
                      )}
                    </button>
                  </td>
                  <td className="px-4 py-3 text-sm text-[var(--slate-400)]" title={formatDate(doc.created_at)}>
                    <div className="truncate">{formatDate(doc.created_at)}</div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => handleDownload(doc.document_id, doc.name)}
                        className="rounded p-1 text-[var(--slate-400)] hover:bg-[var(--violet-500)]/10 hover:text-[var(--violet-400)]"
                        title="Download file"
                      >
                        <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                        </svg>
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedDocs(new Set([doc.document_id]));
                          setShowDeleteModal(true);
                        }}
                        className="rounded p-1 text-[var(--slate-400)] hover:bg-red-500/10 hover:text-red-400"
                        title="Delete file"
                      >
                        <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Delete confirmation modal */}
      {showDeleteModal && (
        <ConfirmModal
          title="Delete Documents?"
          message={`Are you sure you want to delete ${selectedDocs.size} document${selectedDocs.size > 1 ? 's' : ''}? This action cannot be undone and will permanently remove the document${selectedDocs.size > 1 ? 's' : ''} and all associated chunks from the knowledge base.`}
          confirmText="Delete"
          cancelText="Cancel"
          onConfirm={handleDeleteConfirm}
          onCancel={() => setShowDeleteModal(false)}
          isDestructive
        />
      )}

      {/* Sync confirmation modal */}
      {showSyncModal && (
        <ConfirmModal
          title="Sync Knowledge Base?"
          message="This will recalculate the RAG database to include newly added documents. The process may take some time and the service will be unavailable during synchronization. Do you want to continue?"
          confirmText="Start Sync"
          cancelText="Cancel"
          onConfirm={handleSyncConfirm}
          onCancel={() => setShowSyncModal(false)}
        />
      )}

      {/* Syncing overlay with animation */}
      {syncing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm">
          <div className="relative rounded-2xl border border-[var(--violet-500)]/40 bg-[var(--slate-900)] p-8 shadow-2xl">
            <div className="flex flex-col items-center gap-4">
              {/* Animated spinner */}
              <div className="relative h-16 w-16">
                <div className="absolute inset-0 rounded-full border-4 border-[var(--slate-700)]"></div>
                <div className="absolute inset-0 animate-spin rounded-full border-4 border-transparent border-t-[var(--violet-500)] border-r-[var(--violet-500)]"></div>
              </div>
              
              {/* Status text */}
              <div className="text-center">
                <h3 className="mb-2 text-xl font-semibold text-[var(--slate-100)]">
                  Synchronizing Database
                </h3>
                <p className="text-sm text-[var(--slate-400)]">
                  Processing documents and updating indexes...
                </p>
                <p className="mt-2 text-xs text-[var(--slate-500)]">
                  This may take a few moments
                </p>
              </div>

              {/* Pulsing dots */}
              <div className="flex gap-2">
                <div className="h-2 w-2 animate-pulse rounded-full bg-[var(--violet-500)]" style={{ animationDelay: '0ms' }}></div>
                <div className="h-2 w-2 animate-pulse rounded-full bg-[var(--violet-500)]" style={{ animationDelay: '150ms' }}></div>
                <div className="h-2 w-2 animate-pulse rounded-full bg-[var(--violet-500)]" style={{ animationDelay: '300ms' }}></div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
