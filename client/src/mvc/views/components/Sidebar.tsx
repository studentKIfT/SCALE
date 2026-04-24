import type { ChatSession } from '../../models/workspace';

type SidebarProps = {
  chats: ChatSession[];
  activeChatId: string | null;
  onSelectChat: (id: string) => void;
  onNewChat: () => void;
  onDeleteChat: (id: string) => void;
  onToggleSidebar?: () => void;
  isOpen?: boolean;
  showNewChat: boolean;
};

const MAX_PREVIEW_LENGTH = 60;

const getChatPreview = (chat: ChatSession): string => {
  if (!chat.title || chat.title.trim() === '') return 'New conversation';
  return chat.title.length <= MAX_PREVIEW_LENGTH 
    ? chat.title 
    : chat.title.substring(0, MAX_PREVIEW_LENGTH) + '...';
};

const formatChatTime = (dateStr: string): string => {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
};

export const Sidebar = ({ chats, activeChatId, onSelectChat, onNewChat, onDeleteChat, onToggleSidebar, isOpen = true, showNewChat }: SidebarProps) => {
  return (
    <aside className="flex h-full min-h-screen w-full flex-col gap-4 bg-[var(--slate-980)] px-3 py-4 text-[var(--slate-200)]">
      <div className="flex items-center">
        <button
          type="button"
          onClick={onToggleSidebar}
          className="flex h-12 min-h-12 w-12 items-center justify-center rounded-xl bg-[var(--slate-900)]/80 text-[var(--slate-200)] shadow-soft transition-colors hover:bg-[var(--slate-800)]"
          aria-label="Toggle sidebar"
          title="Toggle sidebar"
        >
          <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
      </div>

      {showNewChat ? (
        <button
          type="button"
          onClick={onNewChat}
          className={`mt-2 flex items-center justify-center rounded-xl bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] text-sm font-semibold leading-none text-white shadow-soft transition-all duration-200 ${
            isOpen ? 'h-12 min-h-12 w-[92%] gap-2 px-4' : 'h-12 w-12'
          }`}
          title="New chat"
          aria-label="New chat"
        >
          <span className="text-lg leading-none">+</span>
          <span className={`overflow-hidden whitespace-nowrap leading-none transition-all duration-200 ${
            isOpen ? 'max-w-[200px] opacity-100' : 'max-w-0 opacity-0'
          }`}>
            New Chat
          </span>
        </button>
      ) : null}

      <div className={`flex flex-1 min-h-0 flex-col transition-all duration-200 ${isOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'}`}>
        <div className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--slate-300)]">
          <span>Chat History</span>
        </div>

        <div className="mt-3 flex-1 space-y-2 overflow-y-auto pr-2">
          {chats.map((chat) => {
            const isActive = chat.session_id === activeChatId;
            const preview = getChatPreview(chat);
            const timeStr = formatChatTime(chat.created_at);
            return (
              <div key={chat.session_id} className="group relative">
                <button
                  type="button"
                  onClick={() => onSelectChat(chat.session_id)}
                  className={`flex w-full items-start gap-3 rounded-xl px-3 py-3 text-left transition ${
                    isActive
                      ? 'bg-[var(--slate-850)] border-glow'
                      : 'bg-transparent hover:bg-[var(--slate-900)]'
                  }`}
                >
                  <span className="mt-1 h-3 w-3 flex-shrink-0 rounded-sm border border-[var(--slate-600)]" />
                  <div className="flex-1 overflow-hidden min-w-0 pr-4">
                    <p className="text-sm text-[var(--slate-200)] line-clamp-2" style={{ wordWrap: 'break-word', overflowWrap: 'break-word', wordBreak: 'break-word' }}>{preview}</p>
                    <p className="text-xs text-[var(--slate-400)] mt-1">{timeStr}</p>
                  </div>
                </button>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteChat(chat.session_id);
                  }}
                  className="absolute right-2 top-3 hidden rounded px-2 py-1 text-xs text-[var(--slate-400)] hover:bg-[var(--slate-800)] hover:text-[var(--red-400)] group-hover:block"
                >
                  ×
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </aside>
  );
};
