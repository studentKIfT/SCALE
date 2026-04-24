# SCALE SPICE AI - Frontend Application

Modern React + TypeScript frontend for the SCALE SPICE Circuit Generator with AI-powered schematic generation.

## 🚀 Features

### Authentication & User Management
- **Cookie-based authentication** with httpOnly cookies
- **Guest mode** - start chatting without registration
- User registration with email verification
- Password reset functionality
- Admin role management

### Chat Interface
- **Real-time circuit design conversations**
- Message history with **pagination** (load earlier messages)
- Create, edit, and delete messages
- Multiple chat sessions management
- Guest chat migration to authenticated account

### AI-Generated Content Display
- **SPICE code generation** with collapsible viewer
- **Circuit schematics** rendered from artifacts
- Support for multiple artifact types (SCHEMATIC, LAYOUT, SIMULATION, DOCUMENTATION)
- Download links for non-image artifacts
- Real-time status indicators (VALIDATED, PENDING, ERROR)

### Admin Features
- **Knowledge Base Management**
  - Upload documents (PDF, MD, TXT)
  - Sync KB for AI training
  - View document status
  - Delete documents
- **User Role Management**
  - Promote users to admin
  - Strip admin rights
- **RAG Files Management** (AdminPanel component)

### UI/UX
- Dark/Light theme support
- Responsive layout (mobile-friendly sidebar)
- Real-time loading indicators
- Error handling with user-friendly messages
- Smooth animations and transitions

## 📁 Project Structure

```
src/
├── api/                    # API client modules
│   ├── authApi.ts         # Authentication endpoints
│   ├── sessionsApi.ts     # Chat sessions & messages
│   ├── filesApi.ts        # File upload/download
│   ├── kbApi.ts           # Knowledge Base management
│   ├── usersApi.ts        # User management (admin)
│   └── axiosInstance.ts   # HTTP client configuration
├── components/            # Shared UI components
│   ├── auth/             # Authentication forms
│   ├── artifacts/        # Artifact viewer
│   └── common/           # Common components
├── mvc/                  # MVC architecture
│   ├── models/           # Data models & types
│   ├── views/            # View components
│   │   └── components/   # View-specific components
│   │       ├── chat/     # Chat window, message list, prompt input
│   │       ├── KBManagement.tsx   # Knowledge Base admin panel
│   │       └── ...
│   ├── controllers/      # Business logic controllers
│   └── services/         # Data services
└── services/             # Business services
    └── authService.ts    # Authentication service
```

## 🔧 API Integration

### Base URL
Development: `http://localhost:5000` (proxied via Vite)

### Endpoints Used

#### Authentication (`/auth`)
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `POST /auth/register` - New user registration
- `POST /auth/refresh` - Refresh access token
- `GET /auth/verify-email` - Verify email with token
- `POST /auth/resend-verification` - Resend verification email
- `POST /auth/reset-password` - Request password reset
- `POST /auth/verify-reset-token` - Complete password reset

#### Chat Sessions (`/sessions`)
- `GET /sessions/` - List all chats
- `POST /sessions/` - Create new chat (auto-creates guest session)
- `DELETE /sessions/{id}` - Delete chat
- `GET /sessions/{id}/history` - Get messages with pagination
- `POST /sessions/{id}/messages` - Send message
- `PUT /sessions/{id}/messages/{msg_id}` - Edit message
- `DELETE /sessions/{id}/messages/{msg_id}` - Delete message
- `POST /sessions/{id}/claim` - Claim guest chat
- `DELETE /sessions/guest-session` - Clear guest cookie

#### User Management (`/users`)
- `GET /users/me` - Get current user profile
- `PUT /users/me/update` - Update user profile
- `POST /users/admin/promote` - Promote user to admin (admin only)
- `POST /users/admin/strip` - Remove admin role (admin only)

#### Files (`/files`)
- `POST /files/artifacts` - Upload artifact (admin only)
- `GET /files/artifacts/{id}` - Download artifact
- `POST /files/kb` - Upload KB document (admin only)
- `GET /files/kb/{id}` - Download KB document (admin only)

#### Knowledge Base (`/kb`)
- `GET /kb/documents` - List all documents
- `POST /kb/documents` - Register new document
- `DELETE /kb/documents` - Delete document
- `POST /kb/sync` - Sync KB (process PENDING, remove DEPRECATED)

## 🔐 Authentication Flow

### Cookie-Based System
1. Server sets `access_token` (authenticated users) or `guest_access_token` (guests)
2. Tokens are httpOnly cookies - automatically sent with requests
3. No manual token management in frontend (except localStorage flag for UI state)

### Guest to User Migration
1. Guest chats as anonymous → gets `guest_access_token` cookie
2. User registers/logs in → gets `access_token` cookie (guest cookie persists)
3. Frontend calls `POST /sessions/{id}/claim` for each guest chat
4. Backend validates both cookies and transfers ownership
5. Frontend calls `DELETE /sessions/guest-session` to clear guest cookie

## 🎨 Component Architecture

### MVC Pattern
- **Models** (`workspace.ts`) - Type definitions for all entities
- **Views** - React components rendering UI
- **Controllers** (`useWorkspaceController.ts`) - Business logic and state management

### Key Controllers
- `useWorkspaceController` - Main workspace state management
  - Chat session management
  - Message CRUD operations
  - Pagination support
  - Error handling

### Data Flow
```
User Action → Controller → API Service → Backend
                ↓
            State Update
                ↓
         View Re-render
```

## 🚀 Getting Started

### Prerequisites
- Node.js 18+
- Backend running on `http://localhost:5000`

### Installation
```bash
npm install
```

### Development
```bash
npm run dev
```
Access at: `http://localhost:5173`

### Build
```bash
npm run build
```

### Lint
```bash
npm run lint
```

## 🧩 Key Features Implementation

### Message Pagination
- Initial load: 50 most recent messages
- "Load earlier messages" button appears when `has_more: true`
- Uses cursor-based pagination with `before_id` parameter
- New messages prepended to maintain scroll position

### Artifact Display
- Schematics shown inline above message text
- SPICE code in collapsible `<details>` block
- Other artifacts as download links with file size
- Supports multiple artifacts per message

### Guest Mode
- No authentication required to start chatting
- Full functionality (create chats, send messages)
- Seamless migration to authenticated account
- Guest chats preserved after login

### Admin Panel
- **Knowledge Base**: Upload and manage training documents
- **User Management**: Promote/demote admin roles
- **Sync**: Process pending documents and train AI
- Status indicators (ACTIVE, PENDING, ERROR, DEPRECATED)

## 🔄 State Management

Uses React hooks and local state:
- `useState` for component-local state
- `useEffect` for side effects and data loading
- `useMemo` for computed values
- Custom hook `useWorkspaceController` for shared workspace state

## 🎯 Next Steps

- [ ] WebSocket support for real-time AI responses
- [ ] Message streaming for incremental responses
- [ ] Artifact preview modal
- [ ] Citation links for RAG sources
- [ ] Export chat history
- [ ] Advanced search/filter for documents
- [ ] Batch operations for admin panel

## 📝 Notes

- All dates/times from API should be ISO 8601 format
- File uploads use `multipart/form-data`
- Error responses follow consistent format: `{ error, message }`
- Token refresh handled automatically by axios interceptor
- CORS handled by backend - frontend sends `withCredentials: true`

## 🐛 Troubleshooting

### "Not authenticated" errors
- Check cookies in DevTools (Application → Cookies)
- Verify backend is running on port 5000
- Clear cookies and re-login

### Artifacts not loading
- Check storage_uri paths in API response
- Verify backend serves files from correct directory
- Check CORS and file access permissions

### Guest mode not working
- Backend must set `guest_access_token` cookie on first `POST /sessions/`
- Check Network tab for Set-Cookie header
- Verify `withCredentials: true` in axios config
