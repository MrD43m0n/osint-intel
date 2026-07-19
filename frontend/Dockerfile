# ── Build stage ──
FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm install --legacy-peer-deps

COPY . .
RUN npx vite build

# ── Production stage (nginx) ──
FROM nginx:1.27-alpine

RUN rm -rf /etc/nginx/nginx.conf /etc/nginx/conf.d/

COPY nginx.conf /etc/nginx/nginx.conf

COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 3000

CMD ["nginx", "-g", "daemon off;"]
