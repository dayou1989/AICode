# -*- coding: utf-8 -*-
import os
import json
import logging
import re
from flask import Flask, request, jsonify
from openai import OpenAI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

AMAP_KEY = os.getenv("AMAP_KEY", "")
USE_MCP = os.getenv("USE_MCP", "true").lower() == "true"

MCP_CONFIG = {
    "server_label": "amap-maps",
    "server_description": "高德地图MCP Server，提供地图、导航、路径规划、天气查询等能力。",
    "server_url": "https://dashscope.aliyuncs.com/api/v1/mcps/amap-maps/sse"
}

CITY_CODE_MAP = {
    "北京": "010", "上海": "021", "广州": "020", "深圳": "0755",
    "杭州": "0571", "成都": "028", "重庆": "023", "武汉": "027",
    "西安": "029", "南京": "025", "苏州": "0512", "天津": "022",
    "郑州": "0371", "长沙": "0731", "沈阳": "024", "青岛": "0532",
    "大连": "0411", "厦门": "0592", "宁波": "0574", "济南": "0531",
    "哈尔滨": "0451", "长春": "0431", "福州": "0591", "石家庄": "0311",
    "南昌": "0791", "贵阳": "0851", "太原": "0351", "合肥": "0551",
    "昆明": "0871", "南宁": "0771", "兰州": "0931", "银川": "0951",
    "西宁": "0971", "乌鲁木齐": "0991", "拉萨": "0891", "海口": "0898",
    "台北": "886", "香港": "852", "澳门": "853"
}

def get_weather_by_api(city: str) -> str:
    """通过高德API获取城市天气（备选方案）"""
    if not AMAP_KEY:
        return "错误：未配置高德地图API Key，请在环境变量中设置AMAP_KEY"
    
    city_code = CITY_CODE_MAP.get(city)
    if not city_code:
        city_code = get_city_code_by_geo(city)
        if not city_code:
            return f"未找到城市 {city} 的编码，请尝试其他城市"
    
    url = f"https://restapi.amap.com/v3/weather/weatherInfo?key={AMAP_KEY}&city={city_code}&extensions=base"
    
    try:
        import urllib.request
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        if data.get("status") == "1" and data.get("lives"):
            live = data["lives"][0]
            weather_info = (
                f"🌤️ {live['city']}当前天气\n"
                f"━━━━━━━━━━━━━━━━\n"
                f"🌡️ 温度：{live['temperature']}°C\n"
                f"🌤️ 天气：{live['weather']}\n"
                f"💧 湿度：{live['humidity']}%\n"
                f"🌬️ 风力：{live['windpower']}级\n"
                f"📍 风向：{live['winddirection']}\n"
                f"━━━━━━━━━━━━━━━━\n"
                f"数据更新时间：{live['reporttime']}"
            )
            return weather_info
        else:
            return f"查询天气失败：{data.get('info', '未知错误')}"
    except Exception as e:
        logger.error(f"获取天气失败: {e}")
        return f"查询天气失败，请稍后重试"

def get_city_code_by_geo(city: str) -> str:
    """通过地理编码获取城市编码"""
    if not AMAP_KEY:
        return ""
    
    geo_url = f"https://restapi.amap.com/v3/geocode/geo?key={AMAP_KEY}&address={city}"
    
    try:
        import urllib.request
        with urllib.request.urlopen(geo_url, timeout=10) as response:
            geo_data = json.loads(response.read().decode('utf-8'))
        
        if geo_data.get("geocodes") and geo_data["geocodes"]:
            return geo_data["geocodes"][0]["adcode"]
    except Exception as e:
        logger.error(f"获取城市编码失败: {e}")
    
    return ""

def call_with_mcp(user_message: str) -> str:
    """使用MCP调用高德地图服务（主方案）"""
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise ValueError("未配置DASHSCOPE_API_KEY环境变量")
    
    client = OpenAI(
        api_key=api_key,
        base_url="https://dashscope.aliyuncs.com/api/v2/apps/protocols/compatible-mode/v1"
    )
    
    mcp_tool = {
        "type": "mcp",
        "server_protocol": "sse",
        "server_label": MCP_CONFIG["server_label"],
        "server_description": MCP_CONFIG["server_description"],
        "server_url": MCP_CONFIG["server_url"],
        "headers": {
            "Authorization": "Bearer " + api_key
        }
    }
    
    system_prompt = """你是一个友好的天气助手。当用户询问某个城市的天气时，请直接调用MCP工具获取天气信息并回复用户。"""
    
    response = client.responses.create(
        model="qwen3.5-plus",
        input=user_message,
        tools=[mcp_tool]
    )
    
    return response.output_text

def call_with_amap_api(user_message: str) -> str:
    """使用高德API直接查询天气（备选方案）"""
    city_match = re.search(r'[北京上海广州深圳杭州成都重庆武汉西安南京苏州天津郑州长沙沈阳青岛大连厦门宁波济南哈尔滨长春福州石家庄南昌贵阳太原合肥昆明南宁兰州银川西宁乌鲁木齐拉萨海口台北香港澳门]', user_message)
    
    if city_match:
        city = city_match.group()
        return get_weather_by_api(city)
    
    return "请告诉我需要查询天气的城市名称，例如：杭州天气怎么样？"

def chat_with_llm(user_message: str) -> str:
    """对话主函数，支持MCP和直接API两种方式"""
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        return "错误：未配置DASHSCOPE_API_KEY环境变量"
    
    if USE_MCP:
        try:
            logger.info("尝试使用MCP方式调用...")
            result = call_with_mcp(user_message)
            logger.info("MCP调用成功")
            return result
        except Exception as e:
            logger.warning(f"MCP调用失败: {e}，降级到直接API调用")
            logger.info("使用备选方案：直接调用高德API")
    
    return call_with_amap_api(user_message)

@app.route("/health", methods=["GET"])
def health():
    """健康检查接口"""
    return "OK"

@app.route("/process", methods=["POST"])
def process():
    """对话处理接口"""
    try:
        data = request.json
        
        if not data or not data.get("input"):
            return jsonify({"error": "invalid request"}), 400
        
        input_list = data["input"]
        if not input_list or not input_list[0].get("content"):
            return jsonify({"error": "empty input"}), 400
        
        user_message = input_list[0]["content"][0].get("text", "")
        
        if not user_message:
            return jsonify({"error": "empty message"}), 400
        
        logger.info(f"收到消息: {user_message}")
        
        result = chat_with_llm(user_message)
        
        return jsonify({
            "output": {
                "text": result
            }
        })
        
    except Exception as e:
        logger.error(f"处理请求失败: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
