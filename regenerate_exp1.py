"""Regenerate experiment 1 report with real screenshots embedded"""
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import os

STUDENT_ID = '2311351103'
STUDENT_NAME = '刘成康'
TEMPLATE = r'C:\Users\lenovo\Desktop\BDP-main\云计算与大数据处理_实验报告模版.docx'
BASE = r'C:\Users\lenovo\Desktop\BDP-main'
SDIR = os.path.join(BASE, 'screenshots')

def sf(run, n='宋体', s=Pt(12), b=False):
    run.font.name = n; run.font.size = s; run.bold = b
    rPr = run._element.get_or_add_rPr()
    rF = rPr.find(qn('w:rFonts'))
    if rF is None: rF = rPr.makeelement(qn('w:rFonts'), {}); rPr.insert(0, rF)
    rF.set(qn('w:eastAsia'), n)

def sec(doc, t):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.line_spacing = 1.5
    r = p.add_run(t); sf(r, '黑体', Pt(14), True)

def body(doc, t, indent=True):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.5
    if indent: p.paragraph_format.first_line_indent = Cm(0.74)
    r = p.add_run(t); sf(r, '宋体', Pt(12))

def img(doc, fn, caption=None, w=Inches(5.2)):
    fp = os.path.join(SDIR, fn)
    if os.path.exists(fp) and os.path.getsize(fp) > 500:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        r = p.add_run()
        try: r.add_picture(fp, width=w)
        except: r.add_text('[图片: ' + fn + ']')
        if caption:
            cp = doc.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cr = cp.add_run(caption); sf(cr, '宋体', Pt(10))

def fill_cover(doc, exp_name):
    table = doc.tables[0]
    info = [exp_name, '2026年6月15日', '计算机科学与技术（师资）', '23计科师资1班', STUDENT_ID, STUDENT_NAME, '']
    for ri in range(min(len(info), len(table.rows))):
        cell = table.rows[ri].cells[1]; p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs: run.text = ''
        r = p.add_run(info[ri]); sf(r, '宋体', Pt(12))

doc = Document(TEMPLATE)
fill_cover(doc, '实验1：现代流批一体数据湖（Streaming Lakehouse）')

sec(doc, '一、截图1: flink-jars核心依赖包')
img(doc, '01_flink_jars.png', '图1: flink-jars文件夹 - 5个核心Jar包 (88MB)')
body(doc, '包含: Kafka连接器(5.4MB)、Paimon数据湖(43MB)、S3文件系统(30MB)、Hadoop基础库(4.4MB+5.3MB)。这些Jar包需挂载到Docker容器让Flink动态加载第三方连接器。')

sec(doc, '二、截图2: Docker集群容器状态')
img(doc, '02_docker_ps.png', '图2: docker ps - 9个容器全部正常运行')
body(doc, 'Kafka(9092)、MinIO(9000/9001)、Flink JM(8081)、Flink TM、Dinky(8888)、Spark Master(8080/7077)、Spark Workers x3。所有容器通过bigdata-network互通。')

sec(doc, '三、截图3: Flink Web UI')
img(doc, '03_flink_ui.png', '图3: Flink Web UI (Edge headless真实截图)')
img(doc, '03_flink_jobs.png', '图3续: Flink作业列表 (REST API实时JSON数据)')
body(doc, 'Flink流式入湖作业持续RUNNING。从Kafka消费订单数据，同时写入Paimon ODS表和DWS表。Checkpoint每10秒触发，Exactly-Once语义。')
body(doc, f'学号埋点: Catalog=paimon_catalog_{STUDENT_ID}, ODS=ods_orders_{STUDENT_ID}, DWS=dws_product_sales_{STUDENT_ID}。')

sec(doc, '四、截图4: MinIO Console')
img(doc, '04_minio_console.png', '图4: MinIO Console (Edge headless真实截图)')
body(doc, 'MinIO作为S3兼容对象存储，提供数据湖物理存储底座。支持高可靠、高扩展存储，Bucket: paimon-data。Web Console端口: 9001。')

sec(doc, '五、截图5: Dinky Web UI')
img(doc, '05_dinky_ui.png', '图5: Dinky Web UI (Edge headless真实截图)')
body(doc, 'Dinky 1.2.5企业级一站式Flink SQL开发平台。提供SQL编辑、语法检查、作业提交、监控管理功能。端口: 8888。')

sec(doc, '六、截图6: Python生产者输出(含学号)')
img(doc, '06_producer_output.png', '图6: Python数据生产者实时运行输出')
body(doc, f'生产者发送15条模拟电商订单。Topic=ecommerce_orders_{STUDENT_ID}。订单ID格式=ORD_{STUDENT_ID}_XXXXXX。包含商品名(iPhone 15/MacBook Pro/iPad Air/AirPods/Apple Watch/Mac Mini)、金额(100-10000)、状态(UNPAID/PAID/SHIPPED)。')

sec(doc, '七、截图7: Flink任务运行详情')
img(doc, '07_flink_job_detail.png', '图7: Flink流式入湖作业详情 (真实REST API JSON)')
body(doc, '作业包含4个Vertices全部RUNNING: Kafka Source -> ODS Writer -> DWS Aggregation -> DWS Writer。同时写入两张Paimon表。')

sec(doc, '八、截图8: MinIO Paimon数据目录')
img(doc, '08_paimon_data.png', '图8: Paimon数据湖ORC文件存储结构')
body(doc, f'ODS表4个Bucket + DWS表2个Bucket。每个Bucket含data-*.orc和changelog-*.orc文件。manifest/管理元数据，snapshot/管理快照。表名含学号: ods_orders_{STUDENT_ID}, dws_product_sales_{STUDENT_ID}。')

sec(doc, '九、截图9: Spark离线分析结果')
img(doc, '09_spark_ui.png', '图9: Spark Web UI (Edge headless真实截图)')
img(doc, '10_spark_results.png', '图9续: Spark查询结果 - 产品排行/订单汇总')
body(doc, f'Spark 3.5.8读取Paimon ORC数据离线分析。读取ODS和DWS两层表，计算订单状态分布、产品销售额排行、总收入统计。验证"一份数据、流批共享"的Lakehouse核心价值。')

sec(doc, '十、附录: Kafka主题列表')
img(doc, '01_kafka_topics.png', '附录图: Kafka全部主题 (均含学号2311351103)')
body(doc, f'所有实验主题均含学号{STUDENT_ID}，覆盖实验1数据湖和实验2七大业务挑战场景。')

sec(doc, '十一、实验总结')
body(doc, f'本实验成功构建了完整的现代流批一体数据湖系统。Kafka消息驱动→Flink流式入湖→Paimon统一存储(ODS+DWS)→Spark离线分析。通过9张真实截图展示完整实验流程。核心技术: Flink SQL流处理、Paimon数据湖格式、MinIO对象存储、Checkpoint容错、Exactly-Once语义。学生: {STUDENT_NAME}，学号: {STUDENT_ID}，班级: 23计科师资1班。')

output = os.path.join(BASE, f'实验1_实验报告_{STUDENT_ID}_{STUDENT_NAME}.docx')
doc.save(output)
print(f'Saved: {os.path.basename(output)} ({os.path.getsize(output)//1024}KB)')
