"""
Test script to verify code structure and imports.
"""
import sys


def test_imports():
    """Test that all modules can be imported."""
    print("Testing imports...")

    try:
        from src.ctf.derive import derive_binary_positions, get_condition_id
        print("[OK] CTF derive module imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import CTF derive: {e}")
        return False

    try:
        from src.indexer.gamma import fetch_market_by_slug, fetch_event_by_slug
        print("[OK] Gamma API module imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import Gamma API: {e}")
        return False

    try:
        from src.trade_decoder import decode_transaction, Trade
        print("[OK] Trade decoder module imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import trade decoder: {e}")
        return False

    try:
        from src.market_decoder import decode_market_from_gamma, MarketInfo
        print("[OK] Market decoder module imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import market decoder: {e}")
        return False

    try:
        from src.demo import run_demo
        print("[OK] Demo module imported successfully")
    except Exception as e:
        print(f"[FAIL] Failed to import demo: {e}")
        return False

    return True


def test_ctf_calculations():
    """Test CTF token ID calculations."""
    print("\nTesting CTF calculations...")

    try:
        from src.ctf.derive import derive_binary_positions

        # Test with sample data
        oracle = "0x157Ce2d672854c848c9b79C49a8Cc6cc89176a49"
        question_id = "0x" + "00" * 32  # Sample question ID
        collateral = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"

        positions = derive_binary_positions(
            oracle=oracle,
            question_id=question_id,
            collateral_token=collateral
        )

        print(f"[OK] Condition ID: {positions.condition_id[:10]}...")
        print(f"[OK] YES Token ID: {positions.position_yes[:10]}...")
        print(f"[OK] NO Token ID: {positions.position_no[:10]}...")

        return True
    except Exception as e:
        print(f"[FAIL] CTF calculation failed: {e}")
        return False


def main():
    """Run all tests."""
    print("="*60)
    print("Polymarket Stage 1 - Code Structure Test")
    print("="*60)

    all_passed = True

    # Test imports
    if not test_imports():
        all_passed = False

    # Test CTF calculations
    if not test_ctf_calculations():
        all_passed = False

    print("\n" + "="*60)
    if all_passed:
        print("[SUCCESS] All tests passed!")
        print("\nNext steps:")
        print("1. Copy .env.example to .env")
        print("2. Fill in your RPC_URL in .env")
        print("3. Run the decoders with real transaction data")
    else:
        print("[FAIL] Some tests failed. Please check the errors above.")
        sys.exit(1)
    print("="*60)


if __name__ == '__main__':
    main()
