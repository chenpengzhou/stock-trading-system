#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票选股推送 Bot - 生产版本
全市场策略选股
"""

import sys
import os
import json
import requests
from datetime import datetime

# 配置
BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"
PROGRESS_FILE = "/tmp/stock_push_progress.json"


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")


def get_all_stocks():
    """获取全部A股"""
    import baostock as bs
    
    lg = bs.login()
    if lg.error_code != '0':
        log(f"❌ 登录失败: {lg.error_msg}")
        return []
    
    rs = bs.query_stock_basic()
    stock_list = []
    while rs.error_code == '0' and rs.next():
        code = rs.get_row_data()[0]
        if code.startswith('sh.') or code.startswith('sz.'):
            stock_list.append(code)
    
    bs.logout()
    log(f"✅ 全部A股: {len(stock_list)} 只")
    return stock_list


def get_trading_day():
    """获取最近交易日"""
    import baostock as bs
    
    lg = bs.login()
    rs = bs.query_trade_dates()
    trade_date = None
    while rs.error_code == '0' and rs.next():
        if rs.get_row_data()[1] == '1':
            trade_date = rs.get_row_data()[0]
            break
    bs.logout()
    
    return trade_date or datetime.now().strftime('%Y-%m-%d')


def get_prices_in_batches(stock_list, trade_date, batch_size=100, max_stocks=None):
    """分批获取价格"""
    import baostock as bs
    
    lg = bs.login()
    
    if max_stocks:
        stock_list = stock_list[:max_stocks]
    
    total = len(stock_list)
    data_list = []
    completed = 0
    
    for i in range(0, total, batch_size):
        batch = stock_list[i:i+batch_size]
        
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
        
        completed = min(i + batch_size, total)
        pct = completed * 100 // total
        log(f"  进度: {completed}/{total} ({pct}%)")
        
        # 保存进度
        save_progress(completed, total)
        
        # 短暂休息
        import time
        time.sleep(0.1)
    
    bs.logout()
    return data_list


def save_progress(completed, total):
    """保存进度"""
    try:
        with open(PROGRESS_FILE, 'w') as f:
            json.dump({
                'completed': completed,
                'total': total,
                'timestamp': datetime.now().isoformat()
            }, f)
    except:
        pass


def load_progress():
    """加载进度"""
    try:
        if os.path.exists(PROGRESS_FILE):
            with open(PROGRESS_FILE, 'r') as f:
                return json.load(f)
    except:
        pass
    return None


def apply_strategy(df):
    """应用选股策略"""
    
    # 计算成交额
    df['amount'] = df['close'] * df['volume']
    
    # BULL 增强：成交额最高（资金流入最强的股票）
    bull = df.nlargest(10, 'amount')
    
    # QUALITY：低价股（有成交量支撑）
    quality = df[df['volume'] > df['volume'].median()].nsmallest(10, 'close')
    
    return bull, quality


def send_telegram(message):
    """发送 Telegram"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": CHAT_ID, "text": message}, timeout=30)
    return r.json().get("ok", False)


def main():
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    log(f"📊 生产版本启动...")
    
    import pandas as pd
    
    # 1. 获取交易日
    trade_date = get_trading_day()
    log(f"📅 交易日: {trade_date}")
    
    # 2. 获取全部A股
    stock_list = get_all_stocks()
    
    if not stock_list:
        log("❌ 获取股票列表失败")
        sys.exit(1)
    
    # 3. 获取价格（分批获取全部）
    log("📊 获取价格数据（全部A股）...")
    data_list = get_prices_in_batches(stock_list, trade_date, batch_size=100)
    
    if not data_list:
        log("❌ 获取价格失败")
        sys.exit(1)
    
    log(f"✅ 获取 {len(data_list)} 只股票价格")
    
    # 4. 应用策略
    log("📊 应用选股策略...")
    df = pd.DataFrame(data_list)
    bull, quality = apply_strategy(df)
    
    log(f"✅ BULL 增强: {len(bull)} 只")
    log(f"✅ QUALITY: {len(quality)} 只")
    
    # 5. 生成消息
    msg = f"""========================================
 每日选股推送 - {now}
========================================

✅ 真实数据 - BaoStock
📅 交易日: {trade_date}
📊 全市场: {len(df)} / {len(stock_list)} 只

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
    
    # 6. 推送
    log("📤 推送 Telegram...")
    if send_telegram(msg):
        log("✅ 推送成功!")
        
        # 清理进度文件
        if os.path.exists(PROGRESS_FILE):
            os.remove(PROGRESS_FILE)
    else:
        log("❌ 推送失败")
        sys.exit(1)


if __name__ == '__main__':
    main()
