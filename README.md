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

## ⚙️ Configuration

### Scraping Interval

- **Default**: 30 seconds
- **Configurable**: Edit `scraping_interval` in `main()` function
- **Range**: Any value (seconds, minutes, hours)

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
2. **Runs Thread 1** (scraping) in main thread
3. **Collects basic data** from DexScreener
4. **Processes API requests** for detailed information
5. **Appends data** to existing Google Sheets
6. **Waits for interval** (30 seconds)
7. **Repeats infinitely** until stopped

## 🎉 Benefits

- **Real-time data**: Updates every 30 seconds
- **Comprehensive coverage**: Both basic and detailed information
- **Efficient**: Multithreaded for maximum performance
- **Reliable**: Continuous operation with error handling
- **User-friendly**: Human-readable timestamps and formats

---

**Your 24/7 automated meme coin data collector is ready!** 🚀
