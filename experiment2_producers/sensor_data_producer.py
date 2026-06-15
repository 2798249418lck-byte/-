"""
实验2-挑战4: 迟到与乱序 - 传感器数据（10%迟到）
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
Topic: sensor_data_2311351103
"""
import json, time, random
from datetime import datetime, timedelta
from kafka import KafkaProducer

STUDENT_ID = "2311351103"
TOPIC_NAME = f"sensor_data_{STUDENT_ID}"

producer = KafkaProducer(
    bootstrap_servers=['localhost:9092'],
    value_serializer=lambda v: json.dumps(v).encode('utf-8')
)

sensor_ids = [f"SENSOR_{i:03d}" for i in range(1, 11)]

print(f"🚀 迟到数据实验 - 传感器数据生产者")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print(f"   Topic: {TOPIC_NAME}")
print(f"   10% 数据为迟到数据 (延迟 1-300秒)")
print("=" * 60)

record_id = 1
try:
    while True:
        if random.random() < 0.9:
            event_time = datetime.now()
        else:
            delay = random.randint(1, 300)
            event_time = datetime.now() - timedelta(seconds=delay)

        data = {
            "record_id": f"REC_{STUDENT_ID}_{record_id:08d}",
            "sensor_id": random.choice(sensor_ids),
            "temperature": round(random.uniform(20.0, 30.0), 2),
            "humidity": round(random.uniform(40.0, 80.0), 2),
            "event_time": event_time.strftime("%Y-%m-%d %H:%M:%S"),
            "timestamp": int(event_time.timestamp() * 1000)
        }
        producer.send(TOPIC_NAME, value=data)

        if record_id % 100 == 0:
            print(f"✅ 已发送 {record_id} 条")
        record_id += 1
        time.sleep(0.01)
except KeyboardInterrupt:
    print(f"\n🛑 停止，共 {record_id-1} 条")
    producer.close()
