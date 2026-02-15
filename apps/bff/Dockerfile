FROM node:24-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json* tsconfig.base.json ./
COPY packages/shared/package.json packages/shared/tsconfig.json ./packages/shared/
COPY apps/bff/package.json apps/bff/tsconfig.json ./apps/bff/
COPY apps/web/package.json apps/web/tsconfig.json apps/web/tsconfig.app.json apps/web/tsconfig.node.json ./apps/web/

RUN npm install

COPY packages/shared/src ./packages/shared/src
COPY apps/bff/src ./apps/bff/src
COPY apps/web ./apps/web

RUN npm run build -w @findmypet/shared \
  && npm run build -w @findmypet/bff \
  && npm run build -w @findmypet/web

FROM node:24-alpine AS runner

WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3001
ENV SERVE_STATIC=true
ENV STATIC_DIR=/app/apps/web/dist
ENV DATABASE_PATH=/app/data/findmypet.sqlite
ENV LOCAL_UPLOAD_DIR=/app/data/uploads

COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules
COPY --from=builder /app/packages/shared/package.json ./packages/shared/package.json
COPY --from=builder /app/packages/shared/dist ./packages/shared/dist
COPY --from=builder /app/apps/bff/package.json ./apps/bff/package.json
COPY --from=builder /app/apps/bff/dist ./apps/bff/dist
COPY --from=builder /app/apps/web/dist ./apps/web/dist

RUN mkdir -p /app/data/uploads

EXPOSE 3001

CMD ["node", "apps/bff/dist/index.js"]
