# Для запуска из архива lamp-shop-ms без отдельной копии витрины.
FROM node:22-alpine
WORKDIR /app
ADD https://github.com/msvetnikov/lamp-shop-front.git#main ./
RUN npm ci --no-fund --no-audit && npm run build
CMD ["./node_modules/.bin/vite", "preview", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]
