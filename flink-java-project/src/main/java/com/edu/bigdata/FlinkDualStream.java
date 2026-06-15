package com.edu.bigdata;

import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.table.api.EnvironmentSettings;
import org.apache.flink.table.api.StatementSet;
import org.apache.flink.table.api.TableEnvironment;
import org.apache.flink.table.api.bridge.java.StreamTableEnvironment;

/**
 * Flink 双流处理：Kafka → Paimon 数据湖
 * 学生: 刘成康  学号: 2311351103  班级: 23计科师资1班
 *
 * 同时写入 ODS 层(原始订单) 和 DWS 层(产品销售额汇总)
 */
public class FlinkDualStream {

    public static void main(String[] args) throws Exception {
        // ==========================================
        // 学号埋点
        // ==========================================
        final String STUDENT_ID = "2311351103";
        final String CATALOG_NAME = "paimon_catalog_" + STUDENT_ID;
        final String ODS_TABLE = "ods_orders_" + STUDENT_ID;
        final String DWS_TABLE = "dws_product_sales_" + STUDENT_ID;
        final String TOPIC_NAME = "ecommerce_orders_" + STUDENT_ID;

        StreamExecutionEnvironment env = StreamExecutionEnvironment.getExecutionEnvironment();
        env.setParallelism(1);
        // 开启 Checkpoint，Paimon 依赖此机制实现事务写盘
        env.enableCheckpointing(10000);

        TableEnvironment tEnv = StreamTableEnvironment.create(
                env, EnvironmentSettings.inStreamingMode());

        // 从环境变量读取配置，支持灵活切换运行环境
        String kafkaBootstrapServers = System.getenv().getOrDefault(
                "KAFKA_BOOTSTRAP_SERVERS", "localhost:9092");
        String s3Endpoint = System.getenv().getOrDefault(
                "S3_ENDPOINT", "http://localhost:9000");

        System.out.println("==============================================");
        System.out.println("  Flink 双流处理 - 流批一体数据湖");
        System.out.println("  学生: 刘成康  学号: " + STUDENT_ID);
        System.out.println("  班级: 23计科师资1班");
        System.out.println("  Kafka: " + kafkaBootstrapServers);
        System.out.println("  MinIO: " + s3Endpoint);
        System.out.println("  Topic: " + TOPIC_NAME);
        System.out.println("  Catalog: " + CATALOG_NAME);
        System.out.println("==============================================");

        // 1. 创建 Kafka 源表
        tEnv.executeSql(
                "CREATE TEMPORARY TABLE kafka_source (" +
                "  order_id STRING," +
                "  product_name STRING," +
                "  amount DOUBLE," +
                "  status STRING," +
                "  create_time STRING" +
                ") WITH (" +
                "  'connector' = 'kafka'," +
                "  'topic' = '" + TOPIC_NAME + "'," +
                "  'properties.bootstrap.servers' = '" + kafkaBootstrapServers + "'," +
                "  'scan.startup.mode' = 'latest-offset'," +
                "  'format' = 'json'" +
                ")"
        );

        // 2. 创建 Paimon Catalog
        tEnv.executeSql(
                "CREATE CATALOG " + CATALOG_NAME + " WITH (" +
                "  'type' = 'paimon'," +
                "  'warehouse' = 's3://paimon-data/warehouse'," +
                "  's3.endpoint' = '" + s3Endpoint + "'," +
                "  's3.access-key' = 'admin'," +
                "  's3.secret-key' = 'password123'," +
                "  's3.path.style.access' = 'true'" +
                ")"
        );
        tEnv.executeSql("USE CATALOG " + CATALOG_NAME);

        // 3. 创建 ODS 层表（原始订单明细）
        tEnv.executeSql(
                "CREATE TABLE IF NOT EXISTS " + ODS_TABLE + " (" +
                "  order_id STRING PRIMARY KEY NOT ENFORCED," +
                "  product_name STRING," +
                "  amount DOUBLE," +
                "  status STRING" +
                ")"
        );

        // 4. 创建 DWS 层表（产品销售汇总）
        tEnv.executeSql(
                "CREATE TABLE IF NOT EXISTS " + DWS_TABLE + " (" +
                "  product_name STRING PRIMARY KEY NOT ENFORCED," +
                "  total_amount DOUBLE" +
                ")"
        );

        // 5. 双流并行写入
        StatementSet stmtSet = tEnv.createStatementSet();

        stmtSet.addInsertSql(
                "INSERT INTO " + ODS_TABLE + " " +
                "SELECT order_id, product_name, amount, status " +
                "FROM default_catalog.default_database.kafka_source"
        );

        stmtSet.addInsertSql(
                "INSERT INTO " + DWS_TABLE + " " +
                "SELECT product_name, SUM(amount) as total_amount " +
                "FROM default_catalog.default_database.kafka_source " +
                "WHERE status = 'PAID' " +
                "GROUP BY product_name"
        );

        System.out.println("🚀 Flink 引擎启动，开始向 MinIO Paimon 写入双流数据...");
        stmtSet.execute();
    }
}
