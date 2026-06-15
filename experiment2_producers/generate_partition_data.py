"""
实验2-挑战7: 对象存储访问瓶颈 - 生成分区测试数据（一个月31天）
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: partition_demo_2311351103
"""
import json, random
from datetime import datetime, timedelta
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"partition_demo_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

print(f"🚀 分区测试数据生成器")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print("=" * 60)

start_date = datetime(2023, 10, 1)
record_id = 1

try:
    for day in range(31):
        current_date = start_date + timedelta(days=day)
        dt = current_date.strftime("%Y-%m-%d")
        for i in range(1000):
            data = {
                "record_id": record_id,
                "user_id": f"USER_{random.randint(1, 1000):04d}",
                "product_id": f"PROD_{random.randint(1, 100):03d}",
                "amount": round(random.uniform(10.0, 1000.0), 2),
                "category": random.choice(["Electronics", "Clothing", "Books", "Food"]),
                "dt": dt
            }
            producer.send(TOPIC_NAME, value=data)
            record_id += 1
        print(f"✅ {dt}: 已生成当天1000条 | 累计 {record_id-1} 条")
except KeyboardInterrupt:
    print(f"\n🛑 停止")

print(f"\n🎉 数据生成完成！共 {record_id-1} 条记录（{31}天）")
producer.flush()
producer.close()
