import { useState, useEffect, useMemo } from 'react';
import type { WorkspaceData, ChatSession, ChatMessage } from '../models/workspace';
import { sessionsApi, type SendMessageResponse } from '../../api/sessionsApi';
import {
  getWorkspaceData,
} from '../services/workspaceRepository';

type ViewMode = 'home' | 'chat' | 'settings';

type ErrorState = {
  type: string;
  message: string;
};

type FailedRequest = {
  prompt: string;
  chatId: string | null;
};

export function useWorkspaceController() {
  const [data] = useState<WorkspaceData>(() => getWorkspaceData());
  const [chats, setChats] = useState<ChatSession[]>([]);
  const [chatMessages, setChatMessages] = useState<Record<string, ChatMessage[]>>({});
  const [hasMoreMessages, setHasMoreMessages] = useState<Record<string, boolean>>({});
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>('home');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<ErrorState | null>(null);
  const [lastFailedRequest, setLastFailedRequest] = useState<FailedRequest | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [inFlightChatId, setInFlightChatId] = useState<string | null>(null);
  const [inFlightController, setInFlightController] = useState<AbortController | null>(null);

  const extractErrorInfo = (err: unknown, fallback: string): ErrorState => {
    let type = 'Error';
    let message = fallback;

    if (typeof err === 'string') {
      message = err;
    } else if (err && typeof err === 'object') {
      const maybeError = err as { name?: unknown; message?: unknown; response?: unknown };
      if (typeof maybeError.name === 'string' && maybeError.name) {
        type = maybeError.name;
      }
      if (typeof maybeError.message === 'string' && maybeError.message) {
        message = maybeError.message;
      }
      if (maybeError.response && typeof maybeError.response === 'object') {
        const response = maybeError.response as { status?: number };
        if (typeof response.status === 'number') {
          type = `HTTP ${response.status}`;
        }
      }
    }

    return { type, message };
  };

  const normalizeResponseMessage = (response: SendMessageResponse): ChatMessage => {
    const message = response.message;
    return {
      ...message,
      interaction_id: response.interaction_id,
      spice: response.spice_output ?? message.spice,
      artifacts: response.artifacts ?? message.artifacts,
      isPending: false,
    };
  };

  const buildAssistantMessage = (response: SendMessageResponse): ChatMessage | null => {
    if (!response.llm_response) {
      return null;
    }

    return {
      message_id: `assistant-${response.interaction_id}`,
      interaction_id: response.interaction_id,
      role: 'assistant',
      text: response.llm_response,
      created_at: response.created_at || new Date().toISOString(),
      spice: response.spice_output,
      artifacts: response.artifacts,
    };
  };

  const applyAssistantResponse = (chatId: string, response: SendMessageResponse) => {
    const responseMessage = normalizeResponseMessage(response);
    const assistantMessage = buildAssistantMessage(response);

    setChatMessages((prev) => {
      const currentMessages = prev[chatId] || [];
      const withoutPending = currentMessages.filter((msg) => !msg.isPending);

      if (responseMessage.role === 'user') {
        const lastUser = [...withoutPending].reverse().find((msg) => msg.role === 'user');
        if (lastUser && lastUser.text === responseMessage.text) {
          return {
            ...prev,
            [chatId]: assistantMessage
              ? [...withoutPending, assistantMessage]
              : withoutPending,
          };
        }
      }

      return {
        ...prev,
        [chatId]: assistantMessage
          ? [...withoutPending, responseMessage, assistantMessage]
          : [...withoutPending, responseMessage],
      };
    });
  };
  
  // Provider management
  const [providers, setProviders] = useState<string[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<string>('');

  // Ollama sub-model selection
  const [ollamaModels, setOllamaModels] = useState<string[]>([]);
  const [selectedOllamaModel, setSelectedOllamaModel] = useState<string>('');

  // Fetch Ollama models whenever Ollama is selected as provider
  useEffect(() => {
    if (selectedProvider !== 'ollama') return;
    sessionsApi.getProviderModels('ollama')
      .then((models) => {
        setOllamaModels(models);
        if (models.length > 0 && !selectedOllamaModel) {
          setSelectedOllamaModel(models[0]);
        }
      })
      .catch(() => setOllamaModels([]));
  }, [selectedProvider]); // eslint-disable-line react-hooks/exhaustive-deps

  const refreshProviders = async () => {
    try {
      const providersList = await sessionsApi.getProviders();
      setProviders(providersList);
      if (providersList.length > 0 && !selectedProvider) {
        setSelectedProvider(providersList[0]);
      }
    } catch {
      // silently ignore
    }
  };

  // Load providers and chats on mount
  useEffect(() => {
    const loadData = async () => {
      try {
        setLoading(true);
        setError(null);

        // Load providers
        const providersList = await sessionsApi.getProviders();
        setProviders(providersList);
        if (providersList.length > 0) {
          setSelectedProvider(providersList[0]);
        }

        // Load chats
        const response = await sessionsApi.listSessions();
        setChats(response.chats);
      } catch (err) {
        setError(extractErrorInfo(err, 'Failed to load data'));
        console.error('Error loading data:', err);
        setChats([]); // Start with empty chats on error
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, []);

  // Get active chat
  const activeChat = useMemo(() => {
    if (!activeChatId) return null;
    return chats.find((c) => c.session_id === activeChatId) || null;
  }, [activeChatId, chats]);

  // Get active chat messages
  const activeChatMessages = useMemo(() => {
    if (!activeChatId) return [];
    return chatMessages[activeChatId] || [];
  }, [activeChatId, chatMessages]);

  const selectChat = async (id: string) => {
    setActiveChatId(id);
    setViewMode('chat');
    
    // Load chat history if not already loaded
    if (!chatMessages[id]) {
      try {
        setLoading(true);
        const response = await sessionsApi.getHistory(id, 50);
        setChatMessages((prev) => ({
          ...prev,
          [id]: response.history,
        }));
        setHasMoreMessages((prev) => ({
          ...prev,
          [id]: response.has_more,
        }));
      } catch (err) {
        // Fallback: show empty messages if history can't be loaded
        console.warn('Could not load chat history:', err);
        setChatMessages((prev) => ({
          ...prev,
          [id]: [],
        }));
        setHasMoreMessages((prev) => ({
          ...prev,
          [id]: false,
        }));
      } finally {
        setLoading(false);
      }
    }
  };

  const loadMoreMessages = async () => {
    if (!activeChatId || !hasMoreMessages[activeChatId] || loading) return;

    try {
      setLoading(true);
      const currentMessages = chatMessages[activeChatId] || [];
      const oldestMessageId = currentMessages[0]?.message_id;
      
      if (!oldestMessageId) return;

      const response = await sessionsApi.getHistory(activeChatId, 50, oldestMessageId);
      
      setChatMessages((prev) => ({
        ...prev,
        [activeChatId]: [...response.history, ...currentMessages],
      }));
      setHasMoreMessages((prev) => ({
        ...prev,
        [activeChatId]: response.has_more,
      }));
    } catch (err) {
      console.error('Failed to load more messages:', err);
    } finally {
      setLoading(false);
    }
  };

  const startNewChat = () => {
    setActiveChatId(null);
    setViewMode('home');
  };

  const openSettings = () => {
    setViewMode('settings');
  };

  const closeSettings = () => {
    setViewMode(activeChatId ? 'chat' : 'home');
  };

  const sendMessageToChat = async (chatId: string, content: string, refinementInteractionId?: string) => {
    const userMessage: ChatMessage = {
      message_id: `temp-user-${Date.now()}`,
      role: 'user',
      text: content,
      created_at: new Date().toISOString(),
    };

    const pendingMessage: ChatMessage = {
      message_id: `temp-assistant-${Date.now()}`,
      role: 'assistant',
      text: 'Generating response',
      created_at: new Date().toISOString(),
      isPending: true,
    };

    const controller = new AbortController();
    setInFlightController(controller);
    setInFlightChatId(chatId);
    setIsGenerating(true);

    setChatMessages((prev) => ({
      ...prev,
      [chatId]: [
        ...(prev[chatId] || []),
        userMessage,
        pendingMessage,
      ],
    }));

    try {
      const response = await sessionsApi.sendMessage(
        chatId,
        content,
        selectedProvider,
        refinementInteractionId,
        controller.signal,
        selectedProvider === 'ollama' ? selectedOllamaModel : undefined
      );
      applyAssistantResponse(chatId, response);
      setLastFailedRequest(null);
    } catch (err) {
      const isCanceled = err && typeof err === 'object' && 'code' in err && (err as { code?: string }).code === 'ERR_CANCELED';
      if (!isCanceled) {
        setError(extractErrorInfo(err, 'Failed to send message'));
        setLastFailedRequest({ prompt: content, chatId });
        console.error('Error sending message:', err);
      }
      setChatMessages((prev) => ({
        ...prev,
        [chatId]: (prev[chatId] || []).filter((msg) => !msg.isPending),
      }));
      if (isCanceled) {
        return;
      }
      if (!isCanceled) {
        throw err;
      }
    } finally {
      setIsGenerating(false);
      setInFlightChatId(null);
      setInFlightController(null);
    }
  };

  const createChatFromPrompt = async (prompt: string) => {
    let createdSessionId: string | null = null;
    try {
      setLoading(true);
      setError(null);
      setLastFailedRequest(null);
      
      // Use first 60 characters of the prompt as title
      const title = prompt.length <= 60 ? prompt : prompt.slice(0, 60) + '...';
      
      // Create session via API
      const session = await sessionsApi.createSession(title);
      createdSessionId = session.session_id;
      setChats((prev) => [session, ...prev]);
      setActiveChatId(session.session_id);
      setViewMode('chat');

      setHasMoreMessages((prev) => ({
        ...prev,
        [session.session_id]: false,
      }));

      await sendMessageToChat(session.session_id, prompt);
    } catch (err) {
      const isCanceled = err && typeof err === 'object' && 'code' in err && (err as { code?: string }).code === 'ERR_CANCELED';
      
      if (!isCanceled && !createdSessionId) {
        setError(extractErrorInfo(err, 'Failed to create chat'));
        setLastFailedRequest({ prompt, chatId: null });
        console.error('Error creating chat:', err);
      }

      const sessionId = createdSessionId;
      if (sessionId) {
        setChatMessages((prev) => ({
          ...prev,
          [sessionId]: (prev[sessionId] || []).filter((msg) => !msg.isPending),
        }));
      }
      
      if (!isCanceled) {
        throw err; // Propagate error to caller
      }
    } finally {
      setLoading(false);
    }
  };
  const sendMessage = async (content: string, refinementInteractionId?: string) => {
    if (!activeChatId) {
      await createChatFromPrompt(content);
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setLastFailedRequest(null);
      await sendMessageToChat(activeChatId, content, refinementInteractionId);
    } finally {
      setLoading(false);
    }
  };

  const deleteChat = async (id: string) => {
    try {
      setLoading(true);
      setError(null);
      
      // Delete via API - don't fall back to local deletion
      await sessionsApi.deleteSession(id);

      setChats((prev) => prev.filter((chat) => chat.session_id !== id));
      
      if (activeChatId === id) {
        setActiveChatId(null);
        setViewMode('home');
      }
    } catch (err) {
      setError(extractErrorInfo(err, 'Failed to delete chat'));
      console.error('Error deleting chat:', err);
      throw err; // Propagate error to caller
    } finally {
      setLoading(false);
    }
  };

  const deleteMessage = async (messageId: string) => {
    if (!activeChatId) return;

    try {
      setLoading(true);
      setError(null);
      
      // Delete via API - don't fall back to local deletion
      await sessionsApi.deleteMessage(activeChatId, messageId);

      setChatMessages((prev) => ({
        ...prev,
        [activeChatId]: prev[activeChatId]?.filter((msg) => msg.message_id !== messageId) || [],
      }));
    } catch (err) {
      setError(extractErrorInfo(err, 'Failed to delete message'));
      console.error('Error deleting message:', err);
      throw err; // Propagate error to caller
    } finally {
      setLoading(false);
    }
  };

  const editMessage = async (messageId: string, newText: string) => {
    if (!activeChatId) return;

    try {
      setLoading(true);
      setError(null);
      
      // Edit via API - don't fall back to local edit
      await sessionsApi.editMessage(activeChatId, messageId, newText);
      
      // Reload chat history to get updated messages
      const response = await sessionsApi.getHistory(activeChatId);
      setChatMessages((prev) => ({
        ...prev,
        [activeChatId]: response.history,
      }));
    } catch (err) {
      setError(extractErrorInfo(err, 'Failed to edit message'));
      console.error('Error editing message:', err);
      throw err; // Propagate error to caller
    } finally {
      setLoading(false);
    }
  };

  const retryLastRequest = async () => {
    if (!lastFailedRequest) return;
    const { prompt, chatId } = lastFailedRequest;

    if (!chatId) {
      await createChatFromPrompt(prompt);
      return;
    }

    if (activeChatId !== chatId) {
      setActiveChatId(chatId);
      setViewMode('chat');
    }

    try {
      setLoading(true);
      setError(null);
      await sendMessageToChat(chatId, prompt);
    } finally {
      setLoading(false);
    }
  };

  const stopGenerating = () => {
    if (inFlightController) {
      inFlightController.abort();
    }

    if (inFlightChatId) {
      setChatMessages((prev) => {
        const withoutPending = (prev[inFlightChatId] || []).filter((msg) => !msg.isPending);
        const stoppedMessage: ChatMessage = {
          message_id: `temp-stopped-${Date.now()}`,
          role: 'assistant',
          text: 'Generation stopped.',
          created_at: new Date().toISOString(),
        };

        return {
          ...prev,
          [inFlightChatId]: [...withoutPending, stoppedMessage],
        };
      });
    }

    setIsGenerating(false);
    setInFlightChatId(null);
    setInFlightController(null);
  };

  return {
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
    deleteMessage,
    editMessage,
    loadMoreMessages,
    hasMoreMessages: activeChatId ? hasMoreMessages[activeChatId] : false,
    models: providers.map(p => ({ id: p, name: p })),
    selectedModel: selectedProvider,
    setSelectedModel: setSelectedProvider,
    ollamaModels: ollamaModels.map(m => ({ id: m, name: m })),
    selectedOllamaModel,
    setSelectedOllamaModel,
    loading,
    error,
    retryLastRequest,
    canRetry: Boolean(lastFailedRequest),
    isGenerating,
    stopGenerating,
    refreshProviders,
  };
}