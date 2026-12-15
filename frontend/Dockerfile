FROM node:22-alpine AS build

WORKDIR /workspace
ENV GOMAXPROCS=2 RAYON_NUM_THREADS=2 UV_THREADPOOL_SIZE=2
COPY package.json package-lock.json ./
RUN npm ci --no-fund --no-audit --ignore-scripts --maxsockets=5
COPY index.html tsconfig.json vite.config.ts ./
COPY public/ public/
COPY src/ src/
ARG VITE_MARKET_DEMO=true
RUN npm run build

FROM nginx:alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/dist/ /usr/share/nginx/html/
EXPOSE 80
