#!/usr/bin/env python3
"""
Generate Testnet Wallets for Solana & Ethereum
"""

import json
import os
from pathlib import Path

def generate_solana_wallet():
    """Generate Solana devnet wallet"""
    try:
        from solders.keypair import Keypair
        
        # Generate new keypair
        keypair = Keypair()
        
        # Get public key (address)
        public_key = str(keypair.pubkey())
        
        # Get private key (base58)
        private_key_bytes = bytes(keypair)
        
        # Convert to base58 string for storage
        import base58
        private_key = base58.b58encode(private_key_bytes).decode('utf-8')
        
        return {
            "public_key": public_key,
            "private_key": private_key
        }
    except ImportError as e:
        print(f"⚠️  Missing required packages: {e}")
        print("📦 Installing required packages for Solana...")
        import subprocess
        subprocess.run(["pip", "install", "solders", "base58"], check=False)
        print("\n✅ Packages installed! Please run this script again.")
        exit(0)

def generate_ethereum_wallet():
    """Generate Ethereum Sepolia wallet"""
    try:
        from eth_account import Account
        
        # Enable unaudited HD wallet features
        Account.enable_unaudited_hdwallet_features()
        
        # Generate new account
        account = Account.create()
        
        return {
            "address": account.address,
            "private_key": account.key.hex()
        }
    except ImportError as e:
        print(f"⚠️  Missing required packages: {e}")
        print("📦 Installing required packages for Ethereum...")
        import subprocess
        subprocess.run(["pip", "install", "web3", "eth-account"], check=False)
        print("\n✅ Packages installed! Please run this script again.")
        exit(0)

def save_wallets(solana_wallet, ethereum_wallet):
    """Save wallet details to JSON file"""
    wallets = {
        "testnet_only": True,
        "warning": "NEVER use these private keys on mainnet!",
        "solana_devnet": {
            "network": "devnet",
            "public_key": solana_wallet['public_key'],
            "private_key": solana_wallet['private_key'],
            "rpc_url": "https://api.devnet.solana.com",
            "faucet": "https://faucet.solana.com/"
        },
        "ethereum_sepolia": {
            "network": "sepolia",
            "address": ethereum_wallet['address'],
            "private_key": ethereum_wallet['private_key'],
            "rpc_url": "https://rpc.sepolia.org",
            "chain_id": 11155111,
            "faucets": [
                "https://sepoliafaucet.com/",
                "https://www.alchemy.com/faucets/ethereum-sepolia"
            ]
        }
    }
    
    # Save to file
    with open('testnet_wallets.json', 'w') as f:
        json.dump(wallets, f, indent=2)
    
    # Add to .gitignore if it exists
    gitignore_path = Path('.gitignore')
    if gitignore_path.exists():
        with open('.gitignore', 'r') as f:
            content = f.read()
        if 'testnet_wallets.json' not in content:
            with open('.gitignore', 'a') as f:
                f.write('\n# Testnet wallet file - NEVER commit!\ntestnet_wallets.json\n')
    else:
        with open('.gitignore', 'w') as f:
            f.write('# Testnet wallet file - NEVER commit!\ntestnet_wallets.json\n')
    
    print("\n✅ Wallets saved to: testnet_wallets.json")
    print("✅ Added to .gitignore for security")

def main():
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║      🔐 Testnet Wallet Generator - Multi-Chain             ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print("\n⚠️  These wallets are for TESTNET ONLY!")
    print("⚠️  DO NOT use these for real money!")
    print("\n📝 Generating Solana & Ethereum testnet wallets...\n")
    
    # Generate Solana wallet
    print("🟣 Generating Solana Devnet wallet...")
    solana_wallet = generate_solana_wallet()
    print(f"   ✅ Public Key: {solana_wallet['public_key']}")
    
    # Generate Ethereum wallet
    print("\n🔵 Generating Ethereum Sepolia wallet...")
    ethereum_wallet = generate_ethereum_wallet()
    print(f"   ✅ Address: {ethereum_wallet['address']}")
    
    # Save wallets
    print("\n💾 Saving wallet information...")
    save_wallets(solana_wallet, ethereum_wallet)
    
    print("\n" + "="*70)
    print("📋 NEXT STEPS - GET FREE TESTNET TOKENS:")
    print("="*70)
    
    print("\n🟣 SOLANA DEVNET:")
    print("   ┌─────────────────────────────────────────────────────────┐")
    print(f"   │ Your Address: {solana_wallet['public_key'][:20]}...│")
    print("   └─────────────────────────────────────────────────────────┘")
    print("   1. Visit: https://faucet.solana.com/")
    print("   2. Paste your address above")
    print("   3. Request 2 SOL (free testnet tokens)")
    print("   4. Wait 10-30 seconds for tokens to arrive")
    
    print("\n🔵 ETHEREUM SEPOLIA:")
    print("   ┌─────────────────────────────────────────────────────┐")
    print(f"   │ Your Address: {ethereum_wallet['address']}     │")
    print("   └─────────────────────────────────────────────────────┘")
    print("   1. Visit: https://sepoliafaucet.com/")
    print("   2. OR: https://www.alchemy.com/faucets/ethereum-sepolia")
    print("   3. Paste your address above")
    print("   4. Request 0.5 ETH (free testnet tokens)")
    print("   5. Wait 1-2 minutes for tokens to arrive")
    
    print("\n" + "="*70)
    print("⚠️  SECURITY REMINDERS:")
    print("="*70)
    print("   ✓ These are TESTNET wallets (no real value)")
    print("   ✓ testnet_wallets.json is in .gitignore (safe)")
    print("   ✓ NEVER share your private keys")
    print("   ✓ NEVER use testnet keys on mainnet")
    
    print("\n" + "="*70)
    print("🚀 WHAT'S NEXT:")
    print("="*70)
    print("   1. ✓ Wallets generated")
    print("   2. → Get testnet tokens from faucets above")
    print("   3. → Verify you received tokens")
    print("   4. → I'll implement Thread 4 (Auto-Trading Agent)")
    
    print("\n✅ Wallet generation complete!")
    print("📝 Your wallet details are in: testnet_wallets.json")
    print("\n💡 TIP: Keep this terminal output for easy access to faucet links!")

if __name__ == "__main__":
    main()

