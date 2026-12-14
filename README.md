# 用 Tailscale + ADB 远程控制安卓手机（通用教程）

> 适用：想用电脑远程操作自己的安卓手机的人。不需要 Root，不需要数据线一直连着。
> 文中 `< >` 里的内容换成你自己的实际值。

## 一、原理（一句话）

手机和电脑连在同一个 Tailscale 虚拟内网里，电脑用 ADB 命令远程发指令给手机：点按、滑动、打开 App、截图、输入文字。

```
安卓手机 ──Tailscale──► 电脑
  <手机内网 IP>:5555       adb connect <手机内网 IP>:5555
  无线 ADB                  platform-tools 里的 adb
```

## 二、准备工作

### 手机端

1. 装 Tailscale，登录你的账号，记下手机在 Tailscale 里显示的 IP（一般是 `100.x.x.x`）。
2. 开开发者选项：设置 → 关于手机 → 连续点版本号 7 次。
3. 开无线调试：开发者选项 → 无线调试 → 打开。也可以用传统办法：手机连电脑 USB，跑一次 `adb tcpip 5555`，拔线后无线 ADB 保持在 5555 端口。
   - **手机重启后无线 ADB 会失效**，要重新开一次。
4. 保活：把 Tailscale 加入电池优化白名单，关省电模式，后台锁定 Tailscale；最好一直插着充电。

### 电脑端

1. 装 Tailscale，登录**同一个账号**，确认手机出现在你的设备列表里。
2. 装 ADB：下载 Android platform-tools，解压后把里面的 `adb` 加入 PATH，或每次用完整路径调用。

## 三、连接手机

```bash
adb connect <手机内网 IP>:5555
adb devices
# 应显示 <手机内网 IP>:5555 device
```

连不上时先检查：两边 Tailscale 是不是都显示已连接，手机无线调试是不是开着。

## 四、基本操作

| 操作 | 命令 |
|---|---|
| 唤醒屏幕 | `adb shell input keyevent 224` |
| 上滑解锁（无密码锁屏） | `adb shell input swipe 540 2100 540 500 500`（按自己屏幕尺寸调坐标） |
| 截图 | `adb shell screencap -p /sdcard/screen.png`，再 `adb pull /sdcard/screen.png` 到电脑上看 |
| 点按 | `adb shell input tap <x> <y>` |
| 滑动 | `adb shell input swipe <x1> <y1> <x2> <y2> <时长毫秒>` |
| 按键 | `adb shell input keyevent <键码>`（26=锁屏，3=Home，4=返回） |
| 打开 App | `adb shell am start -n <包名>/<Activity>` |
| 锁屏 | `adb shell input keyevent 26` |
| 查电量 | `adb shell dumpsys battery \| grep level` |
| 查当前 App | `adb shell dumpsys activity activities \| grep mResumedActivity` |

**操作习惯**：先截图看清当前界面再点，点完再截图核对结果，别凭感觉。对方可能正在用手机，点错立刻停手。

**输中文**：`adb shell input text` 对中文常会报错。通用做法是装一个 ADB Keyboard 输入法，输入框聚焦后发广播：

```bash
adb shell am broadcast -a ADB_INPUT_TEXT --es msg "要输入的中文"
```

## 五、坐标怎么对

- 截图尺寸和触摸尺寸可能不一样（有的手机截图比实际屏幕分辨率高一截），直接用截图坐标点按会偏。
- 先实测一次：截一张图，点一个已知位置，看落点偏多少，算出换算比例再用。
- 常用操作（比如某个 App 的固定按钮）第一次点中后，把坐标记下来以后直接用。

## 六、能拿来干什么

- 远程打开 App、点按操作、填表、截图核对
- 定时任务：用电脑上的定时任务（cron / 计划任务）定时执行 ADB 命令，比如每天固定时间打开某个 App 打卡
- 投屏：装 scrcpy 可以实时看手机画面，`scrcpy` 一条命令就能投到电脑上
- 多步复杂任务：可以用 AutoGLM 这类工具让 AI 按步骤操作，但结果必须截图复核，不能只信它的报告

## 七、常见问题

| 现象 | 先查什么 |
|---|---|
| `adb devices` 看不到手机 | Tailscale 两边连没连、无线调试开没开、重启后要重开无线 ADB |
| 连上但命令特别慢 | ADB 偶发慢，单条命令等几十秒正常；重连后第一条常报错，重试即可 |
| 屏幕黑了点不动 | 顶部感应器可能被遮住，手机拿出来放平、别挡顶端，再唤醒一次 |
| 手机重启后全断 | 正常，重启后无线 ADB 失效，重开一次再 `adb connect` |
| 电量很低时断线 | 先充电，低电量下系统会杀后台 |

## 八、安全提醒（教别人时重点说）

- Tailscale 内网 IP 和 ADB 端口只在你自己的内网里用，**不要发到网上、不要暴露到公网**。
- 无线 ADB 开着等于手机留了个远程入口，不用的时候可以关掉无线调试。
- 指纹、人脸、支付密码、短信验证码，这些 ADB 碰不了，也不应该让别人代操作。
- 远程操作前先截图确认对方没在用手机，别在别人正在用的时候乱点。

## 九、进阶（可选）

- **看门狗**：写个每几分钟检查一次连接的脚本，断了自动重连或发通知。
- **投屏直播**：scrcpy + ffmpeg 可以把画面转成网页直播，但要解决公网访问问题（云服务器中继或内网穿透）。
- **定时打卡**：确认好目标 App 的入口和按钮坐标后，用定时任务 + 截图复核的方式跑，跑完把截图发给自己确认。

## 十、本仓库附带脚本

- `scripts/adb-tunnel.py`：本地 TCP 转发器。有些环境里 ADB 不能直连 Tailscale IP，先把本地端口转发过去再连：
  `python3 scripts/adb-tunnel.py <手机 Tailscale IP> 5555 15555`，然后 `adb connect localhost:15555`。
- `scripts/adb-watchdog.sh`：保活脚本，转发器死了自动重启、ADB 掉线自动重连。挂 cron 每 5 分钟跑一次：
  `PHONE_IP=<手机 Tailscale IP> bash scripts/adb-watchdog.sh`
