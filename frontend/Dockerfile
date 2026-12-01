# ---------------------------------------------------------------------------
# Frontend image - MULTI-STAGE build
#
#   Stage 1 "build": Node installs packages and builds static files (dist/)
#   Stage 2 "serve": a tiny Nginx image serves those files
#
# The final image contains only Nginx + the built files - no Node, no
# node_modules - so it is small and has less to attack.
# ---------------------------------------------------------------------------

# ---------- Stage 1: build ----------
FROM node:20-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .
RUN npm run build

# ---------- Stage 2: serve ----------
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
