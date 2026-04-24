# =============================================================================
# SCALE — Frontend image  (multi-stage)
#
# Stage 1 (builder): install Node deps and compile the Vite/React app.
# Stage 2 (runtime): serve the static bundle with nginx; nginx also reverse-
#                    proxies all Flask API paths to the backend service so the
#                    browser sees a single origin (http://localhost).
# =============================================================================

# ---------------------------------------------------------------------------
# Stage 1 — build
# ---------------------------------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies in a separate layer for caching
COPY package.json package-lock.json* ./
RUN npm ci

# Copy the rest of the client source and build
COPY . .
RUN npm run build
# Output: /app/dist/

# ---------------------------------------------------------------------------
# Stage 2 — serve
# ---------------------------------------------------------------------------
FROM nginx:1.27-alpine

# Remove the default nginx welcome page
RUN rm -rf /usr/share/nginx/html/*

# Copy the compiled React app
COPY --from=builder /app/dist /usr/share/nginx/html

# Custom nginx config (SPA routing + API proxy)
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
