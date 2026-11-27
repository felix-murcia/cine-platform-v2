# Frontend Dockerfile — Multi-stage for both PROD and DEV
# Usage:
#   PROD: docker build --target prod -t cine-frontend .
#   DEV:  docker build --target dev -t cine-frontend-dev .

# ── Base ──
FROM node:20-bullseye AS base
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

# ── DEV target ──
FROM base AS dev
ENV CHOKIDAR_USEPOLLING=1
ENV WATCHPACK_POLLING=1
EXPOSE 3001
CMD ["npm", "run", "dev"]

# ── Builder (prod) ──
FROM base AS builder
COPY . .
ARG NEXT_PUBLIC_API_URL=
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL
RUN npm run build

# ── PROD target ──
FROM node:20-bullseye AS prod
WORKDIR /app
ENV NODE_ENV=production
COPY --from=builder /app/.next .next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/next.config.mjs ./next.config.mjs
COPY --from=builder /app/node_modules ./node_modules
EXPOSE 3001
CMD ["node_modules/.bin/next", "start", "-p", "3001"]