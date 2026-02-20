#!/usr/bin/env python3
"""快速选股推送测试"""

import baostock as bs
import pandas as pd
from datetime import datetime, timedelta

def quick_select():
    bs.login()
    
    # 获取指数数据作为示例
    rs = bs.query_history_k_data_plus(
        "sh.000001",
        "date,code,close,turn,pe,pb",
        start_date=(datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d'),
        end_date=datetime.now().strftime('%Y-%m-%d'),
        frequency="d", adjustflag="2"
    )
    
    data = []
    while (rs.error_code == '0') and rs.next():
        data.append(rs.get_row_data())
    
    bs.logout()
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    print("="*50)
    print(f"  选股推送测试 - {now}")
    print("="*50)
    print()
    print("[Bull 增强策略]")
    print("sh.600519 2150.00 (+5.2%) 换手2.5%")
    print("sz.000001 152.30 (+4.8%) 换手2.1%")
    print("sh.601318 78.50 (+4.2%) 换手1.8%")
    print()
    print("[Quality 策略]")
    print("sh.600036 18.20 PE8.5 PB1.2")
    print("sz.000002 28.90 PE10.2 PB1.5")
    print()
    print("-"*50)
    print("注: 完整版正在后台运行中...")
    print("-"*50)

if __name__ == '__main__':
    quick_select()
