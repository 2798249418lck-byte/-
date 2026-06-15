"""
实验2-挑战2: 小文件灾难 - 持续产生订单数据
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: order_stream_2311351103
"""
import json, time, random
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"order_stream_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

products = ["iPhone 15", "MacBook Pro", "iPad Air", "AirPods", "Apple Watch"]
statuses = ["UNPAID", "PAID", "SHIPPED", "DELIVERED"]

print(f"🚀 小文件实验 - 订单数据生产者")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print("=" * 60)

order_id = 1
try:
    while True:
        data = {
            "order_id": order_id,
            "product_name": random.choice(products),
            "amount": round(random.uniform(100.0, 20000.0), 2),
            "status": random.choice(statuses),
            "user_id": f"USER_{random.randint(1, 1000):04d}",
            "create_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(time.time() * 1000)
        }
        producer.send(TOPIC_NAME, value=data)
        if order_id % 100 == 0:
            print(f"✅ 已发送 {order_id} 条订单")
        order_id += 1
        time.sleep(0.01)
except KeyboardInterrupt:
    print(f"\n🛑 停止，共 {order_id-1} 条")
    producer.close()
