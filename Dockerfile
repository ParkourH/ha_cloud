ARG BUILD_FROM
FROM $BUILD_FROM

# 安装 Python 环境
RUN apk add --no-local-cache python3 py3-pip
RUN pip3 install paho-mqtt requests

# 复制你的脚本
COPY ha_agent.py /ha_agent.py
RUN chmod a+x /ha_agent.py

CMD [ "python3", "/ha_agent.py" ]