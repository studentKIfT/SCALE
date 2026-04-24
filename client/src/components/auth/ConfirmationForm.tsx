import { useState, useCallback, useMemo, useRef } from 'react';
import { authService } from '../../services/authService';

type ConfirmationFormProps = {
  confirmationToken: string;
  email: string;
  onConfirmationSuccess: () => void;
  onSwitchToLogin: () => void;
  registrationStatus?: 'pending' | 'success' | 'error';
};

export const ConfirmationForm = ({
  confirmationToken,
  email,
  onConfirmationSuccess,
  onSwitchToLogin,
  registrationStatus = 'pending',
}: ConfirmationFormProps) => {
  void confirmationToken;
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [codeDigits, setCodeDigits] = useState<string[]>(() => Array(6).fill(''));
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);

  const codeValue = useMemo(() => codeDigits.join(''), [codeDigits]);

  const handleConfirmClick = useCallback(async () => {
    try {
      setLoading(true);
      setError('');

      if (!email) {
        setError('Email is missing. Please restart registration.');
        return;
      }

      if (!/^[0-9]{6}$/.test(codeValue)) {
        setError('Please enter the 6-digit code from your email');
        return;
      }

      await authService.confirmRegistration(email, codeValue);
      
      setConfirmed(true);
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Confirmation failed';
      setError(errorMsg);
      console.error('Confirmation error:', err);
    } finally {
      setLoading(false);
    }
  }, [codeValue, email]);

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

  const handleDigitKeyDown = (index: number, event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Backspace' && !codeDigits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  };

  const handleCodePaste = (event: React.ClipboardEvent<HTMLInputElement>) => {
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
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl border border-[var(--violet-500)]/40 bg-[var(--slate-900)]">
            <div className="text-3xl">
              {confirmed ? '✓' : registrationStatus === 'success' ? '📧' : '❌'}
            </div>
          </div>
          <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">
            {confirmed ? 'Email Verified' : registrationStatus === 'success' ? 'Verify Your Email' : 'Confirm Your Email'}
          </h1>
          <p className="text-sm text-[var(--slate-400)]">
            {confirmed
              ? 'You can now access the app'
              : registrationStatus === 'success'
              ? 'Enter the 6-digit code from your email'
              : `A confirmation link has been sent to ${email}`}
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
          {registrationStatus === 'success' && !confirmed && (
            <>
              <div className="mb-6">
                <label
                  htmlFor="code-0"
                  className="mb-3 block text-sm font-semibold text-[var(--slate-200)]"
                >
                  Code
                </label>
                <div className="flex items-center justify-center gap-2 mb-3">
                  {codeDigits.map((digit, index) => (
                    <input
                      key={`code-${index}`}
                      id={`code-${index}`}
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

              {error ? (
                <div className="mb-6 rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                  {error}
                </div>
              ) : null}

              <button
                onClick={handleConfirmClick}
                disabled={loading || codeValue.length !== 6}
                className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed transition-all"
              >
                {loading ? 'Verifying...' : 'Verify Email'}
              </button>
            </>
          )}

          {registrationStatus === 'error' && !confirmed && (
            <>
              <div className="mb-6 rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                Registration failed. Please try again.
              </div>

              <button
                onClick={onSwitchToLogin}
                className="w-full rounded-xl border border-[var(--violet-500)] bg-transparent px-4 py-3 text-sm font-semibold text-[var(--violet-400)] hover:bg-[var(--violet-500)]/10 focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)]"
              >
                Back to Login
              </button>
            </>
          )}

          {registrationStatus === 'pending' && !confirmed && (
            <>
              {error ? (
                <div className="mb-6 rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                  {error}
                </div>
              ) : null}
              <div className="rounded-lg border border-[var(--slate-700)] bg-[var(--slate-800)]/50 p-4">
                <p className="text-sm text-[var(--slate-300)]">
                  We are waiting for the verification code email. Please check your inbox and enter the code.
                </p>
              </div>
            </>
          )}

          {confirmed && (
            <div className="text-center">
              <button
                onClick={onConfirmationSuccess}
                className="w-full rounded-xl bg-gradient-to-r from-green-500 to-green-400 px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-green-600 hover:to-green-500 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2 focus:ring-offset-[var(--slate-900)]"
              >
                Go to App
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
