FROM golang:1.22-alpine AS builder
WORKDIR /app
COPY go.mod ./
RUN go mod download
COPY . .
RUN go build -o /engine ./cmd/engine

FROM alpine:latest
WORKDIR /root/
COPY --from=builder /engine .
CMD ["./engine"]
