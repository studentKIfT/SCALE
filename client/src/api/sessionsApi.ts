import { axiosInstance } from './axiosInstance';
import type { ChatSession, ChatMessage, SPICEOutput, Artifact } from '../mvc/models/workspace';

export interface CreateSessionResponse {
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
  is_anonymous: boolean;
}

export interface ListSessionsResponse {
  chats: ChatSession[];
  total: number;
}

export interface ChatHistoryResponse {
  session_id: string;
  title: string;
  has_more: boolean;
  history: ChatMessage[];
}

export interface SendMessageResponse {
  interaction_id: string;
  message: ChatMessage;
  llm_response?: string;
  spice_output?: SPICEOutput;
  artifacts?: Artifact[];
  created_at: string;
}

export interface GetProvidersResponse {
  providers: string[];
}

export interface GetProviderModelsResponse {
  models: string[];
}

export const sessionsApi = {
  // Create a new chat session
  createSession: async (title: string): Promise<CreateSessionResponse> => {
    const response = await axiosInstance.post<CreateSessionResponse>('/sessions/', {
      title,
    });
    return response.data;
  },

  // List all chat sessions for current user
  listSessions: async (): Promise<ListSessionsResponse> => {
    const response = await axiosInstance.get<ListSessionsResponse>('/sessions/');
    return response.data;
  },

  // Get chat history with pagination
  getHistory: async (
    sessionId: string,
    limit: number = 50,
    beforeId?: string
  ): Promise<ChatHistoryResponse> => {
    const response = await axiosInstance.get<ChatHistoryResponse>(`/sessions/${sessionId}`, {
      params: {
        limit,
        ...(beforeId && { before_id: beforeId }),
      },
    });
    return response.data;
  },

  // Get list of available LLM providers
  getProviders: async (): Promise<string[]> => {
    const response = await axiosInstance.get<GetProvidersResponse>('/sessions/providers');
    return response.data.providers;
  },

  // Get available models for a specific provider
  getProviderModels: async (provider: string): Promise<string[]> => {
    const response = await axiosInstance.get<GetProviderModelsResponse>(
      `/sessions/providers/${provider}/models`
    );
    return response.data.models;
  },

  // Send a message and get AI response
  sendMessage: async (
    sessionId: string,
    text: string,
    provider: string,
    refinement?: string,
    signal?: AbortSignal,
    model?: string
  ): Promise<SendMessageResponse> => {
    const payload: Record<string, unknown> = {
      text,
      provider,
    };
    if (model) {
      payload.model = model;
    }
    if (refinement) {
      payload.refinement = refinement;
    }
    const response = await axiosInstance.post<SendMessageResponse>(
      `/sessions/${sessionId}`,
      payload,
      signal ? { signal } : undefined
    );
    return response.data;
  },

  // Edit a message and regenerate AI response
  editMessage: async (sessionId: string, messageId: string, text: string): Promise<SendMessageResponse> => {
    const response = await axiosInstance.put<SendMessageResponse>(
      `/sessions/${sessionId}/messages/${messageId}`,
      { text }
    );
    return response.data;
  },

  // Delete a specific message
  deleteMessage: async (sessionId: string, messageId: string): Promise<{ message: string }> => {
    const response = await axiosInstance.delete<{ message: string }>(
      `/sessions/${sessionId}/messages/${messageId}`
    );
    return response.data;
  },

  // Delete entire chat session
  deleteSession: async (sessionId: string): Promise<{ message: string }> => {
    const response = await axiosInstance.delete<{ message: string }>(`/sessions/${sessionId}`);
    return response.data;
  },

  // Claim a guest chat (transfer to authenticated user)
  claimSession: async (sessionId: string): Promise<CreateSessionResponse> => {
    const response = await axiosInstance.post<CreateSessionResponse>(
      `/sessions/${sessionId}/claim`
    );
    return response.data;
  },

  // Clear guest session cookie after all chats are claimed
  clearGuestSession: async (): Promise<{ message: string }> => {
    const response = await axiosInstance.delete<{ message: string }>(`/sessions/guest-session`);
    return response.data;
  },
};
