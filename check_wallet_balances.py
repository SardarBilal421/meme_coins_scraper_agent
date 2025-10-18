#!/usr/bin/env python3
"""
Check Testnet Wallet Balances
Verifies you have testnet tokens before starting Thread 4
"""

import json
import os
from pathlib import Path

def check_solana_balance(public_key):
    """Check Solana devnet balance"""
    try:
        from solana.rpc.api import Client
        from solders.pubkey import Pubkey
        
        # Connect to Solana devnet
        client = Client("https://api.devnet.solana.com")
        
        # Convert string to Pubkey object
        pubkey = Pubkey.from_string(public_key)
        
        # Get balance
        response = client.get_balance(pubkey)
        balance_lamports = response.value
        balance_sol = balance_lamports / 1_000_000_000  # Convert lamports to SOL
        
        return balance_sol
    except ImportError:
        print("⚠️  Installing Solana package...")
        import subprocess
        subprocess.run(["pip", "install", "solana"], check=False)
        print("✅ Installed. Please run this script again.")
        exit(0)
    except Exception as e:
        print(f"❌ Error checking Solana balance: {e}")
        return None

def check_ethereum_balance(address):
    """Check Ethereum Sepolia balance"""
    try:
        from web3 import Web3
        
        # Try multiple RPC endpoints
        rpc_endpoints = [
            "https://rpc.sepolia.org",
            "https://eth-sepolia.public.blastapi.io",
            "https://sepolia.gateway.tenderly.co"
        ]
        
        w3 = None
        for rpc in rpc_endpoints:
            try:
                w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 10}))
                if w3.is_connected():
                    break
            except:
                continue
        
        # Check connection
        if not w3 or not w3.is_connected():
            print("⚠️  Cannot connect to Sepolia RPC (all endpoints tried)")
            return None
        
        # Get balance
        balance_wei = w3.eth.get_balance(address)
        balance_eth = w3.from_wei(balance_wei, 'ether')
        
        return float(balance_eth)
    except ImportError:
        print("⚠️  Installing Web3 package...")
        import subprocess
        subprocess.run(["pip", "install", "web3"], check=False)
        print("✅ Installed. Please run this script again.")
        exit(0)
    except Exception as e:
        print(f"❌ Error checking Ethereum balance: {e}")
        return None

def main():
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║        💰 Testnet Wallet Balance Checker                   ║")
    print("╚══════════════════════════════════════════════════════════════╝\n")
    
    # Check if wallet file exists
    wallet_file = Path('testnet_wallets.json')
    if not wallet_file.exists():
        print("❌ testnet_wallets.json not found!")
        print("\n📝 Please run first: python generate_testnet_wallets.py")
        return
    
    # Load wallet data
    try:
        with open('testnet_wallets.json', 'r') as f:
            wallets = json.load(f)
    except Exception as e:
        print(f"❌ Error reading wallet file: {e}")
        return
    
    print("🔍 Checking wallet balances...\n")
    
    # Check Solana balance
    print("🟣 SOLANA DEVNET:")
    print("─" * 60)
    solana_address = wallets['solana_devnet']['public_key']
    print(f"   Address: {solana_address}")
    print(f"   Network: Devnet")
    print(f"   Checking balance... ", end="", flush=True)
    
    sol_balance = check_solana_balance(solana_address)
    if sol_balance is not None:
        print(f"✓")
        print(f"   💰 Balance: {sol_balance:.4f} SOL")
        
        if sol_balance >= 1.0:
            print("   ✅ You have enough SOL for testing!")
        elif sol_balance > 0:
            print("   ⚠️  Low balance. Consider getting more from faucet.")
            print("   🔗 Faucet: https://faucet.solana.com/")
        else:
            print("   ❌ No SOL found. Please visit faucet:")
            print("   🔗 https://faucet.solana.com/")
            print(f"   📋 Your address: {solana_address}")
    else:
        print("❌ Could not check balance")
    
    print()
    
    # Check Ethereum balance
    print("🔵 ETHEREUM SEPOLIA:")
    print("─" * 60)
    eth_address = wallets['ethereum_sepolia']['address']
    print(f"   Address: {eth_address}")
    print(f"   Network: Sepolia Testnet")
    print(f"   Checking balance... ", end="", flush=True)
    
    eth_balance = check_ethereum_balance(eth_address)
    if eth_balance is not None:
        print(f"✓")
        print(f"   💰 Balance: {eth_balance:.4f} ETH")
        
        if eth_balance >= 0.1:
            print("   ✅ You have enough ETH for testing!")
        elif eth_balance > 0:
            print("   ⚠️  Low balance. Consider getting more from faucet.")
            print("   🔗 Faucet: https://sepoliafaucet.com/")
        else:
            print("   ❌ No ETH found. Please visit faucet:")
            print("   🔗 https://sepoliafaucet.com/")
            print("   🔗 Or: https://www.alchemy.com/faucets/ethereum-sepolia")
            print(f"   📋 Your address: {eth_address}")
    else:
        print("❌ Could not check balance")
    
    print("\n" + "="*60)
    
    # Final status
    if sol_balance and sol_balance >= 1.0 and eth_balance and eth_balance >= 0.1:
        print("✅ READY TO START THREAD 4!")
        print("🚀 You have sufficient testnet tokens on both chains")
        print("\n💡 Next: I'll implement the auto-trading system!")
    else:
        print("⚠️  NOT READY YET")
        print("📝 Please get testnet tokens from faucets above")
        print("🔄 Then run this script again to verify")
    
    print("="*60)

if __name__ == "__main__":
    main()

