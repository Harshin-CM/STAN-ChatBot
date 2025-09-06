



import os
import time
import redis
from rq import Worker, Queue, Connection
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Redis connection
redis_url = os.getenv('REDIS_URL', 'redis://redis:6379/0')
conn = redis.from_url(redis_url)

if __name__ == '__main__':
    # Set up the Redis connection and worker
    with Connection(conn):
        worker = Worker(Queue('default'))
        worker.work()
