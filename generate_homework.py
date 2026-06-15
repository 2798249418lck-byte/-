"""
生成5次书面作业Word文档
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

STUDENT_ID = "2311351103"
STUDENT_NAME = "刘成康"
TEMPLATE = r'C:\Users\lenovo\Desktop\BDP-main\云计算与大数据处理_实验报告模版.docx'
OUTPUT = r'C:\Users\lenovo\Desktop\BDP-main\课程作业_{}_{}.docx'.format(STUDENT_ID, STUDENT_NAME)

def set_font(run, name='宋体', size=Pt(12), bold=False):
    run.font.name = name; run.font.size = size; run.bold = bold
    rPr = run._element.get_or_add_rPr()
    rF = rPr.find(qn('w:rFonts'))
    if rF is None: rF = rPr.makeelement(qn('w:rFonts'), {}); rPr.insert(0, rF)
    rF.set(qn('w:eastAsia'), name)

def section(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text); set_font(r, '黑体', Pt(14), True)

def body(doc, text, indent=True):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.5
    if indent: p.paragraph_format.first_line_indent = Cm(0.74)
    r = p.add_run(text); set_font(r, '宋体', Pt(12))

def code(doc, text):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text); set_font(r, 'Consolas', Pt(9))

doc = Document(TEMPLATE)
# Fill cover
table = doc.tables[0]
info = ['《云计算与大数据处理》课程作业', '2026年6月15日', '计算机科学与技术（师资）', '23计科师资1班', STUDENT_ID, STUDENT_NAME, '']
for ri in range(min(len(info), len(table.rows))):
    cell = table.rows[ri].cells[1]; p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs: run.text = ''
    r = p.add_run(info[ri]); set_font(r, '宋体', Pt(12))

section(doc, '第一次作业：大数据处理与存储基础（教材第1-2章）')

body(doc, '1. 大数据基本特征及挑战：')
body(doc, '大数据具有"4V"特征：(1) Volume(规模)：数据量从TB级到PB级乃至EB级，传统单机存储和关系型数据库无法承载。例如淘宝每日新增订单数据TB级，传统MySQL单表千万级即需分库分表。(2) Velocity(速度)：数据产生和需要处理的速度极快，实时性要求高。例如双十一每秒58.3万笔交易，传统批处理无法满足秒级响应。(3) Variety(多样性)：数据结构多样（结构化/半结构化/非结构化），包括文本、图像、视频、日志等。例如社交媒体同时处理文字、图片、视频，传统关系型模型难以建模。(4) Veracity(价值密度低)：海量数据中有价值信息稀疏，需要高效挖掘算法。')
body(doc, '2. 数据组织方式比较：')
body(doc, '(1) 行式存储：按行连续存储所有列，适合OLTP频繁读写整行。典型场景：银行交易记录。(2) 列式存储：按列独立存储，压缩率高，适合OLAP聚合分析。典型场景：数据仓库报表。(3) 键值存储：简单Key-Value模型，查询高效。适合缓存、会话管理。典型场景：Redis购物车。(4) 文档存储：JSON/BSON嵌套结构，Schema灵活。适合内容管理、用户画像。典型场景：MongoDB商品目录。')
body(doc, '3. HDFS架构：NameNode管理元数据（文件名→Block映射），DataNode存储实际数据块，Client通过NameNode获取Block位置后直接与DataNode交互。读取过程：Client→NameNode(获取Block列表)→DataNode1(读取Block1)→DataNode2(读取Block2)→...→Client组装文件。')

section(doc, '第二次作业：大数据管理与MapReduce编程（教材第3-4章）')

body(doc, '1. MapReduce电商订单统计：')
code(doc, '# Map函数输入: (行偏移, CSV行)')
code(doc, '# Map输出: (商品类别, 订单金额)')
code(doc, 'def map(line):')
code(doc, '    fields = line.split(",")')
code(doc, '    if fields[4] == "PAID":  # 过滤非PAID订单')
code(doc, '        emit(fields[2], float(fields[3]))')
code(doc, '')
code(doc, '# Reduce函数输入: (商品类别, [金额列表])')
code(doc, '# Reduce输出: (商品类别, (订单数, 总额, 平均金额))')
code(doc, 'def reduce(category, amounts):')
code(doc, '    count = len(amounts)')
code(doc, '    total = sum(amounts)')
code(doc, '    avg = total / count')
code(doc, '    emit(category, (count, total, avg))')
body(doc, '可以使用Combiner：Map端局部聚合（count, sum）后先合并再传输，减少网络I/O。Combiner要求操作满足交换律和结合律（count和sum都满足）。如果某类别数据量远大于其他（数据倾斜），可采用加盐（Salt）或范围分区方案打散热点key。')

section(doc, '第三次作业：大数据流处理（教材第5章）')

body(doc, '1. 批处理vs流处理：批处理处理有界数据集，延迟高（分钟-小时级），适合离线报表；流处理处理无界数据流，延迟低（毫秒-秒级），适合实时监控。批处理实例：T+1日销售报表；流处理实例：实时大屏监控、风控系统。')
body(doc, '2. 分布式流处理系统概念：(1) 数据封装(Event/Tuple)：将原始数据包装为统一事件格式。(2) 应用拓扑(DAG)：定义数据处理逻辑图。(3) 并行度：每个算子实例数，解决吞吐量问题。(4) 数据分组(keyBy/shuffle/broadcast)：控制数据如何在并行实例间路由，解决数据分布和负载均衡问题。')
body(doc, '3. Spark Streaming温度统计：')
code(doc, '// 1. 读取流数据，解析为(设备编号, 时间戳, 温度)')
code(doc, 'val sensorStream = streamingContext.socketTextStream("localhost", 9999)')
code(doc, '  .map(line => { val p = line.split(","); (p(0), p(2).toDouble) })')
code(doc, '// 2. 5分钟窗口聚合，按设备编号分组求平均温度')
code(doc, 'val avgTemp = sensorStream.window(Minutes(5))')
code(doc, '  .mapValues(t => (t, 1))')
code(doc, '  .reduceByKey((a,b) => (a._1+b._1, a._2+b._2))')
code(doc, '  .mapValues{ case (sum, cnt) => sum / cnt }')
code(doc, '// 3. 过滤平均温度>80的设备并输出')
code(doc, 'avgTemp.filter{ case (dev, temp) => temp > 80 }.print()')

section(doc, '第四次作业：图计算（教材第6章）')

body(doc, '1. 图计算概念：顶点(Vertex)表示实体（人/网页/商品），边(Edge)表示关系（好友/链接/购买），属性图(Property Graph)在顶点和边上附加键值对属性。社交网络：顶点=用户，边=关注关系；网页链接：顶点=网页，边=超链接；商品推荐：顶点=用户+商品，边=购买/浏览行为（二分图）。')
body(doc, '2. 图计算编程模型比较：(1) 以顶点为中心(Pregel)：每个顶点独立计算，通过消息传递通信，适合PageRank、最短路径。(2) 以边为中心：计算聚焦在边上，适合边权重更新、社区发现。(3) 以路径为中心：关注图中路径模式，适合链路预测、影响力传播。(4) 以子图为中心：处理特定子图结构，适合模体检测、频繁子图挖掘。')
body(doc, '3. 有向图分析 E={(1,2),(1,3),(2,3),(3,1),(3,4),(4,2)}：')
body(doc, '入度: 顶点1:1, 顶点2:2, 顶点3:2, 顶点4:1。出度: 顶点1:2, 顶点2:1, 顶点3:2, 顶点4:1。点切割(Edge-Cut)时，被多条边连接的顶点可能需要在多个分区建立副本，如顶点2和3各有2条入边，若这些入边分布在不同分区则需要副本。')

section(doc, '第五次作业：大数据系统管理与优化（教材第7-8章）')

body(doc, '1. YARN架构：ResourceManager(RM)负责全局资源调度；NodeManager(NM)管理单节点资源并监控容器；ApplicationMaster(AM)为每个应用申请资源并监控任务；Container是资源抽象（CPU+内存），运行具体任务。RM→NM→Container形成三级资源管理体系。')
body(doc, '2. ZooKeeper分布式协调：利用复制状态机(Replicated State Machine)在多节点间保持数据一致性，通过ZAB(ZooKeeper Atomic Broadcast)一致性协议实现主备切换和写操作的线性一致性。应用场景：(1)分布式锁—多个服务争抢唯一资源；(2)服务注册与发现—Dubbo/Spring Cloud微服务动态上下线感知。')
body(doc, '3. Spark作业优化方案：(1)数据本地化：提高PROCESS_LOCAL和NODE_LOCAL比例，减少跨节点数据传输；(2)负载均衡与推测执行：开启spark.speculation=true，对慢任务启动推测副本，避免长尾效应拖慢整体；(3)中间结果缓存：对重复使用的RDD/DataFrame调用.cache()或.persist()，避免重复计算。')

doc.save(OUTPUT)
print(f'作业文档保存至: {OUTPUT}')
