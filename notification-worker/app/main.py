import os
import time
import redis

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

def main():
    r = redis.from_url(REDIS_URL)
    pubsub = r.pubsub()
    pubsub.subscribe("logiheart:alerts")
    print("LogiHeart Notification Worker aguardando eventos no Redis...")

    for message in pubsub.listen():
        if message["type"] == "message":
            print(f"Alerta recebido: {message['data'].decode('utf-8')}")
        time.sleep(0.1)

if __name__ == "__main__":
    main()
