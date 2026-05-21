#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Python天气数据获取脚本 v2.0
======================
功能：通过城市名获取实时天气 + 7天预报
数据源：Open-Meteo (api.open-meteo.com) — 免费开源，无需API Key
特点：全球城市支持、中英文双语、JSON输出、批量查询

用法：
  python weather_fetch.py 北京          查询单个城市
  python weather_fetch.py 上海 深圳 广州  批量查询
  python weather_fetch.py --list        查看支持的城市
  python weather_fetch.py --save 成都    查询并保存JSON
  python weather_fetch.py --json 北京    纯JSON输出
"""

import sys
import os
import json
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime

# ═══════════════════════════════════════════
# 城市数据库（名称 → 经纬度）
# ═══════════════════════════════════════════

CITIES = {
    # ── 北京 ──
    "北京":      (39.9042, 116.4074),
    "朝阳":      (39.9219, 116.4432),
    "海淀":      (39.9561, 116.2981),
    "丰台":      (39.8585, 116.2870),
    "通州":      (39.9023, 116.6570),
    "大兴":      (39.7268, 116.3380),
    # ── 上海 ──
    "上海":      (31.2304, 121.4737),
    "浦东":      (31.2213, 121.5440),
    "闵行":      (31.1128, 121.3817),
    # ── 天津 ──
    "天津":      (39.3434, 117.3616),
    # ── 重庆 ──
    "重庆":      (29.4316, 106.9123),
    # ── 东北 ──
    "哈尔滨":    (45.8038, 126.5350),
    "长春":      (43.8868, 125.3245),
    "沈阳":      (41.8057, 123.4315),
    "大连":      (38.9140, 121.6147),
    "鞍山":      (41.1078, 122.9943),
    # ── 华北 ──
    "石家庄":    (38.0428, 114.5149),
    "保定":      (38.8739, 115.4646),
    "唐山":      (39.6303, 118.1802),
    "太原":      (37.8706, 112.5509),
    "呼和浩特":  (40.8422, 111.7496),
    # ── 华东 ──
    "南京":      (32.0603, 118.7969),
    "苏州":      (31.2990, 120.5853),
    "无锡":      (31.4904, 120.3114),
    "常州":      (31.8110, 119.9742),
    "杭州":      (30.2741, 120.1551),
    "宁波":      (29.8683, 121.5440),
    "绍兴":      (30.0300, 120.5800),
    "温州":      (27.9949, 120.6994),
    "合肥":      (31.8206, 117.2272),
    "芜湖":      (31.3536, 118.4331),
    "济南":      (36.6512, 116.9973),
    "青岛":      (36.0671, 120.3826),
    "福州":      (26.0745, 119.2965),
    "厦门":      (24.4798, 118.0894),
    "泉州":      (24.8741, 118.6760),
    "南昌":      (28.6829, 115.8582),
    "九江":      (29.7051, 115.9928),
    "赣州":      (25.8311, 114.9349),
    # ── 华中 ──
    "郑州":      (34.7466, 113.6253),
    "洛阳":      (34.6181, 112.4540),
    "开封":      (34.7973, 114.3073),
    "武汉":      (30.5928, 114.3055),
    "襄阳":      (32.0089, 112.1227),
    "长沙":      (28.2282, 112.9388),
    # ── 华南 ──
    "广州":      (23.1291, 113.2644),
    "深圳":      (22.5431, 114.0579),
    "珠海":      (22.2710, 113.5767),
    "东莞":      (23.0208, 113.7528),
    "佛山":      (23.0219, 113.1317),
    "中山":      (22.5470, 113.3940),
    "惠州":      (23.1107, 114.4160),
    "汕头":      (23.3791, 116.7053),
    "湛江":      (21.2746, 110.3580),
    "南宁":      (22.8170, 108.3665),
    "柳州":      (24.3135, 109.4280),
    "桂林":      (25.2742, 110.2900),
    "海口":      (20.0440, 110.3499),
    "三亚":      (18.2528, 109.5120),
    "香港":      (22.3193, 114.1694),
    "澳门":      (22.1987, 113.5439),
    "台北":      (25.0330, 121.5654),
    # ── 西南 ──
    "成都":      (30.5728, 104.0668),
    "绵阳":      (31.4675, 104.6786),
    "贵阳":      (26.6470, 106.6302),
    "遵义":      (27.6946, 106.9274),
    "昆明":      (25.0389, 102.7183),
    "拉萨":      (29.6500, 91.1000),
    # ── 西北 ──
    "西安":      (34.2603, 108.9420),
    "兰州":      (36.0611, 103.8343),
    "西宁":      (36.6230, 101.7790),
    "银川":      (38.4872, 106.2309),
    "乌鲁木齐":  (43.8256, 87.6168),
}

# ═══════════════════════════════════════════
# WMO天气代码 → 中文描述
# ═══════════════════════════════════════════

WMO_CODES = {
    0:  ("☀️",  "晴天"),
    1:  ("🌤",  "少云"),
    2:  ("⛅️", "多云"),
    3:  ("☁️",  "阴天"),
    45: ("🌫",  "雾"),
    48: ("🌫",  "雾凇"),
    51: ("🌦",  "小毛毛雨"),
    53: ("🌦",  "中毛毛雨"),
    55: ("🌦",  "大毛毛雨"),
    56: ("🌧",  "冻毛毛雨（轻度）"),
    57: ("🌧",  "冻毛毛雨（重度）"),
    61: ("🌧",  "小雨"),
    63: ("🌧",  "中雨"),
    65: ("🌧",  "大雨"),
    66: ("🌧",  "冻雨（轻度）"),
    67: ("🌧",  "冻雨（重度）"),
    71: ("🌨",  "小雪"),
    73: ("🌨",  "中雪"),
    75: ("🌨",  "大雪"),
    77: ("❄️",  "雪粒"),
    80: ("🌦",  "阵雨（小）"),
    81: ("🌦",  "阵雨（中）"),
    82: ("🌦",  "阵雨（大）"),
    85: ("🌨",  "阵雪（小）"),
    86: ("🌨",  "阵雪（大）"),
    95: ("⛈",  "雷暴"),
    96: ("⛈",  "雷暴伴冰雹（小）"),
    99: ("⛈",  "雷暴伴冰雹（大）"),
}


def get_wmo_desc(code):
    """转换WMO天气代码为中文字段"""
    icon, desc = WMO_CODES.get(code, ("❓", "未知"))
    return f"{icon} {desc}"


def fetch_weather(city_name):
    """获取指定城市的实时天气 + 7天预报"""
    coord = CITIES.get(city_name)
    if not coord:
        # 模糊匹配
        matches = [c for c in CITIES if city_name in c or c in city_name]
        if matches:
            coord = CITIES[matches[0]]
            city_name = matches[0]
        else:
            return {"error": f"暂不支持城市: {city_name}，用 --list 查看支持列表"}

    lat, lon = coord

    # 构建Open-Meteo API请求
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m,pressure_msl",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,sunrise,sunset,uv_index_max,wind_speed_10m_max,wind_direction_10m_dominant",
        "timezone": "Asia/Shanghai",
        "forecast_days": 7,
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(params)

    headers = {
        "User-Agent": "WeatherFetch/2.0 (Python)"
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        resp = urllib.request.urlopen(req, timeout=15)
        raw = resp.read().decode("utf-8")
        api_data = json.loads(raw)
    except urllib.error.HTTPError as e:
        return {"error": f"API请求失败 (HTTP {e.code})", "city": city_name}
    except urllib.error.URLError as e:
        return {"error": f"网络连接失败: {e.reason}", "city": city_name}
    except json.JSONDecodeError:
        return {"error": "API返回数据格式异常", "city": city_name}
    except Exception as e:
        return {"error": f"未知错误: {str(e)}", "city": city_name}

    # ── 解析当前天气 ──
    current = api_data.get("current", {})
    current_units = api_data.get("current_units", {})

    weather_code = current.get("weather_code", 0)
    icon, desc = WMO_CODES.get(weather_code, ("❓", "未知"))

    result = {
        "city": city_name,
        "query_time": current.get("time", datetime.now().strftime("%Y-%m-%dT%H:%M")),
        "current": {
            "temperature": f"{current.get('temperature_2m', '?')}{current_units.get('temperature_2m', '°C')}",
            "feels_like": f"{current.get('apparent_temperature', '?')}{current_units.get('apparent_temperature', '°C')}",
            "humidity": f"{current.get('relative_humidity_2m', '?')}{current_units.get('relative_humidity_2m', '%')}",
            "weather": f"{icon} {desc}",
            "wind_speed": f"{current.get('wind_speed_10m', '?')}{current_units.get('wind_speed_10m', 'km/h')}",
            "pressure": f"{current.get('pressure_msl', '?')}{current_units.get('pressure_msl', 'hPa')}" if current.get('pressure_msl') else None,
        },
        "forecast": [],
    }

    # ── 解析7天预报 ──
    daily = api_data.get("daily", {})
    dates = daily.get("time", [])
    max_temps = daily.get("temperature_2m_max", [])
    min_temps = daily.get("temperature_2m_min", [])
    feel_max = daily.get("apparent_temperature_max", [])
    feel_min = daily.get("apparent_temperature_min", [])
    weather_codes = daily.get("weather_code", [])
    uvs = daily.get("uv_index_max", [])
    sunrises = daily.get("sunrise", [])
    sunsets = daily.get("sunset", [])
    wind_max = daily.get("wind_speed_10m_max", [])
    wind_dir = daily.get("wind_direction_10m_dominant", [])

    for i in range(min(len(dates), 7)):
        wc = weather_codes[i] if i < len(weather_codes) else 0
        day_icon, day_desc = WMO_CODES.get(wc, ("❓", "未知"))

        # 中文日期
        dt = dates[i]
        weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        try:
            dt_obj = datetime.strptime(dt, "%Y-%m-%d")
            weekday = weekday_names[dt_obj.weekday()]
        except:
            weekday = ""

        day_data = {
            "date": dt,
            "weekday": weekday,
            "weather": f"{day_icon} {day_desc}",
            "temp_max": f"{max_temps[i] if i < len(max_temps) else '?'}°C",
            "temp_min": f"{min_temps[i] if i < len(min_temps) else '?'}°C",
            "feels_like": f"{feel_min[i] if i < len(feel_min) else '?'}~{feel_max[i] if i < len(feel_max) else '?'}°C",
            "uv_index": uvs[i] if i < len(uvs) else None,
            "sunrise": sunrises[i].split("T")[1] if i < len(sunrises) and "T" in sunrises[i] else None,
            "sunset": sunsets[i].split("T")[1] if i < len(sunsets) and "T" in sunsets[i] else None,
            "wind_max": f"{wind_max[i] if i < len(wind_max) else '?'} km/h",
        }
        # 只有今天的数据才加入实时体感
        if i == 0:
            result["current"]["weather"] = day_data["weather"]

        result["forecast"].append(day_data)

    # 添加数据源信息
    result["source"] = "Open-Meteo (https://open-meteo.com)"

    return result


def print_weather(data):
    """美化输出天气数据"""
    if "error" in data:
        print(f"❌ {data['error']}")
        return

    city = data["city"]
    qtime = data["query_time"]
    cur = data["current"]

    print(f"\n{'═'*52}")
    print(f"  🌍  {city} 天气预报")
    print(f"  🕐  更新: {qtime}")
    print(f"{'═'*52}")

    # 当前天气
    print(f"\n  🎯  【实时天气】")
    print(f"      🌡  温度: {cur['temperature']}  (体感 {cur['feels_like']})")
    print(f"      ☁️   天气: {cur['weather']}")
    print(f"      💧  湿度: {cur['humidity']}")
    print(f"      🌬  风速: {cur['wind_speed']}")
    if cur.get('pressure'):
        print(f"      🔵  气压: {cur['pressure']}")

    # 7天预报
    print(f"\n  📅  【7天预报】")
    print(f"  {'─'*48}")
    header = f"  {'日期':<12} {'星期':<6} {'天气':<18} {'气温':<14} {'风速':<10}"
    print(header)
    print(f"  {'─'*48}")

    for day in data["forecast"]:
        date_display = day['date'][5:]  # 去掉年份
        line = (f"  {date_display:<12} {day['weekday']:<6} "
                f"{day['weather']:<18} "
                f"{day['temp_min']}~{day['temp_max']:<8} "
                f"{day['wind_max']:<10}")
        print(line)

    print(f"  {'─'*48}")
    print(f"  📊  紫外线: ", end="")
    uv_values = [d['uv_index'] for d in data['forecast'] if d['uv_index'] is not None]
    if uv_values:
        uv_str = " → ".join([f"{uv}" for uv in uv_values])
        print(f"{uv_str}")
    else:
        print("N/A")

    # 日出日落（只显示今天）
    today = data['forecast'][0]
    if today.get('sunrise') and today.get('sunset'):
        print(f"  🌅  日出/日落: {today['sunrise']} / {today['sunset']}")

    print(f"\n  📡  数据源: {data['source']}")
    print(f"{'═'*52}\n")


def save_to_json(data, filename=None):
    """保存天气数据为JSON文件"""
    if "error" in data:
        print(f"❌ 无法保存: {data['error']}")
        return None

    city = data["city"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if not filename:
        filename = f"weather_{city}_{timestamp}.json"

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✅ 已保存到: {os.path.abspath(filename)}")
    return filename


def list_cities():
    """列出所有支持的城市"""
    provinces = {
        "北京": ["北京", "朝阳", "海淀", "丰台", "通州", "大兴"],
        "上海": ["上海", "浦东", "闵行"],
        "天津": ["天津"],
        "重庆": ["重庆"],
        "东北": ["哈尔滨", "长春", "沈阳", "大连", "鞍山"],
        "华北": ["石家庄", "保定", "唐山", "太原", "呼和浩特"],
        "华东": ["南京", "苏州", "无锡", "常州", "杭州", "宁波", "绍兴", "温州",
                 "合肥", "芜湖", "济南", "青岛", "福州", "厦门", "泉州",
                 "南昌", "九江", "赣州"],
        "华中": ["郑州", "洛阳", "开封", "武汉", "襄阳", "长沙"],
        "华南": ["广州", "深圳", "珠海", "东莞", "佛山", "中山", "惠州",
                 "汕头", "湛江", "南宁", "柳州", "桂林", "海口", "三亚",
                 "香港", "澳门", "台北"],
        "西南": ["成都", "绵阳", "贵阳", "遵义", "昆明", "拉萨"],
        "西北": ["西安", "兰州", "西宁", "银川", "乌鲁木齐"],
    }
    print(f"\n📋 支持的城市 ({len(CITIES)} 个):\n")
    for region, cities in provinces.items():
        existing = [c for c in cities if c in CITIES]
        if existing:
            print(f"  【{region}】{' / '.join(existing)}")
    print()


def main():
    args = sys.argv[1:]

    if not args or "--help" in args or "-h" in args:
        print("""
Python天气数据获取脚本 v2.0
===============================
基于 Open-Meteo 免费API，无需API Key

用法:
  python weather_fetch.py <城市名>            查询单个城市
  python weather_fetch.py <城市1> <城市2>     批量查询
  python weather_fetch.py --list              查看支持的城市
  python weather_fetch.py --save <城市名>      查询并保存JSON
  python weather_fetch.py --json <城市名>      纯JSON输出(供其他程序调用)

示例:
  python weather_fetch.py 北京
  python weather_fetch.py 上海 深圳 广州
  python weather_fetch.py --save 成都
  python weather_fetch.py --json 上海
""")
        return

    if "--list" in args:
        list_cities()
        return

    save_mode = "--save" in args
    json_mode = "--json" in args
    cities = [a for a in args if a not in ("--save", "--json")]

    results = []
    for i, city in enumerate(cities):
        data = fetch_weather(city)
        results.append(data)
        if json_mode:
            continue
        print_weather(data)
        if save_mode:
            save_to_json(data)

    # JSON批量输出
    if json_mode:
        if len(results) == 1:
            print(json.dumps(results[0], ensure_ascii=False, indent=2))
        else:
            print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
