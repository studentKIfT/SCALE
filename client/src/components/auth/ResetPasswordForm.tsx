import { useMemo, useRef, useState, type ClipboardEvent, type FormEvent, type KeyboardEvent } from 'react';
import { authService } from '../../services/authService';

type ResetPasswordFormProps = {
  email: string;
  onSwitchToLogin: () => void;
  onPasswordReset: () => void;
};

const PasswordRequirement = ({ met, text }: { met: boolean; text: string }) => (
  <div className={`flex items-center gap-2 text-xs ${met ? 'text-teal-400' : 'text-slate-500'}`}>
    <span className={`h-3 w-3 flex items-center justify-center rounded text-[10px] font-bold ${
      met ? 'bg-teal-500/20 border border-teal-500' : 'bg-slate-700/20 border border-slate-600'
    }`}>
      {met ? '✓' : '○'}
    </span>
    <span>{text}</span>
  </div>
);

export const ResetPasswordForm = ({
  email,
  onSwitchToLogin,
  onPasswordReset,
}: ResetPasswordFormProps) => {
  const [codeDigits, setCodeDigits] = useState<string[]>(() => Array(6).fill(''));
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);

  const codeValue = useMemo(() => codeDigits.join(''), [codeDigits]);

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

  const passwordError = validatePassword(newPassword);
  const passwordsMatch = newPassword && confirmPassword && newPassword === confirmPassword;
  const passwordValid = !passwordError && newPassword.length > 0;

  const handleResetPassword = async (e: FormEvent) => {
    e.preventDefault();

    if (!email) {
      setError('Email is missing. Please restart password reset.');
      return;
    }

    if (!/^[0-9]{6}$/.test(codeValue)) {
      setError('Please enter the 6-digit code from your email');
      return;
    }

    if (!passwordValid) {
      setError('Password does not meet requirements');
      return;
    }

    if (!passwordsMatch) {
      setError('Passwords do not match');
      return;
    }

    try {
      setLoading(true);
      setError('');
      await authService.verifyResetToken(email, codeValue, newPassword);
      setSuccess(true);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Failed to reset password';
      setError(errorMsg);
      console.error('Reset password error:', err);
    } finally {
      setLoading(false);
    }
  };

  if (success) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-atmosphere px-6 py-12">
        <div className="w-full max-w-md">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-green-500/40 bg-[var(--slate-900)]">
              <div className="text-3xl">✓</div>
            </div>
            <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">
              Password Reset Successful!
            </h1>
            <p className="text-sm text-[var(--slate-400)]">
              Your password has been successfully changed. You can now sign in with your new password.
            </p>
          </div>

          <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
            <div className="space-y-4 text-center">
              <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-green-500/20">
                <svg
                  className="h-6 w-6 text-green-500"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M5 13l4 4L19 7"
                  />
                </svg>
              </div>
              <p className="text-sm text-[var(--slate-300)]">
                You're all set! Ready to explore SCALE?
              </p>
              <button
                onClick={onPasswordReset}
                className="w-full rounded-xl bg-gradient-to-r from-green-500 to-green-400 px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-green-600 hover:to-green-500 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2 focus:ring-offset-[var(--slate-900)]"
              >
                Go to App
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const handleDigitChange = (index: number, value: string) => {
    // Allow empty or single digit
    const newValue = value.slice(-1);
    
    // Only accept digits
    if (newValue && !/^[0-9]$/.test(newValue)) {
      return;
    }

    setCodeDigits((prev) => {
      const next = [...prev];
      next[index] = newValue;
      return next;
    });

    // Auto-advance to next field
    if (newValue && index < 5) {
      setTimeout(() => {
        inputRefs.current[index + 1]?.focus();
      }, 0);
    }
  };

  const handleDigitKeyDown = (index: number, event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Backspace' && !codeDigits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  };

  const handleCodePaste = (event: ClipboardEvent<HTMLInputElement>) => {
    const pasted = event.clipboardData.getData('text').replace(/\s+/g, '');
    if (!/^[0-9]{6}$/.test(pasted)) {
      return;
    }

    const nextDigits = pasted.split('');
    setCodeDigits(nextDigits);
    inputRefs.current[5]?.focus();
    event.preventDefault();
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-atmosphere px-6 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[var(--violet-500)]/40 bg-[var(--slate-900)] text-2xl font-bold text-[var(--violet-300)]">
            S
          </div>
          <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">Reset Your Password</h1>
          <p className="text-sm text-[var(--slate-400)]">
            Enter the 6-digit code from your email and choose a new password
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
          <form onSubmit={handleResetPassword} className="space-y-5">
            {error && (
              <div className="rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                {error}
              </div>
            )}

            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Email Address
              </label>
              <input
                id="email"
                type="email"
                value={email}
                disabled
                className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-800)] px-4 py-3 text-sm text-[var(--slate-500)] cursor-not-allowed"
              />
            </div>

            <div>
              <label
                htmlFor="reset-code-0"
                className="mb-3 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Code
              </label>
              <div className="flex items-center justify-center gap-2 mb-3">
                {codeDigits.map((digit, index) => (
                  <input
                    key={`reset-code-${index}`}
                    id={`reset-code-${index}`}
                    ref={(el) => {
                      inputRefs.current[index] = el;
                    }}
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={1}
                    value={digit}
                    onChange={(event) => handleDigitChange(index, event.target.value)}
                    onKeyDown={(event) => handleDigitKeyDown(index, event)}
                    onPaste={index === 0 ? handleCodePaste : undefined}
                    className="h-14 w-14 rounded-lg border-2 border-[var(--slate-700)] bg-[var(--slate-850)] text-center text-xl font-semibold text-[var(--slate-100)] shadow-soft focus:border-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)]/50 transition-colors"
                  />
                ))}
              </div>
              <p className="mt-2 text-xs text-[var(--slate-500)]">
                We sent a 6-digit code to {email}.
              </p>
            </div>

            <div>
              <label
                htmlFor="password"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                New Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showNewPassword ? 'text' : 'password'}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="••••••••"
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
              {newPassword && (
                <div className="mt-3 space-y-1.5">
                  <PasswordRequirement met={newPassword.length >= 8} text="At least 8 characters" />
                  <PasswordRequirement met={/[A-Z]/.test(newPassword)} text="One uppercase letter" />
                  <PasswordRequirement met={/[a-z]/.test(newPassword)} text="One lowercase letter" />
                  <PasswordRequirement met={/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(newPassword)} text="One special character" />
                </div>
              )}
            </div>
            <div>
              <label
                htmlFor="confirmPassword"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Confirm Password
              </label>
              <div className="relative">
                <input
                  id="confirmPassword"
                  type={showConfirmPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="••••••••"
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
              {confirmPassword && (
                <p className={`mt-2 text-xs ${passwordsMatch ? 'text-teal-400' : 'text-[var(--red-400)]'}`}>
                  {passwordsMatch ? '✓ Passwords match' : '✗ Passwords do not match'}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={loading || codeValue.length !== 6 || !passwordValid || !passwordsMatch}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              {loading ? 'Resetting Password...' : 'Reset Password'}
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
