import { useState } from 'react';
import { RAGManagement } from './RAGManagement';
import { ApiKeyManagement } from './ApiKeyManagement';
import { AdminManagement } from './AdminManagement';

type SettingsViewProps = {
  onBack: () => void;
  onChangePassword: () => void;
  onChangeUsername: (username: string) => Promise<void>;
  onLogout: () => void;
  userRole?: 'user' | 'admin';
  currentUsername?: string;
  onProvidersChanged?: () => void;
};

export const SettingsView = ({ onBack, onChangePassword, onChangeUsername, onLogout, userRole, currentUsername, onProvidersChanged }: SettingsViewProps) => {
  const [activeSection, setActiveSection] = useState<'general' | 'kb' | 'apikeys' | 'admins'>('general');
  const [newUsername, setNewUsername] = useState('');
  const [usernameError, setUsernameError] = useState('');
  const [usernameSuccess, setUsernameSuccess] = useState(false);
  const [savingUsername, setSavingUsername] = useState(false);

  const handleUsernameSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newUsername.trim();
    if (!trimmed || trimmed === currentUsername) return;
    setSavingUsername(true);
    setUsernameError('');
    setUsernameSuccess(false);
    try {
      await onChangeUsername(trimmed);
      setUsernameSuccess(true);
      setNewUsername('');
      setTimeout(() => setUsernameSuccess(false), 2500);
    } catch (err) {
      setUsernameError(err instanceof Error ? err.message : 'Failed to update username');
    } finally {
      setSavingUsername(false);
    }
  };
  const isAdmin = userRole === 'admin';

  return (
    <section className="flex min-h-0 flex-1 flex-col px-6 py-10 overflow-y-auto">
      <div className="flex items-center justify-between mb-8">
        <h1 className="text-3xl font-semibold text-[var(--slate-100)]">Settings</h1>
        <button
          type="button"
          onClick={onBack}
          className="rounded-full border border-[var(--slate-700)] bg-[var(--slate-850)] px-5 py-2.5 text-sm font-semibold text-[var(--slate-200)] hover:bg-[var(--slate-800)] transition"
        >
          Back
        </button>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-1 mb-8 border-b border-[var(--slate-800)]">
        <button
          type="button"
          onClick={() => setActiveSection('general')}
          className={`px-4 py-3 text-sm font-semibold transition border-b-2 ${
            activeSection === 'general'
              ? 'border-[var(--violet-500)] text-[var(--slate-200)]'
              : 'border-transparent text-[var(--slate-500)] hover:text-[var(--slate-400)]'
          }`}
        >
          General
        </button>
        {isAdmin && (
          <button
            type="button"
            onClick={() => setActiveSection('kb')}
            className={`px-4 py-3 text-sm font-semibold transition border-b-2 flex items-center gap-2 ${
              activeSection === 'kb'
                ? 'border-[var(--violet-500)] text-[var(--slate-200)]'
                : 'border-transparent text-[var(--slate-500)] hover:text-[var(--slate-400)]'
            }`}
          >
            <svg className="h-4 w-4" fill="currentColor" viewBox="0 0 20 20">
              <path fillRule="evenodd" d="M4 4a2 2 0 012-2h4.586A2 2 0 0112 2.586L15.414 6A2 2 0 0116 7.414V16a2 2 0 01-2 2H6a2 2 0 01-2-2V4z" clipRule="evenodd" />
            </svg>
            Knowledge Base
          </button>
        )}
        {isAdmin && (
          <button
            type="button"
            onClick={() => setActiveSection('apikeys')}
            className={`px-4 py-3 text-sm font-semibold transition border-b-2 flex items-center gap-2 ${
              activeSection === 'apikeys'
                ? 'border-[var(--violet-500)] text-[var(--slate-200)]'
                : 'border-transparent text-[var(--slate-500)] hover:text-[var(--slate-400)]'
            }`}
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
            </svg>
            API Keys
          </button>
        )}
        {isAdmin && (
          <button
            type="button"
            onClick={() => setActiveSection('admins')}
            className={`px-4 py-3 text-sm font-semibold transition border-b-2 flex items-center gap-2 ${
              activeSection === 'admins'
                ? 'border-[var(--violet-500)] text-[var(--slate-200)]'
                : 'border-transparent text-[var(--slate-500)] hover:text-[var(--slate-400)]'
            }`}
          >
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
            Admins
          </button>
        )}
      </div>

      {/* Content */}
      <div className="flex-1">
        {activeSection === 'general' ? (
          <div className="max-w-2xl space-y-4">
            <div className="flex gap-4">
              {/* Change Username */}
              <form onSubmit={handleUsernameSubmit} className="flex-1 rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)]/50 px-4 py-3.5 space-y-3">
                <div>
                  <p className="text-sm font-semibold text-[var(--slate-200)]">Change Username</p>
                  <p className="text-xs text-[var(--slate-500)] mt-1">
                    Current: <span className="text-[var(--slate-400)]">{currentUsername ?? '—'}</span>
                  </p>
                </div>
                <input
                  type="text"
                  value={newUsername}
                  onChange={(e) => { setNewUsername(e.target.value); setUsernameError(''); setUsernameSuccess(false); }}
                  placeholder="New username"
                  className="w-full rounded-lg border border-[var(--slate-700)] bg-[var(--slate-900)] px-3 py-2 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none"
                />
                {usernameError && <p className="text-xs text-red-400">{usernameError}</p>}
                {usernameSuccess && <p className="text-xs text-green-400">Username updated!</p>}
                <button
                  type="submit"
                  disabled={savingUsername || !newUsername.trim() || newUsername.trim() === currentUsername}
                  className="rounded-lg bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
                >
                  {savingUsername ? 'Saving…' : 'Save'}
                </button>
              </form>

              {/* Change Password */}
              <button
                type="button"
                onClick={onChangePassword}
                className="flex-1 rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)]/50 hover:bg-[var(--slate-800)]/50 px-4 py-3.5 text-left transition group"
              >
                <p className="text-sm font-semibold text-[var(--slate-200)] group-hover:text-[var(--slate-100)]">
                  Change Password
                </p>
                <p className="text-xs text-[var(--slate-500)] mt-1">Update your account security</p>
              </button>
            </div>

            <button
              type="button"
              onClick={onLogout}
              className="inline-flex items-center rounded-lg border border-red-400/40 bg-[var(--slate-850)] px-3 py-2 text-xs font-semibold text-red-300 hover:border-red-400/70 hover:text-red-200"
            >
              Log out
            </button>
          </div>
        ) : activeSection === 'kb' ? (
          <RAGManagement onBack={() => setActiveSection('general')} />
        ) : activeSection === 'apikeys' ? (
          <ApiKeyManagement onProvidersChanged={onProvidersChanged} />
        ) : (
          <AdminManagement />
        )}
      </div>
    </section>
  );
};
