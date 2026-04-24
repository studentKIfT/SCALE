type ConfirmModalProps = {
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
  onConfirm: () => void;
  onCancel: () => void;
  isDestructive?: boolean;
};

export const ConfirmModal = ({
  title,
  message,
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  onConfirm,
  onCancel,
  isDestructive = false,
}: ConfirmModalProps) => {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onCancel}
      />
      <div className="relative z-10 w-full max-w-md rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)] p-6 shadow-2xl">
        <h3 className="mb-3 text-xl font-semibold text-[var(--slate-100)]">
          {title}
        </h3>
        <p className="mb-6 text-sm text-[var(--slate-300)]">{message}</p>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="flex-1 rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-2.5 text-sm font-semibold text-[var(--slate-200)] hover:bg-[var(--slate-800)]"
          >
            {cancelText}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`flex-1 rounded-xl px-4 py-2.5 text-sm font-semibold text-white transition-colors ${
              isDestructive
                ? 'bg-red-600 hover:bg-red-700'
                : 'bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] hover:from-[var(--violet-600)] hover:to-[var(--violet-500)]'
            }`}
            style={isDestructive ? { backgroundColor: 'var(--red-600)' } : undefined}
            onMouseEnter={(e) => {
              if (isDestructive) {
                e.currentTarget.style.backgroundColor = 'var(--red-700)';
              }
            }}
            onMouseLeave={(e) => {
              if (isDestructive) {
                e.currentTarget.style.backgroundColor = 'var(--red-600)';
              }
            }}
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
};
