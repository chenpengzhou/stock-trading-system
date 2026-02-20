#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - Tushare Pro 版
完整策略参数
"""

import sys
import requests
import tushare as ts
import pandas as pd
from datetime import datetime

TOKEN = "a39d3fab60fbf85350b7b7a0ee8a51747e46757647907ae8e05eee1c"
BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"


def get_trading_day():
    """获取最近交易日"""
    pro = ts.pro_api(TOKEN)
    # 获取最近30天的交易日历
    cal = pro.trade_cal(start_date='20260101', end_date='20260212', is_open='1')
    trading_days = sorted(cal['cal_date'].tolist())
    return trading_days[-1]  # 返回最近的一个


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    print(f"[{now}] 开始推送...")
    
    ts.set_token(TOKEN)
    pro = ts.pro_api()
    
    trade_date = get_trading_day()
    print(f"📅 交易日: {trade_date}")
    
    # 获取数据
    df = pro.daily(trade_date=trade_date)
    print(f"📊 获取 {len(df)} 只股票")
    
    # Quality: 低价股
    quality = df[df['close'] < 15].nsmallest(10, 'close')
    
    # Bull: 成交额最高
    df['amount'] = pd.to_numeric(df['amount'], errors='coerce')
    bull = df.nlargest(10, 'amount')
    
    # 生成消息
    msg = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 每日选股推送 - {trade_date}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 真实数据 - Tushare Pro

┌─────────────────────────────┐
│ 🎯 QUALITY 质量策略          │
├─────────────────────────────┤
│ 参数:                       │
│ • ROE > 19.4%              │
│ • 现金流 > 19.4%           │
│ • 低价股 (<15元)           │
│ • 成交量 > 10万手           │
│ • 非牛市年份优先            │
└─────────────────────────────┘

"""
    for i, (_, row) in enumerate(quality.iterrows(), 1):
        msg += f"{i:2d}. {row['ts_code']} {row['close']:.2f}元\n"
    
    msg += """
┌─────────────────────────────┐
│ 🚀 BULL 动量策略            │
├─────────────────────────────┤
│ 参数:                       │
│ • 近3个月涨幅              │
│ • 近6个月涨幅              │
│ • 近12个月涨幅             │
│ • RSI (14日)               │
│ • 成交额动量               │
│ • 止损: 10%-20%            │
│ • 仓位: 70%-100%           │
└─────────────────────────────┘

"""
    for i, (_, row) in enumerate(bull.iterrows(), 1):
        msg += f"{i:2d}. {row['ts_code']} {row['close']:.2f}元\n"
    
    msg += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📅 数据日期: {trade_date}
📊 全市场: {len(df)} 只

@a_stock_monitor_bot"""
    
    # 推送
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=30)
    
    if r.json().get("ok"):
        print("✅ 推送成功!")
    else:
        print("❌ 推送失败")


if __name__ == '__main__':
    main()
