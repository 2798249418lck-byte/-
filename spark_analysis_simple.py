"""
实验1: 流批一体数据湖 - Spark 离线分析
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班

从 Paimon 数据湖 (共享卷) 读取 ORC 数据进行离线分析
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sum as spark_sum, count, avg, desc, max as spark_max

STUDENT_ID = "2311351103"
print("=" * 60)
print(f"  实验1: 流批一体数据湖 - Spark 离线分析")
print(f"  学生: 刘成康  学号: {STUDENT_ID}")
print("=" * 60)

spark = SparkSession.builder \
    .appName(f"Paimon_Lakehouse_Analysis_{STUDENT_ID}") \
    .master("spark://spark-master:7077") \
    .config("spark.sql.adaptive.enabled", "true") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# ==========================================
# 1. 读取 Paimon ODS 层 ORC 数据
# ==========================================
ods_path = "/opt/paimon-data/warehouse/default.db/ods_orders_2311351103/bucket-*/data-*.orc"
print(f"\n[1] 读取 ODS 层数据: {ods_path}")
ods_df = spark.read.orc(ods_path)
ods_df.createOrReplaceTempView("ods_orders")
print(f"    ODS 记录数: {ods_df.count()}")
print("    ODS 前5条:")
ods_df.show(5, truncate=False)

# ==========================================
# 2. 读取 Paimon DWS 层 ORC 数据
# ==========================================
dws_path = "/opt/paimon-data/warehouse/default.db/dws_product_sales_2311351103/bucket-*/data-*.orc"
print(f"\n[2] 读取 DWS 层数据: {dws_path}")
dws_df = spark.read.orc(dws_path)
dws_df.createOrReplaceTempView("dws_product_sales")
print(f"    DWS 记录数: {dws_df.count()}")
print("    DWS 前5条:")
dws_df.show(5, truncate=False)

# ==========================================
# 3. 数据分析
# ==========================================
print("\n[3] 数据分析结果:")

print("\n  (a) 订单状态分布 (ODS):")
spark.sql("""
    SELECT status, COUNT(*) as cnt, ROUND(AVG(amount), 2) as avg_amount
    FROM ods_orders
    GROUP BY status ORDER BY cnt DESC
""").show()

print("\n  (b) 产品销售排行 (DWS):")
spark.sql("""
    SELECT product_name, CAST(total_amount AS DOUBLE) as total_sales, order_count
    FROM dws_product_sales
    ORDER BY total_sales DESC
""").show()

print("\n  (c) 统计摘要:")
spark.sql("""
    SELECT
        COUNT(*) as total_orders,
        ROUND(SUM(amount), 2) as total_revenue
    FROM ods_orders
""").show()

print("\n" + "=" * 60)
print(f"  Spark 离线分析完成! 学号: {STUDENT_ID}")
print(f"  数据来源: Paimon 数据湖 (MinIO共享卷)")
print(f"  ODS表: ods_orders_{STUDENT_ID}")
print(f"  DWS表: dws_product_sales_{STUDENT_ID}")
print("=" * 60)

spark.stop()
