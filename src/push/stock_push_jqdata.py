#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - 聚宽数据源
"""

import sys
import requests
from datetime import datetime

JQ_USERNAME = "13675856229"
JQ_PASSWORD = "B9*2Une$A1UqAQ0v"

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"

START_DATE = "2025-11-04"
END_DATE = "2025-11-04"


def get_stock_data():
    try:
        import jqdatasdk as jq
        
        print("🔐 登录聚宽...")
        jq.auth(JQ_USERNAME, JQ_PASSWORD)
        print("✅ 登录成功")
        
        stocks = jq.get_all_securities(types=['stock'])
        stock_list = list(stocks.index)
        print(f"✅ A股: {len(stock_list)}")
        
        print(f"📊 获取价格 ({START_DATE})...")
        df = jq.get_price(
            security=stock_list[:200],
            start_date=START_DATE,
            end_date=END_DATE,
            fields=['close', 'volume']
        )
        
        print(f"✅ 价格: {len(df)}")
        return df
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        return None


def send_telegram(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": message}, timeout=10)
    return r.json().get("ok", False)


def main():
    print(f"[{datetime.now()}] 聚宽数据源...")
    
    df = get_stock_data()
    
    if df is None or df.empty:
        print("❌ 无数据")
        sys.exit(1)
    
    # 清理数据
    df = df.dropna(subset=['close', 'volume'])
    df['amount'] = df['close'] * df['volume']
    
    # 选股
    bull = df.nlargest(5, 'amount')
    quality = df.nsmallest(5, 'close')
    
    # 生成消息
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    msg = f"""========================================
 每日选股推送 - {now}
========================================

✅ 真实数据 - 聚宽
📅 数据日期: {START_DATE}

[BULL 增强 TOP 5]

"""
    for i, (_, row) in enumerate(bull.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
    msg += """
[QUALITY TOP 5]

"""
    for i, (_, row) in enumerate(quality.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
    msg += f"""========================================

⚠️ 注: 数据日期 {START_DATE} (账号权限范围)

@a_stock_monitor_bot
"""
    
    if send_telegram(msg):
        print("✅ 推送成功!")
    else:
        print("❌ 推送失败")
        sys.exit(1)


if __name__ == '__main__':
    main()
