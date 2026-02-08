"""
Trade Decoder - Parse Polymarket OrderFilled events from transaction logs.
"""
import os
import json
import argparse
from dataclasses import dataclass, asdict
from decimal import Decimal
from typing import List, Optional
from web3 import Web3
from dotenv import load_dotenv


# Polymarket Exchange Contracts
CTF_EXCHANGE = "0x4bFb41d5B3570DeFd03C39a9A4D8dE6Bd8B8982E"
NEGRISK_CTF_EXCHANGE = "0xC5d563A36AE78145C45a50134d48A1215220f80a"

# OrderFilled event signature
# event OrderFilled(bytes32 indexed orderHash, address indexed maker, address indexed taker,
#                   uint256 makerAssetId, uint256 takerAssetId, uint256 makerAmountFilled,
#                   uint256 takerAmountFilled, uint256 fee)
ORDER_FILLED_TOPIC = Web3.keccak(text="OrderFilled(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)").hex()


@dataclass(frozen=True)
class Trade:
    """Represents a parsed trade from OrderFilled event."""
    tx_hash: str
    log_index: int
    exchange: str
    order_hash: str
    maker: str
    taker: str
    maker_asset_id: str
    taker_asset_id: str
    maker_amount: str
    taker_amount: str
    fee: str
    price: str
    token_id: str
    side: str


def parse_order_filled_log(log: dict, tx_hash: str) -> Optional[Trade]:
    """
    Parse an OrderFilled log entry into a Trade object.

    Args:
        log: Log entry from transaction receipt
        tx_hash: Transaction hash

    Returns:
        Trade object or None if parsing fails
    """
    try:
        # Extract indexed parameters from topics
        order_hash = log['topics'][1].hex() if isinstance(log['topics'][1], bytes) else log['topics'][1]
        maker = '0x' + log['topics'][2].hex()[-40:] if isinstance(log['topics'][2], bytes) else '0x' + log['topics'][2][-40:]
        taker = '0x' + log['topics'][3].hex()[-40:] if isinstance(log['topics'][3], bytes) else '0x' + log['topics'][3][-40:]

        # Extract non-indexed parameters from data
        data = log['data']
        if isinstance(data, str):
            data = bytes.fromhex(data[2:] if data.startswith('0x') else data)

        # Parse data: 8 uint256 values (32 bytes each)
        maker_asset_id = int.from_bytes(data[0:32], 'big')
        taker_asset_id = int.from_bytes(data[32:64], 'big')
        maker_amount = int.from_bytes(data[64:96], 'big')
        taker_amount = int.from_bytes(data[96:128], 'big')
        fee = int.from_bytes(data[128:160], 'big')

        # Determine price, token_id, and side
        if maker_asset_id == 0:
            # Maker pays USDC, buys token (BUY)
            price = str(Decimal(maker_amount) / Decimal(taker_amount)) if taker_amount > 0 else "0"
            token_id = hex(taker_asset_id)
            side = "BUY"
        else:
            # Maker pays token, gets USDC (SELL)
            price = str(Decimal(taker_amount) / Decimal(maker_amount)) if maker_amount > 0 else "0"
            token_id = hex(maker_asset_id)
            side = "SELL"

        exchange = log['address'] if isinstance(log['address'], str) else log['address'].lower()

        return Trade(
            tx_hash=tx_hash,
            log_index=log['logIndex'],
            exchange=exchange,
            order_hash=order_hash,
            maker=maker,
            taker=taker,
            maker_asset_id=str(maker_asset_id),
            taker_asset_id=str(taker_asset_id),
            maker_amount=str(maker_amount),
            taker_amount=str(taker_amount),
            fee=str(fee),
            price=price,
            token_id=token_id,
            side=side
        )
    except Exception as e:
        print(f"Error parsing log: {e}")
        return None


def decode_transaction(w3: Web3, tx_hash: str) -> List[Trade]:
    """
    Decode all OrderFilled events from a transaction.

    Args:
        w3: Web3 instance
        tx_hash: Transaction hash to decode

    Returns:
        List of Trade objects
    """
    # Get transaction receipt
    receipt = w3.eth.get_transaction_receipt(tx_hash)

    trades = []
    exchange_addresses = {CTF_EXCHANGE.lower(), NEGRISK_CTF_EXCHANGE.lower()}

    for log in receipt['logs']:
        # Check if log is from a Polymarket exchange
        log_address = log['address'].lower() if isinstance(log['address'], str) else log['address']
        if log_address not in exchange_addresses:
            continue

        # Check if log is OrderFilled event
        if len(log['topics']) < 1:
            continue

        topic0 = log['topics'][0].hex() if isinstance(log['topics'][0], bytes) else log['topics'][0]
        if topic0.lower() != ORDER_FILLED_TOPIC.lower():
            continue

        # Filter out duplicate logs where taker == exchange (to avoid double counting)
        trade = parse_order_filled_log(log, tx_hash)
        if trade and trade.taker.lower() != trade.exchange.lower():
            trades.append(trade)

    return trades


def main():
    """Main entry point for trade decoder CLI."""
    load_dotenv()

    parser = argparse.ArgumentParser(description='Decode Polymarket trades from transaction hash')
    parser.add_argument('--tx-hash', required=True, help='Transaction hash to decode')
    parser.add_argument('--output', help='Output JSON file path (optional)')
    args = parser.parse_args()

    # Initialize Web3
    rpc_url = os.getenv('RPC_URL')
    if not rpc_url:
        raise ValueError("RPC_URL not set in .env file")

    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise ConnectionError("Failed to connect to RPC")

    # Decode transaction
    trades = decode_transaction(w3, args.tx_hash)

    # Convert to JSON-serializable format
    trades_json = [asdict(trade) for trade in trades]

    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(trades_json, f, indent=2)
        print(f"Trades written to {args.output}")
    else:
        print(json.dumps(trades_json, indent=2))


if __name__ == '__main__':
    main()
