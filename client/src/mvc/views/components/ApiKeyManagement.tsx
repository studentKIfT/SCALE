import { useState, useEffect } from 'react';
import { apiKeysApi, type ApiKeyEntry } from '../../../api/apiKeysApi';
import { ConfirmModal } from '../../../components/common/ConfirmModal';

const PROVIDER_ICONS: Record<string, string> = {
  openai: 'O',
  anthropic: 'A',
  gemini: 'G',
  perplexity: 'P',
};

type AddKeyModalProps = {
  initial?: ApiKeyEntry;
  onSave: (provider: string, apiKey: string) => Promise<void>;
  onClose: () => void;
  saving: boolean;
};

const AddKeyModal = ({ initial, onSave, onClose, saving }: AddKeyModalProps) => {
  const [provider, setProvider] = useState(initial?.provider ?? '');
  const [apiKey, setApiKey] = useState('');
  const [showKey, setShowKey] = useState(false);
  const [saveError, setSaveError] = useState('');

  const PROVIDERS = [
    { value: 'openai', label: 'OpenAI' },
    { value: 'anthropic', label: 'Anthropic' },
    { value: 'gemini', label: 'Gemini' },
    { value: 'perplexity', label: 'Perplexity' },
  ];

  const handleSubmit = async () => {
    if (!provider || !apiKey.trim()) return;
    setSaveError('');
    try {
      await onSave(provider, apiKey.trim());
    } catch (err: any) {
      const msg = err?.response?.data?.message || err?.message || 'Failed to save API key.';
      setSaveError(msg);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)] p-6 shadow-2xl">
        <h3 className="mb-5 text-lg font-semibold text-[var(--slate-100)]">
          {initial ? `Update ${initial.label} Key` : 'Add API Key'}
        </h3>

        <div className="space-y-4">
          {/* Provider select */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[var(--slate-400)]">
              Provider
            </label>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
              disabled={!!initial}
              className="w-full rounded-lg border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 py-2 text-sm text-[var(--slate-200)] disabled:opacity-60"
            >
              <option value="">Select provider…</option>
              {PROVIDERS.map((p) => (
                <option key={p.value} value={p.value}>
                  {p.label}
                </option>
              ))}
            </select>
          </div>

          {/* API key input */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-[var(--slate-400)]">
              API Key
            </label>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="Paste your API key here…"
                className="w-full rounded-lg border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 py-2 pr-10 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:outline-none focus:border-[var(--violet-500)]"
              />
              <button
                type="button"
                onClick={() => setShowKey((v) => !v)}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-[var(--slate-500)] hover:text-[var(--slate-300)]"
                tabIndex={-1}
              >
                {showKey ? (
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 4.411m0 0L21 21" />
                  </svg>
                ) : (
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                  </svg>
                )}
              </button>
            </div>
          </div>
        </div>

        {saveError && (
          <p className="mt-4 text-xs text-red-400">{saveError}</p>
        )}

        <div className="mt-4 flex justify-end gap-3">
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
            disabled={!provider || !apiKey.trim() || saving}
            className="rounded-lg bg-gradient-to-br from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
          >
            {saving ? 'Saving…' : 'Save Key'}
          </button>
        </div>
      </div>
    </div>
  );
};

export const ApiKeyManagement = ({ onProvidersChanged }: { onProvidersChanged?: () => void }) => {
  const [keys, setKeys] = useState<ApiKeyEntry[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editEntry, setEditEntry] = useState<ApiKeyEntry | undefined>(undefined);
  const [deleteTarget, setDeleteTarget] = useState<string[] | null>(null);

  useEffect(() => {
    load();
  }, []);

  const load = async () => {
    try {
      setLoading(true);
      setError('');
      const res = await apiKeysApi.listKeys();
      setKeys(res.api_keys);
    } catch {
      setError('Failed to load API keys.');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async (provider: string, apiKey: string) => {
    setSaving(true);
    try {
      const updated = await apiKeysApi.setKey(provider, apiKey);
      setKeys((prev) => prev.map((k) => (k.provider === updated.provider ? updated : k)));
      setShowModal(false);
      setEditEntry(undefined);
      onProvidersChanged?.();
    } catch (err) {
      throw err; // let the modal display the error inline
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (providers: string[]) => {
    try {
      setLoading(true);
      setError('');
      if (providers.length === 1) {
        await apiKeysApi.deleteKey(providers[0]);
      } else {
        await apiKeysApi.deleteKeys(providers);
      }
      setSelected(new Set());
      await load();
      onProvidersChanged?.();
    } catch (err: any) {
      const serverMsg = err?.response?.data?.message || err?.response?.data?.error || err?.message;
      setError(serverMsg ? `Delete failed: ${serverMsg}` : 'Failed to delete API key(s).');
    } finally {
      setDeleteTarget(null);
      setLoading(false);
    }
  };

  const toggleSelect = (provider: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      next.has(provider) ? next.delete(provider) : next.add(provider);
      return next;
    });
  };

  const toggleAll = () => {
    if (selected.size === configuredKeys.length) {
      setSelected(new Set());
    } else {
      setSelected(new Set(configuredKeys.map((k) => k.provider)));
    }
  };

  const configuredKeys = keys.filter((k) => k.has_key);
  const configuredCount = configuredKeys.length;

  return (
    <div className="flex min-h-0 flex-1 flex-col overflow-hidden p-6">
      {/* Header */}
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-[var(--slate-100)]">API Key Management</h2>
          <p className="text-sm text-[var(--slate-400)]">
            {configuredCount} of {keys.length} providers configured
          </p>
        </div>

        <div className="flex items-center gap-3">
          {selected.size > 0 && (
            <button
              type="button"
              onClick={() => setDeleteTarget(Array.from(selected))}
              disabled={loading}
              className="rounded-xl border border-red-500/50 bg-red-500/10 px-4 py-2 text-sm font-semibold text-red-400 hover:bg-red-500/20 disabled:opacity-50"
            >
              Delete Selected ({selected.size})
            </button>
          )}
          <button
            type="button"
            onClick={() => { setEditEntry(undefined); setShowModal(true); }}
            className="rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-sm font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)]"
          >
            + Add Key
          </button>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="mb-4 rounded-lg border border-red-500/50 bg-red-500/10 px-4 py-3 text-sm text-red-400">
          {error}
        </div>
      )}

      {/* Table */}
      <div className="flex-1 overflow-x-auto rounded-xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60">
        {loading && keys.length === 0 ? (
          <div className="flex h-48 items-center justify-center text-[var(--slate-400)]">
            Loading…
          </div>
        ) : configuredKeys.length === 0 ? (
          <div className="flex h-48 flex-col items-center justify-center text-[var(--slate-400)]">
            <svg className="mb-3 h-10 w-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 7a2 2 0 012 2m4 0a6 6 0 01-7.743 5.743L11 17H9v2H7v2H4a1 1 0 01-1-1v-2.586a1 1 0 01.293-.707l5.964-5.964A6 6 0 1121 9z" />
            </svg>
            <p className="text-sm">No API keys configured</p>
            <p className="mt-1 text-xs text-[var(--slate-500)]">Click "+ Add Key" to get started</p>
          </div>
        ) : (
          <table className="w-full">
            <thead className="border-b border-[var(--slate-700)] bg-[var(--slate-850)]">
              <tr>
                <th className="w-12 px-4 py-3 text-left">
                  <input
                    type="checkbox"
                    checked={selected.size === configuredKeys.length && configuredKeys.length > 0}
                    onChange={toggleAll}
                    className="h-4 w-4 rounded border-[var(--slate-600)] bg-[var(--slate-800)] text-[var(--violet-500)]"
                  />
                </th>
                <th className="px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Provider</th>
                <th className="px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Key Preview</th>
                <th className="w-28 px-4 py-3 text-left text-xs font-semibold text-[var(--slate-300)]">Actions</th>
              </tr>
            </thead>
            <tbody>
              {configuredKeys.map((entry) => (
                <tr
                  key={entry.provider}
                  className="border-b border-[var(--slate-800)] hover:bg-[var(--slate-850)]/50"
                >
                  <td className="px-4 py-3">
                    <input
                      type="checkbox"
                      checked={selected.has(entry.provider)}
                      onChange={() => toggleSelect(entry.provider)}
                      className="h-4 w-4 rounded border-[var(--slate-600)] bg-[var(--slate-800)] text-[var(--violet-500)]"
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--slate-800)] text-xs font-bold text-[var(--violet-400)]">
                        {PROVIDER_ICONS[entry.provider] ?? '?'}
                      </span>
                      <span className="text-sm font-semibold text-[var(--slate-200)]">{entry.label}</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono text-sm text-[var(--slate-400)]">
                    {entry.key_preview}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        title="Edit key"
                        onClick={() => { setEditEntry(entry); setShowModal(true); }}
                        className="rounded p-1.5 text-[var(--slate-400)] hover:bg-[var(--violet-500)]/10 hover:text-[var(--violet-400)]"
                      >
                        <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536M9 11l6-6 3 3-6 6H9v-3z" />
                        </svg>
                      </button>
                      <button
                        type="button"
                        title="Delete key"
                        onClick={() => setDeleteTarget([entry.provider])}
                        className="rounded p-1.5 text-[var(--slate-400)] hover:bg-red-500/10 hover:text-red-400"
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

      {/* Add/Edit modal */}
      {showModal && (
        <AddKeyModal
          initial={editEntry}
          onSave={handleSave}
          onClose={() => { setShowModal(false); setEditEntry(undefined); }}
          saving={saving}
        />
      )}

      {/* Delete confirmation */}
      {deleteTarget && (
        <ConfirmModal
          title="Delete API Key?"
          message={`Remove the key for ${deleteTarget.join(', ')}? The key will be cleared from .env and the provider will stop working until a new key is added.`}
          confirmText="Delete"
          cancelText="Cancel"
          onConfirm={() => handleDelete(deleteTarget)}
          onCancel={() => setDeleteTarget(null)}
          isDestructive
        />
      )}
    </div>
  );
};
