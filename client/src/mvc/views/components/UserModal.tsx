type UserModalProps = {
  name: string;
  email: string;
  onClose: () => void;
  onOpenSettings: () => void;
  onLogout: () => void;
};

export const UserModal = ({ name, email, onClose, onOpenSettings, onLogout }: UserModalProps) => {
  return (
    <div className="fixed inset-0 z-50" onClick={onClose}>
      <div
        className="absolute right-6 top-16 w-72 rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)] p-5 text-[var(--slate-200)] shadow-soft"
        onClick={(event) => event.stopPropagation()}
      >
        <div>
          <p className="text-sm font-semibold">{name}</p>
          <p className="text-xs text-[var(--slate-300)]">{email}</p>
        </div>

        <div className="mt-4 flex flex-col gap-2">
          <button
            type="button"
            onClick={onOpenSettings}
            className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white"
          >
            Settings
          </button>
          <button
            type="button"
            onClick={onLogout}
            className="w-full rounded-xl border border-red-400/40 bg-[var(--slate-850)] px-4 py-2 text-sm font-semibold text-red-300 hover:border-red-400/70 hover:text-red-200"
          >
            Log out
          </button>
        </div>
      </div>
    </div>
  );
};
