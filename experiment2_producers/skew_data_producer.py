"""
实验2-挑战1: 数据倾斜 - 模拟倾斜的点击流数据
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班

数据分布: iPhone15 占 90%，其他商品共享 10%
Topic: click_stream_2311351103
"""
import json, time, random
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"click_stream_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

items = [
    ('iPhone15', 0.90),
    ('MacBookPro', 0.03),
    ('iPadAir', 0.03),
    ('AirPods', 0.02),
    ('AppleWatch', 0.02)
]

print(f"🚀 数据倾斜实验 - 点击流数据生产者")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print(f"   数据分布: iPhone15 (90%), 其他商品 (10%)")
print("=" * 60)

click_id = 1
try:
    while True:
        r = random.random()
        cumulative = 0
        selected_item = 'iPhone15'
        for item, prob in items:
            cumulative += prob
            if r <= cumulative:
                selected_item = item
                break

        data = {
            "click_id": f"CLK_{STUDENT_ID}_{click_id:08d}",
            "item_id": selected_item,
            "user_id": f"USER_{random.randint(1, 10000):05d}",
            "click_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(time.time() * 1000)
        }
        producer.send(TOPIC_NAME, value=data)

        if click_id % 100 == 0:
            print(f"✅ 已发送 {click_id} 条 | 当前商品: {selected_item}")
        click_id += 1
        time.sleep(0.01)
except KeyboardInterrupt:
    print(f"\n🛑 停止发送，共 {click_id-1} 条")
    producer.close()
