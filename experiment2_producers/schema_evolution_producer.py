"""
实验2-挑战6: Schema演进 - 用户数据持续写入
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: schema_evolution_2311351103
"""
import json, time
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"schema_evolution_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

print(f"🚀 Schema演进实验 - 用户数据生产者")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print("=" * 60)

user_id = 4
try:
    while True:
        data = {
            "user_id": user_id,
            "username": f"User_{user_id}",
            "email": f"user_{user_id}@example.com",
            "create_time": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        producer.send(TOPIC_NAME, value=data)
        if user_id % 10 == 0:
            print(f"✅ 已发送 {user_id-3} 条用户记录")
        user_id += 1
        time.sleep(0.1)
except KeyboardInterrupt:
    print(f"\n🛑 停止")
    producer.close()
