import type { ProjectSummary } from '../../models/workspace';
import { useEffect, useRef, useState } from 'react';
type TopBarProps = {
  project: ProjectSummary;
  onUserClick?: () => void;
  isGuest?: boolean;
  onSignIn?: () => void;
  userName?: string;
};

export const TopBar = ({
  project: _project,
  onUserClick,
  isGuest = false,
  onSignIn,
  userName = 'User'
}: TopBarProps) => {
  const [showGuestInfo, setShowGuestInfo] = useState(false);
  const guestInfoRef = useRef<HTMLDivElement | null>(null);

  const handleToggleGuestInfo = () => {
    setShowGuestInfo((prev) => !prev);
  };

  useEffect(() => {
    if (!showGuestInfo) return;

    const handleClickOutside = (event: MouseEvent) => {
      if (!guestInfoRef.current) return;
      if (!guestInfoRef.current.contains(event.target as Node)) {
        setShowGuestInfo(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [showGuestInfo]);

  return (
    <header className="flex items-center justify-between gap-3 border-b border-[var(--slate-800)] bg-[var(--slate-900)]/60 px-6 py-4">
      <div className="flex items-center gap-2">
        <span className="h-0.5 w-4 bg-green-500/70" />
        <span className="text-xl font-semibold tracking-[0.2em] text-green-500">SCALE</span>
        <span className="h-0.5 w-4 bg-green-500/70" />
      </div>
      <div className="flex flex-1 items-center justify-end gap-3">
          {isGuest ? (
            <div className="relative" ref={guestInfoRef}>
              <button
                type="button"
                onClick={handleToggleGuestInfo}
                className="flex items-center gap-2 rounded-full border border-[var(--slate-700)] bg-[var(--slate-900)]/60 px-3 py-1 text-xs font-semibold text-[var(--slate-300)] hover:border-[var(--violet-500)]/40 hover:text-[var(--slate-100)]"
              >
                Guest mode
                <span className="flex h-5 w-5 items-center justify-center rounded-full border border-[var(--slate-600)] text-[var(--slate-300)]">
                  <svg className="h-3 w-3" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <circle cx="12" cy="12" r="9" />
                    <path d="M12 10v6" />
                    <path d="M12 7h.01" />
                  </svg>
                </span>
              </button>
              {showGuestInfo ? (
                <div className="absolute right-0 mt-2 w-72 rounded-lg border border-[var(--slate-700)] bg-[var(--slate-900)]/95 p-3 text-xs text-[var(--slate-300)] shadow-soft">
                  Chats are stored only within this browser session. They will be moved to your account after registration, but will be lost if you log in or switch sessions.
                </div>
              ) : null}
            </div>
          ) : null}
          {isGuest && onSignIn ? (
            <button
              type="button"
              onClick={onSignIn}
              className="rounded-full bg-gradient-to-r from-[var(--violet-500)] to-[var(--violet-400)] px-4 py-2 text-xs font-semibold text-white hover:from-[var(--violet-600)] hover:to-[var(--violet-500)]"
            >
              Sign In
            </button>
          ) : null}
          {!isGuest && (
            <button
              type="button"
              onClick={onUserClick}
              className="flex items-center gap-2 rounded-full border border-[var(--slate-700)] bg-[var(--slate-850)] px-3 py-1 text-xs font-semibold text-[var(--slate-200)] hover:border-[var(--violet-500)]/40"
            >
              {userName}
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[var(--slate-700)] text-[10px] font-semibold">
                {userName.charAt(0).toUpperCase()}
              </span>
            </button>
          )}
      </div>
    </header>
  );
};
