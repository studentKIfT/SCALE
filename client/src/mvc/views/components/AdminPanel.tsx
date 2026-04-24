import { useState } from 'react';

type RAGFile = {
  id: string;
  name: string;
  size: number;
  uploadedAt: string;
  type: 'pdf' | 'txt' | 'docx' | 'md';
};

// Mock data - будут приходить с бэка
const MOCK_FILES: RAGFile[] = [
  {
    id: 'file-1',
    name: 'Circuit_Design_Guide.pdf',
    size: 2456000,
    uploadedAt: '2026-02-15 10:30',
    type: 'pdf',
  },
  {
    id: 'file-2',
    name: 'SPICE_Simulation_Manual.pdf',
    size: 1820000,
    uploadedAt: '2026-02-14 14:20',
    type: 'pdf',
  },
  {
    id: 'file-3',
    name: 'Semiconductor_Basics.docx',
    size: 850000,
    uploadedAt: '2026-02-12 09:15',
    type: 'docx',
  },
];

const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
};

const getFileTypeColor = (type: string): { bg: string; text: string } => {
  const colors: Record<string, { bg: string; text: string }> = {
    pdf: { bg: 'bg-[var(--red-500)]/10', text: 'text-[var(--red-400)]' },
    txt: { bg: 'bg-[var(--blue-500)]/10', text: 'text-[var(--blue-400)]' },
    docx: { bg: 'bg-[var(--violet-500)]/10', text: 'text-[var(--violet-400)]' },
    md: { bg: 'bg-[var(--amber-500)]/10', text: 'text-[var(--amber-400)]' },
  };
  return colors[type] || colors.pdf;
};

const getFileIcon = (type: string) => {
  const icons: Record<string, React.ReactNode> = {
    pdf: (
      <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
        <path d="M4 3a2 2 0 012-2h7.793a1 1 0 01.707.293l2.207 2.207a1 1 0 01.293.707V17a2 2 0 01-2 2H6a2 2 0 01-2-2V3z" />
      </svg>
    ),
    txt: (
      <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
        <path d="M4 3a2 2 0 012-2h7.793a1 1 0 01.707.293l2.207 2.207a1 1 0 01.293.707V17a2 2 0 01-2 2H6a2 2 0 01-2-2V3z" />
      </svg>
    ),
    docx: (
      <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
        <path d="M4 3a2 2 0 012-2h7.793a1 1 0 01.707.293l2.207 2.207a1 1 0 01.293.707V17a2 2 0 01-2 2H6a2 2 0 01-2-2V3z" />
      </svg>
    ),
    md: (
      <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
        <path d="M4 3a2 2 0 012-2h7.793a1 1 0 01.707.293l2.207 2.207a1 1 0 01.293.707V17a2 2 0 01-2 2H6a2 2 0 01-2-2V3z" />
      </svg>
    ),
  };
  return icons[type] || icons.pdf;
};

export const AdminPanel = () => {
  const [files, setFiles] = useState<RAGFile[]>(MOCK_FILES);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files;
    if (fileList) {
      await processFiles(fileList);
    }
  };

  const handleDrag = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const handleDrop = async (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files) {
      await processFiles(e.dataTransfer.files);
    }
  };

  const processFiles = async (fileList: FileList) => {
    setUploading(true);
    await new Promise((resolve) => setTimeout(resolve, 1500));

    const newFiles = Array.from(fileList).map((file) => ({
      id: `file-${Date.now()}-${Math.random()}`,
      name: file.name,
      size: file.size,
      uploadedAt: new Date().toLocaleString(),
      type: file.name.split('.').pop()?.toLowerCase() as 'pdf' | 'txt' | 'docx' | 'md',
    }));

    setFiles((prev) => [...newFiles, ...prev]);
    setUploading(false);
  };

  const handleDelete = (id: string) => {
    setDeletingId(id);
    setTimeout(() => {
      setFiles((prev) => prev.filter((f) => f.id !== id));
      setDeletingId(null);
    }, 300);
  };

  return (
    <div className="space-y-6">
      {/* Upload Zone */}
      <div>
        <h3 className="text-sm font-semibold text-[var(--slate-200)] mb-3">Upload Documents</h3>
        <div
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          className={`relative rounded-2xl border-2 border-dashed transition-all duration-200 ${
            dragActive
              ? 'border-[var(--violet-400)] bg-[var(--violet-500)]/20'
              : 'border-[var(--slate-600)] hover:border-[var(--slate-500)] bg-[var(--slate-900)]/50'
          }`}
        >
          <label className="flex cursor-pointer flex-col items-center justify-center gap-2 px-6 py-8">
            <div
              className={`p-3 rounded-full transition ${
                dragActive
                  ? 'bg-[var(--violet-500)]/20'
                  : 'bg-[var(--slate-800)]/50'
              }`}
            >
              <svg
                className={`h-6 w-6 transition ${
                  dragActive ? 'text-[var(--violet-300)]' : 'text-[var(--slate-500)]'
                }`}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
            </div>
            <div className="text-center">
              <p className="text-sm font-semibold text-[var(--slate-200)]">
                Drop files here or click to select
              </p>
              <p className="text-xs text-[var(--slate-500)] mt-1">
                PDF, TXT, DOCX or Markdown (Max 50MB)
              </p>
            </div>
            <input
              type="file"
              multiple
              onChange={handleFileSelect}
              disabled={uploading}
              className="hidden"
              accept=".pdf,.txt,.docx,.md"
            />
          </label>
        </div>

        {uploading && (
          <div className="mt-3 flex items-center justify-center gap-2">
            <div className="flex gap-1">
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--violet-400)]" style={{ animationDelay: '0s' }} />
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--violet-400)]" style={{ animationDelay: '0.2s' }} />
              <div className="h-1.5 w-1.5 animate-bounce rounded-full bg-[var(--violet-400)]" style={{ animationDelay: '0.4s' }} />
            </div>
            <p className="text-xs text-[var(--slate-400)]">Uploading...</p>
          </div>
        )}
      </div>

      {/* Files List */}
      <div>
        <h3 className="text-sm font-semibold text-[var(--slate-200)] mb-3">
          Documents {files.length > 0 && <span className="text-[var(--slate-500)]">({files.length})</span>}
        </h3>

        {files.length === 0 ? (
          <div className="rounded-xl border border-[var(--slate-800)] bg-[var(--slate-900)]/30 px-4 py-8 text-center">
            <p className="text-sm text-[var(--slate-500)]">No documents yet. Upload one to get started.</p>
          </div>
        ) : (
          <div className="space-y-2">
            {files.map((file) => {
              const fileColor = getFileTypeColor(file.type);
              const isDeleting = deletingId === file.id;

              return (
                <div
                  key={file.id}
                  className={`group flex items-center justify-between rounded-xl border border-[var(--slate-800)] bg-[var(--slate-900)]/50 p-3 transition-all duration-300 hover:border-[var(--slate-700)] hover:bg-[var(--slate-800)]/50 ${
                    isDeleting ? 'opacity-50' : ''
                  }`}
                >
                  <div className="flex items-center gap-3 flex-1 min-w-0">
                    <div className={`flex-shrink-0 p-2 rounded-lg ${fileColor.bg}`}>
                      <div className={fileColor.text}>{getFileIcon(file.type)}</div>
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-[var(--slate-200)] truncate" title={file.name}>
                        {file.name}
                      </p>
                      <p className="text-xs text-[var(--slate-500)]">
                        {formatFileSize(file.size)} • {file.uploadedAt}
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleDelete(file.id)}
                    className="ml-3 flex-shrink-0 p-2 rounded-lg text-[var(--slate-600)] hover:bg-[var(--red-500)]/10 hover:text-[var(--red-400)] transition opacity-0 group-hover:opacity-100"
                    title="Delete file"
                  >
                    <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
                      <path
                        fillRule="evenodd"
                        d="M9 2a1 1 0 00-.894.553L7.382 4H4a1 1 0 000 2v10a2 2 0 002 2h8a2 2 0 002-2V6a1 1 0 100-2h-3.382l-.724-1.447A1 1 0 0011 2H9zM7 8a1 1 0 012 0v6a1 1 0 11-2 0V8zm5-1a1 1 0 00-1 1v6a1 1 0 102 0V8a1 1 0 00-1-1z"
                        clipRule="evenodd"
                      />
                    </svg>
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
