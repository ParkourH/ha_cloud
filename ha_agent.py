import os
import json
import requests
import paho.mqtt.client as mqtt
import time
import sys

# ======= 1. 从 HA Add-on 环境读取配置 =======
# Add-on 的配置存储在 /data/options.json
OPTIONS_PATH = "/data/options.json"

if os.path.exists(OPTIONS_PATH):
    with open(OPTIONS_PATH) as f:
        config = json.load(f)
else:
    print("错误: 找不到配置文件 /data/options.json，请确保在 Add-on 界面填写了配置")
    sys.exit(1)

MQTT_HOST = config.get("mqtt_host", "47.94.248.80")
MQTT_PORT = config.get("mqtt_port", 1883)
DEVICE_ID = config.get("device_id", "HA_DEFAULT_ID")

# 在 Add-on 内部，直接通过 supervisor 访问，无需公网或内网 IP
HA_URL = "http://supervisor/core/api" 
# 从系统环境变量自动获取令牌 (Add-on 专属)
HA_TOKEN = os.getenv("SUPERVISOR_TOKEN")

if not HA_TOKEN:
    print("错误: 无法获取 SUPERVISOR_TOKEN，请检查 Add-on 配置是否开启了 apparmor 或权限限制")
    sys.exit(1)

# ======= 2. 逻辑处理 =======

headers = {
    "Authorization": f"Bearer {HA_TOKEN}",
    "content-type": "application/json",
}

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✅ 已成功连接云端 MQTT: {MQTT_HOST}")
        # 订阅指令主题
        client.subscribe(f"cmd/{DEVICE_ID}/#")
    else:
        print(f"❌ 连接云端失败，代码: {rc}")

def on_message(client, userdata, msg):
    print(f"📩 收到远程指令: {msg.topic}")
    try:
        payload = json.loads(msg.payload.decode())
        domain = payload.get("domain")
        service = payload.get("service")
        entity_id = payload.get("entity_id")

        # 构造发往 HA Core 的请求
        # 注意：Add-on 内部访问 API 路径略有不同
        url = f"{HA_URL}/services/{domain}/{service}"
        data = {"entity_id": entity_id}
        
        print(f"🚀 执行本地控制: {domain}.{service} -> {entity_id}")
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code in [200, 201]:
            print("✨ 执行成功")
            client.publish(f"stat/{DEVICE_ID}/res", "ok")
        else:
            print(f"⚠️ HA 报错: {response.status_code} - {response.text}")

    except Exception as e:
        print(f"解析或执行指令出错: {e}")

# ======= 3. 启动运行 =======

client = mqtt.Client(DEVICE_ID)
client.on_connect = on_connect
client.on_message = on_message

# 设置断线重连逻辑
client.reconnect_delay_set(min_delay=1, max_delay=30)

while True:
    try:
        print(f"🔄 正在尝试连接云端 {MQTT_HOST}...")
        client.connect(MQTT_HOST, MQTT_PORT, 60)
        client.loop_forever()
    except Exception as e:
        print(f"🔌 连接断开: {e}，5秒后尝试重连...")
        time.sleep(5)