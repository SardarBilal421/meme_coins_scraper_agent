# 💰 Thread 4: Auto-Trading System (Solana Testnet)

## 🎯 Overview

Thread 4 is an automated trading agent that:

- **Monitors** high-scoring tokens from Thread 3
- **Automatically invests** $1-2 USDT per token
- **Tracks positions** in real-time
- **Exits at 10% profit** automatically
- **Works on Solana devnet** (testnet - no real money risk)

## ✨ Features

- ✅ **Automated Trading**: Hands-free investment management
- ✅ **Risk Management**: $100 total budget, $2 per coin max
- ✅ **Profit Targets**: Auto-exit at 10% profit
- ✅ **Real-time Monitoring**: Live P&L tracking
- ✅ **Portfolio Dashboard**: Beautiful terminal dashboard
- ✅ **Google Sheets Integration**: All trades saved to sheets
- ✅ **Testnet Only**: No real money at risk!

## 🚀 Quick Start

### Step 1: Generate Testnet Wallet (Already Done!)

```bash
python generate_testnet_wallets.py
```

You should already have:

- ✅ Solana devnet wallet created
- ✅ 1 SOL in your wallet (from faucet)

### Step 2: Run the System with Trading

```bash
python multithreaded_dexscreener_system.py
```

When prompted:

- Choose **Option 1** to enable auto-trading
- Choose **Option 2** for analysis only (no trading)

## 📊 How It Works

### 1. **Token Selection** 🎯

Thread 4 monitors the `Potential_Meme_Coins` worksheet and looks for:

- Tokens on **Solana chain**
- **Investment score ≥ 70**
- Not already in portfolio
- Available budget

### 2. **Auto-Buy** 🟢

When a suitable token is found:

- Invests **$2 USDT** (configurable)
- Calculates tokens based on current price
- Creates position tracking
- Updates remaining budget

### 3. **Position Monitoring** 📊

Every 30 seconds:

- Simulates price updates (testnet)
- Calculates current P&L
- Checks if profit target reached
- Displays live dashboard

### 4. **Auto-Exit** 🔴

When **10% profit** is reached:

- Automatically sells position
- Returns funds to budget
- Records exit in Google Sheets
- Shows trade statistics

## 💰 Trading Configuration

Current settings (editable in code):

```python
total_budget = 100          # $100 USDT total
investment_per_coin = 2     # $2 per coin
target_profit_percent = 10  # 10% profit target
```

You can customize these in `multithreaded_dexscreener_system.py` line ~1030:

```python
self.trader = SolanaTestnetTrader(
    wallet_config=wallets['solana_devnet'],
    total_budget=100,              # Change here
    investment_per_coin=2,          # Change here
    target_profit_percent=10        # Change here
)
```

## 📈 Portfolio Dashboard

Thread 4 displays a live portfolio dashboard:

```
======================================================================
💰 SOLANA TRADING PORTFOLIO - LIVE STATUS
======================================================================

📊 PORTFOLIO SUMMARY:
   💵 Total Budget: $100.00
   💰 Invested: $12.00
   💼 Remaining: $88.00
   📈 Net P&L: +$1.50

📈 TRADING STATS:
   🔄 Total Trades: 6
   ✅ Successful Exits: 2
   🟢 Active Positions: 4
   🔴 Exited Positions: 2

🟢 ACTIVE POSITIONS:
   1. 📈 BONK (BONK)
      💵 Invested: $2.00 | Current: $2.15
      📊 P&L: +$0.15 (+7.50%) | Target: +10%

🔴 RECENT EXITS:
   1. ✅ PEPE: +$0.25 (+12.50%)
   2. ✅ DOGE: +$0.20 (+10.00%)
======================================================================
```

## 📝 Google Sheets Output

Thread 4 creates a new worksheet: **`Trading_Positions`**

Columns:

- Token_Name, Token_Symbol, Chain
- Entry_Price, Current_Price, Exit_Price
- Investment_Amount, Current_Value
- Profit_Loss, Profit_Loss_Percent
- Status (Active/Exited)
- Entry_Time, Exit_Time, Hold_Time
- Investment_Score, Risk_Level

## 🎮 Trading Cycle

Thread 4 runs in a continuous loop:

1. **Wait 30 seconds** after each cycle
2. **Scan** Potential_Meme_Coins worksheet
3. **Evaluate** Solana tokens (score ≥ 70)
4. **Buy** suitable tokens (up to budget)
5. **Monitor** all active positions
6. **Exit** positions at 10% profit
7. **Display** portfolio dashboard
8. **Save** to Google Sheets
9. **Repeat**

## ⚙️ Testnet vs Mainnet

### Current: Testnet (Safe!) ✅

- Uses **Solana devnet** (testnet)
- **Simulated** price movements
- **No real money** at risk
- Perfect for testing strategy

### Future: Mainnet (Real Money!) ⚠️

To use real money, you would need to:

1. Change RPC to mainnet
2. Use real wallet with real SOL
3. Connect to actual DEXs (Raydium/Jupiter)
4. Handle real slippage and fees
5. **Risk losing your investment**

**⚠️ NOT RECOMMENDED** until thoroughly tested on testnet!

## 🛡️ Safety Features

- ✅ **Budget Limits**: Won't invest more than total budget
- ✅ **Per-Coin Limits**: Maximum $2 per token
- ✅ **Score Filtering**: Only trades high-quality tokens (70+)
- ✅ **Chain Filtering**: Only Solana tokens
- ✅ **Testnet Only**: No real money at risk
- ✅ **Stop on Error**: Gracefully handles failures

## 🔧 Troubleshooting

### Issue: "testnet_wallets.json not found"

**Solution:** Run `python generate_testnet_wallets.py` first

### Issue: "Failed to connect to Solana"

**Solution:** Check your internet connection, Solana devnet might be down

### Issue: "Low SOL balance"

**Solution:** Visit https://faucet.solana.com/ and request more SOL

### Issue: No tokens being traded

**Solution:**

- Check if Potential_Meme_Coins has Solana tokens
- Check if tokens have score ≥ 70
- Check if you have remaining budget

## 📚 Advanced Customization

### Add Stop-Loss

Edit `solana_trading_agent.py`, method `should_exit_position()`:

```python
# Add stop-loss at -20%
if position['profit_loss_percent'] <= -20:
    return True
```

### Change Monitoring Interval

Edit `multithreaded_dexscreener_system.py`, line ~1092:

```python
time.sleep(30)  # Change to desired seconds
```

### Adjust Investment Criteria

Edit `solana_trading_agent.py`, method `should_invest_in_token()`:

```python
# Require score ≥ 80 instead of 70
if score < 80:
    return False
```

## 🎯 Performance Metrics

Thread 4 tracks:

- **Total Trades**: Number of positions opened
- **Successful Exits**: Profitable trades
- **Win Rate**: Successful / Total
- **Total Profit**: Sum of all gains
- **Total Loss**: Sum of all losses
- **Net P&L**: Profit - Loss
- **Active Positions**: Currently holding
- **Average Hold Time**: Time from entry to exit

## 🚨 Important Warnings

1. **Testnet Only**: This is for TESTING. Don't use on mainnet without understanding risks.
2. **Simulated Prices**: Testnet prices are simulated, not real.
3. **No Real DEX**: Testnet doesn't execute real trades on Raydium/Jupiter.
4. **For Learning**: Use this to understand trading logic before risking real money.

## 💡 Tips for Success

1. **Start Small**: Use testnet first, get comfortable with the system
2. **Monitor Closely**: Watch the dashboard during first few cycles
3. **Adjust Settings**: Tweak budget, per-coin amount, target profit
4. **Check Sheets**: Review Trading_Positions worksheet regularly
5. **Be Patient**: Let the system run for multiple cycles
6. **Test Strategies**: Try different investment scores, profit targets

## 🎉 Ready to Trade!

Once you run the system with Option 1, Thread 4 will:

- ✅ Initialize with your wallet
- ✅ Check SOL balance
- ✅ Wait for Thread 3 analysis
- ✅ Start monitoring and trading
- ✅ Display live portfolio
- ✅ Save everything to Google Sheets

**Happy Trading! (Safely on testnet!)** 🚀💰

---

**Questions?** Check the main README.md or review the code in:

- `solana_trading_agent.py` - Trading logic
- `multithreaded_dexscreener_system.py` - Integration

**Need help?** Make sure you have:

- ✅ Testnet wallet generated
- ✅ SOL in devnet wallet
- ✅ System running with Option 1
