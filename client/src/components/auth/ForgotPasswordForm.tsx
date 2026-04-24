import { useState, type FormEvent } from 'react';
import { authService } from '../../services/authService';
import { ResetPasswordForm } from './ResetPasswordForm';

type ForgotPasswordFormProps = {
  onSwitchToLogin: () => void;
  onPasswordResetSuccess?: () => void;
};

export const ForgotPasswordForm = ({ onSwitchToLogin, onPasswordResetSuccess }: ForgotPasswordFormProps) => {
  const [login, setLogin] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [step, setStep] = useState<'request' | 'reset'>('request');
  const [resetEmail, setResetEmail] = useState('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!login) return;

    try {
      setLoading(true);
      setError('');
      await authService.resetPassword(login);
      setResetEmail(login);
      setStep('reset');
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to send reset email';
      setError(errorMsg);
      console.error('Reset password request error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (step === 'reset') {
    return (
      <ResetPasswordForm
        email={resetEmail}
        onSwitchToLogin={onSwitchToLogin}
        onPasswordReset={() => {
          onPasswordResetSuccess?.();
          onSwitchToLogin();
        }}
      />
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-atmosphere px-6 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[var(--violet-500)]/40 bg-[var(--slate-900)] text-2xl font-bold text-[var(--violet-300)]">
            S
          </div>
          <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">Forgot Password?</h1>
          <p className="text-sm text-[var(--slate-400)]">
            Enter your email address and we'll send you a link to reset your password
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
          <form onSubmit={handleSubmit} className="space-y-5">
            {error && (
              <div className="rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="login"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Email Address or Username
              </label>
              <input
                id="login"
                type="text"
                value={login}
                onChange={(e) => setLogin(e.target.value)}
                placeholder="your@email.com"
                required
                className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              {loading ? 'Sending Reset Email...' : 'Send Reset Link'}
            </button>

            <button
              type="button"
              onClick={onSwitchToLogin}
              className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 text-sm font-semibold text-[var(--slate-200)] hover:bg-[var(--slate-800)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)]"
            >
              Back to Sign In
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
