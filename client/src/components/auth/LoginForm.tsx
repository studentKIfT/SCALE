import { useState, type FormEvent } from 'react';
import { authService } from '../../services/authService';

type LoginFormProps = {
  onSwitchToRegister: () => void;
  onSwitchToForgotPassword: () => void;
  onLoginSuccess: () => void;
  onSwitchToVerification?: (email: string) => void;
  registrationSuccess?: boolean;
  onDismissRegistrationSuccess?: () => void;
  passwordResetSuccess?: boolean;
  onDismissPasswordResetSuccess?: () => void;
};

export const LoginForm = ({
  onSwitchToRegister,
  onSwitchToForgotPassword,
  onLoginSuccess,
  onSwitchToVerification,
  registrationSuccess = false,
  onDismissRegistrationSuccess,
  passwordResetSuccess = false,
  onDismissPasswordResetSuccess,
}: LoginFormProps) => {
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!login || !password) return;

    try {
      setLoading(true);
      setError(null);
      
      // If this is a registration login, claim guest chats first
      if (registrationSuccess) {
        try {
          await authService.claimGuestChats();
        } catch (err) {
          // Log error but don't block login
          console.error('Failed to claim guest chats:', err);
        }
      }
      
      // Login will also clear guest session
      await authService.login(login, password);
      onLoginSuccess();
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Login failed';
      if (errorMsg.startsWith('NOT_ACTIVATED:') && onSwitchToVerification) {
        onSwitchToVerification(errorMsg.slice('NOT_ACTIVATED:'.length));
        return;
      }
      setError(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-atmosphere px-6 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[var(--violet-500)]/40 bg-[var(--slate-900)] text-2xl font-bold text-[var(--violet-300)]">
            S
          </div>
          <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">Welcome Back</h1>
          <p className="text-sm text-[var(--slate-400)]">
            Sign in to your SCALE account
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
          {registrationSuccess && (
            <div className="mb-6 rounded-lg border border-green-500/50 bg-green-500/10 px-4 py-3 text-sm text-green-400 flex items-start justify-between gap-3">
              <div className="flex items-start gap-3 flex-1">
                <span className="text-lg mt-px">✓</span>
                <div>
                  <p className="font-semibold">Registration Successful!</p>
                  <p className="text-xs text-green-300/80 mt-1">Now you can use your credentials to sign in</p>
                </div>
              </div>
              <button
                type="button"
                onClick={onDismissRegistrationSuccess}
                className="text-green-400/60 hover:text-green-400 mt-px"
              >
                ✕
              </button>
            </div>
          )}
          {passwordResetSuccess && (
            <div className="mb-6 rounded-lg border border-green-500/50 bg-green-500/10 px-4 py-3 text-sm text-green-400 flex items-start justify-between gap-3">
              <div className="flex items-start gap-3 flex-1">
                <span className="text-lg mt-px">✓</span>
                <div>
                  <p className="font-semibold">Password Reset Successful!</p>
                  <p className="text-xs text-green-300/80 mt-1">Your password has been changed. Please sign in with your new password</p>
                </div>
              </div>
              <button
                type="button"
                onClick={onDismissPasswordResetSuccess}
                className="text-green-400/60 hover:text-green-400 mt-px"
              >
                ✕
              </button>
            </div>
          )}
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label
                htmlFor="login"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Email or Username
              </label>
              <input
                id="login"
                type="text"
                value={login}
                onChange={(e) => setLogin(e.target.value)}
                placeholder="your@email.com or username"
                required
                className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
              />
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 pr-14 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  className="absolute right-2 top-1/2 -translate-y-1/2 flex h-9 w-9 items-center justify-center text-[var(--slate-400)] hover:text-[var(--slate-200)]"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? (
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

            {error && (
              <div className="rounded-xl bg-red-500/10 p-3 text-sm text-red-400 border border-red-500/20">
                {error}
              </div>
            )}

            <div className="flex items-center justify-end text-sm">
              <button
                type="button"
                onClick={onSwitchToForgotPassword}
                className="font-semibold text-[var(--violet-400)] hover:text-[var(--violet-300)]"
              >
                Forgot password?
              </button>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-[var(--slate-400)]">
            Don't have an account?{' '}
            <button
              type="button"
              onClick={onSwitchToRegister}
              className="font-semibold text-[var(--violet-400)] hover:text-[var(--violet-300)]"
            >
              Sign up
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
