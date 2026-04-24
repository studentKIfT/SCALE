import { useState, useEffect } from 'react';
import { WorkspaceView } from './mvc/views/WorkspaceView';
import { AuthView } from './components/auth/AuthView';
import { authService } from './services/authService';

const App = () => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isGuest, setIsGuest] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    // Check if demo mode is enabled or user is authenticated
    const isDemoMode = localStorage.getItem('demo-mode') === 'true' || 
                       new URLSearchParams(window.location.search).has('demo');
    const authenticated = authService.isAuthenticated();
    
    if (isDemoMode) {
      // In demo mode, set a temporary token
      if (!authenticated) {
        authService.setToken(`demo_token_${Date.now()}`);
        console.log('[Demo Mode] Enabled - using demo token');
      }
      setIsAuthenticated(true);
      setIsGuest(false);
    } else if (authenticated) {
      setIsAuthenticated(true);
      setIsGuest(false);
    } else {
      // Allow guest access - no authentication required
      setIsAuthenticated(false);
      setIsGuest(true);
    }
    setIsLoading(false);
  }, []);

  const handleAuthenticated = () => {
    setIsAuthenticated(true);
    setIsGuest(false);
  };

  const handleLogout = async () => {
    try {
      await authService.logout();
    } catch (error) {
      console.error('[App] Logout error:', error);
    } finally {
      // Clear all local state
      setIsAuthenticated(false);
      setIsGuest(true);
      // Reload page to clear all React state including chats
      window.location.reload();
    }
  };

  const handleSwitchToAuth = () => {
    setIsGuest(false);
  };

  const handleReturnToGuest = () => {
    setIsAuthenticated(false);
    setIsGuest(true);
  };

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center bg-atmosphere">
        <div className="flex flex-col items-center gap-4">
          <div className="h-12 w-12 animate-spin rounded-full border-4 border-[var(--slate-700)] border-t-[var(--violet-500)]"></div>
          <p className="text-sm text-[var(--slate-400)]">Loading...</p>
        </div>
      </div>
    );
  }

  if (isGuest) {
    return <WorkspaceView onLogout={handleLogout} isGuest={true} onSwitchToAuth={handleSwitchToAuth} />;
  }

  if (!isAuthenticated) {
    return <AuthView onAuthenticated={handleAuthenticated} onReturnToGuest={handleReturnToGuest} />;
  }

  return <WorkspaceView onLogout={handleLogout} isGuest={false} />;
};

export default App;