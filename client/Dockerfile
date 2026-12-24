FROM node:24-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Local files may be private to their owner, and nginx runs as another user.
RUN npm run build && chmod -R a+rX dist nginx.conf

FROM nginxinc/nginx-unprivileged:1.29-alpine AS web
COPY --from=build /app/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=2s \
    CMD wget -q --spider http://127.0.0.1:8080/ || exit 1
