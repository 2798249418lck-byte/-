@echo off
set EDGE="C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
set D=C:\Users\lenovo\Desktop\BDP-main\screenshots

echo Taking Flink UI...
%EDGE% --headless --disable-gpu --no-sandbox --screenshot=%D%\03_flink_ui.png --window-size=1280,800 http://localhost:8081 2>nul
echo Flink: %ERRORLEVEL%

echo Taking MinIO Console...
%EDGE% --headless --disable-gpu --no-sandbox --screenshot=%D%\04_minio_console.png --window-size=1280,800 http://localhost:9001 2>nul
echo MinIO: %ERRORLEVEL%

echo Taking Dinky UI...
%EDGE% --headless --disable-gpu --no-sandbox --screenshot=%D%\05_dinky_ui.png --window-size=1280,800 http://localhost:8888 2>nul
echo Dinky: %ERRORLEVEL%

echo Taking Spark UI...
%EDGE% --headless --disable-gpu --no-sandbox --screenshot=%D%\09_spark_ui.png --window-size=1280,800 http://localhost:8080 2>nul
echo Spark: %ERRORLEVEL%

echo Taking Flink Job Detail...
%EDGE% --headless --disable-gpu --no-sandbox --screenshot=%D%\03b_flink_job_detail.png --window-size=1280,800 "http://localhost:8081/#/job/running" 2>nul
echo FlinkDetail: %ERRORLEVEL%

echo Done. Checking file sizes:
dir %D%\*.png
