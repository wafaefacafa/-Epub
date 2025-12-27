@echo off
setlocal
chcp 65001 >nul

echo ==========================================
echo      Wenku8Downloader 自动配置与启动
echo ==========================================

:: 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python。请确保已安装 Python 3.9+ 并添加到环境变量 PATH 中。
    pause
    exit /b 1
)

:: 检查虚拟环境是否存在
if not exist "venv" (
    echo [信息] 未检测到虚拟环境，正在创建...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [错误] 创建虚拟环境失败。
        pause
        exit /b 1
    )
    echo [成功] 虚拟环境已创建。
) else (
    echo [信息] 检测到现有虚拟环境。
)

:: 激活虚拟环境
call venv\Scripts\activate

:: 检查依赖安装标记或直接尝试安装
echo [信息] 正在检查并安装/更新依赖...
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败。请检查网络连接或 Python 版本兼容性。
    pause
    exit /b 1
)

:: 启动应用
echo.
echo [信息] 正在启动 Streamlit 应用...
echo [提示] 如果浏览器没有自动打开，请复制下方的 URL 到浏览器访问。
echo.
streamlit run app.py

if %errorlevel% neq 0 (
    echo [错误] 应用启动异常。
    pause
)

endlocal
