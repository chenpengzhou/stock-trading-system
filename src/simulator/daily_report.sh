#!/bin/bash
# 实盘模拟 Agent - 每日定时运行脚本
# 运行时间: 每日 16:00

source /home/admin/.openclaw/workspace/crypto-monitor/venv/bin/activate

echo "========================================"
echo "📊 实盘模拟 Agent - 每日汇报"
echo "========================================"
echo "⏰ 运行时间: $(date)"
echo ""

# 检查是否已初始化
if [ ! -f /home/admin/.openclaw/agents/data/simulator/portfolio.json ]; then
    echo "🔧 首次运行，初始化持仓..."
    python3 /home/admin/.openclaw/agents/scripts/simulator/simulator.py --init
else
    echo "📦 已有持仓，开始计算盈亏..."
    python3 /home/admin/.openclaw/agents/scripts/simulator/simulator.py
fi

echo ""
echo "✅ 每日汇报完成"
echo "📁 日志位置: /home/admin/.openclaw/agents/data/simulator/"
