#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - 快速版
"""

import sys
import requests
from datetime import datetime

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    print(f"[{now}] BaoStock...")
    
    import baostock as bs
    import pandas as pd
    
    # 1. 登录
    lg = bs.login()
    print(f"登录: {lg.error_code}")
    
    # 2. 获取交易日
    rs = bs.query_trade_dates()
    trade_date = None
    while rs.error_code == '0' and rs.next():
        if rs.get_row_data()[1] == '1':
            trade_date = rs.get_row_data()[0]
            break
    
    print(f"交易日: {trade_date}")
    
    # 3. 获取全部A股
    print("获取A股列表...")
    rs = bs.query_stock_basic()
    stock_list = []
    while rs.error_code == '0' and rs.next():
        code = rs.get_row_data()[0]
        if code.startswith('sh.') or code.startswith('sz.'):
            stock_list.append(code)
    
    print(f"✅ A股: {len(stock_list)} 只")
    
    # 4. 获取价格（分批获取，先测试100只）
    print("获取价格数据...")
    data_list = []
    batch_size = 50
    max_stocks = 200  # 先处理200只
    
    for i in range(0, min(len(stock_list), max_stocks), batch_size):
        batch = stock_list[i:i+batch_size]
        print(f"  批次 {i//batch_size + 1}: {len(batch)} 只...")
        
        for code in batch:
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
    
    bs.logout()
    print(f"✅ 获取 {len(data_list)} 只股票价格")
    
    if not data_list:
        print("❌ 无数据")
        sys.exit(1)
    
    # 5. 策略选股
    df = pd.DataFrame(data_list)
    df['amount'] = df['close'] * df['volume']
    
    bull = df.nlargest(10, 'amount')
    quality = df[df['volume'] > 100000].nsmallest(10, 'close')
    
    # 6. 推送
    msg = f"""========================================
 每日选股推送 - {now}
========================================

✅ 真实数据 - BaoStock
📅 交易日: {trade_date}
📊 全市场: {len(df)} / {len(stock_list)} 只

[BULL 增强 TOP 10 - 成交额]

"""
    for i, (_, row) in enumerate(bull.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
    msg += """
[QUALITY TOP 10 - 低价]

"""
    for i, (_, row) in enumerate(quality.iterrows(), 1):
        msg += f"{i}. {row['code']} {row['close']:.2f}元\n"
    
    msg += "========================================\n@a_stock_monitor_bot"
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": message}, timeout=10)
    
    if r.json().get("ok"):
        print("✅ 推送成功!")
    else:
        print("❌ 推送失败")
        sys.exit(1)


if __name__ == '__main__':
    main()
