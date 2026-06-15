"""Simple Kafka producer runner for in-container execution"""
from kafka import KafkaProducer
import json
import random
from datetime import datetime

STUDENT_ID = "2311351103"
TOPIC = f"ecommerce_orders_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers='kafka:29092',
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

products = ["iPhone 15", "MacBook Pro", "iPad Air", "AirPods", "Apple Watch", "Mac Mini"]
statuses = ["UNPAID", "PAID", "SHIPPED"]

print(f"生产者启动: 学号={STUDENT_ID}")
print(f"Topic: {TOPIC}")
print("=" * 60)

for i in range(15):
    order_id = f"ORD_{STUDENT_ID}_{i+1:06d}"
    order = {
        "order_id": order_id,
        "product_name": random.choice(products),
        "amount": round(random.uniform(100, 10000), 2),
        "status": random.choice(statuses),
        "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    future = producer.send(TOPIC, order)
    result = future.get(timeout=10)
    print(f"  [{i+1:3d}] {order_id} | {order['product_name']:15s} | {order['amount']:8.2f} | {order['status']}")

producer.flush()
producer.close()
print(f"\n成功发送 15 条订单数据到 {TOPIC}")
