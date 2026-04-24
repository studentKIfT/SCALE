import { useState, type FormEvent } from 'react';

type PasswordRequirementProps = {
  met: boolean;
  text: string;
};

const PasswordRequirement = ({ met, text }: PasswordRequirementProps) => (
  <div className={`flex items-center gap-2 text-xs ${met ? 'text-teal-400' : 'text-slate-500'}`}>
    <span className={`h-4 w-4 flex items-center justify-center rounded text-xs font-bold ${
      met ? 'bg-teal-500/20 border border-teal-500' : 'bg-slate-700/20 border border-slate-600'
    }`}>
      {met ? '✓' : '○'}
    </span>
    <span>{text}</span>
  </div>
);

type ChangePasswordFormProps = {
  onBack: () => void;
  onSubmit: (newPassword: string) => Promise<void>;
};

export const ChangePasswordForm = ({ onBack, onSubmit }: ChangePasswordFormProps) => {
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const validatePassword = (pwd: string): string | null => {
    if (pwd.length < 8) {
      return 'Password must be at least 8 characters';
    }
    if (!/[A-Z]/.test(pwd)) {
      return 'Password must contain at least one uppercase letter';
    }
    if (!/[a-z]/.test(pwd)) {
      return 'Password must contain at least one lowercase letter';
    }
    if (!/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(pwd)) {
      return 'Password must contain at least one special character (!@#$%^&*...)';
    }
    return null;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    const passwordError = validatePassword(newPassword);
    if (passwordError) {
      setError(passwordError);
      return;
    }

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    setIsLoading(true);
    try {
      await onSubmit(newPassword);
      setSuccess(true);
      setTimeout(() => {
        onBack();
      }, 1500);
    } catch (err) {
      setIsLoading(false);
      const message = err instanceof Error ? err.message : 'Failed to change password';
      setError(message);
    }
  };

  return (
    <section className="flex min-h-0 flex-1 flex-col px-6 py-10">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold text-[var(--slate-100)]">Change Password</h1>
        <button
          type="button"
          onClick={onBack}
          className="rounded-full border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 py-1 text-xs font-semibold text-[var(--slate-200)] hover:bg-[var(--slate-800)]"
        >
          Back
        </button>
      </div>

      <div className="mt-8 max-w-md">
        {success ? (
          <div className="rounded-xl border border-[var(--teal-500)]/50 bg-[var(--teal-500)]/10 px-4 py-3 text-sm text-[var(--teal-400)]">
            Password changed successfully!
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            {error ? (
              <div className="rounded-xl border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                {error}
              </div>
            ) : null}

            <div>
              <label
                htmlFor="newPassword"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                New Password
              </label>
              <div className="relative">
                <input
                  id="newPassword"
                  type={showNewPassword ? 'text' : 'password'}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Enter new password"
                  required
                  minLength={8}
                  className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 pr-14 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
                />
                <button
                  type="button"
                  onClick={() => setShowNewPassword((prev) => !prev)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center text-[var(--slate-400)] hover:text-[var(--slate-200)]"
                  aria-label={showNewPassword ? 'Hide password' : 'Show password'}
                >
                  {showNewPassword ? (
                    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-5 0-9.27-3.11-11-8 1.21-3.42 3.82-6.04 7.06-7.29" />
                      <path d="M1 1l22 22" />
                      <path d="M9.88 9.88a3 3 0 1 0 4.24 4.24" />
                      <path d="M9.08 5.08A10.94 10.94 0 0 1 12 4c5 0 9.27 3.11 11 8-.7 1.98-1.86 3.7-3.36 5.03" />
                    </svg>
                  ) : (
                    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                      <circle cx="12" cy="12" r="3" />
                    </svg>
                  )}
                </button>
              </div>
              <div className="mt-2 space-y-1">
                <PasswordRequirement
                  met={newPassword.length >= 8}
                  text="At least 8 characters"
                />
                <PasswordRequirement
                  met={/[A-Z]/.test(newPassword)}
                  text="One uppercase letter (A-Z)"
                />
                <PasswordRequirement
                  met={/[a-z]/.test(newPassword)}
                  text="One lowercase letter (a-z)"
                />
                <PasswordRequirement
                  met={/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(newPassword)}
                  text="One special character (!@#$%^&*...)"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="confirmPassword"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Confirm New Password
              </label>
              <div className="relative">
                <input
                  id="confirmPassword"
                  type={showConfirmPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirm new password"
                  required
                  minLength={8}
                  className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 pr-14 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
                />
                <button
                  type="button"
                  onClick={() => setShowConfirmPassword((prev) => !prev)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center text-[var(--slate-400)] hover:text-[var(--slate-200)]"
                  aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                >
                  {showConfirmPassword ? (
                    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-5 0-9.27-3.11-11-8 1.21-3.42 3.82-6.04 7.06-7.29" />
                      <path d="M1 1l22 22" />
                      <path d="M9.88 9.88a3 3 0 1 0 4.24 4.24" />
                      <path d="M9.08 5.08A10.94 10.94 0 0 1 12 4c5 0 9.27 3.11 11 8-.7 1.98-1.86 3.7-3.36 5.03" />
                    </svg>
                  ) : (
                    <svg aria-hidden="true" className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                      <circle cx="12" cy="12" r="3" />
                    </svg>
                  )}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? 'Changing Password...' : 'Change Password'}
            </button>
          </form>
        )}
      </div>
    </section>
  );
};
