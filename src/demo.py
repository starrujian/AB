"""
Demo script - Comprehensive demonstration of trade and market decoding.
"""
import os
import json
import argparse
from typing import Dict, Any, List
from web3 import Web3
from dotenv import load_dotenv

from src.trade_decoder import decode_transaction
from src.market_decoder import decode_market_from_gamma
from src.indexer.gamma import fetch_event_by_slug


def parse_position_split_logs(w3: Web3, tx_hash: str) -> List[Dict[str, Any]]:
    """
    Parse PositionSplit events from transaction logs.

    Args:
        w3: Web3 instance
        tx_hash: Transaction hash

    Returns:
        List of position split events
    """
    # PositionSplit event signature
    # event PositionSplit(address indexed stakeholder, IERC20 indexed collateralToken,
    #                     bytes32 indexed parentCollectionId, bytes32 conditionId,
    #                     uint256[] partition, uint256 amount)
    position_split_topic = Web3.keccak(text="PositionSplit(address,address,bytes32,bytes32,uint256[],uint256)").hex()

    receipt = w3.eth.get_transaction_receipt(tx_hash)
    splits = []

    for log in receipt['logs']:
        if len(log['topics']) < 1:
            continue

        topic0 = log['topics'][0].hex() if isinstance(log['topics'][0], bytes) else log['topics'][0]
        if topic0.lower() == position_split_topic.lower():
            try:
                stakeholder = '0x' + log['topics'][1].hex()[-40:] if isinstance(log['topics'][1], bytes) else '0x' + log['topics'][1][-40:]
                collateral_token = '0x' + log['topics'][2].hex()[-40:] if isinstance(log['topics'][2], bytes) else '0x' + log['topics'][2][-40:]
                parent_collection_id = log['topics'][3].hex() if isinstance(log['topics'][3], bytes) else log['topics'][3]

                splits.append({
                    'stakeholder': stakeholder,
                    'collateralToken': collateral_token,
                    'parentCollectionId': parent_collection_id,
                    'logIndex': log['logIndex']
                })
            except Exception as e:
                print(f"Error parsing PositionSplit log: {e}")

    return splits


def run_demo(tx_hash: str, event_slug: str, output_path: str = None) -> Dict[str, Any]:
    """
    Run comprehensive demo of trade and market decoding.

    Args:
        tx_hash: Transaction hash to analyze
        event_slug: Event slug for market lookup
        output_path: Optional output file path

    Returns:
        Dictionary with all decoded information
    """
    load_dotenv()

    # Initialize Web3
    rpc_url = os.getenv('RPC_URL')
    if not rpc_url:
        raise ValueError("RPC_URL not set in .env file")

    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise ConnectionError("Failed to connect to RPC")

    # Gamma API URL
    gamma_url = os.getenv('GAMMA_API_URL', 'https://gamma-api.polymarket.com')

    # Decode trades
    print(f"Decoding trades from transaction {tx_hash}...")
    trades = decode_transaction(w3, tx_hash)
    trades_json = [vars(trade) if hasattr(trade, '__dict__') else trade for trade in trades]

    # Parse position splits
    print(f"Parsing position splits...")
    position_splits = parse_position_split_logs(w3, tx_hash)

    # Fetch event and market info
    print(f"Fetching event data for slug: {event_slug}...")
    try:
        event_data = fetch_event_by_slug(gamma_url, event_slug)
    except Exception as e:
        print(f"Warning: Could not fetch event data: {e}")
        event_data = None

    # Decode market (use first market from event if available)
    market_info = None
    if event_data and 'markets' in event_data and len(event_data['markets']) > 0:
        market_slug = event_data['markets'][0].get('slug')
        if market_slug:
            print(f"Decoding market: {market_slug}...")
            market_info = decode_market_from_gamma(gamma_url, market_slug)
            market_json = vars(market_info) if hasattr(market_info, '__dict__') else market_info
        else:
            market_json = None
    else:
        # Try to decode market directly from event slug
        try:
            print(f"Decoding market from event slug: {event_slug}...")
            market_info = decode_market_from_gamma(gamma_url, event_slug)
            market_json = vars(market_info) if hasattr(market_info, '__dict__') else market_info
        except Exception as e:
            print(f"Warning: Could not decode market: {e}")
            market_json = None

    # Assemble result
    result = {
        'stage1': {
            'tx_hash': tx_hash,
            'trades': trades_json,
            'position_split': position_splits,
            'market': market_json,
            'gamma': event_data
        }
    }

    # Output results
    if output_path:
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"\nDemo output written to {output_path}")
    else:
        print("\n" + "="*80)
        print("DEMO OUTPUT")
        print("="*80)
        print(json.dumps(result, indent=2))

    return result


def main():
    """Main entry point for demo CLI."""
    parser = argparse.ArgumentParser(description='Comprehensive demo of Polymarket decoding')
    parser.add_argument('--tx-hash', required=True, help='Transaction hash to analyze')
    parser.add_argument('--event-slug', required=True, help='Event slug for market lookup')
    parser.add_argument('--output', help='Output JSON file path (optional)')
    args = parser.parse_args()

    run_demo(args.tx_hash, args.event_slug, args.output)


if __name__ == '__main__':
    main()
