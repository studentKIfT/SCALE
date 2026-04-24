import { useState, useEffect } from 'react';
import { LoginForm } from './LoginForm';
import { RegisterForm } from './RegisterForm';
import { ForgotPasswordForm } from './ForgotPasswordForm';
import { ConfirmationForm } from './ConfirmationForm';
import { authService } from '../../services/authService';

type AuthMode = 'login' | 'register' | 'forgot-password' | 'confirmation';

type AuthViewProps = {
  onAuthenticated: () => void;
  onReturnToGuest?: () => void;
};

export const AuthView = ({ onAuthenticated, onReturnToGuest }: AuthViewProps) => {
  const [mode, setMode] = useState<AuthMode>('login');
  const [confirmationToken, setConfirmationToken] = useState('');
  const [confirmationEmail, setConfirmationEmail] = useState('');
  const [confirmationStatus, setConfirmationStatus] = useState<'pending' | 'success'>('pending');
  const [registrationSuccess, setRegistrationSuccess] = useState(false);
  const [passwordResetSuccess, setPasswordResetSuccess] = useState(false);

  // Check for email verification token in URL on mount
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get('token');
    if (token) {
      // Show confirmation form with pre-filled token
      setConfirmationToken(token);
      setMode('confirmation');
      // Clean up URL
      window.history.replaceState({}, document.title, window.location.pathname);
    }
  }, []);

  return (
    <div className="relative">
      {onReturnToGuest && mode === 'login' ? (
        <button
          type="button"
          onClick={onReturnToGuest}
          className="fixed right-6 top-6 z-10 rounded-full border border-[var(--slate-700)] bg-[var(--slate-900)]/90 px-4 py-2 text-xs font-semibold text-[var(--slate-200)] shadow-soft hover:bg-[var(--slate-800)]"
        >
          Continue as guest
        </button>
      ) : null}
      {mode === 'login' && (
        <LoginForm
          onSwitchToRegister={() => setMode('register')}
          onSwitchToForgotPassword={() => setMode('forgot-password')}
          onLoginSuccess={() => onAuthenticated()}
          onSwitchToVerification={(email) => {
            setConfirmationEmail(email);
            setConfirmationStatus('success');
            authService.resendVerification(email).catch(() => {});
            setMode('confirmation');
          }}
          registrationSuccess={registrationSuccess}
          onDismissRegistrationSuccess={() => setRegistrationSuccess(false)}
          passwordResetSuccess={passwordResetSuccess}
          onDismissPasswordResetSuccess={() => setPasswordResetSuccess(false)}
        />
      )}
      {mode === 'register' && (
        <RegisterForm
          onSwitchToLogin={() => setMode('login')}
          onSwitchToForgotPassword={() => setMode('forgot-password')}
          onRegisterSuccess={() => onAuthenticated()}
        />
      )}
      {mode === 'forgot-password' && (
        <ForgotPasswordForm
          onSwitchToLogin={() => setMode('login')}
          onPasswordResetSuccess={() => {
            setPasswordResetSuccess(true);
            setMode('login');
          }}
        />
      )}
      {mode === 'confirmation' && (
        <ConfirmationForm
          confirmationToken={confirmationToken}
          email={confirmationEmail}
          registrationStatus={confirmationStatus}
          onConfirmationSuccess={() => {
            setRegistrationSuccess(true);
            setMode('login');
          }}
          onSwitchToLogin={() => setMode('login')}
        />
      )}
    </div>
  );
};
