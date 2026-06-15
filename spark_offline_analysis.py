"""
实验1: 流批一体数据湖 - Spark 离线分析脚本
学生: 刘成康  学号: 2311351103  班级: 23计科师资1班

通过 docker exec 在 Spark Master 容器内执行，读取 Paimon 数据湖进行离线分析。
执行命令:
  docker exec -it bigdata-spark-master /opt/spark/bin/spark-submit \\
    --master spark://spark-master:7077 \\
    /opt/spark-apps/spark_offline_analysis.py
"""
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, sum as spark_sum, count, avg, desc

STUDENT_ID = "2311351103"

print("🚀 正在向集群提交任务，并动态下载依赖包 (首次运行需耐心等待)...")

# ==========================================
# 1. 声明分布式架构与环境初始化
# ==========================================
spark = SparkSession.builder \
    .appName(f"Paimon_Lakehouse_Offline_Analysis_{STUDENT_ID}") \
    .master("spark://spark-master:7077") \
    .config("spark.sql.catalog.paimon", "org.apache.paimon.spark.SparkCatalog") \
    .config("spark.sql.catalog.paimon.warehouse", "file:///opt/paimon-data/warehouse") \
    .config("spark.sql.extensions", "org.apache.paimon.spark.extensions.PaimonSparkSessionExtensions") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

print("\n" + "=" * 80)
print(f"📊 现代流批一体数据湖离线分析报告")
print(f"   学生: 刘成康  学号: {STUDENT_ID}")
print("=" * 80)

# 切换到 Paimon Catalog
spark.sql("USE paimon_catalog")

# 显示所有数据库和表
print("\n📚 数据库列表:")
spark.sql("SHOW DATABASES").show()

print("\n📋 表列表:")
spark.sql("SHOW TABLES").show()

# ==========================================
# 2. ODS 层原始订单数据分析
# ==========================================
print("\n" + "=" * 80)
print("📈 1. ODS层原始订单数据分析")
print("=" * 80)

print("\n📐 订单表结构:")
spark.sql("DESCRIBE ods_orders").show()

total_orders = spark.sql("SELECT COUNT(*) as total_orders FROM ods_orders").collect()[0][0]
print(f"\n📊 总订单数: {total_orders}")

print("\n📝 订单数据样本:")
spark.sql("SELECT * FROM ods_orders ORDER BY order_id DESC LIMIT 10").show(truncate=False)

print("\n📊 订单状态分布:")
spark.sql("""
    SELECT status, COUNT(*) as count,
           ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM ods_orders), 2) as percentage
    FROM ods_orders
    GROUP BY status
    ORDER BY count DESC
""").show(truncate=False)

# ==========================================
# 3. DWS 层产品销售聚合分析
# ==========================================
print("\n" + "=" * 80)
print("📈 2. DWS层产品销售聚合分析")
print("=" * 80)

print("\n💰 产品销售数据 (按销售额降序):")
spark.sql("SELECT * FROM dws_product_sales ORDER BY total_amount DESC").show(truncate=False)

total_sales = spark.sql("SELECT SUM(total_amount) as total_sales FROM dws_product_sales").collect()[0][0]
print(f"\n💵 总销售额: ¥{total_sales:,.2f}" if total_sales else "\n💵 暂无销售数据")

# ==========================================
# 4. 流批一体验证
# ==========================================
print("\n" + "=" * 80)
print("🔍 3. 流批一体验证分析")
print("=" * 80)

offline_sales = spark.sql("""
    SELECT product_name, SUM(amount) as offline_total_amount, COUNT(*) as order_count
    FROM ods_orders
    WHERE status = 'PAID'
    GROUP BY product_name
    ORDER BY offline_total_amount DESC
""")

streaming_sales = spark.sql("SELECT * FROM dws_product_sales")

print("\n📊 离线计算结果:")
offline_sales.show(truncate=False)
print("\n📊 流式计算结果:")
streaming_sales.show(truncate=False)

# 对比
print("\n🔍 结果一致性验证:")
comparison = offline_sales.alias("offline").join(
    streaming_sales.alias("streaming"),
    col("offline.product_name") == col("streaming.product_name"),
    "outer"
)
comparison.select(
    col("offline.product_name"),
    col("offline.offline_total_amount"),
    col("streaming.total_amount"),
    (col("offline.offline_total_amount") - col("streaming.total_amount")).alias("difference"),
    col("offline.order_count")
).orderBy(col("offline_total").desc_nulls_last()).show(truncate=False)

# ==========================================
# 5. 数据质量检查
# ==========================================
print("\n" + "=" * 80)
print("🔍 4. 数据质量检查")
print("=" * 80)

print("\n⚠️  空值检查:")
spark.sql("""
    SELECT
        COUNT(*) as total_records,
        COUNT(order_id) as valid_order_id,
        COUNT(product_name) as valid_product_name,
        COUNT(amount) as valid_amount,
        COUNT(status) as valid_status,
        COUNT(*) - COUNT(order_id) as missing_order_id,
        COUNT(*) - COUNT(product_name) as missing_product_name
    FROM ods_orders
""").show(truncate=False)

print("\n🔄 重复订单检查:")
spark.sql("""
    SELECT order_id, COUNT(*) as duplicate_count
    FROM ods_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
    ORDER BY duplicate_count DESC
""").show(truncate=False)

# ==========================================
# 6. 分析总结
# ==========================================
print("\n" + "=" * 80)
print("📝 分析总结")
print("=" * 80)
print(f"  学生: 刘成康  学号: {STUDENT_ID}")
print(f"  ✅ 总订单数: {total_orders}")
print(f"  ✅ 总销售额: ¥{total_sales:,.2f}" if total_sales else "  ✅ 等待数据写入...")
print(f"  ✅ 流批一体计算一致性验证完成")
print(f"  ✅ 数据质量检查完成")
print("\n🎉 恭喜！您已成功完成现代流批一体数据湖的完整实验流程！")

spark.stop()
print("\n👋 Spark 会话已关闭")
