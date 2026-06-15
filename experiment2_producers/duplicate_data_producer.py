"""
实验2-挑战5: Exactly-Once - 包含30%重复数据的订单流
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: duplicate_data_2311351103
"""
import json, time, random
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"duplicate_data_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

print(f"🚀 Exactly-Once实验 - 含重复数据的订单流")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print(f"   70% 新订单, 30% 重复订单")
print("=" * 60)

sent_orders = []
order_id = 1
try:
    while True:
        if random.random() < 0.7 or len(sent_orders) < 10:
            data = {
                "order_id": order_id,
                "user_id": f"USER_{random.randint(1, 1000):04d}",
                "product_id": f"PROD_{random.randint(1, 100):03d}",
                "amount": round(random.uniform(100.0, 1000.0), 2),
                "status": random.choice(["PAID", "SHIPPED", "DELIVERED"]),
                "create_time": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            sent_orders.append(data.copy())
            order_id += 1
        else:
            data = random.choice(sent_orders).copy()
            data["create_time"] = time.strftime("%Y-%m-%d %H:%M:%S")

        producer.send(TOPIC_NAME, value=data)

        if (order_id - 1) % 50 == 0:
            print(f"✅ 已发送 {order_id-1} 条 (含重复) | 缓存: {len(sent_orders)}")
        time.sleep(0.02)
except KeyboardInterrupt:
    print(f"\n🛑 停止，共 {order_id-1} 条")
    producer.close()
