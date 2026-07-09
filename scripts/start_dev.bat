@echo off
rem Start the Python RPC server in the background
start "ThinkWell RPC" cmd /c "python -m ai_assistant.ui_bridge.rpc_server"

rem Give the server a moment to start
ping -n 3 127.0.0.1 > nul

rem Launch the WinUI front-end (assumes you have built the project first)
cd ..\winui_frontend\ThinkWell.WinUI\bin\Debug\net8.0-windows10.0.19041.0
start "ThinkWell UI" ThinkWell.WinUI.exe