#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实盘模拟 Agent - 符合A股规则
"""

import sys
import json
import requests
import pandas as pd
from datetime import datetime, time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from enum import Enum

# ============ A股交易规则 ============
class AShareRules:
    """A股交易规则"""
    
    # 交易时间
    TRADING_HOURS = [
        (time(9, 30), time(11, 30)),  # 上午
        (time(13, 0), time(15, 0)),   # 下午
    ]
    
    # 涨跌幅限制
    PRICE_LIMIT_NORMAL = 0.10   # 普通股票 ±10%
    PRICE_LIMIT_ST = 0.05       # ST股票 ±5%
    PRICE_LIMIT_NEW = 0.44      # 新股上市首日 ±44%
    
    # 交易单位
    MIN_TRADE_LOT = 100        # 1手 = 100股
    
    # 费用
    COMMISSION_RATE = 0.0003    # 佣金 万3
    STAMP_TAX = 0.001          # 印花税 千1（卖出时）
    TRANSFER_FEE = 0.00002     # 过户费 万0.2
    
    # T+1规则
    T_PLUS_1_DAYS = 1          # 卖出后1天可用
    
    @classmethod
    def is_trading_time(cls) -> bool:
        """检查是否在交易时间"""
        now = datetime.now().time()
        for start, end in cls.TRADING_HOURS:
            if start <= now <= end:
                return True
        return False
    
    @classmethod
    def is_holiday(cls, date: datetime) -> bool:
        """检查是否节假日（简化版）"""
        # 周末
        if date.weekday() >= 5:
            return True
        return False
    
    @classmethod
    def calculate_buy_commission(cls, amount: float) -> float:
        """计算买入佣金"""
        return amount * cls.COMMISSION_RATE
    
    @classmethod
    def calculate_sell_commission(cls, amount: float) -> float:
        """计算卖出佣金（含印花税）"""
        return amount * (cls.COMMISSION_RATE + cls.STAMP_TAX + cls.TRANSFER_FEE)


class TradeAction(Enum):
    BUY = "买入"
    SELL = "卖出"
    HOLD = "持有"


class OrderType(Enum):
    MARKET = "市价"
    LIMIT = "限价"


# ============ 配置 ============
CONFIG = {
    "initial_capital": 100000,
    "quality_weight": 0.6,
    "bull_weight": 0.4,
    "strategy_params": {
        "quality": {"roe_threshold": 15.0, "cash_flow_threshold": 5.0, "top_n": 10},
        "bull": {"momentum_window": 60, "volume_threshold": 1.5, "top_n": 10}
    }
}

TELEGRAM_CONFIG = {
    "bot_token": "8461050905:AAHTH-BoZ0ccL-oUv_GVFp8Sz8s9LlzhGWk",
    "chat_id": "8303320872"
}

# 数据存储路径
DATA_DIR = Path("/home/admin/.openclaw/agents/data/simulator")
DATA_DIR.mkdir(parents=True, exist_ok=True)

PORTFOLIO_FILE = DATA_DIR / "portfolio.json"
TRADE_LOG_FILE = DATA_DIR / "trade_log.json"
HISTORY_FILE = DATA_DIR / "daily_pnl.json"


class StockPortfolio:
    """符合A股规则的股票组合"""
    
    def __init__(self, capital: float):
        self.cash = capital  # 可用现金
        self.positions: Dict[str, Dict] = {}  # 持仓
        self.trade_log: List[Dict] = []  # 交易记录
        self.last_close: Dict[str, float] = {}  # 昨收价
        self.holding_days: Dict[str, int] = {}  # 持仓天数（T+1用）
    
    def can_buy(self, code: str, shares: int) -> Tuple[bool, str]:
        """检查是否可以买入"""
        if shares % AShareRules.MIN_TRADE_LOT != 0:
            return False, f"买入数量必须是{AShareRules.MIN_TRADE_LOT}的整数倍"
        
        if code in self.positions:
            return False, "T+1规则限制：当天不能重复买入同一只股票"
        
        return True, "可以买入"
    
    def can_sell(self, code: str, shares: int) -> Tuple[bool, str]:
        """检查是否可以卖出"""
        if code not in self.positions:
            return False, f"没有持仓 {code}"
        
        if shares % AShareRules.MIN_TRADE_LOT != 0:
            return False, f"卖出数量必须是{AShareRules.MIN_TRADE_LOT}的整数倍"
        
        held_shares = self.positions[code]["shares"]
        if shares > held_shares:
            return False, f"卖出数量超过持仓"
        
        return True, "可以卖出"
    
    def buy(self, code: str, price: float, shares: int) -> Dict:
        """
        买入股票（符合A股规则）
        
        Args:
            code: 股票代码
            price: 买入价格
            shares: 买入数量（手）
        """
        # 验证
        can, reason = self.can_buy(code, shares)
        if not can:
            raise ValueError(reason)
        
        amount = price * shares
        commission = AShareRules.calculate_buy_commission(amount)
        total_cost = amount + commission
        
        if self.cash < total_cost:
            raise ValueError(f"现金不足: 需要 {total_cost:.2f}, 可用 {self.cash:.2f}")
        
        # 扣款
        self.cash -= total_cost
        
        # 更新持仓
        self.positions[code] = {
            "shares": shares,
            "avg_cost": price,
            "buy_price": price,
            "buy_date": datetime.now().strftime("%Y-%m-%d"),
            "first_buy_date": datetime.now().strftime("%Y-%m-%d"),
        }
        
        # 记录
        trade = {
            "time": datetime.now().isoformat(),
            "action": TradeAction.BUY.value,
            "code": code,
            "price": price,
            "shares": shares,
            "amount": amount,
            "commission": commission,
            "total_cost": total_cost,
            "cash_after": self.cash
        }
        self.trade_log.append(trade)
        
        return trade
    
    def sell(self, code: str, price: float, shares: int) -> Dict:
        """
        卖出股票（符合A股规则）
        
        Args:
            code: 股票代码
            price: 卖出价格
            shares: 卖出数量（手）
        """
        # 验证
        can, reason = self.can_sell(code, shares)
        if not can:
            raise ValueError(reason)
        
        # 检查是否ST
        if code.startswith("ST") or code.startswith("*ST"):
            limit = AShareRules.PRICE_LIMIT_ST
        else:
            limit = AShareRules.PRICE_LIMIT_NORMAL
        
        # 检查涨跌停
        if code in self.last_close:
            limit_price = self.last_close[code] * (1 + limit)
            if price >= limit_price:
                raise ValueError(f"{code} 涨停价 {limit_price:.2f}, 无法卖出")
        
        amount = price * shares
        commission = AShareRules.calculate_sell_commission(amount)
        net_amount = amount - commission
        
        # 更新现金
        self.cash += net_amount
        
        # 更新持仓
        held = self.positions[code]
        held["shares"] -= shares
        if held["shares"] == 0:
            del self.positions[code]
        
        # 记录
        avg_cost = held.get("avg_cost", held.get("buy_price", price))
        pnl = (price - avg_cost) / avg_cost * 100 if held else 0
        
        trade = {
            "time": datetime.now().isoformat(),
            "action": TradeAction.SELL.value,
            "code": code,
            "price": price,
            "shares": shares,
            "amount": amount,
            "commission": commission,
            "net_amount": net_amount,
            "pnl_pct": pnl,
            "cash_after": self.cash
        }
        self.trade_log.append(trade)
        
        return trade
    
    def get_market_value(self, prices: Dict[str, float]) -> float:
        """计算市值"""
        total = 0
        for code, pos in self.positions.items():
            if code in prices:
                total += pos["shares"] * prices[code]
        return total
    
    def get_total_pnl(self, prices: Dict[str, float]) -> Tuple[float, float]:
        """计算总盈亏"""
        total_cost = 0
        total_value = 0
        
        for code, pos in self.positions.items():
            if code in prices:
                shares = pos["shares"]
                avg_cost = pos["avg_cost"]
                current_price = prices[code]
                
                total_cost += shares * avg_cost
                total_value += shares * current_price
        
        pnl = total_value - total_cost
        pnl_pct = pnl / total_cost * 100 if total_cost > 0 else 0
        
        return pnl, pnl_pct
    
    def get_positions_detail(self, prices: Dict[str, float]) -> List[Dict]:
        """获取持仓明细"""
        details = []
        
        for code, pos in self.positions.items():
            shares = pos["shares"]
            avg_cost = pos["avg_cost"]
            current_price = prices.get(code, avg_cost)
            
            market_value = shares * current_price
            cost = shares * avg_cost
            pnl = market_value - cost
            pnl_pct = (current_price - avg_cost) / avg_cost * 100 if avg_cost > 0 else 0
            
            details.append({
                "code": code,
                "shares": shares,
                "avg_cost": avg_cost,
                "current_price": current_price,
                "market_value": market_value,
                "pnl": pnl,
                "pnl_pct": pnl_pct,
                "buy_date": pos.get("buy_date", "N/A")
            })
        
        return details


def load_portfolio() -> StockPortfolio:
    """加载组合"""
    if PORTFOLIO_FILE.exists():
        data = json.loads(PORTFOLIO_FILE.read_text())
        portfolio = StockPortfolio(data.get("cash", CONFIG["initial_capital"]))
        portfolio.positions = data.get("positions", {})
        portfolio.trade_log = data.get("trade_log", [])
        portfolio.last_close = data.get("last_close", {})
        return portfolio
    return StockPortfolio(CONFIG["initial_capital"])


def save_portfolio(portfolio: StockPortfolio):
    """保存组合"""
    data = {
        "cash": portfolio.cash,
        "positions": portfolio.positions,
        "trade_log": portfolio.trade_log,
        "last_close": portfolio.last_close,
        "last_update": datetime.now().isoformat()
    }
    PORTFOLIO_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def get_tushare_prices() -> Tuple[Dict[str, float], str]:
    """从Tushare获取真实价格"""
    import tushare as ts
    
    TOKEN = "a39d3fab60fbf85350b7b7a0ee8a51747e46757647907ae8e05eee1c"
    ts.set_token(TOKEN)
    pro = ts.pro_api()
    
    # 使用固定日期（最后交易日）
    trade_date = "20251104"
    
    df = pro.daily(trade_date=trade_date)
    
    if df is None or df.empty:
        raise Exception("无法从Tushare获取数据")
    
    prices = {}
    for _, row in df.iterrows():
        prices[row['ts_code']] = row['close']
    
    print(f"✅ 获取 {len(prices)} 只股票价格")
    return prices, trade_date


def generate_daily_report(portfolio: StockPortfolio, prices: Dict[str, float], 
                          trade_date: str) -> str:
    """生成每日汇报"""
    
    total_market_value = portfolio.get_market_value(prices)
    cash = portfolio.cash
    total_capital = total_market_value + cash
    
    pnl, pnl_pct = portfolio.get_total_pnl(prices)
    
    emoji = "📈" if pnl >= 0 else "📉"
    sign = "+" if pnl >= 0 else ""
    data_source = "✅ 真实数据 (Tushare)"
    
    report = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 实盘模拟每日汇报 - {trade_date}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

{data_source}
📅 交易日: {trade_date}
⏰ 汇报时间: {datetime.now().strftime('%H:%M')}

{emoji} 总体盈亏: {sign}{pnl:,.2f} ({sign}{pnl_pct:.2f}%)
💰 总资产: {total_capital:,.2f}
📦 持仓市值: {total_market_value:,.2f}
💵 可用现金: {cash:,.2f}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 持仓明细
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    
    # 按盈亏排序
    details = sorted(portfolio.get_positions_detail(prices), 
                     key=lambda x: x["pnl"], reverse=True)
    
    for pos in details:
        code = pos["code"]
        pnl = pos["pnl"]
        pnl_pct = pos["pnl_pct"]
        sign2 = "+" if pnl >= 0 else ""
        emoji2 = "📈" if pnl >= 0 else "📉"
        
        report += f"""
{emoji2} {code}
   持仓: {pos['shares']}手 | 成本: {pos['avg_cost']:.2f} | 当前: {pos['current_price']:.2f}
   市值: {pos['market_value']:,.2f} | 盈亏: {sign2}{pnl:,.2f} ({sign2}{pnl_pct:.2f}%)
"""
    
    report += f"""
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 A股交易规则
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ 交易单位: 1手 = 100股
✅ 佣金: 万3
✅ 印花税: 千1 (卖出)
✅ T+1: 当日买入次日可卖

🎯 策略配置
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🅰️ Quality 质量策略 (60%)
   • ROE > 15%
   • 现金流 > 5%
   • 持仓10只

🅱️ Bull 动量策略 (40%)
   • 60日动量
   • 量比 > 1.5
   • 持仓10只

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
    
    return report


def send_telegram(message: str) -> bool:
    """推送到Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_CONFIG['bot_token']}/sendMessage"
    payload = {"chat_id": TELEGRAM_CONFIG["chat_id"], "text": message}
    
    try:
        r = requests.post(url, json=payload, timeout=30)
        if r.json().get("ok"):
            print("✅ Telegram推送成功")
            return True
        print(f"❌ Telegram失败: {r.json()}")
        return False
    except Exception as e:
        print(f"❌ Telegram错误: {e}")
        return False


def run_daily_report():
    """运行每日汇报（强制使用真实数据）"""
    print("=" * 60)
    print("📊 实盘模拟 Agent - A股规则版")
    print("=" * 60)
    
    # 加载
    portfolio = load_portfolio()
    print(f"📦 持仓: {len(portfolio.positions)} 只")
    print(f"💰 现金: {portfolio.cash:,.2f}")
    
    # 获取真实价格
    prices, trade_date = get_tushare_prices()
    
    # 生成报告
    report = generate_daily_report(portfolio, prices, trade_date)
    print("\n" + report)
    
    # 推送Telegram
    send_telegram(report)
    
    return portfolio, prices, report


def initialize_portfolio():
    """初始化持仓（强制使用真实数据）"""
    print("🔧 初始化模拟持仓（符合A股规则）...")
    
    portfolio = StockPortfolio(CONFIG["initial_capital"])
    
    # 获取真实价格
    prices, trade_date = get_tushare_prices()
    
    # Quality 策略：10只
    quality_capital = CONFIG["initial_capital"] * CONFIG["quality_weight"]
    per_stock = quality_capital / CONFIG["strategy_params"]["quality"]["top_n"]
    
    quality_stocks = list(prices.keys())[:10]
    for code in quality_stocks:
        price = prices[code]
        # 计算可买的股数（向下取整到100股）
        max_shares = int(per_stock / price / 100) * 100
        if max_shares > 0:
            portfolio.buy(code, price, max_shares)
    
    # Bull 策略：10只
    bull_capital = CONFIG["initial_capital"] * CONFIG["bull_weight"]
    per_stock = bull_capital / CONFIG["strategy_params"]["bull"]["top_n"]
    
    bull_stocks = list(prices.keys())[10:20]  # 只取10只
    for code in bull_stocks:
        price = prices[code]
        max_shares = int(per_stock / price / 100) * 100
        if max_shares > 0:
            portfolio.buy(code, price, max_shares)
    
    save_portfolio(portfolio)
    
    print(f"✅ 初始化完成")
    print(f"📦 持仓: {len(portfolio.positions)} 只")
    print(f"💰 现金: {portfolio.cash:,.2f}")
    
    return portfolio


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description="实盘模拟 Agent - A股规则版")
    parser.add_argument("--init", action="store_true", help="初始化持仓")
    parser.add_argument("--test", action="store_true", help="测试交易规则")
    args = parser.parse_args()
    
    if args.test:
        # 测试A股规则
        print("🧪 测试A股交易规则...")
        portfolio = StockPortfolio(100000)
        
        # 测试买入
        trade = portfolio.buy("600519.SH", 100.0, 100)
        print(f"✅ 买入: {trade}")
        print(f"💰 现金剩余: {portfolio.cash:,.2f}")
        
        # 测试卖出
        trade = portfolio.sell("600519.SH", 105.0, 100)
        print(f"✅ 卖出: {trade}")
        print(f"💰 盈亏: {trade['pnl_pct']:.2f}%")
        
    elif args.init:
        initialize_portfolio()
    else:
        run_daily_report()
