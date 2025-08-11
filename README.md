# 🚀 Multithreaded DexScreener System

A powerful, continuous web scraping system that collects meme coin data from DexScreener using both web scraping and API integration.

## ✨ Features

- **🔄 Continuous Operation**: Runs 24/7 with configurable intervals
- **🧵 Multithreaded**: Scraping and API processing run simultaneously
- **📊 Dual Data Collection**: Basic scraping + detailed API data
- **⏰ Smart Timestamps**: Both relative ("5 minutes ago") and exact ("4:00 PM of 8 August 2025")
- **🔗 Chain ID Detection**: Automatically identifies blockchain networks
- **📈 Google Sheets Integration**: Real-time data upload to your spreadsheet
- **⚡ Fast Scraping**: Configurable intervals (default: 30 seconds)

## 🎯 What It Does

### Thread 1: Web Scraping

- Scrapes DexScreener for basic token information
- Extracts: Token Name, Pair, Chain ID, Token Address, DexScreener URL
- Saves to **Basic_Data** worksheet

### Thread 2: API Processing

- Uses DexScreener API for detailed token information
- Gets: Price, Volume, Liquidity, Market Cap, FDV, etc.
- Saves to **Detailed_API_Data** worksheet
- Respects rate limits (300 requests/minute)

### Thread 3: Investment Analysis 🧠

- Analyzes detailed API data to find potential meme coins
- Calculates investment scores (0-100) based on multiple metrics
- Applies smart filters for liquidity, market cap, volume, FDV ratio
- Provides risk assessment and investment recommendations
- Saves to **Potential_Meme_Coins** worksheet

### Thread 4: Investment Monitoring & Exit Strategy 💰

- Monitors invested meme coins in real-time
- Automatically triggers exit strategies when 10% gain target is reached
- Manages investment portfolio with $1000 total budget
- Limits individual investments to maximum $10 per coin
- Creates **Investment_Monitoring** worksheet with live tracking
- Simulates price movements and calculates returns
- Provides comprehensive investment performance analytics

## 💰 Portfolio Tracking & P&L Monitoring

### **Real-Time Portfolio Status**

- **Total Portfolio Value**: Current worth of all investments
- **Real-Time P&L**: Live profit/loss calculations for each investment
- **Investment Breakdown**: Detailed view of each coin's performance
- **Status Tracking**: Active, Exited, or Pending investments

### **Portfolio Dashboard Features**

- **📊 Portfolio Summary**: Total invested, current value, overall P&L
- **🎯 Individual Investments**: Token-by-token performance analysis
- **📈 Performance Metrics**: P&L percentage, tokens owned, current value
- **🔄 Status Monitoring**: Active vs. exited investment tracking
- **💡 Smart Insights**: Performance analysis and recommendations

### **How to Check Your Portfolio**

#### **Option 1: Quick Portfolio Check**

```bash
.\check_portfolio.bat
```

- Shows real-time portfolio status
- Displays P&L for each investment
- Updates Portfolio_Summary worksheet
- No scraping - just portfolio analysis

#### **Option 2: Main System with Portfolio Tracking**

```bash
.\run_continuous_multithreaded.bat
```

- Choose option 2 when prompted
- Full portfolio analysis and monitoring
- Continuous investment tracking

#### **Option 3: Google Sheets Direct Access**

- **Portfolio_Summary** worksheet: Live portfolio overview
- **Investment_Monitoring** worksheet: Detailed investment tracking
- Real-time updates every 30 seconds

### **Portfolio Metrics Explained**

- **Total Invested**: Sum of all your investment amounts
- **Current Value**: Current worth of all your holdings
- **Total P&L**: Overall profit/loss across all investments
- **P&L %**: Percentage gain/loss on total investment
- **Tokens Owned**: Number of tokens you hold for each investment
- **Status**: Active (monitoring), Exited (target reached), or Pending

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Google Sheets

- Create `credentials.json` with your Google Cloud service account
- Share your Google Sheet with the service account email

### 3. Run the System

```bash
.\run_continuous_multithreaded.bat
```

## 📊 Output Format

### Basic_Data Worksheet

| Timestamp | Rank | Token_Name | Pair | Chain_ID | Token_Address | DexScreener_URL |
| --------- | ---- | ---------- | ---- | -------- | ------------- | --------------- |

### Detailed_API_Data Worksheet

| Chain_ID | Pair_Address | Token_Name | Token_Symbol | Price_USD | Volume_24h | Liquidity_USD | Market_Cap | Pair_Created_Relative | Pair_Created_Exact | ... |
| -------- | ------------ | ---------- | ------------ | --------- | ---------- | ------------- | ---------- | --------------------- | ------------------ | --- |

### Potential_Meme_Coins Worksheet 🎯

| Timestamp | Token_Name | Token_Symbol | Chain_ID | Price_USD | Volume_24h | Liquidity_USD | Market_Cap | Investment_Score | Risk_Level | Investment_Recommendation | Analysis_Notes |
| --------- | ---------- | ------------ | -------- | --------- | ---------- | ------------- | ---------- | ---------------- | ---------- | ------------------------- | -------------- |

### Investment_Monitoring Worksheet 💰

| Token_Name | Token_Symbol | Chain_ID | Initial_Price | Investment_Amount | Investment_Score | Risk_Level | Investment_Date | Current_Price | Current_Gain_Percentage | Status | Exit_Date | Exit_Price | Total_Return | Notes |
| ---------- | ------------ | -------- | ------------- | ----------------- | ---------------- | ---------- | --------------- | ------------- | ----------------------- | ------ | --------- | ---------- | ------------ | ----- |

### Portfolio_Summary Worksheet 📊

| Portfolio Overview     | Value             |
| ---------------------- | ----------------- |
| Total Invested         | $X,XXX.XX         |
| Current Value          | $X,XXX.XX         |
| Total P&L              | +$XXX.XX (+X.XX%) |
| Active Investments     | X                 |
| Exited Investments     | X                 |
| Profitable Investments | X                 |
| Losing Investments     | X                 |

**Individual Investments Table:**

| Token_Name | Token_Symbol | Chain_ID | Investment_Amount | Initial_Price | Current_Price | Tokens_Owned | Current_Value | P&L | P&L\_% | Status | Investment_Score | Risk_Level |
| ---------- | ------------ | -------- | ----------------- | ------------- | ------------- | ------------ | ------------- | --- | ------ | ------ | ---------------- | ---------- |

## ⚙️ Configuration

### Scraping Interval

- **Default**: 30 seconds
- **Configurable**: Edit `scraping_interval` in `main()` function
- **Range**: Any value (seconds, minutes, hours)

### Investment Analysis Parameters

- **Min Liquidity**: $10,000 (configurable)
- **Min Market Cap**: $50,000 (configurable)
- **Min Volume**: $5,000 (configurable)
- **Max FDV Ratio**: 100x (configurable)

### Investment Monitoring Parameters

- **Target Gain**: 10% (configurable)
- **Total Budget**: $1,000 (configurable)
- **Max Per Coin**: $10 (configurable)
- **Monitoring Interval**: 30 seconds (configurable)
- **Min Investment Score**: 70+ (for investment selection)

### Target URL

- **Default**: `https://dexscreener.com/?rankBy=pairAge&order=asc`
- **Configurable**: Edit `target_url` in `main()` function

## 🔧 System Requirements

- Python 3.10+
- Chrome browser
- Google Cloud service account
- Internet connection

## 📁 File Structure

```
📁 Web Scrapping/
├── 🐍 multithreaded_dexscreener_system.py    # Main system
├── 🚀 run_continuous_multithreaded.bat       # Windows launcher
├── 📋 requirements.txt                        # Python dependencies
├── 📖 README.md                               # This file
├── 🔒 .gitignore                              # Git ignore rules
└── 📄 LICENSE                                 # License file
```

## 🎮 Controls

- **Start**: Run `run_continuous_multithreaded.bat`
- **Stop**: Press `Ctrl+C` in terminal
- **Monitor**: Check your Google Sheet for real-time updates

## 🔄 How It Works

1. **Starts Thread 2** (API processing) in background
2. **Starts Thread 3** (investment analysis) in background
3. **Starts Thread 4** (investment monitoring) in background
4. **Runs Thread 1** (scraping) in main thread
5. **Collects basic data** from DexScreener
6. **Processes API requests** for detailed information
7. **Analyzes data** to find potential meme coins
8. **Monitors investments** and manages exit strategies
9. **Appends data** to existing Google Sheets
10. **Waits for interval** (30 seconds)
11. **Repeats infinitely** until stopped

## 🎉 Benefits

- **Real-time data**: Updates every 30 seconds
- **Comprehensive coverage**: Basic, detailed, and analyzed data
- **Investment insights**: Smart filtering and scoring for meme coins
- **Efficient**: Multithreaded for maximum performance
- **Reliable**: Continuous operation with error handling
- **User-friendly**: Human-readable timestamps and investment recommendations

## 🧠 Investment Analysis Features

### **Smart Filtering**

- **Liquidity**: Minimum $10K for safe trading
- **Market Cap**: Minimum $50K for established projects
- **Volume**: Minimum $5K for active trading
- **FDV Ratio**: Maximum 100x to avoid overvaluation
- **Price Stability**: Avoid extreme pump and dumps

### **Investment Scoring (0-100)**

- **Volume Score**: 0-25 points based on trading activity
- **Liquidity Score**: 0-25 points based on pool size
- **Market Cap Score**: 0-20 points based on project size
- **FDV Ratio Score**: 0-15 points based on valuation
- **Price Change Score**: 0-15 points based on stability
- **Chain Bonus**: 0-5 points for major blockchains

### **Risk Assessment**

- **Low Risk**: Score 80-100 (Strong Buy)
- **Medium-Low Risk**: Score 60-79 (Buy)
- **Medium Risk**: Score 40-59 (Hold)
- **High Risk**: Score 20-39 (Sell)
- **Very High Risk**: Score 0-19 (Avoid)

## 💰 Investment Monitoring Features (Thread 4)

### **Portfolio Management**

- **Total Budget**: $1,000 investment pool
- **Per-Coin Limit**: Maximum $10 per individual investment
- **Smart Allocation**: 10% of remaining budget per investment
- **Risk-Based Selection**: Only invests in coins with score 70+

### **Exit Strategy Automation**

- **Target Gain**: 10% profit target (configurable)
- **Automatic Exit**: Triggers when target is reached
- **Real-Time Monitoring**: Continuous price tracking
- **Performance Analytics**: Comprehensive return calculations

### **Investment Tracking**

- **Entry/Exit Records**: Complete investment lifecycle
- **Gain/Loss Calculation**: Real-time performance metrics
- **Status Monitoring**: Active, Exited, or Pending status
- **Historical Data**: Complete investment history

---

**Your 24/7 automated meme coin data collector and investment analyzer is ready!** 🚀🧠
