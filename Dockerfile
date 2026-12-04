FROM node:22-bookworm-slim AS web
WORKDIR /app
COPY . .
RUN npm ci && npm test && npm run build

FROM golang:1.25-bookworm AS backend
WORKDIR /src
COPY server/go.mod server/go.sum ./
RUN go mod download
COPY server/ .
RUN go test ./... && CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /museum .

FROM debian:bookworm-slim
WORKDIR /app
COPY --from=backend /museum /usr/local/bin/museum
COPY --from=web /app/dist /app/dist
ENV SITE_DIR=/app/dist PORT=8080 MUSEUM_CAPACITY=15
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/usr/local/bin/museum"]
