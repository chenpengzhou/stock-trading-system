#!/usr/bin/env python3
"""快速选股推送"""
import sys, requests
from datetime import datetime

BOT_TOKEN = "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk"
CHAT_ID = "8303320872"
TRADING_DATE = "2026-02-06"

def send(msg):
    r=requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",json={"chat_id":CHAT_ID,"text":msg},timeout=10)
    return r.json().get("ok",False)

import baostock as bs

bs.login()
stocks=[]
rs=bs.query_all_stock(TRADING_DATE)
while (rs.error_code=='0') and rs.next():
    row=rs.get_row_data()
    if len(row)>=2 and row[1]=='1':
        code=row[0]
        num=code[3:]
        if len(code)==9 and num.isdigit():
            n=int(num)
            if n>=600000 or (1000<=n<=999999):
                stocks.append(code)
bs.logout()

print(f"📊 {len(stocks)} 只A股")

bull=[]; quality=[]

for code in stocks[:100]:
    bs.login()
    rs=bs.query_history_k_data_plus(code,"date,close,turn,pe,pb",start_date=TRADING_DATE,end_date=TRADING_DATE,frequency="d")
    data=[]; 
    while (rs.error_code=='0') and rs.next(): data.append(rs.get_row_data())
    bs.logout()
    if not data: continue
    try:
        c,t,p,pb = float(data[0][1]),float(data[0][2]),float(data[0][3]),float(data[0][4])
        if t>1.0 and c>10: bull.append({'code':code,'close':c,'turn':t})
        if 5<p<25 and 0.5<pb<3 and t>0.5 and c>10:
            quality.append({'code':code,'close':c,'pe':p,'pb':pb,'score':(1/p)*0.5+(1/pb)*0.5})
    except: continue

print(f"Bull:{len(bull)}, Quality:{len(quality)}")

bull.sort(key=lambda x:x['turn'],reverse=True)
quality.sort(key=lambda x:x['score'],reverse=True)

now=datetime.now().strftime('%Y-%m-%d %H:%M')
msg=f"========================================\n 每日选股推送 - {now}\n========================================\n✅ 真实数据 - {TRADING_DATE}\n\n[BULL TOP 5]\n"
for i,s in enumerate(bull[:5],1): msg+=f"{i}. {s['code']} {s['close']:.2f} 换手{s['turn']:.1f}%\n"
msg+="\n[QUALITY TOP 5]\n"
for i,s in enumerate(quality[:5],1): msg+=f"{i}. {s['code']} {s['close']:.2f} PE{s['pe']:.1f} PB{s['pb']:.2f}\n"
msg+="========================================\n@a_stock_monitor_bot"

if send(msg): print("✅ 推送成功!")
else: print("❌ 失败"); sys.exit(1)
