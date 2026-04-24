import type { ChatThread, WorkspaceData } from '../models/workspace';
import mainscreenData from '../../data/mainscreen-data.json';

const STORAGE_KEY = 'scale-ui-chats';

export const getWorkspaceData = (): WorkspaceData => {
  return mainscreenData as WorkspaceData;
};

export const readStoredChats = (): ChatThread[] | null => {
  if (typeof window === 'undefined') {
    return null;
  }

  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) {
    return null;
  }

  try {
    const parsed = JSON.parse(raw) as ChatThread[];
    return Array.isArray(parsed) ? parsed : null;
  } catch {
    return null;
  }
};

export const writeStoredChats = (chats: ChatThread[]) => {
  if (typeof window === 'undefined') {
    return;
  }

  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(chats));
};
