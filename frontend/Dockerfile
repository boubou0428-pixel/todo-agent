FROM node:18-alpine AS build

WORKDIR /app

# 安装依赖
COPY package.json package-lock.json ./
RUN npm ci

# 构建参数：后端地址
ARG VITE_API_URL
ENV VITE_API_URL=$VITE_API_URL

# 构建
COPY . .
RUN npm run build

# 输出静态文件
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html

# nginx 配置：SPA 路由 + API 代理
RUN echo 'server { \
    listen 80; \
    location / { \
        try_files $uri $uri/ /index.html; \
    } \
    location /api/ { \
        proxy_pass '"'"'$BACKEND_URL'"'"'; \
        proxy_set_header Host $host; \
        proxy_set_header X-Real-IP $remote_addr; \
        proxy_read_timeout 300s; \
        client_max_body_size 10M; \
    } \
}' > /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
