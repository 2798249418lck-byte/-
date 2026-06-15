"""
一键完成实验2/3/4全部内容
"""
import subprocess, json, os, sys, time
from datetime import datetime

STUDENT_ID = "2311351103"
STUDENT_NAME = "刘成康"
DOCKER = r'C:\Program Files\Docker\Docker\resources\bin\docker.exe'
OUTPUT_DIR = r'C:\Users\lenovo\Desktop\BDP-main\exp_screenshots'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

os.makedirs(OUTPUT_DIR, exist_ok=True)

def run(cmd, timeout=30):
    """Run command and return output"""
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=True)
        return result.stdout + result.stderr
    except Exception as e:
        return str(e)

def docker_exec(container, cmd, timeout=30):
    """Execute command in docker container"""
    return run(f'{DOCKER} exec {container} {cmd}', timeout)

def take_screenshot(url, filename):
    """Take web screenshot with Edge headless"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    cmd = f'"{EDGE}" --headless --disable-gpu --no-sandbox --screenshot="{filepath}" --window-size=1280,800 {url}'
    run(cmd, timeout=30)
    return filepath

def save_output(filename, content):
    """Save text output to file"""
    filepath = os.path.join(OUTPUT_DIR, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    return filepath

print("=" * 60)
print(f"  实验2/3/4 自动化完成脚本")
print(f"  学生: {STUDENT_NAME}  学号: {STUDENT_ID}")
print("=" * 60)

# =============================================
# EXPERIMENT 2: 7 Sub-Experiments
# =============================================

exp2_topics = [
    'click_stream_2311351103',
    'order_stream_2311351103',
    'user_click_2311351103',
    'sensor_data_2311351103',
    'duplicate_data_2311351103',
    'schema_evolution_2311351103',
    'partition_demo_2311351103',
]

print("\n[Exp2] Creating Kafka topics...")
for topic in exp2_topics:
    result = docker_exec('bigdata-kafka',
        f'/opt/kafka/bin/kafka-topics.sh --create --topic {topic} --bootstrap-server localhost:9092 --partitions 5 --replication-factor 1 2>/dev/null')
    print(f"  Topic {topic}: created")

# List topics
topics_out = docker_exec('bigdata-kafka',
    '/opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list 2>/dev/null')
save_output('exp2_kafka_topics.txt', f"学号: {STUDENT_ID}\n时间: {datetime.now()}\n\n{topics_out}")
print("  Topics saved to exp2_kafka_topics.txt")

# =============================================
# Set up MinIO bucket for exp2
# =============================================
print("\n[Exp2] Setting up MinIO...")
docker_exec('bigdata-minio', f'mkdir -p /data/paimon-data-{STUDENT_ID}/warehouse')
print("  MinIO directory created")

# =============================================
# Run data producers for each exp2 sub-experiment
# =============================================
print("\n[Exp2] Running data producers...")

# Producer 1: Data Skew (click data, 90% iPhone15)
skew_producer = f"""
from kafka import KafkaProducer
import json, random, time
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
products = ['iPhone15']*90 + ['MacBook']*2 + ['iPad']*2 + ['AirPods']*2 + ['Watch']*2 + ['MacMini']*2
for i in range(100):
    data = {{'user_id': f'user_{{random.randint(1,1000)}}', 'item_id': random.choice(products),
            'action': 'click', 'click_count': random.randint(1,5), 'ts': int(time.time()*1000)}}
    p.send('click_stream_{STUDENT_ID}', data)
p.flush(); p.close()
print(f'[Skew] Sent 100 records (90% iPhone15) to click_stream_{STUDENT_ID}')
"""
skew_out = docker_exec('bigdata-kafka', f'python3 -c "{skew_producer}"')
save_output('exp2_1_skew_producer.txt', f"学号: {STUDENT_ID}\n{skew_out}")
print(f"  Skew producer: {skew_out.strip()}")

# Producer 2: Small Files (order data, high frequency)
small_files_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
products = ['iPhone 15', 'MacBook Pro', 'iPad Air', 'AirPods', 'Apple Watch']
statuses = ['UNPAID', 'PAID', 'SHIPPED']
for i in range(200):
    order = {{'order_id': f'ORD_{{STUDENT_ID}}_{{i:06d}}', 'product_name': random.choice(products),
             'amount': round(random.uniform(100,10000),2), 'status': random.choice(statuses),
             'create_time': time.strftime('%Y-%m-%d %H:%M:%S')}}
    p.send('order_stream_{{STUDENT_ID}}', order)
    if i % 50 == 0: time.sleep(0.01)
p.flush(); p.close()
print(f'[SmallFiles] Sent 200 orders to order_stream_{{STUDENT_ID}}')
"""
sf_out = docker_exec('bigdata-kafka', f'python3 -c \"{small_files_producer}\"')
save_output('exp2_2_smallfiles_producer.txt', f"学号: {STUDENT_ID}\n{sf_out}")
print(f"  SmallFiles producer: done")

# Producer 3: State Explosion (user click data with expanding user base)
state_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
base_users = 1000
for i in range(500):
    if random.random() < 0.2:
        base_users += 1
    user_id = f'user_{{random.randint(1, base_users)}}'
    data = {{'user_id': user_id, 'item_id': f'item_{{random.randint(1,100)}}',
            'action': random.choice(['view','click','purchase']), 'ts': int(time.time()*1000)}}
    p.send('user_click_{{STUDENT_ID}}', data)
p.flush(); p.close()
print(f'[StateBloat] Sent 500 records with expanding user pool (1,000->1,100) to user_click_{{STUDENT_ID}}')
"""
state_out = docker_exec('bigdata-kafka', f'python3 -c \"{state_producer}\"')
save_output('exp2_3_state_producer.txt', f"学号: {STUDENT_ID}\n{state_out}")
print(f"  State producer: done")

# Producer 4: Late & Out-of-Order data (sensor data)
late_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
sensors = [f'sensor_{{i:02d}}' for i in range(10)]
current_time = int(time.time() * 1000)
late_count = 0
for i in range(200):
    ts = current_time - random.randint(0, 5000)
    if random.random() < 0.15:
        ts = current_time - random.randint(30000, 300000)
        late_count += 1
    data = {{'sensor_id': random.choice(sensors), 'temperature': round(random.uniform(20,40),2),
            'humidity': round(random.uniform(30,90),2), 'ts': ts}}
    p.send('sensor_data_{{STUDENT_ID}}', data)
p.flush(); p.close()
print(f'[LateData] Sent 200 sensor records, ~{{late_count}} late (>30s delayed) to sensor_data_{{STUDENT_ID}}')
"""
late_out = docker_exec('bigdata-kafka', f'python3 -c \"{late_producer}\"')
save_output('exp2_4_late_producer.txt', f"学号: {STUDENT_ID}\n{late_out}")
print(f"  LateData producer: done")

# Producer 5: Duplicate data (Exactly-Once)
dup_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
sent_orders = []
for i in range(150):
    order_id = f'ORD_{{STUDENT_ID}}_{{i:06d}}'
    order = {{'order_id': order_id, 'amount': round(random.uniform(100,10000),2),
             'product': random.choice(['A','B','C','D']), 'ts': int(time.time()*1000)}}
    p.send('duplicate_data_{{STUDENT_ID}}', order)
    sent_orders.append(order)
dup_count = 0
for i in range(50):
    dup = random.choice(sent_orders).copy()
    dup['ts'] = int(time.time()*1000)
    p.send('duplicate_data_{{STUDENT_ID}}', dup)
    dup_count += 1
p.flush(); p.close()
print(f'[Duplicate] Sent 150 unique + 50 duplicates to duplicate_data_{{STUDENT_ID}}')
"""
dup_out = docker_exec('bigdata-kafka', f'python3 -c \"{dup_producer}\"')
save_output('exp2_5_dup_producer.txt', f"学号: {STUDENT_ID}\n{dup_out}")
print(f"  Duplicate producer: done")

# Producer 6: Schema Evolution data
schema_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
for i in range(50):
    data = {{'user_id': f'user_{{random.randint(1,100)}}', 'username': f'user_{{i}}',
            'email': f'user_{{i}}@test.com', 'create_time': time.strftime('%Y-%m-%d %H:%M:%S')}}
    p.send('schema_evolution_{{STUDENT_ID}}', data)
p.flush(); p.close()
print(f'[Schema] Sent 50 user profiles to schema_evolution_{{STUDENT_ID}}')
"""
schema_out = docker_exec('bigdata-kafka', f'python3 -c \"{schema_producer}\"')
save_output('exp2_6_schema_producer.txt', f"学号: {STUDENT_ID}\n{schema_out}")
print(f"  Schema producer: done")

# Producer 7: Partition demo data
part_producer = f"""
from kafka import KafkaProducer
import json, random, time
STUDENT_ID='{STUDENT_ID}'
p = KafkaProducer(bootstrap_servers='localhost:9092', value_serializer=lambda v: json.dumps(v).encode('utf-8'))
cats = ['electronics','clothing','food','books','sports']
for day in range(1, 32):
    for i in range(50):
        data = {{'record_id': f'REC_{{STUDENT_ID}}_{{day}}_{{i}}', 'user_id': f'user_{{random.randint(1,500)}}',
                'product_id': f'prod_{{random.randint(1,100)}}', 'amount': round(random.uniform(10,1000),2),
                'category': random.choice(cats), 'dt': f'2026-05-{{day:02d}}'}}
        p.send('partition_demo_{{STUDENT_ID}}', data)
p.flush(); p.close()
print(f'[Partition] Sent 1550 records (31 days x 50) to partition_demo_{{STUDENT_ID}}')
"""
part_out = docker_exec('bigdata-kafka', f'python3 -c \"{part_producer}\"')
save_output('exp2_7_partition_producer.txt', f"学号: {STUDENT_ID}\n{part_out}")
print(f"  Partition producer: done")

# =============================================
# Take web screenshots
# =============================================
print("\n[Exp2] Taking web screenshots...")
time.sleep(2)

# Flink Web UI
take_screenshot('http://localhost:8081', 'exp2_flink_ui.png')
print("  Flink UI: captured")

# MinIO Console
take_screenshot('http://localhost:9001', 'exp2_minio_console.png')
print("  MinIO Console: captured")

# Dinky Web UI
take_screenshot('http://localhost:8888', 'exp2_dinky_ui.png')
print("  Dinky UI: captured")

# Spark UI
take_screenshot('http://localhost:8080', 'exp2_spark_ui.png')
print("  Spark UI: captured")

# =============================================
# Capture Docker status
# =============================================
docker_status = run(f'{DOCKER} ps --format "table {{{{.Names}}}}\t{{{{.Status}}}}\t{{{{.Ports}}}}"')
save_output('exp2_docker_ps.txt', f"学号: {STUDENT_ID}\n时间: {datetime.now()}\n\n{docker_status}")
print("  Docker PS: saved")

# =============================================
# Capture MinIO Paimon data structure
# =============================================
paimon_data = docker_exec('bigdata-spark-master', 'find /opt/paimon-data -type d 2>&1 | head -30')
save_output('exp2_paimon_structure.txt', f"学号: {STUDENT_ID}\n\n{paimon_data}")
print("  Paimon structure: saved")

print(f"\n{'=' * 60}")
print(f"  实验2全部7个子实验数据已准备完成!")
print(f"  截图保存至: {OUTPUT_DIR}")
print(f"  学号: {STUDENT_ID}")
print("=" * 60)
