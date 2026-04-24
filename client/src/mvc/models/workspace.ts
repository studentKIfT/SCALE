export type SidebarItem = {
  id: string;
  label: string;
  description: string;
  count?: number;
};

export type ProjectSummary = {
  name: string;
  code: string;
  owner: string;
  stage: string;
  lastUpdated: string;
};

export type WorkspaceData = {
  start_data: ProjectSummary;
  sidebar: SidebarItem[];
};

export type ChatRole = 'user' | 'assistant';

// Artifact types
export type ArtifactType = 'SCHEMATIC' | 'LAYOUT' | 'SIMULATION' | 'DOCUMENTATION' | 'GENERIC';

export type Artifact = {
  artifact_id: string;
  artifact_type: ArtifactType;
  mime_type: string; // e.g. "image/png", "application/pdf"
  storage_uri: string; // e.g. "/artifacts/550e8400.png"
  size_bytes: number;
  created_at: string;
};

// SPICE code object
export type SPICEOutput = {
  spice_id: string;
  spice_text: string;
  status: 'VALIDATED' | 'PENDING' | 'ERROR';
  created_at: string;
};

// Message with full API structure
export type ChatMessage = {
  message_id: string;
  interaction_id?: string;
  role: ChatRole;
  text: string;
  created_at: string;
  has_spice?: boolean;
  spice?: SPICEOutput;
  artifacts?: Artifact[];
  isPending?: boolean; // Local UI state
};

// Chat session
export type ChatSession = {
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
  is_anonymous?: boolean;
};

// Legacy type - keeping for backward compatibility
export type ChatThread = ChatSession & {
  messages?: ChatMessage[];
};

