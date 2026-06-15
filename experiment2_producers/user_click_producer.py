"""
实验2-挑战3: 状态爆炸 - 用户点击流（无限新用户增长）
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: user_click_2311351103
"""
import json, time, random
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"user_click_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

print(f"🚀 状态爆炸实验 - 用户点击流")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print("=" * 60)

click_id = 1
user_pool = list(range(1, 1001))  # 初始1000个用户

try:
    while True:
        if random.random() < 0.8:
            user_id = random.choice(user_pool)
        else:
            user_id = len(user_pool) + 1
            user_pool.append(user_id)

        data = {
            "click_id": f"CLK_{STUDENT_ID}_{click_id:08d}",
            "user_id": f"USER_{user_id:05d}",
            "page_url": f"/page_{random.randint(1, 100)}",
            "click_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(time.time() * 1000)
        }
        producer.send(TOPIC_NAME, value=data)

        if click_id % 100 == 0:
            print(f"✅ 已发送 {click_id} 条 | 用户池: {len(user_pool)}")
        click_id += 1
        time.sleep(0.01)
except KeyboardInterrupt:
    print(f"\n🛑 停止，共 {click_id-1} 条")
    producer.close()
