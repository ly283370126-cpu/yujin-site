' 无黑窗静默启动《雨烬》本地预览服务并打开浏览器
Option Explicit
Dim shell, fso, dir, nodeCmd
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
nodeCmd = "node """ & dir & "\preview-server.mjs"""
shell.Run nodeCmd, 0, False
WScript.Sleep 600
shell.Run "http://127.0.0.1:4173", 1, False
