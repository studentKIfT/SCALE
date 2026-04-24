import { useState, useEffect } from 'react';
import { adminApi, type AdminUser } from '../../../api/adminApi';
import { axiosInstance } from '../../../api/axiosInstance';
import { ConfirmModal } from '../../../components/common/ConfirmModal';

type PromoteModalProps = {
  onPromote: (identifier: string) => Promise<void>;
  onClose: () => void;
  saving: boolean;
};

const PromoteModal = ({ onPromote, onClose, saving }: PromoteModalProps) => {
  const [identifier, setIdentifier] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async () => {
    const val = identifier.trim();
    if (!val) return;
    setError('');
    try {
      await onPromote(val);
    } catch (err: any) {
      const status = err?.response?.status;
      if (status === 400) {
        setError('User not found. Check the username or email and try again.');
      } else if (status === 403) {
        setError('You do not have permission to promote users.');
      } else {
        setError(err?.response?.data?.message || 'Failed to promote user.');
      }
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)] p-6 shadow-2xl">
        <h3 className="mb-5 text-lg font-semibold text-[var(--slate-100)]">Promote User to Admin</h3>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[var(--slate-400)]">
            Username or Email
          </label>
          <input
            type="text"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
            placeholder="e.g. john_doe or john@example.com"
            autoFocus
            className="w-full rounded-lg border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 py-2 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:outline-none focus:border-[var(--violet-500)]"
          />
        </div>

        {error && <p className="mt-4 text-xs text-red-400">{error}</p>}

        <div className="mt-5 flex justify-end gap-3">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-[var(--slate-700)] px-4 py-2 text-sm font-semibold text-[var(--slate-300)] hover:bg-[var(--slate-800)]"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleSubmit}
            disabled={!identifier.trim() || saving}
            className="rounded-lg bg-gradient-to-br from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
          >
            {saving ? 'Promoting…' : 'Promote'}
          </button>
        </div>
      </div>
    </div>
  );
};

export const AdminManagement = () => {
  const [admins, setAdmins] = useState<AdminUser[]>([]);
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [stripTarget, setStripTarget] = useState<AdminUser | null>(null);

  useEffect(() => {
    load();
    axiosInstance.get<{ account: { id: string } }>('/users/me')
      .then((r) => setCurrentUserId(r.data.account.id))
      .catch(() => {});
  }, []);

  const load = async () => {
    try {
      setLoading(true);
      setError('');
      setAdmins(await adminApi.listAdmins());
    } catch {
      setError('Failed to load admin list.');
    } finally {
      setLoading(false);
    }
  };

  const handlePromote = async (identifier: string) => {
    setSaving(true);
    try {
      await adminApi.promote(identifier);
      setShowModal(false);
      await load();
    } catch (err) {
      throw err;
    } finally {
      setSaving(false);
    }
  };

  const handleStrip = async (admin: AdminUser) => {
    try {
      setLoading(true);
      setError('');
      await adminApi.strip(admin.username);
      await load();
    } catch (err: any) {
      const status = err?.response?.status;
      if (status === 400) {
        setError('User not found.');
      } else if (status === 403) {
        setError('You do not have permission to strip admin rights.');
      } else {
        setError('Failed to remove admin rights.');
      }
    } finally {
      setStripTarget(null);
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden p-6">
      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-[var(--slate-100)]">Admin Management</h2>
          <p className="text-sm text-[var(--slate-400)]">
            {admins.length} administrator{admins.length !== 1 ? 's' : ''} configured
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowModal(true)}
          className="rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)]"
        >
          + Promote User
        </button>
      </div>

      {/* Error */}
      {error && (
        <div className="mb-4 rounded-lg border border-red-500/50 bg-red-500/10 px-4 py-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="flex-1 overflow-x-auto rounded-xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60">
        {loading && admins.length === 0 ? (
          <div className="flex h-48 items-center justify-center text-[var(--slate-400)]">
            Loading…
          </div>
        ) : admins.length === 0 ? (
          <div className="flex h-48 flex-col items-center justify-center text-[var(--slate-400)]">
            <svg className="mb-3 h-10 w-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            <p className="text-sm">No admins found</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="border-b border-[var(--slate-700)] bg-[var(--slate-850)]">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Username</th>
                <th className="px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Email</th>
                <th className="w-28 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Actions</th>
              </tr>
            </thead>
            <tbody>
              {admins.map((admin) => (
                <tr
                  key={admin.id}
                  className="border-b border-[var(--slate-800)] hover:bg-[var(--slate-850)]/50"
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--slate-800)] text-xs font-bold text-[var(--violet-400)]">
                        {admin.username[0].toUpperCase()}
                      </span>
                      <span className="text-sm font-semibold text-[var(--slate-200)]">{admin.username}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-sm text-[var(--slate-400)]">{admin.email}</td>
                  <td className="px-4 py-3">
                    {admin.id !== currentUserId && (
                      <button
                        type="button"
                        title="Strip admin rights"
                        onClick={() => setStripTarget(admin)}
                        className="rounded p-1.5 text-[var(--slate-400)] hover:bg-red-500/10 hover:text-red-400"
                      >
                        <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7a4 4 0 11-8 0 4 4 0 018 0zM9 14a6 6 0 00-6 6v1h12v-1a6 6 0 00-6-6zM21 12h-6" />
                        </svg>
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Promote modal */}
      {showModal && (
        <PromoteModal
          onPromote={handlePromote}
          onClose={() => setShowModal(false)}
          saving={saving}
        />
      )}

      {/* Strip confirmation */}
      {stripTarget && (
        <ConfirmModal
          title="Remove Admin Rights?"
          message={`Strip admin privileges from "${stripTarget.username}"? They will become a regular user.`}
          confirmText="Strip"
          cancelText="Cancel"
          onConfirm={() => handleStrip(stripTarget)}
          onCancel={() => setStripTarget(null)}
          isDestructive
        />
      )}
    </div>
  );
};
