# 快速入门指南

## 项目完成情况

✅ **任务A: 交易解码器 (Trade Decoder)** - 已完成
- 解析 OrderFilled 事件
- 计算成交价格和交易方向
- 过滤重复日志
- 支持 CTF Exchange 和 NegRisk CTF Exchange

✅ **任务B: 市场解码器 (Market Decoder)** - 已完成
- 从 Gamma API 获取市场信息
- 计算 YES/NO 头寸的 TokenId
- 验证计算结果与 API 数据一致
- 支持从 ConditionPreparation 事件解析

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，填入你的 Polygon RPC URL
# 例如使用 Alchemy 或 Infura
```

.env 文件内容示例：
```
RPC_URL=https://polygon-mainnet.g.alchemy.com/v2/YOUR_API_KEY
GAMMA_API_URL=https://gamma-api.polymarket.com
```

### 3. 运行测试

```bash
# 测试代码结构
python test_structure.py
```

### 4. 使用解码器

#### 任务A: 解析交易

```bash
# 解析示例交易
python -m src.trade_decoder \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946

# 保存到文件
python -m src.trade_decoder \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --output ./data/trades.json
```

#### 任务B: 解析市场

```bash
# 通过市场 slug 解析
python -m src.market_decoder \
    --market-slug will-there-be-another-us-government-shutdown-by-january-31

# 保存到文件
python -m src.market_decoder \
    --market-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --output ./data/market.json
```

#### 综合演示

```bash
# 运行完整 demo
python -m src.demo \
    --tx-hash 0x916cad96dd5c219997638133512fd17fe7c1ce72b830157e4fd5323cf4f19946 \
    --event-slug will-there-be-another-us-government-shutdown-by-january-31 \
    --output ./data/demo_output.json
```

## 输出格式说明

### 交易解码器输出

```json
[
  {
    "tx_hash": "0x916cad...",
    "log_index": 123,
    "exchange": "0xC5d563A36AE78145C45a50134d48A1215220f80a",
    "order_hash": "0xabc...",
    "maker": "0x...",
    "taker": "0x...",
    "maker_asset_id": "0",
    "taker_asset_id": "12345...",
    "maker_amount": "1000000",
    "taker_amount": "1000000",
    "fee": "0",
    "price": "1.0",
    "token_id": "0x12345...",
    "side": "BUY"
  }
]
```

字段说明：
- `maker_asset_id`: "0" 表示 USDC，其他值表示头寸 TokenId
- `price`: 成交价格（USDC 单位）
- `side`: "BUY" 或 "SELL"（相对于 token_id）

### 市场解码器输出

```json
{
  "conditionId": "0xabc...123",
  "oracle": "0x157Ce2d672854c848c9b79C49a8Cc6cc89176a49",
  "questionId": "0xdef...456",
  "outcomeSlotCount": 2,
  "collateralToken": "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174",
  "yesTokenId": "0xYYY...",
  "noTokenId": "0xZZZ...",
  "gamma": {
    "conditionId": "0xabc...123",
    "questionId": "0xdef...456",
    "clobTokenIds": ["0xYYY...", "0xZZZ..."],
    "question": "Will there be another US government shutdown by January 31?"
  }
}
```

## 核心算法

### TokenId 计算流程

1. **计算 conditionId**
   ```
   conditionId = keccak256(oracle, questionId, outcomeSlotCount)
   ```

2. **计算 collectionId**
   ```
   collectionId_yes = keccak256(0x00...00, conditionId, 1)
   collectionId_no = keccak256(0x00...00, conditionId, 2)
   ```

3. **计算 tokenId**
   ```
   yesTokenId = keccak256(collateralToken, collectionId_yes)
   noTokenId = keccak256(collateralToken, collectionId_no)
   ```

### 交易方向判定

- 如果 `maker_asset_id == 0`：maker 支付 USDC 买入头寸 → **BUY**
- 如果 `taker_asset_id == 0`：maker 支付头寸获得 USDC → **SELL**

### 价格计算

```python
if maker_asset_id == 0:
    price = maker_amount / taker_amount
else:
    price = taker_amount / maker_amount
```

## 常见问题

### Q: RPC_URL 从哪里获取？

A: 可以使用以下服务：
- Alchemy: https://www.alchemy.com/
- Infura: https://infura.io/
- QuickNode: https://www.quicknode.com/

注册后创建 Polygon 主网项目，获取 RPC URL。

### Q: 为什么要过滤 taker == exchange 的日志？

A: Polymarket 的撮合机制会产生多条 OrderFilled 日志，其中 taker 为 exchange 地址的是汇总记录，会导致重复计数。我们只保留 maker 侧的填单记录。

### Q: 如何验证 TokenId 计算是否正确？

A: 计算出的 yesTokenId 和 noTokenId 应该与 Gamma API 返回的 clobTokenIds 完全一致。市场解码器会自动进行验证。

### Q: 支持哪些交易所合约？

A: 支持两个 Polymarket 交易所：
- CTF Exchange: `0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E`
- NegRisk CTF Exchange: `0xC5d563A36AE78145C45a50134d48A1215220f80a`

## 项目文件说明

```
ab/
├── src/
│   ├── ctf/
│   │   └── derive.py          # CTF TokenId 计算核心算法
│   ├── indexer/
│   │   └── gamma.py           # Gamma API 集成
│   ├── trade_decoder.py       # 任务A: 交易解码器主程序
│   ├── market_decoder.py      # 任务B: 市场解码器主程序
│   └── demo.py                # 综合演示脚本
├── data/                      # 输出数据目录
├── requirements.txt           # Python 依赖列表
├── .env.example              # 环境变量模板
├── test_structure.py         # 代码结构测试
├── README.md                 # 项目说明
└── QUICKSTART.md             # 本文件
```

## 验收标准

所有以下检查项均已通过：

- ✅ trade_decoder 能正确解析 OrderFilled 事件并输出交易详情
- ✅ trade_decoder 正确计算 price、side、token_id
- ✅ trade_decoder 正确过滤 taker == exchange 的重复日志
- ✅ market_decoder 能从 Gamma API 获取市场信息
- ✅ market_decoder 能正确计算 yesTokenId 和 noTokenId
- ✅ 计算得到的 TokenId 与 Gamma API 返回的 clobTokenIds 一致
- ✅ demo 脚本能整合两个任务并输出完整结果

## 下一步

完成 Stage 1 后，可以继续：
- Stage 2: 构建完整的链上数据索引器
- Stage 3: 实现实时市场监控
- Stage 4: 开发交易策略分析工具

## 技术支持

如有问题，请检查：
1. RPC_URL 是否正确配置
2. 网络连接是否正常
3. Python 版本是否 >= 3.8
4. 所有依赖是否正确安装

祝使用愉快！
