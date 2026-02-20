#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - BaoStock 精简版
只获取活跃股票，约10分钟完成
"""

import sys
import requests
import baostock as bs
from datetime import datetime

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"


def get_trading_day():
    """获取交易日"""
    lg = bs.login()
    rs = bs.query_trade_dates()
    trade_date = None
    while rs.error_code == '0' and rs.next():
        if rs.get_row_data()[1] == '1':
            trade_date = rs.get_row_data()[0]
            break
    bs.logout()
    return trade_date or datetime.now().strftime('%Y-%m-%d')


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    print(f"[{now}] BaoStock 精简版...")
    
    lg = bs.login()
    print(f"登录: {lg.error_code}")
    
    # 获取交易日
    trade_date = get_trading_day()
    print(f"交易日: {trade_date}")
    
    # 获取活跃股票列表（分批获取，选择有成交量的）
    print("📊 获取活跃股票...")
    
    # 常用活跃股票代码池
    active_stocks = []
    
    # 沪深300成分股
    rs = bs.query_hs300_stocks()
    while rs.error_code == '0' and rs.next():
        active_stocks.append(rs.get_row_data()[0])
    
    # 中证500成分股
    rs = bs.query_zz500_stocks()
    while rs.error_code == '0' and rs.next():
        active_stocks.append(rs.get_row_data()[0])
    
    # 上证50成分股
    rs = bs.query_sz50_stocks()
    while rs.error_code == '0' and rs.next():
        active_stocks.append(rs.get_row_data()[0])
    
    # 去重，限制1000只
    active_stocks = list(set(active_stocks))[:1000]
    print(f"✅ 活跃股票: {len(active_stocks)} 只")
    
    # 获取价格
    print("📊 获取价格数据...")
    data_list = []
    for i, code in enumerate(active_stocks):
        rs = bs.query_history_k_data_plus(
            code, "date,code,close,volume",
            start_date=trade_date, end_date=trade_date, frequency="d"
        )
        while rs.error_code == '0' and rs.next():
            row = rs.get_row_data()
            if row[2]:
                data_list.append({
                    'code': code,
                    'close': float(row[2]),
                    'volume': float(row[3]) if row[3] else 0
                })
                break
        
        if (i + 1) % 100 == 0:
            print(f"  进度: {i+1}/{len(active_stocks)}")
    
    bs.logout()
    print(f"✅ 获取 {len(data_list)} 只价格")
    
    if not data_list:
        print("❌ 无数据")
        sys.exit(1)
    
    # 策略选股
    import pandas as pd
    df = pd.DataFrame(data_list)
    df['amount'] = df['close'] * df['volume']
    
    bull = df.nlargest(10, 'amount')
    quality = df[df['volume'] > df['volume'].median()].nsmallest(10, 'close')
    
    # 生成消息
    msg = f"""========================================
 每日选股推送 - {now}
========================================

✅ 真实数据 - BaoStock
📅 交易日: {trade_date}
📊 活跃股票: {len(df)} / {len(active_stocks)} 只

[BULL 增强 TOP 10 - 成交额最高]

"""
    for i, (_, row) in enumerate(bull.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
    msg += """
[QUALITY TOP 10 - 低价股]

"""
    for i, (_, row) in enumerate(quality.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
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
