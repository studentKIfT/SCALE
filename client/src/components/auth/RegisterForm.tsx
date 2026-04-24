import { useState, type FormEvent } from 'react';
import { authService } from '../../services/authService';
import { ConfirmationForm } from './ConfirmationForm';

type PasswordRequirementProps = {
  met: boolean;
  text: string;
};

const PasswordRequirement = ({ met, text }: PasswordRequirementProps) => (
  <div className={`flex items-center gap-2 ${met ? 'text-teal-400' : 'text-slate-500'}`}>
    <span className={`h-4 w-4 flex items-center justify-center rounded text-xs font-bold ${
      met ? 'bg-teal-500/20 border border-teal-500' : 'bg-slate-700/20 border border-slate-600'
    }`}>
      {met ? '✓' : '○'}
    </span>
    <span>{text}</span>
  </div>
);

type RegisterFormProps = {
  onSwitchToLogin: () => void;
  onSwitchToForgotPassword: () => void;
  onRegisterSuccess: () => void;
};

export const RegisterForm = ({ onSwitchToLogin, onSwitchToForgotPassword, onRegisterSuccess }: RegisterFormProps) => {
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [registrationStep, setRegistrationStep] = useState<'form' | 'confirmation'>('form');
  const [registrationStatus, setRegistrationStatus] = useState<'pending' | 'success' | 'error'>('pending');
  const [confirmationToken, setConfirmationToken] = useState('');
  const isAlreadyTaken = /already taken/i.test(error);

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

    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    const passwordError = validatePassword(password);
    if (passwordError) {
      setError(passwordError);
      return;
    }

    if (!username || !email || !password) {
      setError('All fields are required');
      return;
    }

    try {
      setLoading(true);
      const response = await authService.register(username, email, password);
      
      // Show confirmation form - user will enter token from email
      sessionStorage.setItem('registrationEmail', email);
      setConfirmationToken(response.confirmationToken || '');
      setRegistrationStatus('success');
      setRegistrationStep('confirmation');
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Registration failed';
      setError(errorMsg);
      setRegistrationStatus('error');
    } finally {
      setLoading(false);
    }
  };

  if (registrationStep === 'confirmation') {
    return (
      <ConfirmationForm
        confirmationToken={confirmationToken}
        email={email}
        onConfirmationSuccess={onRegisterSuccess}
        onSwitchToLogin={onSwitchToLogin}
        registrationStatus={registrationStatus}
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
          <h1 className="mb-2 text-3xl font-bold text-[var(--slate-100)]">Create Account</h1>
          <p className="text-sm text-[var(--slate-400)]">
            Sign up for SCALE and start designing circuits
          </p>
        </div>

        <div className="rounded-2xl border border-[var(--slate-700)] bg-[var(--slate-900)]/60 p-8 shadow-soft">
          <form onSubmit={handleSubmit} className="space-y-5">
            {error ? (
              <div className="rounded-lg border border-[var(--red-500)]/50 bg-[var(--red-500)]/10 px-4 py-3 text-sm text-[var(--red-400)]">
                <p>{error}</p>
                {isAlreadyTaken ? (
                  <button
                    type="button"
                    onClick={onSwitchToForgotPassword}
                    className="mt-2 text-xs font-semibold text-[var(--violet-300)] hover:text-[var(--violet-200)]"
                  >
                    Forgot password? Recover access
                  </button>
                ) : null}
              </div>
            ) : null}

            <div>
              <label
                htmlFor="username"
                className="mb-2 block text-sm font-semibold text-[var(--slate-200)]"
              >
                Full Name
              </label>
              <input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="John Doe"
                required
                className="w-full rounded-xl border border-[var(--slate-700)] bg-[var(--slate-850)] px-4 py-3 text-sm text-[var(--slate-200)] placeholder:text-[var(--slate-600)] focus:border-[var(--violet-500)] focus:outline-none focus:ring-1 focus:ring-[var(--violet-500)]"
              />
            </div>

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
                onChange={(e) => setEmail(e.target.value)}
                placeholder="your@email.com"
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
                  minLength={8}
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
              <div className="mt-2 space-y-1 text-xs">
                <PasswordRequirement
                  met={password.length >= 8}
                  text="At least 8 characters"
                />
                <PasswordRequirement
                  met={/[A-Z]/.test(password)}
                  text="One uppercase letter (A-Z)"
                />
                <PasswordRequirement
                  met={/[a-z]/.test(password)}
                  text="One lowercase letter (a-z)"
                />
                <PasswordRequirement
                  met={/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(password)}
                  text="One special character (!@#$%^&*...)"
                />
              </div>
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

            <div className="flex items-start gap-2 text-sm">
              <input
                type="checkbox"
                required
                className="mt-0.5 h-4 w-4 rounded border-[var(--slate-600)] bg-[var(--slate-800)] text-[var(--violet-500)] focus:ring-[var(--violet-500)]"
              />
              <label className="text-[var(--slate-300)]">
                I agree to the{' '}
                <a href="#" className="font-semibold text-[var(--violet-400)] hover:text-[var(--violet-300)]">
                  Terms of Service
                </a>{' '}
                and{' '}
                <a href="#" className="font-semibold text-[var(--violet-400)] hover:text-[var(--violet-300)]">
                  Privacy Policy
                </a>
              </label>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-3 text-sm font-semibold text-white shadow-soft hover:from-[var(--violet-600)] hover:to-[var(--violet-500)] focus:outline-none focus:ring-2 focus:ring-[var(--violet-500)] focus:ring-offset-2 focus:ring-offset-[var(--slate-900)] disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-[var(--slate-400)]">
            Already have an account?{' '}
            <button
              type="button"
              onClick={onSwitchToLogin}
              className="font-semibold text-[var(--violet-400)] hover:text-[var(--violet-300)]"
            >
              Sign in
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
