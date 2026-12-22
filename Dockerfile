# Wattwise — servidor + versão web da app numa só imagem (D-077).
# 1) compila a app web (Expo) para ficheiros estáticos
FROM node:22-slim AS web
WORKDIR /mobile
COPY mobile/package.json mobile/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY mobile/ ./
ENV EXPO_PUBLIC_API_URL="" EXPO_NO_TELEMETRY=1
RUN npx expo export --platform web --output-dir dist

# 2) servidor Python com o motor; a estrutura de pastas do repositório mantém-se (config/ ao lado de core/)
FROM python:3.13-slim
WORKDIR /app
COPY config/ config/
COPY core/ core/
COPY backend/ backend/
RUN pip install --no-cache-dir -e core -e backend
COPY --from=web /mobile/dist /app/web
ENV WATTWISE_WEB=/app/web PYTHONUNBUFFERED=1
WORKDIR /app/backend
# o Render define a variável PORT
CMD ["sh", "-c", "uvicorn app.demo_local:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
