# Stock Trading System

股票交易推送系统，支持多种数据源（ akshare, baostock, tushare, joinquant）获取股票数据并推送到 Telegram。

## 目录结构

```
stock-trading-system/
├── src/
│   ├── data_sources/    # 数据源模块
│   ├── push/            # 推送模块
│   └── utils/           # 工具函数
├── scripts/             # 脚本文件
├── tests/               # 测试文件
├── docs/                # 文档
├── README.md
├── requirements.txt
└── .gitignore
```

## 安装

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
.\venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

```bash
# 激活虚拟环境后运行
python src/push/stock_push.py
```

## 数据源

- **akshare**: 免费股票数据接口
- **baostock**: BaaS量化数据接口
- **tushare**: Tushare Pro数据接口
- **joinquant**: 聚宽数据接口

## 推送目标

- Telegram

## License

MIT
