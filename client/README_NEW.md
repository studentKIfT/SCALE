# SCALE SPICE AI - Frontend

Modern React + TypeScript frontend for AI-powered electronic circuit design and SPICE code generation.

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Build for production
npm run build
```

Visit `http://localhost:5173` (backend must run on `http://localhost:5000`)

## ✨ Features

### 🎨 User Experience
- **Guest Mode** - Start designing circuits without registration
- **Cookie-based Auth** - Secure, httpOnly authentication
- **Real-time Chat** - Natural language circuit design interface  
- **Message Pagination** - Load history on demand (50 messages/request)
- **Dark/Light Theme** - Persistent theme preference

### 🔧 Circuit Design
- **AI-Generated Schematics** - Visual circuit diagrams from text
- **SPICE Code Generation** - Production-ready netlists
- **Multi-format Artifacts** - Schematics, layouts, simulations, docs
- **Status Indicators** - VALIDATED, PENDING, ERROR states
- **Download Support** - Export artifacts in various formats

### 👨‍💼 Admin Features
- **Knowledge Base Management** - Upload training documents (PDF/MD/TXT)
- **Document Sync** - Process and index uploaded files
- **User Management** - Promote/demote admin roles
- **RAG Configuration** - Manage retrieval-augmented generation

## 📁 Project Structure

```
src/
├── api/              # API clients (auth, sessions, files, kb, users)
├── components/       # Shared UI components
├── mvc/             
│   ├── models/      # TypeScript types
│   ├── views/       # React components
│   │   └── components/  # Feature components
│   ├── controllers/ # Business logic
│   └── services/    # Data repositories
└── services/        # Authentication service
```

## 🔌 API Integration

### Endpoints
- **Auth**: `/auth/*` (login, register, verify, reset)
- **Sessions**: `/sessions/*` (chat CRUD, messages, claim)
- **Users**: `/users/*` (profile, admin actions)
- **Files**: `/files/*` (upload/download artifacts & KB docs)
- **KB**: `/kb/*` (knowledge base management)

See [IMPLEMENTATION.md](./IMPLEMENTATION.md) for detailed API documentation.

## 🛠️ Tech Stack

- **React 19** - UI framework
- **TypeScript 5.9** - Type safety
- **Vite 7** - Build tool
- **Tailwind CSS 3** - Styling
- **Axios** - HTTP client
- **Zustand** - State management (if needed)

## 🎯 Development

### Prerequisites
- Node.js 18+
- Backend API running on port 5000

### Scripts
```bash
npm run dev      # Start dev server (localhost:5173)
npm run build    # Build for production
npm run preview  # Preview production build
npm run lint     # Run ESLint
```

### Environment
No `.env` needed! Configure backend URL in `src/api/axiosInstance.ts`:
```typescript
baseURL: '/', // Proxied in dev, direct in prod
```

## 🔐 Authentication Flow

1. **Guest Mode**: Instant access, auto-generated `guest_access_token`
2. **Registration**: Email verification via token link
3. **Login**: Sets `access_token` httpOnly cookie
4. **Guest Migration**: Claim guest chats after login
5. **Token Refresh**: Automatic via Axios interceptor

## 🧩 Key Components

### WorkspaceView
Main application container with chat interface

### ChatWindow
Message display with pagination and input

### MessageList
Renders messages with artifacts, SPICE code, and status

### KBManagement
Admin panel for knowledge base document management

### ArtifactViewer
Display component for circuit schematics and diagrams

## 📊 State Management

Uses React hooks + custom controller:
- `useWorkspaceController` - Central workspace state
- `useState` - Component-local state
- `useEffect` - Side effects & data loading
- `useMemo` - Computed values

## 🎨 Theming

Dark/Light themes via CSS variables:
- Defined in `index.css`
- Toggled via `data-theme` attribute
- Persists in component state

## 🐛 Troubleshooting

### Cookies not working
- Check `withCredentials: true` in axios config
- Verify backend CORS settings
- Check DevTools → Application → Cookies

### Artifacts not loading
- Verify `storage_uri` paths in API response
- Check backend file serving configuration
- Ensure CORS allows file downloads

### Guest mode not activating
- Backend must set `guest_access_token` on first chat creation
- Check Network tab for Set-Cookie header

## 📚 Documentation

- [IMPLEMENTATION.md](./IMPLEMENTATION.md) - Technical deep-dive
- [UPDATE_SUMMARY.md](./UPDATE_SUMMARY.md) - Recent changes

## 🚢 Deployment

### Production Build
```bash
npm run build
# Output: dist/
```

### Environment Config
Update `axiosInstance.ts` for production:
```typescript
baseURL: 'https://api.yourdomain.com',
```

### Hosting
Compatible with:
- Vercel
- Netlify
- AWS S3 + CloudFront
- Any static host

## 🤝 Contributing

1. Create feature branch
2. Make changes
3. Run `npm run lint`
4. Test thoroughly
5. Submit PR

## 📄 License

See LICENSE file

## 🔗 Links

- Backend API: `http://localhost:5000`
- Swagger Docs: `http://localhost:5000/swagger.json`

---

Built with ❤️ for the SCALE project
