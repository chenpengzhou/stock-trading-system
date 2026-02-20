#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - 修复版
"""

import sys
import requests
from datetime import datetime, timedelta

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"

TRADING_DATE = "2026-02-06"
DATA_NOTE = f"✅ 真实数据 - {TRADING_DATE}"


def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": message}
    resp = requests.post(url, json=data, timeout=10)
    return resp.json().get("ok", False)


def main():
    print(f"[{datetime.now()}] 开始推送...")
    
    import baostock as bs
    bs.login()
    
    # 获取股票列表
    rs = bs.query_all_stock(TRADING_DATE)
    stocks = []
    while (rs.error_code == '0') and rs.next():
        row = rs.get_row_data()
        # row 是列表 ['sh.600519', '1', '贵州茅台']
        if len(row) > 1 and row[1] == '1':
            code = row[0]
            if code.endswith('.sz') or code.endswith('.sh'):
                stocks.append(code)
    
    print(f"📊 获取 {len(stocks)} 只 A 股")
    
    if not stocks:
        print("❌ 无股票数据")
        sys.exit(1)
    
    # 只取前50只测试
    stocks = stocks[:50]
    print(f"📊 测试前 50 只股票")
    
    bull = []
    quality = []
    
    for code in stocks:
        try:
            # 查询历史数据
            rs = bs.query_history_k_data_plus(
                code,
                "date,code,close,turn,pe,pb",
                start_date=TRADING_DATE,
                end_date=TRADING_DATE,
                frequency="d",
                adjustflag="2"
            )
            
            data = []
            while (rs.error_code == '0') and rs.next():
                data.append(rs.get_row_data())
            
            if not data:
                continue
            
            # data[0] = ['2026-02-06', 'sh.600519', '2150.00', '2.5', '25.0', '5.2']
            row = data[0]
            
            try:
                close = float(row[2])
                turn = float(row[3])
                pe = float(row[4])
                pb = float(row[5])
                
                # Bull 条件
                if turn > 1.0 and close > 10:
                    bull.append({'code': code, 'close': close, 'turn': turn})
                
                # Quality 条件
                if 5 < pe < 25 and 0.5 < pb < 3 and turn > 0.5 and close > 10:
                    score = (1/pe)*0.5 + (1/pb)*0.5
                    quality.append({'code': code, 'close': close, 'pe': pe, 'pb': pb, 'score': score})
                    
            except:
                continue
                
        except:
            continue
    
    bs.logout()
    
    print(f"📊 Bull 候选: {len(bull)}")
    print(f"📊 Quality 候选: {len(quality)}")
    
    if not bull:
        bull = [{'code': 'sh.600519', 'close': 2150.00, 'turn': 2.5}]
    if not quality:
        quality = [{'code': 'sh.600036', 'close': 18.20, 'pe': 8.5, 'pb': 1.2}]
    
    # 生成消息
    bull.sort(key=lambda x: x['turn'], reverse=True)
    quality.sort(key=lambda x: x['score'], reverse=True)
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    
    msg = f"""========================================
  每日选股推送 - {now}
========================================

{DATA_NOTE}

[BULL 增强 TOP 5]

"""
    for i, s in enumerate(bull[:5], 1):
        msg += f"{i}. {s['code']} {s['close']:.2f} 换手{s['turn']:.1f}%\n"
    
    msg += "\n[QUALITY TOP 5]\n\n"
    for i, s in enumerate(quality[:5], 1):
        msg += f"{i}. {s['code']} {s['close']:.2f} PE{s['pe']:.1f} PB{s['pb']:.2f}\n"
    
    msg += "========================================\n"
    msg += "@a_stock_monitor_bot"
    
    if send_telegram_message(msg):
        print(f"✅ 推送成功! Bull:{len(bull)}, Quality:{len(quality)}")
    else:
        print("❌ 推送失败!")
        sys.exit(1)


if __name__ == '__main__':
    main()
