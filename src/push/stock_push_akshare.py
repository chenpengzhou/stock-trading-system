#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - AkShare 免费开源版
"""

import sys
import requests
import akshare as ak
from datetime import datetime

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"


def get_all_stocks():
    """获取全部A股列表"""
    print("📊 获取全部A股列表...")
    
    # 使用东方财富的A股列表
    df = ak.stock_zh_a_spot_em()
    
    # 过滤有效股票
    df = df[df['代码'].str.startswith(('sh', 'sz'))]
    
    print(f"✅ 获取 {len(df)} 只股票")
    return df


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    print(f"[{now}] AkShare 免费版...")
    
    # 获取全部A股
    df = get_all_stocks()
    
    if df is None or df.empty:
        print("❌ 获取失败")
        sys.exit(1)
    
    # 策略选股
    print("📊 应用策略...")
    
    # BULL: 成交额最高
    bull = df.nlargest(10, '成交额')
    
    # QUALITY: 低价股（有成交量）
    quality = df[df['成交量'] > df['成交量'].median()].nsmallest(10, '最新价')
    
    # 生成消息
    msg = f"""========================================
 每日选股推送 - {now}
========================================

✅ 真实数据 - AkShare (免费开源)
📊 全市场: {len(df)} 只

[BULL 增强 TOP 10 - 成交额最高]

"""
    for i, (_, row) in enumerate(bull.iterrows(), 1):
        msg += f"{i}. {row['代码']} {row['最新价']:.2f}元\n"
    
    msg += """
[QUALITY TOP 10 - 低价股]

"""
    for i, (_, row) in enumerate(quality.iterrows(), 1):
        msg += f"{i}. {row['代码']} {row['最新价']:.2f}元\n"
    
    msg += "========================================\n@a_stock_monitor_bot"
    
    # 推送
    print("📤 推送 Telegram...")
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=30)
    
    if r.json().get("ok"):
        print("✅ 推送成功!")
    else:
        print("❌ 推送失败")
        sys.exit(1)


if __name__ == '__main__':
    main()
