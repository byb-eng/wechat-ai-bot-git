@echo off
chcp 65001 >nul
title 微信AI机器人

:: 切换到 bat 文件所在目录（确保和 bot.py 在同一个文件夹）
cd /d "%~dp0"

echo ================================================
echo   微信 AI 机器人 — 一键启动
echo ================================================
echo.

:: 激活 conda 环境
call C:\Users\ROG\anaconda3\Scripts\activate.bat wechat

echo [1/3] 环境已激活
echo.

:: 询问是否重新校准坐标
echo 是否重新校准微信聊天区域坐标？
echo   （如果微信窗口位置没变，选 N 直接启动）
echo.
set /p RECAL="重新校准? (y/N): "

if /i "%RECAL%"=="y" (
    echo.
    echo [2/3] 启动校准工具...
    echo 请按照提示把鼠标移到对应位置
    echo.
    python calibrate.py
    if errorlevel 1 (
        echo.
        echo [错误] 校准失败，请检查报错信息
        pause
        exit /b 1
    )
    echo.
    echo 校准完成！
) else (
    echo [2/3] 跳过校准，使用上次保存的坐标
)

echo.
echo [3/3] 启动机器人...
echo 请确保微信已打开并登录小号
echo 按 Ctrl+C 可退出
echo.
echo ================================================
echo.

python bot.py

echo.
echo 程序已退出
pause