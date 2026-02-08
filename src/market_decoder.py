"""
Market Decoder - Parse Polymarket market parameters and derive token IDs.
"""
import os
import json
import argparse
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from web3 import Web3
from dotenv import load_dotenv

from src.ctf.derive import derive_binary_positions
from src.indexer.gamma import fetch_market_by_slug, get_market_condition_info


# Polymarket constants
USDC_POLYGON = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"  # USDC.e on Polygon
UMA_ORACLE_V2 = "0x157Ce2d672854c848c9b79C49a8Cc6cc89176a49"  # UMA Adapter V2

# ConditionPreparation event signature
# event ConditionPreparation(bytes32 indexed conditionId, address indexed oracle,
#                            bytes32 indexed questionId, uint256 outcomeSlotCount)
CONDITION_PREPARATION_TOPIC = Web3.keccak(text="ConditionPreparation(bytes32,address,bytes32,uint256)").hex()


@dataclass
class MarketInfo:
    """Represents decoded market information."""
    conditionId: str
    oracle: str
    questionId: str
    outcomeSlotCount: int
    collateralToken: str
    yesTokenId: str
    noTokenId: str
    gamma: Optional[Dict[str, Any]] = None


def parse_condition_preparation_log(log: dict) -> Dict[str, Any]:
    """
    Parse a ConditionPreparation log entry.

    Args:
        log: Log entry from transaction receipt

    Returns:
        Dictionary with condition parameters
    """
    # Extract indexed parameters from topics
    condition_id = log['topics'][1].hex() if isinstance(log['topics'][1], bytes) else log['topics'][1]
    oracle = '0x' + log['topics'][2].hex()[-40:] if isinstance(log['topics'][2], bytes) else '0x' + log['topics'][2][-40:]
    question_id = log['topics'][3].hex() if isinstance(log['topics'][3], bytes) else log['topics'][3]

    # Extract non-indexed parameter from data
    data = log['data']
    if isinstance(data, str):
        data = bytes.fromhex(data[2:] if data.startswith('0x') else data)

    outcome_slot_count = int.from_bytes(data[0:32], 'big')

    return {
        'conditionId': condition_id,
        'oracle': oracle,
        'questionId': question_id,
        'outcomeSlotCount': outcome_slot_count
    }


def decode_market_from_log(w3: Web3, tx_hash: str, log_index: int) -> MarketInfo:
    """
    Decode market information from a ConditionPreparation event log.

    Args:
        w3: Web3 instance
        tx_hash: Transaction hash containing the event
        log_index: Index of the log in the transaction

    Returns:
        MarketInfo object
    """
    receipt = w3.eth.get_transaction_receipt(tx_hash)

    # Find the specific log
    target_log = None
    for log in receipt['logs']:
        if log['logIndex'] == log_index:
            target_log = log
            break

    if not target_log:
        raise ValueError(f"Log index {log_index} not found in transaction")

    # Parse the log
    condition_params = parse_condition_preparation_log(target_log)

    # Derive token IDs
    positions = derive_binary_positions(
        oracle=condition_params['oracle'],
        question_id=condition_params['questionId'],
        collateral_token=USDC_POLYGON,
        condition_id=condition_params['conditionId'],
        outcome_slot_count=condition_params['outcomeSlotCount']
    )

    return MarketInfo(
        conditionId=condition_params['conditionId'],
        oracle=condition_params['oracle'],
        questionId=condition_params['questionId'],
        outcomeSlotCount=condition_params['outcomeSlotCount'],
        collateralToken=USDC_POLYGON,
        yesTokenId=positions.position_yes,
        noTokenId=positions.position_no
    )


def decode_market_from_gamma(base_url: str, market_slug: str) -> MarketInfo:
    """
    Decode market information from Gamma API.

    Args:
        base_url: Gamma API base URL
        market_slug: Market slug identifier

    Returns:
        MarketInfo object with calculated token IDs
    """
    # Fetch market data from Gamma API
    market_data = fetch_market_by_slug(base_url, market_slug)

    # Extract condition info
    condition_info = get_market_condition_info(market_data)

    condition_id = condition_info['conditionId']
    question_id = condition_info['questionId']

    # Get oracle address (default to UMA Oracle V2 if not specified)
    oracle = market_data.get('oracle', UMA_ORACLE_V2)

    # Derive token IDs
    positions = derive_binary_positions(
        oracle=oracle,
        question_id=question_id,
        collateral_token=USDC_POLYGON,
        condition_id=condition_id,
        outcome_slot_count=2
    )

    # Verify against Gamma API data if available
    gamma_tokens = condition_info.get('clobTokenIds', [])
    if gamma_tokens:
        calculated_tokens = {positions.position_yes, positions.position_no}
        gamma_tokens_set = set(gamma_tokens)

        if calculated_tokens != gamma_tokens_set:
            print(f"Warning: Calculated tokens {calculated_tokens} don't match Gamma tokens {gamma_tokens_set}")

    return MarketInfo(
        conditionId=condition_id,
        oracle=oracle,
        questionId=question_id,
        outcomeSlotCount=2,
        collateralToken=USDC_POLYGON,
        yesTokenId=positions.position_yes,
        noTokenId=positions.position_no,
        gamma=condition_info
    )


def main():
    """Main entry point for market decoder CLI."""
    load_dotenv()

    parser = argparse.ArgumentParser(description='Decode Polymarket market parameters')
    parser.add_argument('--market-slug', help='Market slug from Gamma API')
    parser.add_argument('--tx-hash', help='Transaction hash with ConditionPreparation event')
    parser.add_argument('--log-index', type=int, help='Log index in transaction')
    parser.add_argument('--output', help='Output JSON file path (optional)')
    args = parser.parse_args()

    if not args.market_slug and not (args.tx_hash and args.log_index is not None):
        parser.error("Either --market-slug or (--tx-hash and --log-index) must be provided")

    market_info = None

    if args.market_slug:
        # Decode from Gamma API
        gamma_url = os.getenv('GAMMA_API_URL', 'https://gamma-api.polymarket.com')
        market_info = decode_market_from_gamma(gamma_url, args.market_slug)
    else:
        # Decode from transaction log
        rpc_url = os.getenv('RPC_URL')
        if not rpc_url:
            raise ValueError("RPC_URL not set in .env file")

        w3 = Web3(Web3.HTTPProvider(rpc_url))
        if not w3.is_connected():
            raise ConnectionError("Failed to connect to RPC")

        market_info = decode_market_from_log(w3, args.tx_hash, args.log_index)

    # Convert to JSON-serializable format
    market_json = asdict(market_info)

    # Output results
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(market_json, f, indent=2)
        print(f"Market info written to {args.output}")
    else:
        print(json.dumps(market_json, indent=2))


if __name__ == '__main__':
    main()
