import { useEffect, useState } from 'react';
import { useWorkspaceController } from '../controllers/useWorkspaceController';
import { Sidebar } from './components/Sidebar';
import { TopBar } from './components/TopBar';
import { WorkspaceHero } from './components/WorkspaceHero';
import { PromptSuggestions } from './components/PromptSuggestions';
import { HomeComposer } from './components/HomeComposer';
import { UserModal } from './components/UserModal';
import { SettingsView } from './components/SettingsView';
import { ChangePasswordForm } from './components/ChangePasswordForm';
import { ChatWindow } from './components/chat/ChatWindow';
import { ConfirmModal } from '../../components/common/ConfirmModal';
import { authService } from '../../services/authService';
import type { UserProfile } from '../../services/authService';

type WorkspaceViewProps = {
  onLogout?: () => void;
  isGuest?: boolean;
  onSwitchToAuth?: () => void;
};

export const WorkspaceView = ({ onLogout, isGuest = false, onSwitchToAuth }: WorkspaceViewProps) => {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const [isUserModalOpen, setIsUserModalOpen] = useState(false);
  const [isImageViewerOpen, setIsImageViewerOpen] = useState(false);
  const [chatToDelete, setChatToDelete] = useState<string | null>(null);
  const [showChangePassword, setShowChangePassword] = useState(false);
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null);
  const {
    data,
    chats,
    activeChat,
    activeChatMessages,
    viewMode,
    selectChat,
    startNewChat,
    openSettings,
    closeSettings,
    createChatFromPrompt,
    sendMessage,
    deleteChat,
    loadMoreMessages,
    hasMoreMessages,
    models,
    selectedModel,
    setSelectedModel,
    ollamaModels,
    selectedOllamaModel,
    setSelectedOllamaModel,
    error,
    retryLastRequest,
    canRetry,
    isGenerating,
    stopGenerating,
    refreshProviders,
  } = useWorkspaceController();

  const isSettingsMode = viewMode === 'settings' || showChangePassword;

  // Load current user information (only for authenticated users)
  useEffect(() => {
    if (isGuest) return;

    const loadUser = async () => {
      const MAX_RETRIES = 3;
      const RETRY_DELAY_MS = 2000;

      for (let attempt = 1; attempt <= MAX_RETRIES; attempt++) {
        try {
          const user = await authService.getCurrentUser();
          setCurrentUser(user);
          return;
        } catch (error) {
          if (attempt < MAX_RETRIES) {
            await new Promise((resolve) => setTimeout(resolve, RETRY_DELAY_MS));
          } else {
            // All retries exhausted — fall back for demo tokens
            const token = authService.getToken();
            if (token?.includes('demo_token')) {
              setCurrentUser({
                id: 'user',
                username: 'User',
                email: 'user@example.com',
                role: 'user',
                created_at: new Date().toISOString(),
                preferences: {
                  theme: 'dark',
                  llm_model: 'gpt-4',
                  settings_json: {},
                  updated_at: new Date().toISOString(),
                },
              });
            } else {
              console.error('Failed to load user after retries:', error);
            }
          }
        }
      }
    };
    loadUser();
  }, [isGuest]);

  const promptSuggestions = [
    'Design a basic voltage divider circuit',
    'Create a BJT transistor amplifier',
    'Generate a SPICE model for LED circuit',
    'Build a simple RC oscillator',
  ];

  // Set dark theme on mount

  const handleSelectChat = (id: string) => {
    selectChat(id);
    if (window.matchMedia('(max-width: 767px)').matches) {
      setIsSidebarOpen(false);
    }
  };

  const handleNewChat = () => {
    startNewChat();
    if (window.matchMedia('(max-width: 767px)').matches) {
      setIsSidebarOpen(false);
    }
  };

  const handleDeleteChat = (id: string) => {
    setChatToDelete(id);
  };

  const confirmDeleteChat = () => {
    if (chatToDelete) {
      deleteChat(chatToDelete);
      setChatToDelete(null);
    }
  };

  const cancelDeleteChat = () => {
    setChatToDelete(null);
  };

  const handleOpenSettings = () => {
    setIsUserModalOpen(false);
    openSettings();
  };

  const handleOpenChangePassword = () => {
    setShowChangePassword(true);
  };

  const handleCloseChangePassword = () => {
    setShowChangePassword(false);
  };

  const handleChangePasswordSubmit = async (newPassword: string) => {
    try {
      await authService.updateProfile({ password: newPassword });
      setShowChangePassword(false);
    } catch (error) {
      console.error('Failed to change password:', error);
      throw error;
    }
  };

  const handleChangeUsername = async (username: string) => {
    await authService.updateProfile({ username });
    // Refresh currentUser so the new username shows everywhere
    try {
      const updated = await authService.getCurrentUser();
      setCurrentUser(updated);
    } catch {
      // non-critical
    }
  };

  const handleLogout = () => {
    setIsUserModalOpen(false);
    if (onLogout) {
      onLogout();
    }
  };

  const userEmail = `${data.start_data.owner.toLowerCase().replace(/\s+/g, '')}`;

  return (
    <div className="bg-atmosphere h-screen animate-fade overflow-hidden text-[var(--slate-200)]">
      <div className="flex h-full">
        <div
          className={`fixed inset-y-0 left-0 z-40 w-20 transform ${isSettingsMode ? 'transition-all duration-0' : 'transition-all duration-300'} md:static md:inset-auto md:z-auto md:overflow-hidden ${
            isSidebarOpen ? 'translate-x-0 w-[260px] md:w-[280px] lg:w-[320px]' : 'translate-x-0'
          } ${isImageViewerOpen ? 'hidden' : ''} ${isSettingsMode ? 'opacity-0 pointer-events-none bg-[var(--slate-900)]' : ''}`}
        >
          <Sidebar
            chats={chats}
            activeChatId={activeChat?.session_id ?? null}
            onSelectChat={handleSelectChat}
            onNewChat={handleNewChat}
            onDeleteChat={handleDeleteChat}
            onToggleSidebar={() => setIsSidebarOpen((prev) => !prev)}
            isOpen={isSidebarOpen}
            showNewChat
          />
        </div>

        {isSidebarOpen ? (
          <button
            type="button"
            aria-label="Close sidebar"
            onClick={() => setIsSidebarOpen(false)}
            className="fixed inset-0 z-30 bg-black/40 md:hidden"
          />
        ) : null}

        <div className="relative z-0 flex min-h-0 flex-1 flex-col">
          <TopBar
            project={data.start_data}
            onUserClick={() => setIsUserModalOpen(true)}
            isGuest={isGuest}
            onSignIn={onSwitchToAuth}
            userName={currentUser?.username || 'User'}
          />

          {showChangePassword ? (
            <ChangePasswordForm
              onBack={handleCloseChangePassword}
              onSubmit={handleChangePasswordSubmit}
            />
          ) : viewMode === 'settings' ? (
            <SettingsView
              onBack={closeSettings}
              onChangePassword={handleOpenChangePassword}
              onChangeUsername={handleChangeUsername}
              onLogout={handleLogout}
              userRole={currentUser?.role}
              currentUsername={currentUser?.username}
              onProvidersChanged={refreshProviders}
            />
          ) : viewMode === 'chat' && activeChat ? (
            <div className="w-[80%] mx-auto flex min-h-0 flex-1">
              <ChatWindow
                chat={activeChat}
                messages={activeChatMessages}
                onSend={sendMessage}
                models={models}
                selectedModel={selectedModel}
                onSelectModel={setSelectedModel}
                ollamaModels={ollamaModels}
                selectedOllamaModel={selectedOllamaModel}
                onSelectOllamaModel={setSelectedOllamaModel}
                errorMessage={error}
                onRetry={retryLastRequest}
                canRetry={canRetry}
                isGenerating={isGenerating}
                onStop={stopGenerating}
                onLoadMore={loadMoreMessages}
                hasMore={hasMoreMessages}
                onImageOpen={() => setIsImageViewerOpen(true)}
                onImageClose={() => setIsImageViewerOpen(false)}
              />
            </div>
          ) : (
            <div className="w-[80%] mx-auto flex min-h-0 flex-1 flex-col">
              <main className="flex flex-1 flex-col items-center justify-center px-6">
                <WorkspaceHero
                  title="SPICE Circuit Generator"
                  description="Transform natural language into SPICE code and generate electronic circuit schematics."
                />
                <PromptSuggestions
                  prompts={promptSuggestions}
                  onSelect={createChatFromPrompt}
                />
              </main>
              <HomeComposer
                onSubmit={createChatFromPrompt}
                models={models}
                selectedModel={selectedModel}
                onSelectModel={setSelectedModel}
                ollamaModels={ollamaModels}
                selectedOllamaModel={selectedOllamaModel}
                onSelectOllamaModel={setSelectedOllamaModel}
              />
            </div>
          )}
        </div>
      </div>

      {isUserModalOpen ? (
        <UserModal
          name={currentUser?.username || data.start_data.owner}
          email={currentUser?.email || userEmail}
          onClose={() => setIsUserModalOpen(false)}
          onOpenSettings={handleOpenSettings}
          onLogout={handleLogout}
        />
      ) : null}

      {chatToDelete ? (
        <ConfirmModal
          title="Delete Chat?"
          message="Are you sure you want to delete this chat? This action cannot be undone."
          confirmText="Delete"
          cancelText="Cancel"
          isDestructive
          onConfirm={confirmDeleteChat}
          onCancel={cancelDeleteChat}
        />
      ) : null}
    </div>
  );
};
