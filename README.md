# Polymarket Stage 1: Architecture and On-chain Data Decoding

本项目实现了Polymarket链上数据的解码功能，包括交易解码器和市场参数解码器。

## 项目结构

```
ab/
├── src/
│   ├── ctf/
│   │   ├── __init__.py
│   │   └── derive.py          # CTF Token ID计算工具
│   ├── indexer/
│   │   ├── __init__.py
│   │   └── gamma.py           # Gamma API集成
│   ├── trade_decoder.py       # 任务A: 交易解码器
│   ├── market_decoder.py      # 任务B: 市场解码器
│   └── demo.py                # 综合演示脚本
├── data/                      # 输出数据目录
├── requirements.txt           # Python依赖
├── .env.example              # 环境变量示例
└── README.md                 # 本文件
```

## 安装

1. 安装依赖：
```bash
pip install -r requirements.txt
```

2. 配置环境变量：
```bash
cp .env.example .env
# 编辑 .env 文件，填入有效的 RPC_URL
```

## 使用方法

### 任务A: 交易解码器

解析指定交易的OrderFilled事件：

```bash
# 基础用法
python -m src.trade_decoder --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946

# 输出到文件
python -m src.trade_decoder \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --output ./data/trades.json
```

输出格式：
```json
[
  {
    "tx_hash": "0x916cad...",
    "log_index": 123,
    "exchange": "0xC5d563A36AE78145C45a50134d48A1215220f80a",
    "maker": "0x...",
    "taker": "0x...",
    "maker_asset_id": "0",
    "taker_asset_id": "12345...",
    "maker_amount": "1000000",
    "taker_amount": "1000000",
    "price": "1.0",
    "token_id": "12345...",
    "side": "BUY"
  }
]
```

### 任务B: 市场解码器

通过Gamma API slug获取市场信息并计算TokenId：

```bash
# 通过市场slug
python -m src.market_decoder \
    --market-slug will-there-be-another-us-government-shutdown-by-january-31

# 通过交易哈希解析ConditionPreparation事件
python -m src.market_decoder \
    --tx-hash <condition_preparation_tx_hash> \
    --log-index <log_index>

# 输出到文件
python -m src.market_decoder \
    --market-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --output ./data/market.json
```

输出格式：
```json
{
  "conditionId": "0xabc...123",
  "oracle": "0x157Ce2d672854c848c9b79C49a8Cc6cc89176a49",
  "questionId": "0xdef...456",
  "outcomeSlotCount": 2,
  "collateralToken": "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174",
  "yesTokenId": "0xYYY...",
  "noTokenId": "0xZZZ...",
  "gamma": { ... }
}
```

### 综合演示

运行完整demo，同时执行交易解析和市场解码：

```bash
python -m src.demo \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --event-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --output ./data/demo_output.json
```

## 核心概念

### 交易解码 (Trade Decoder)

- 解析Polygon链上的OrderFilled事件
- 计算成交价格和交易方向
- 过滤重复日志（taker == exchange）
- 支持CTF Exchange和NegRisk CTF Exchange

### 市场解码 (Market Decoder)

- 从Gamma API获取市场元数据
- 计算YES/NO头寸的TokenId
- 验证计算结果与API数据一致
- 支持从ConditionPreparation事件解析

### CTF Token ID计算

使用Gnosis条件代币框架的标准算法：

1. `conditionId = keccak256(oracle, questionId, outcomeSlotCount)`
2. `collectionId = keccak256(parentCollectionId, conditionId, indexSet)`
3. `tokenId = keccak256(collateralToken, collectionId)`

## 验证清单

- [x] trade_decoder 能正确解析 OrderFilled 事件
- [x] trade_decoder 正确计算 price、side、token_id
- [x] trade_decoder 正确过滤重复日志
- [x] market_decoder 能从 Gamma API 获取市场信息
- [x] market_decoder 能正确计算 yesTokenId 和 noTokenId
- [x] 计算的 TokenId 与 Gamma API 返回的 clobTokenIds 一致
- [x] demo 脚本能整合两个任务并输出完整结果

## 技术栈

- Python 3.8+
- web3.py - 以太坊交互
- requests - HTTP请求
- python-dotenv - 环境变量管理
- eth-abi - ABI编码/解码

## 许可证

MIT
