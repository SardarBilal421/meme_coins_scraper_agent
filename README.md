# 🚀 Multithreaded DexScreener System

A powerful, continuous web scraping system that collects and analyzes meme coin data from DexScreener using both web scraping and API integration.

## ✨ Features

- **🔄 Continuous Operation**: Runs 24/7 with configurable intervals
- **🧵 Multithreaded**: 3 threads working simultaneously for maximum efficiency
- **📊 Dual Data Collection**: Basic scraping + detailed API data
- **🧠 Smart Analysis**: Automated filtering and scoring of potential meme coins
- **⏰ Smart Timestamps**: Both relative ("5 minutes ago") and exact ("4:00 PM of 8 August 2025")
- **🔗 Chain ID Detection**: Automatically identifies blockchain networks
- **📈 Google Sheets Integration**: Real-time data upload to your spreadsheet
- **⚡ Fast Scraping**: Configurable intervals (default: 30 seconds)

## 🎯 What It Does

### Thread 1: Web Scraping 🔍

- Opens browser and scrapes DexScreener for newly listed tokens
- Extracts: Token Name, Pair, Chain ID, Token Address, DexScreener URL
- Saves to **Basic_Data** worksheet
- Automatically handles Cloudflare protection
- Scrapes up to 100 tokens per run

### Thread 2: API Processing 📡

- Uses DexScreener API for detailed token information
- Gets: Price, Volume, Liquidity, Market Cap, FDV, etc.
- Saves to **Detailed_API_Data** worksheet
- Respects rate limits (300 requests/minute)
- Converts timestamps to human-readable format

### Thread 3: Investment Analysis 🧠

- Analyzes detailed API data to find potential meme coins
- Calculates investment scores (0-100) based on multiple metrics
- Applies smart filters for liquidity, market cap, volume, FDV ratio
- Provides risk assessment and investment recommendations
- Saves to **Potential_Meme_Coins** worksheet

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Google Sheets

- Create a Google Cloud project and enable Google Sheets API
- Download `credentials.json` with your service account credentials
- Share your Google Sheet with the service account email
- Update the `spreadsheet_id` in the code with your Sheet ID

### 3. Run the System

```bash
python multithreaded_dexscreener_system.py
```

Or use the batch file (Windows):

```bash
.\run_continuous_multithreaded.bat
```

## 📊 Output Format

### Basic_Data Worksheet

| Timestamp           | Rank | Token_Name | Pair      | Chain_ID | Token_Address                              | DexScreener_URL             |
| ------------------- | ---- | ---------- | --------- | -------- | ------------------------------------------ | --------------------------- |
| 2025-10-17 14:30:00 | 1    | PEPE       | PEPE/WETH | ethereum | 0x6982508145454ce325ddbe47a25d4ec3d2311933 | https://dexscreener.com/... |

### Detailed_API_Data Worksheet

| Chain_ID | Pair_Address | Token_Name | Token_Symbol | Price_USD  | Volume_24h | Liquidity_USD | Market_Cap | FDV      | Pair_Created_Relative | Pair_Created_Exact          | ... |
| -------- | ------------ | ---------- | ------------ | ---------- | ---------- | ------------- | ---------- | -------- | --------------------- | --------------------------- | --- |
| ethereum | 0x123...     | PEPE       | PEPE         | 0.00000123 | 1234567    | 5000000       | 10000000   | 15000000 | 2 hours ago           | 12:30 PM of 17 October 2025 | ... |

### Potential_Meme_Coins Worksheet 🎯

| Timestamp           | Token_Name | Token_Symbol | Chain_ID | Price_USD  | Volume_24h | Liquidity_USD | Market_Cap | FDV      | Price_Change_24h | Investment_Score | Risk_Level | Investment_Recommendation | Analysis_Notes                             |
| ------------------- | ---------- | ------------ | -------- | ---------- | ---------- | ------------- | ---------- | -------- | ---------------- | ---------------- | ---------- | ------------------------- | ------------------------------------------ |
| 2025-10-17 14:30:00 | PEPE       | PEPE         | ethereum | 0.00000123 | 1234567    | 5000000       | 10000000   | 15000000 | 12.5             | 85.5             | Low Risk   | Strong Buy                | High trading volume; Strong liquidity pool |

## ⚙️ Configuration

### Scraping Interval

- **Default**: 30 seconds (0.5 minutes)
- **Configurable**: Edit `scraping_interval` in `main()` function
- **Range**: Any value (seconds, minutes, hours)

```python
scraping_interval = 0.5  # 30 seconds
```

### Investment Analysis Parameters

Edit these in the `__init__()` method:

```python
self.min_liquidity_usd = 10000      # Minimum $10K liquidity
self.min_market_cap = 50000         # Minimum $50K market cap
self.min_volume_24h = 5000          # Minimum $5K 24h volume
self.max_fdv_ratio = 100            # Max FDV to Market Cap ratio
self.min_price_change_24h = -50     # Minimum -50% 24h change
self.max_price_change_24h = 200     # Maximum +200% 24h change
```

### Target URL

- **Default**: `https://dexscreener.com/?rankBy=pairAge&order=asc`
- **Configurable**: Edit `target_url` in `main()` function

## 🔧 System Requirements

- Python 3.10+
- Chrome browser installed
- Google Cloud service account with Sheets API enabled
- Internet connection
- Windows/Linux/Mac OS

## 📁 File Structure

```
📁 Web Scrapping/
├── 🐍 multithreaded_dexscreener_system.py    # Main system (3 threads)
├── 🚀 run_continuous_multithreaded.bat       # Windows launcher
├── 📋 requirements.txt                        # Python dependencies
├── 🔑 credentials.json                        # Google Sheets credentials (you provide)
├── 📖 README.md                               # This file
└── 📄 LICENSE                                 # License file
```

## 🎮 Controls

- **Start**: Run `python multithreaded_dexscreener_system.py` or `run_continuous_multithreaded.bat`
- **Stop**: Press `Ctrl+C` in terminal
- **Monitor**: Check your Google Sheet for real-time updates

## 🔄 How It Works

1. **Starts Thread 2** (API processing) in background
2. **Starts Thread 3** (investment analysis) in background
3. **Runs Thread 1** (scraping) in main thread
4. **Thread 1** collects basic data from DexScreener and adds to queue
5. **Thread 2** processes API requests for detailed information
6. **Thread 3** analyzes data to find potential meme coins
7. **All data** appended to existing Google Sheets
8. **Waits for interval** (30 seconds by default)
9. **Repeats infinitely** until stopped

## 🎉 Benefits

- **Real-time data**: Updates every 30 seconds
- **Comprehensive coverage**: Basic, detailed, and analyzed data
- **Investment insights**: Smart filtering and scoring for meme coins
- **Efficient**: Multithreaded for maximum performance
- **Reliable**: Continuous operation with error handling
- **User-friendly**: Human-readable timestamps and investment recommendations

## 🧠 Investment Analysis Features

### **Smart Filtering**

The system filters out low-quality tokens based on:

- **Liquidity**: Minimum $10K for safe trading
- **Market Cap**: Minimum $50K for established projects
- **Volume**: Minimum $5K for active trading
- **FDV Ratio**: Maximum 100x to avoid overvaluation
- **Price Stability**: Avoid extreme pump and dumps (-50% to +200%)

### **Investment Scoring (0-100)**

Each coin gets a score based on:

- **Volume Score**: 0-25 points based on trading activity
- **Liquidity Score**: 0-25 points based on pool size
- **Market Cap Score**: 0-20 points based on project size
- **FDV Ratio Score**: 0-15 points based on valuation
- **Price Change Score**: 0-15 points based on stability
- **Chain Bonus**: 0-5 points for major blockchains (Solana, Ethereum, BSC)

### **Risk Assessment**

- **Low Risk**: Score 80-100 (Strong Buy)
- **Medium-Low Risk**: Score 60-79 (Buy)
- **Medium Risk**: Score 40-59 (Hold)
- **High Risk**: Score 20-39 (Sell)
- **Very High Risk**: Score 0-19 (Avoid)

## 🛠️ Troubleshooting

### Cloudflare Protection

The system automatically handles Cloudflare protection. If you encounter issues:

- The system will wait up to 60 seconds for Cloudflare to clear
- If timeout occurs, the system will retry on the next run

### Google Sheets Authentication

If you encounter authentication errors:

1. Make sure `credentials.json` is in the same directory
2. Verify the service account has access to your Google Sheet
3. Check that the Sheets API is enabled in your Google Cloud project

### Browser Issues

If the browser fails to start:

1. Make sure Chrome is installed
2. Update Chrome to the latest version
3. The system will automatically download the correct ChromeDriver

## 📝 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

---

**Your 24/7 automated meme coin data collector and analyzer is ready!** 🚀🧠
