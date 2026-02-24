set appPosixPath to POSIX path of (path to me)
set appDir to do shell script "dirname " & quoted form of appPosixPath
set projectDir to do shell script "cd " & quoted form of (appDir & "/..") & " && pwd"
set pyPath to projectDir & "/.venv/bin/python"

try
    do shell script "test -x " & quoted form of pyPath
on error
    display alert "尚未安裝依賴" message "請先雙擊 friend_install.command 完成初始化。"
    return
end try

set symbols to {"SPY", "QQQ", "NVDA", "TSLA", "AAPL", "MSFT", "META"}
set picked to choose from list symbols with prompt "選擇晨報標的" default items {"NVDA"}
if picked is false then return
set sym to item 1 of picked

set actions to {"跑今日晨報", "打開該標的最新報告", "取消"}
set actionBtn to button returned of (display dialog "標的：" & sym buttons actions default button "跑今日晨報")

if actionBtn is "跑今日晨報" then
    do shell script "cd " & quoted form of projectDir & " && UNDERLYING=" & sym & " " & quoted form of pyPath & " -m scripts.run_morning_report"
    set reportPath to do shell script "bash -lc " & quoted form of ("ls -1t " & quoted form of (projectDir & "/reports") & "/*-" & sym & ".md 2>/dev/null | head -n 1")
    if reportPath is "" then
        display alert "找不到報告" message "晨報已執行，但沒有找到輸出檔。"
        return
    end if
    do shell script "open " & quoted form of reportPath
    display notification "晨報已完成：" & sym with title "期權晨報助手"
else if actionBtn is "打開該標的最新報告" then
    set reportPath to do shell script "bash -lc " & quoted form of ("ls -1t " & quoted form of (projectDir & "/reports") & "/*-" & sym & ".md 2>/dev/null | head -n 1")
    if reportPath is "" then
        display alert "找不到報告" message "請先執行一次晨報。"
        return
    end if
    do shell script "open " & quoted form of reportPath
end if
