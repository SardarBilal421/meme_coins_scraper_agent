#!/usr/bin/env python3
"""
Thread 4: Solana Auto-Trading Agent (Testnet)
Automatically trades tokens with 10% profit target
"""

import json
import time
from datetime import datetime
from pathlib import Path
import random

# Solana imports - packages should be installed via requirements.txt
from solana.rpc.api import Client
from solders.pubkey import Pubkey

class SolanaTestnetTrader:
    def __init__(self, wallet_config, total_budget=100, investment_per_coin=2, target_profit_percent=10):
        """
        Initialize Solana testnet trader
        
        Args:
            wallet_config: Wallet configuration from testnet_wallets.json
            total_budget: Total USDT budget for trading (default: $100)
            investment_per_coin: Amount to invest per coin (default: $2)
            target_profit_percent: Profit target percentage (default: 10%)
        """
        self.wallet_config = wallet_config
        self.total_budget = total_budget
        self.investment_per_coin = investment_per_coin
        self.target_profit_percent = target_profit_percent
        self.remaining_budget = total_budget
        
        # Active positions
        self.positions = []
        
        # Trading statistics
        self.stats = {
            'total_trades': 0,
            'successful_exits': 0,
            'total_profit': 0,
            'total_loss': 0,
            'active_positions': 0
        }
        
        print("💰 Solana Testnet Trader initialized")
        print(f"   Total Budget: ${total_budget}")
        print(f"   Per Coin: ${investment_per_coin}")
        print(f"   Target Profit: {target_profit_percent}%")
        print(f"   Wallet: {wallet_config['public_key'][:20]}...")
    
    def connect_to_solana(self):
        """Connect to Solana devnet"""
        try:
            print(f"🔗 Connecting to: {self.wallet_config['rpc_url']}")
            print(f"🔗 Wallet: {self.wallet_config['public_key']}")
            
            # Connect to devnet
            self.client = Client(self.wallet_config['rpc_url'])
            
            # Convert wallet public key
            self.wallet_pubkey = Pubkey.from_string(self.wallet_config['public_key'])
            
            # Test connection by checking balance
            try:
                balance_response = self.client.get_balance(self.wallet_pubkey)
                balance = balance_response.value / 1_000_000_000
                print(f"✅ Connection verified - Balance: {balance:.4f} SOL")
            except Exception as test_error:
                print(f"⚠️ Connection test warning: {test_error}")
            
            print("✅ Connected to Solana devnet successfully")
            return True
            
        except Exception as e:
            print(f"❌ Failed to connect to Solana: {e}")
            print(f"🔍 Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_wallet_balance(self):
        """Get current SOL balance"""
        try:
            response = self.client.get_balance(self.wallet_pubkey)
            balance_sol = response.value / 1_000_000_000
            return balance_sol
        except Exception as e:
            print(f"❌ Error getting balance: {e}")
            return 0
    
    def should_invest_in_token(self, token_data):
        """
        Decide if we should invest in this token
        
        Criteria:
        - Investment score >= 70
        - Remaining budget available
        - Not already invested in this token
        - Token is on Solana chain
        """
        try:
            # Check chain
            if token_data.get('Chain_ID', '').lower() != 'solana':
                return False
            
            # Check investment score
            score = float(token_data.get('Investment_Score', 0))
            if score < 70:
                return False
            
            # Check remaining budget
            if self.remaining_budget < self.investment_per_coin:
                print(f"⚠️ Insufficient budget. Remaining: ${self.remaining_budget:.2f}")
                return False
            
            # Check if already invested
            token_name = token_data.get('Token_Name', '')
            for position in self.positions:
                if position['token_name'] == token_name and position['status'] == 'active':
                    return False  # Already invested
            
            return True
            
        except Exception as e:
            print(f"❌ Error evaluating token: {e}")
            return False
    
    def simulate_buy_token(self, token_data):
        """
        Simulate buying a token on Solana DEX (Raydium/Jupiter)
        
        In testnet, we simulate the trade since we need actual liquidity pools
        For mainnet, this would connect to Raydium/Jupiter SDK
        """
        try:
            token_name = token_data.get('Token_Name', 'Unknown')
            token_symbol = token_data.get('Token_Symbol', 'UNKNOWN')
            price_usd = float(token_data.get('Price_USD', 0))
            
            if price_usd == 0:
                print(f"⚠️ Invalid price for {token_name}")
                return None
            
            # Calculate tokens to buy
            tokens_bought = self.investment_per_coin / price_usd
            
            # Create position
            position = {
                'token_name': token_name,
                'token_symbol': token_symbol,
                'chain': 'solana',
                'entry_price': price_usd,
                'current_price': price_usd,
                'investment_amount': self.investment_per_coin,
                'tokens_owned': tokens_bought,
                'current_value': self.investment_per_coin,
                'profit_loss': 0,
                'profit_loss_percent': 0,
                'status': 'active',
                'entry_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'exit_time': None,
                'exit_price': None,
                'investment_score': token_data.get('Investment_Score', 0),
                'risk_level': token_data.get('Risk_Level', 'Unknown')
            }
            
            # Add to positions
            self.positions.append(position)
            self.remaining_budget -= self.investment_per_coin
            self.stats['total_trades'] += 1
            self.stats['active_positions'] += 1
            
            print(f"\n🟢 BUY: {token_name} ({token_symbol})")
            print(f"   💵 Investment: ${self.investment_per_coin}")
            print(f"   💰 Price: ${price_usd:.8f}")
            print(f"   🪙 Tokens: {tokens_bought:,.2f}")
            print(f"   📊 Score: {position['investment_score']}")
            print(f"   💼 Remaining Budget: ${self.remaining_budget:.2f}")
            
            return position
            
        except Exception as e:
            print(f"❌ Error buying token: {e}")
            return None
    
    def simulate_token_price_update(self, position):
        """
        Simulate token price updates for testnet
        
        For mainnet, this would fetch real-time prices from DEX
        For testnet, we simulate realistic price movements
        """
        try:
            # Simulate price change (-5% to +15%)
            # Slightly biased towards gains for testing
            price_change_percent = random.uniform(-5, 15)
            
            # Update current price
            new_price = position['entry_price'] * (1 + price_change_percent / 100)
            position['current_price'] = new_price
            
            # Update current value
            position['current_value'] = position['tokens_owned'] * new_price
            
            # Calculate P&L
            position['profit_loss'] = position['current_value'] - position['investment_amount']
            position['profit_loss_percent'] = (position['profit_loss'] / position['investment_amount']) * 100
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating price: {e}")
            return False
    
    def should_exit_position(self, position):
        """Check if we should exit this position"""
        if position['status'] != 'active':
            return False
        
        # Exit if profit target reached
        if position['profit_loss_percent'] >= self.target_profit_percent:
            return True
        
        # Optional: Add stop-loss logic here
        # if position['profit_loss_percent'] <= -20:  # 20% stop loss
        #     return True
        
        return False
    
    def simulate_sell_token(self, position):
        """
        Simulate selling a token on Solana DEX
        
        For mainnet, this would execute actual sell on Raydium/Jupiter
        """
        try:
            position['status'] = 'exited'
            position['exit_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            position['exit_price'] = position['current_price']
            
            # Update budget
            self.remaining_budget += position['current_value']
            self.stats['active_positions'] -= 1
            
            # Update stats
            if position['profit_loss'] > 0:
                self.stats['successful_exits'] += 1
                self.stats['total_profit'] += position['profit_loss']
            else:
                self.stats['total_loss'] += abs(position['profit_loss'])
            
            print(f"\n🔴 SELL: {position['token_name']} ({position['token_symbol']})")
            print(f"   💵 Investment: ${position['investment_amount']:.2f}")
            print(f"   💰 Exit Value: ${position['current_value']:.2f}")
            print(f"   📈 P&L: ${position['profit_loss']:+.2f} ({position['profit_loss_percent']:+.2f}%)")
            print(f"   ⏱️ Hold Time: {self.calculate_hold_time(position)}")
            print(f"   💼 New Budget: ${self.remaining_budget:.2f}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error selling token: {e}")
            return False
    
    def calculate_hold_time(self, position):
        """Calculate how long we held the position"""
        try:
            entry = datetime.strptime(position['entry_time'], "%Y-%m-%d %H:%M:%S")
            exit_time = datetime.strptime(position['exit_time'], "%Y-%m-%d %H:%M:%S")
            diff = exit_time - entry
            
            hours = diff.total_seconds() / 3600
            if hours < 1:
                return f"{int(diff.total_seconds() / 60)} minutes"
            else:
                return f"{hours:.1f} hours"
        except:
            return "Unknown"
    
    def monitor_positions(self):
        """Monitor all active positions and exit if target reached"""
        active_positions = [p for p in self.positions if p['status'] == 'active']
        
        if not active_positions:
            return
        
        print(f"\n📊 Monitoring {len(active_positions)} active position(s)...")
        
        for position in active_positions:
            # Update price
            self.simulate_token_price_update(position)
            
            # Check if should exit
            if self.should_exit_position(position):
                self.simulate_sell_token(position)
            else:
                # Show current status
                emoji = "🟢" if position['profit_loss'] >= 0 else "🔴"
                print(f"   {emoji} {position['token_name']}: {position['profit_loss_percent']:+.2f}% (Target: +{self.target_profit_percent}%)")
    
    def get_portfolio_summary(self):
        """Get current portfolio summary"""
        total_invested = sum(p['investment_amount'] for p in self.positions)
        total_current_value = sum(p['current_value'] for p in self.positions if p['status'] == 'active')
        total_current_value += sum(p['current_value'] for p in self.positions if p['status'] == 'exited')
        
        active_count = len([p for p in self.positions if p['status'] == 'active'])
        exited_count = len([p for p in self.positions if p['status'] == 'exited'])
        
        return {
            'total_invested': total_invested,
            'current_value': total_current_value,
            'remaining_budget': self.remaining_budget,
            'total_profit': self.stats['total_profit'],
            'total_loss': self.stats['total_loss'],
            'net_profit': self.stats['total_profit'] - self.stats['total_loss'],
            'active_positions': active_count,
            'exited_positions': exited_count,
            'total_trades': self.stats['total_trades'],
            'successful_exits': self.stats['successful_exits']
        }
    
    def display_portfolio_dashboard(self):
        """Display beautiful portfolio dashboard"""
        summary = self.get_portfolio_summary()
        
        print("\n" + "="*70)
        print("💰 SOLANA TRADING PORTFOLIO - LIVE STATUS")
        print("="*70)
        
        print(f"\n📊 PORTFOLIO SUMMARY:")
        print(f"   💵 Total Budget: ${self.total_budget:.2f}")
        print(f"   💰 Invested: ${summary['total_invested']:.2f}")
        print(f"   💼 Remaining: ${summary['remaining_budget']:.2f}")
        print(f"   📈 Net P&L: ${summary['net_profit']:+.2f}")
        
        print(f"\n📈 TRADING STATS:")
        print(f"   🔄 Total Trades: {summary['total_trades']}")
        print(f"   ✅ Successful Exits: {summary['successful_exits']}")
        print(f"   🟢 Active Positions: {summary['active_positions']}")
        print(f"   🔴 Exited Positions: {summary['exited_positions']}")
        
        # Show active positions
        active = [p for p in self.positions if p['status'] == 'active']
        if active:
            print(f"\n🟢 ACTIVE POSITIONS:")
            for i, pos in enumerate(active, 1):
                emoji = "📈" if pos['profit_loss'] >= 0 else "📉"
                print(f"   {i}. {emoji} {pos['token_name']} ({pos['token_symbol']})")
                print(f"      💵 Invested: ${pos['investment_amount']:.2f} | Current: ${pos['current_value']:.2f}")
                print(f"      📊 P&L: ${pos['profit_loss']:+.2f} ({pos['profit_loss_percent']:+.2f}%) | Target: +{self.target_profit_percent}%")
        
        # Show recent exits
        exited = [p for p in self.positions if p['status'] == 'exited'][-5:]  # Last 5 exits
        if exited:
            print(f"\n🔴 RECENT EXITS:")
            for i, pos in enumerate(exited, 1):
                emoji = "✅" if pos['profit_loss'] >= 0 else "❌"
                print(f"   {i}. {emoji} {pos['token_name']}: ${pos['profit_loss']:+.2f} ({pos['profit_loss_percent']:+.2f}%)")
        
        print("="*70)
    
    def save_positions_to_sheet(self, spreadsheet):
        """Save trading positions to Google Sheets"""
        try:
            # Get or create worksheet
            try:
                worksheet = spreadsheet.worksheet('Trading_Positions')
            except:
                worksheet = spreadsheet.add_worksheet(title='Trading_Positions', rows=10000, cols=20)
            
            # Prepare headers
            headers = [
                'Token_Name', 'Token_Symbol', 'Chain', 'Entry_Price', 'Current_Price',
                'Investment_Amount', 'Tokens_Owned', 'Current_Value', 'Profit_Loss',
                'Profit_Loss_Percent', 'Status', 'Entry_Time', 'Exit_Time', 'Exit_Price',
                'Investment_Score', 'Risk_Level', 'Hold_Time'
            ]
            
            # Prepare data
            data = [headers]
            for pos in self.positions:
                row = [
                    pos['token_name'],
                    pos['token_symbol'],
                    pos['chain'],
                    f"${pos['entry_price']:.8f}",
                    f"${pos['current_price']:.8f}",
                    f"${pos['investment_amount']:.2f}",
                    f"{pos['tokens_owned']:,.2f}",
                    f"${pos['current_value']:.2f}",
                    f"${pos['profit_loss']:+.2f}",
                    f"{pos['profit_loss_percent']:+.2f}%",
                    pos['status'],
                    pos['entry_time'],
                    pos['exit_time'] or '',
                    f"${pos['exit_price']:.8f}" if pos['exit_price'] else '',
                    pos['investment_score'],
                    pos['risk_level'],
                    self.calculate_hold_time(pos) if pos['exit_time'] else 'Active'
                ]
                data.append(row)
            
            # Update sheet
            worksheet.clear()
            worksheet.update('A1', data)
            
            print("✅ Trading positions saved to Google Sheets")
            return True
            
        except Exception as e:
            print(f"❌ Error saving to sheets: {e}")
            return False

