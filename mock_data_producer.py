"""
实验1: 流批一体数据湖 - 模拟电商订单数据生产者
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班

Topic: ecommerce_orders_2311351103
订单ID格式: ORD_2311351103_序号
"""
import json
import time
import random
from kafka import KafkaProducer
from datetime import datetime

# ==========================================
# 学号埋点
# ==========================================
STUDENT_ID = "2311351103"
TOPIC_NAME = f"ecommerce_orders_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

products = ["iPhone 15", "MacBook Pro", "iPad Air", "AirPods"]
statuses = ["UNPAID", "PAID", "SHIPPED"]

print("=" * 60)
print(f"  实验1: 流批一体数据湖 - 订单数据生产者")
print(f"  学生: 刘成康  学号: {STUDENT_ID}")
print(f"  Topic: {TOPIC_NAME}")
print("=" * 60)
print("🚀 业务系统上线，开始向 Kafka 发送实时订单...")
print()

order_id_counter = 1
try:
    while True:
        data = {
            "order_id": f"ORD_{STUDENT_ID}_{order_id_counter}",
            "product_name": random.choice(products),
            "amount": round(random.uniform(100.0, 20000.0), 2),
            "status": random.choice(statuses),
            "create_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        producer.send(TOPIC_NAME, value=data)
        print(f"✅ 发送: {data['order_id']} | {data['product_name']} | ¥{data['amount']} | {data['status']}")
        order_id_counter += 1
        time.sleep(1)
except KeyboardInterrupt:
    print(f"\n🛑 停止发送，共发送 {order_id_counter - 1} 条订单")
    producer.close()
