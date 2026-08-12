# --- Stage 1: build the static React app ---
FROM node:20-slim AS build

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --include=optional

COPY . .

# Build with a same-origin API path -- nginx (below) proxies /api/* to the
# backend container, so the browser never needs to know the backend's
# address or deal with CORS.
ENV VITE_API_URL=/api
RUN npm run build

# --- Stage 2: serve it with nginx ---
FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
