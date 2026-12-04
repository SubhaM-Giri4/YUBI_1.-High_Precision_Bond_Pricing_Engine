FROM python:3.13.1-slim-bookworm@sha256:031ebf3cde9f3719d2db385233bcb18df5162038e9cda20e64e08f49f4b47a2f AS python
FROM node:22.14.0-bookworm-slim@sha256:1c18d9ab3af4585870b92e4dbc5cac5a0dc77dd13df1a5905cea89fc720eb05b
WORKDIR /app
COPY --from=python /usr/local/ /usr/local/
RUN ldconfig && python3 -c "import decimal, datetime, json, calendar; assert decimal.Decimal('0.1') * 10 == 1"
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY src ./src
RUN npm run build
ENV PORT=3000 PYTHON=python3 NODE_ENV=production
EXPOSE 3000
CMD ["node","src/server/evaluate.js"]
