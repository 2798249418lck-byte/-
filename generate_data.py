"""
《云计算与大数据处理》综合实验 - 数据生成器
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班

使用 Faker 库生成中文电商测试数据，发送到 Kafka。
Topic: ecommerce_orders_2311351103
订单ID格式: ORD_2311351103_序号
"""

import json
import time
import random
from faker import Faker
from kafka import KafkaProducer
from kafka.errors import KafkaError

# ==========================================
# 学号埋点配置
# ==========================================
STUDENT_ID = "2311351103"
STUDENT_NAME = "刘成康"
STUDENT_CLASS = "23计科师资1班"

KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'
TOPIC_NAME = f'ecommerce_orders_{STUDENT_ID}'

# 初始化 Faker，生成中文测试数据
fake = Faker('zh_CN')


def create_kafka_producer():
    """创建 Kafka 生产者实例"""
    try:
        producer = KafkaProducer(
            bootstrap_servers=[KAFKA_BOOTSTRAP_SERVERS],
            value_serializer=lambda v: json.dumps(v).encode('utf-8'),
            retries=3
        )
        return producer
    except Exception as e:
        print(f"连接 Kafka 失败，请检查端口: {e}")
        return None


def generate_mock_order(order_counter):
    """生成一条模拟电商订单"""
    product_pool = ['机械键盘', '游戏鼠标', '27寸显示器', '降噪耳机', '智能手表', '显卡', 'ITX机箱']

    order_data = {
        "order_id": f"ORD_{STUDENT_ID}_{order_counter}",
        "user_id": random.randint(10000, 99999),
        "user_name": fake.name(),
        "product_name": random.choice(product_pool),
        "amount": round(random.uniform(50.0, 8000.0), 2),
        "status": random.choice(['PAID', 'UNPAID', 'REFUNDED']),
        "create_time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    }
    return order_data


def main():
    print("=" * 60)
    print(f"  《云计算与大数据处理》数据生成器")
    print(f"  学生: {STUDENT_NAME}  学号: {STUDENT_ID}")
    print(f"  班级: {STUDENT_CLASS}")
    print("=" * 60)
    print(f"  连接 Kafka: {KAFKA_BOOTSTRAP_SERVERS}")
    print(f"  Topic: {TOPIC_NAME}")
    print("=" * 60)

    producer = create_kafka_producer()
    if not producer:
        return

    print("连接成功！开始向 Kafka 发送模拟订单数据...")
    print("按 Ctrl+C 停止发送。\n")

    order_counter = 0
    try:
        while True:
            order_counter += 1
            order = generate_mock_order(order_counter)
            future = producer.send(TOPIC_NAME, value=order)

            try:
                record_metadata = future.get(timeout=10)
                print(f"[✅ 发送] 分区:{record_metadata.partition} "
                      f"偏移量:{record_metadata.offset} | "
                      f"{order['order_id']} | "
                      f"{order['product_name']} | "
                      f"¥{order['amount']}")
            except KafkaError as e:
                print(f"[❌ 发送失败]: {e}")

            time.sleep(random.uniform(0.5, 2.0))

    except KeyboardInterrupt:
        print(f"\n🛑 停止发送，共发送 {order_counter} 条记录")
    finally:
        if producer:
            producer.flush()
            producer.close()


if __name__ == '__main__':
    main()
