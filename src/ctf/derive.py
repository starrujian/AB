"""
Conditional Token Framework (CTF) position derivation utilities.
Implements the Gnosis CTF position ID calculation logic.
"""
from dataclasses import dataclass
from typing import Optional
from eth_abi import encode
from web3 import Web3


@dataclass(frozen=True)
class BinaryPositions:
    """Represents YES and NO position token IDs for a binary market."""
    condition_id: str
    collection_id_yes: str
    collection_id_no: str
    position_yes: str
    position_no: str


def get_condition_id(oracle: str, question_id: str, outcome_slot_count: int) -> str:
    """
    Calculate conditionId from oracle, questionId, and outcomeSlotCount.

    conditionId = keccak256(abi.encodePacked(oracle, questionId, outcomeSlotCount))
    """
    oracle_bytes = bytes.fromhex(oracle[2:] if oracle.startswith('0x') else oracle)
    question_id_bytes = bytes.fromhex(question_id[2:] if question_id.startswith('0x') else question_id)

    # encodePacked: oracle (20 bytes) + questionId (32 bytes) + outcomeSlotCount (32 bytes as uint256)
    packed = oracle_bytes + question_id_bytes + outcome_slot_count.to_bytes(32, 'big')
    condition_id = Web3.keccak(packed)

    return '0x' + condition_id.hex()


def get_collection_id(
    parent_collection_id: str,
    condition_id: str,
    index_set: int
) -> str:
    """
    Calculate collectionId from parentCollectionId, conditionId, and indexSet.

    collectionId = keccak256(abi.encodePacked(parentCollectionId, conditionId, indexSet))
    """
    parent_bytes = bytes.fromhex(parent_collection_id[2:] if parent_collection_id.startswith('0x') else parent_collection_id)
    condition_bytes = bytes.fromhex(condition_id[2:] if condition_id.startswith('0x') else condition_id)

    # encodePacked: parentCollectionId (32 bytes) + conditionId (32 bytes) + indexSet (32 bytes as uint256)
    packed = parent_bytes + condition_bytes + index_set.to_bytes(32, 'big')
    collection_id = Web3.keccak(packed)

    return '0x' + collection_id.hex()


def get_position_id(collateral_token: str, collection_id: str) -> str:
    """
    Calculate positionId (tokenId) from collateralToken and collectionId.

    positionId = uint256(keccak256(abi.encodePacked(collateralToken, collectionId)))
    """
    collateral_bytes = bytes.fromhex(collateral_token[2:] if collateral_token.startswith('0x') else collateral_token)
    collection_bytes = bytes.fromhex(collection_id[2:] if collection_id.startswith('0x') else collection_id)

    # encodePacked: collateralToken (20 bytes) + collectionId (32 bytes)
    packed = collateral_bytes + collection_bytes
    position_id = Web3.keccak(packed)

    # Convert to uint256 (already 32 bytes, just format as hex string)
    return '0x' + position_id.hex()


def derive_binary_positions(
    oracle: str,
    question_id: str,
    collateral_token: str,
    condition_id: Optional[str] = None,
    outcome_slot_count: int = 2
) -> BinaryPositions:
    """
    Derive YES and NO position token IDs for a binary market.

    Args:
        oracle: Oracle contract address
        question_id: Question identifier (bytes32)
        collateral_token: Collateral token address (USDC.e on Polygon)
        condition_id: Optional pre-calculated conditionId
        outcome_slot_count: Number of outcomes (default 2 for binary)

    Returns:
        BinaryPositions containing both YES and NO token IDs
    """
    # Calculate conditionId if not provided
    if condition_id is None:
        condition_id = get_condition_id(oracle, question_id, outcome_slot_count)

    # Parent collection ID is always 0 for Polymarket (no nested conditions)
    parent_collection_id = '0x' + '00' * 32

    # Calculate collection IDs for YES (indexSet=1) and NO (indexSet=2)
    collection_id_yes = get_collection_id(parent_collection_id, condition_id, 1)
    collection_id_no = get_collection_id(parent_collection_id, condition_id, 2)

    # Calculate position IDs (token IDs)
    position_yes = get_position_id(collateral_token, collection_id_yes)
    position_no = get_position_id(collateral_token, collection_id_no)

    return BinaryPositions(
        condition_id=condition_id,
        collection_id_yes=collection_id_yes,
        collection_id_no=collection_id_no,
        position_yes=position_yes,
        position_no=position_no
    )
