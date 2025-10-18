#!/usr/bin/env python3
"""
Multithreaded DexScreener System
Thread 1: Scrapes basic data and adds to sheet
Thread 2: Uses API to get detailed token information
Thread 3: Analyzes tokens and finds potential meme coins
Thread 4: Auto-trades tokens on Solana with 10% profit target
"""

import json
import re
import os
import pandas as pd
from datetime import datetime
import time
import random
import threading
import requests
from queue import Queue
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Google Sheets imports
import gspread
from google.oauth2.service_account import Credentials

# Thread 4: Trading agent
from solana_trading_agent import SolanaTestnetTrader

class MultithreadedDexScreenerSystem:
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.spreadsheet_id = "1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g"
        self.client = None
        self.spreadsheet = None
        
        # Queues for thread communication
        self.scraped_data_queue = Queue()
        self.api_data_queue = Queue()
        self.potential_coins_queue = Queue()
        self.trading_queue = Queue()
        
        # Thread control
        self.scraping_complete = False
        self.api_processing_complete = False
        self.analysis_complete = False
        self.trading_active = False
        
        # Thread 4: Trading agent
        self.trader = None
        self.enable_trading = True  # Set to False to disable trading
        
        # User agents for stealth
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0'
        ]
        
        # Chain ID mapping
        self.chain_id_mapping = {
            'ethereum': 'ethereum',
            'solana': 'solana',
            'bsc': 'bsc',
            'polygon': 'polygon',
            'arbitrum': 'arbitrum',
            'avalanche': 'avalanche',
            'fantom': 'fantom',
            'cronos': 'cronos',
            'optimism': 'optimism'
        }
        
        # Investment analysis parameters
        self.min_liquidity_usd = 10000  # Minimum $10K liquidity
        self.min_market_cap = 50000     # Minimum $50K market cap
        self.max_fdv_ratio = 100        # Max FDV to Market Cap ratio
        self.min_volume_24h = 5000      # Minimum $5K 24h volume
        self.max_holders = 1000         # Maximum holders (avoid over-distributed)
        self.min_price_change_24h = -50  # Minimum -50% 24h change (avoid pump and dumps)
        self.max_price_change_24h = 200  # Maximum +200% 24h change
        
    def authenticate_google_sheets(self):
        """Authenticate with Google Sheets API"""
        try:
            if not os.path.exists("credentials.json"):
                print("❌ credentials.json not found!")
                return False
            
            scope = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            
            credentials = Credentials.from_service_account_file(
                "credentials.json", 
                scopes=scope
            )
            
            self.client = gspread.authorize(credentials)
            print("✅ Successfully authenticated with Google Sheets API")
            
            try:
                self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
                print(f"✅ Opened your Google Sheet: {self.spreadsheet.title}")
                return True
            except Exception as e:
                print(f"❌ Failed to open spreadsheet: {str(e)}")
                return False
                
        except Exception as e:
            print(f"❌ Authentication failed: {str(e)}")
            return False
    
    def create_browser(self):
        """Create a browser with fast, robust settings"""
        chrome_options = Options()
        
        user_agent = random.choice(self.user_agents)
        chrome_options.add_argument(f"--user-agent={user_agent}")
        
        # Fast performance options
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-logging")
        chrome_options.add_argument("--log-level=3")
        
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        try:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            # Faster timeouts
            driver.set_page_load_timeout(30)
            driver.implicitly_wait(10)
            
            return driver
        except Exception as e:
            print(f"❌ Browser creation failed: {e}")
            return None
    
    def wait_for_cloudflare(self, driver, max_wait=60):
        """Wait for Cloudflare protection to clear"""
        print("⏳ Waiting for Cloudflare protection to clear...")
        start_time = time.time()
        
        while time.time() - start_time < max_wait:
            try:
                page_title = driver.title.lower()
                
                if "just a moment" not in page_title:
                    print("✅ Cloudflare protection cleared!")
                    return True
                
                print(f"⏳ Still waiting for Cloudflare... ({int(time.time() - start_time)}s)")
                time.sleep(2)
                
            except Exception as e:
                print(f"⚠️ Error checking Cloudflare status: {e}")
                time.sleep(2)
        
        print("⏰ Timeout waiting for Cloudflare protection")
        return False
    
    def extract_chain_id_from_url(self, url):
        """Extract chain ID from DexScreener URL"""
        if not url:
            return "Unknown"
        
        for chain_name, chain_id in self.chain_id_mapping.items():
            if f'/{chain_name}/' in url:
                return chain_id
        
        return "Unknown"
    
    def scrape_basic_data(self, driver):
        """Scrape basic data and add to queue for API processing"""
        try:
            print("🔍 Thread 1: Scraping basic data from DexScreener...")
            
            time.sleep(5)
            
            crypto_data = []
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Look for token links
            print("🔍 Looking for token links...")
            links = driver.find_elements(By.TAG_NAME, "a")
            token_links = []
            
            for link in links:
                href = link.get_attribute('href')
                if href and any(chain in href for chain in ['/ethereum/', '/solana/', '/bsc/', '/polygon/', '/arbitrum/']):
                    token_links.append(link)
            
            print(f"   Found {len(token_links)} token links")
            
            for i, link in enumerate(token_links[:100]):
                try:
                    # Get the parent container
                    container = link.find_element(By.XPATH, "..")
                    container_text = container.text.strip()
                    
                    if not container_text:
                        continue
                    
                    # Extract token name
                    token_name = link.text.strip() if link.text.strip() else "Unknown Token"
                    
                    # Extract pair from container text
                    pair = "Unknown/Unknown"
                    pair_match = re.search(r'([A-Za-z0-9]{2,})\s*/\s*([A-Za-z0-9]{2,})', container_text)
                    if pair_match:
                        token1 = pair_match.group(1)
                        token2 = pair_match.group(2)
                        pair = f"{token1}/{token2}"
                    
                    # Extract address from href
                    href = link.get_attribute('href')
                    address = None
                    if href:
                        address_match = re.search(r'/([a-zA-Z0-9]{32,})', href)
                        address = address_match.group(1) if address_match else None
                    
                    # Extract chain ID
                    chain_id = self.extract_chain_id_from_url(href)
                    
                    # Create basic data record
                    basic_data = {
                        'Timestamp': timestamp,
                        'Rank': str(i+1),
                        'Token_Name': token_name,
                        'Pair': pair,
                        'Chain_ID': chain_id,
                        'Token_Address': address,
                        'DexScreener_URL': href
                    }
                    
                    crypto_data.append(basic_data)
                    
                    # Add to queue for API processing
                    if address and chain_id != "Unknown":
                        api_request = {
                            'chain_id': chain_id,
                            'pair_address': address,
                            'token_name': token_name,
                            'pair': pair
                        }
                        self.scraped_data_queue.put(api_request)
                    
                except Exception as e:
                    continue
            
            if crypto_data:
                print(f"✅ Thread 1: Scraped {len(crypto_data)} basic records")
                return crypto_data
            else:
                print("⚠️ Thread 1: No basic data found")
                return None
            
        except Exception as e:
            print(f"❌ Thread 1: Error in basic scraping: {e}")
            return None
    
    def convert_timestamp_to_relative_time(self, timestamp_ms):
        """Convert Unix timestamp (milliseconds) to human-readable relative time"""
        try:
            if not timestamp_ms or timestamp_ms == 'Unknown':
                return 'Unknown'
            
            # Convert milliseconds to seconds
            timestamp_seconds = int(timestamp_ms) / 1000
            
            # Get current time
            current_time = time.time()
            
            # Calculate time difference
            time_diff = current_time - timestamp_seconds
            
            # Convert to minutes, hours, days
            if time_diff < 60:  # Less than 1 minute
                return f"{int(time_diff)} seconds ago"
            elif time_diff < 3600:  # Less than 1 hour
                minutes = int(time_diff / 60)
                return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
            elif time_diff < 86400:  # Less than 1 day
                hours = int(time_diff / 3600)
                return f"{hours} hour{'s' if hours != 1 else ''} ago"
            elif time_diff < 2592000:  # Less than 1 month
                days = int(time_diff / 86400)
                return f"{days} day{'s' if days != 1 else ''} ago"
            elif time_diff < 31536000:  # Less than 1 year
                months = int(time_diff / 2592000)
                return f"{months} month{'s' if months != 1 else ''} ago"
            else:  # More than 1 year
                years = int(time_diff / 31536000)
                return f"{years} year{'s' if years != 1 else ''} ago"
                
        except Exception as e:
            print(f"⚠️ Error converting timestamp {timestamp_ms}: {e}")
            return 'Unknown'
    
    def convert_timestamp_to_exact_datetime(self, timestamp_ms):
        """Convert Unix timestamp (milliseconds) to exact date and time format"""
        try:
            if not timestamp_ms or timestamp_ms == 'Unknown':
                return 'Unknown'
            
            # Convert milliseconds to seconds
            timestamp_seconds = int(timestamp_ms) / 1000
            
            # Convert to datetime object
            dt = datetime.fromtimestamp(timestamp_seconds)
            
            # Format as "4:00 PM of 8 August 2025"
            formatted_time = dt.strftime("%I:%M %p of %d %B %Y")
            
            return formatted_time
                
        except Exception as e:
            print(f"⚠️ Error converting timestamp to exact datetime {timestamp_ms}: {e}")
            return 'Unknown'
    
    def get_token_details_from_api(self, chain_id, pair_address):
        """Get detailed token information from DexScreener API"""
        try:
            url = f"https://api.dexscreener.com/latest/dex/pairs/{chain_id}/{pair_address}"
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                if 'pairs' in data and data['pairs']:
                    pair_data = data['pairs'][0]
                    
                    # Convert timestamp to both relative time and exact datetime
                    pair_created_timestamp = pair_data.get('pairCreatedAt', 'Unknown')
                    relative_time = self.convert_timestamp_to_relative_time(pair_created_timestamp)
                    exact_datetime = self.convert_timestamp_to_exact_datetime(pair_created_timestamp)
                    
                    # Extract detailed information
                    detailed_data = {
                        'Chain_ID': chain_id,
                        'Pair_Address': pair_address,
                        'Token_Name': pair_data.get('baseToken', {}).get('name', 'Unknown'),
                        'Token_Symbol': pair_data.get('baseToken', {}).get('symbol', 'Unknown'),
                        'Token_Address': pair_data.get('baseToken', {}).get('address', 'Unknown'),
                        'Quote_Token': pair_data.get('quoteToken', {}).get('symbol', 'Unknown'),
                        'Price_USD': pair_data.get('priceUsd', 'Unknown'),
                        'Price_Native': pair_data.get('priceNative', 'Unknown'),
                        'Price_Change_24h': pair_data.get('priceChange', {}).get('h24', 'Unknown'),
                        'Volume_24h': pair_data.get('volume', {}).get('h24', 'Unknown'),
                        'Liquidity_USD': pair_data.get('liquidity', {}).get('usd', 'Unknown'),
                        'Market_Cap': pair_data.get('marketCap', 'Unknown'),
                        'FDV': pair_data.get('fdv', 'Unknown'),
                        'Pair_Created_Relative': relative_time,  # "5 minutes ago", "2 hours ago"
                        'Pair_Created_Exact': exact_datetime,   # "4:00 PM of 8 August 2025"
                        'DEX_ID': pair_data.get('dexId', 'Unknown'),
                        'Pair_Address_API': pair_data.get('pairAddress', 'Unknown'),
                        'API_Response_Time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    }
                    
                    return detailed_data
                else:
                    return None
            else:
                print(f"⚠️ API request failed for {chain_id}/{pair_address}: {response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ API error for {chain_id}/{pair_address}: {e}")
            return None
    
    def api_processing_thread(self):
        """Thread 2: Process API requests and get detailed token information"""
        print("🚀 Thread 2: Starting API processing...")
        
        detailed_records = []
        request_count = 0
        
        while True:
            try:
                # Check if scraping is complete and queue is empty
                if self.scraping_complete and self.scraped_data_queue.empty():
                    break
                
                # Get API request from queue
                try:
                    api_request = self.scraped_data_queue.get(timeout=1)
                    request_count += 1
                    
                    print(f"🔍 Thread 2: Processing API request {request_count}: {api_request['chain_id']}/{api_request['pair_address']}")
                    
                    # Get detailed token information
                    detailed_data = self.get_token_details_from_api(
                        api_request['chain_id'], 
                        api_request['pair_address']
                    )
                    
                    if detailed_data:
                        detailed_records.append(detailed_data)
                        print(f"✅ Thread 2: Got detailed data for {api_request['token_name']}")
                    else:
                        print(f"⚠️ Thread 2: No detailed data for {api_request['token_name']}")
                    
                    # Rate limiting: 300 requests per minute = 5 requests per second
                    time.sleep(0.2)  # 5 requests per second
                    
                except Exception as e:
                    print(f"⚠️ Thread 2: Error processing API request: {e}")
                    continue
            except Exception as e:
                print(f"❌ Thread 2: Critical error: {e}")
                break
        
        print(f"🎯 Thread 2: API processing complete. Got {len(detailed_records)} detailed records")
        
        # Add detailed records to API queue for main thread
        for record in detailed_records:
            self.api_data_queue.put(record)
        
        self.api_processing_complete = True
    
    def analyze_potential_meme_coins(self):
        """Thread 3: Analyze detailed API data to find potential meme coins for investment"""
        print("🧠 Thread 3: Starting potential meme coin analysis...")
        
        try:
            # Wait for API processing to complete
            while not self.api_processing_complete:
                time.sleep(1)
                print("⏳ Thread 3: Waiting for API data to be ready...")
            
            print("✅ Thread 3: API data ready, starting analysis...")
            
            # Get the Detailed_API_Data worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Detailed_API_Data')
                print("✅ Thread 3: Found Detailed_API_Data worksheet")
            except Exception as e:
                print(f"❌ Thread 3: Error accessing Detailed_API_Data worksheet: {e}")
                return
            
            # Get all data from the worksheet
            try:
                all_data = worksheet.get_all_records()
                print(f"📊 Thread 3: Retrieved {len(all_data)} records for analysis")
                
                # Debug: Show available columns
                if all_data:
                    print(f"🔍 Thread 3: Available columns: {list(all_data[0].keys())}")
                
            except Exception as e:
                print(f"❌ Thread 3: Error retrieving data: {e}")
                return
            
            if not all_data:
                print("⚠️ Thread 3: No data to analyze")
                return
            
            # Analyze each coin and calculate potential score
            potential_coins = []
            analyzed_count = 0
            
            for record in all_data:
                try:
                    analyzed_count += 1
                    if analyzed_count % 10 == 0:  # Progress update every 10 coins
                        print(f"📊 Thread 3: Analyzed {analyzed_count}/{len(all_data)} coins...")
                    
                    # Parse and validate data
                    analysis_result = self.analyze_single_coin(record)
                    
                    if analysis_result and analysis_result.get('Investment_Score', 0) > 0:
                        potential_coins.append(analysis_result)
                        print(f"🎯 Thread 3: Found potential coin: {analysis_result['Token_Name']} (Score: {analysis_result['Investment_Score']:.2f})")
                    
                except Exception as e:
                    print(f"⚠️ Thread 3: Error analyzing coin #{analyzed_count}: {e}")
                    continue
            
            # Sort by investment score (highest first)
            potential_coins.sort(key=lambda x: x.get('Investment_Score', 0), reverse=True)
            
            print(f"🎉 Thread 3: Analysis complete! Found {len(potential_coins)} potential meme coins")
            
            # Add to queue for main thread
            for coin in potential_coins:
                self.potential_coins_queue.put(coin)
            
            self.analysis_complete = True
            
        except Exception as e:
            print(f"❌ Thread 3: Critical error in analysis: {e}")
            self.analysis_complete = True
    
    def analyze_single_coin(self, record):
        """Analyze a single coin and calculate investment potential score"""
        try:
            # Debug: Print the record structure
            print(f"🔍 Thread 3: Analyzing record with keys: {list(record.keys())}")
            
            # Extract and clean data with flexible column mapping
            token_name = str(record.get('Token_Name', record.get('Token Name', 'Unknown'))).strip()
            token_symbol = str(record.get('Token_Symbol', record.get('Token Symbol', 'Unknown'))).strip()
            chain_id = str(record.get('Chain_ID', record.get('Chain ID', 'Unknown'))).strip()
            
            # Parse numeric values with flexible column mapping
            try:
                price_usd = self.parse_numeric_value(record.get('Price_USD', record.get('Price USD', '0')))
                volume_24h = self.parse_numeric_value(record.get('Volume_24h', record.get('Volume 24h', '0')))
                liquidity_usd = self.parse_numeric_value(record.get('Liquidity_USD', record.get('Liquidity USD', '0')))
                market_cap = self.parse_numeric_value(record.get('Market_Cap', record.get('Market Cap', '0')))
                fdv = self.parse_numeric_value(record.get('FDV', '0'))
                price_change_24h = self.parse_percentage(record.get('Price_Change_24h', record.get('Price Change 24h', '0')))
                
                print(f"🔍 Thread 3: Parsed values - Price: ${price_usd}, Volume: ${volume_24h}, Liquidity: ${liquidity_usd}, Market Cap: ${market_cap}")
                
            except Exception as e:
                print(f"⚠️ Thread 3: Error parsing numeric values: {e}")
                return None
            
            # Skip if essential data is missing
            if not all([token_name, token_symbol, chain_id, price_usd > 0]):
                print(f"⚠️ Thread 3: Skipping {token_name} - missing essential data")
                return None
            
            # Apply investment filters
            if not self.passes_investment_filters(volume_24h, liquidity_usd, market_cap, fdv, price_change_24h):
                print(f"⚠️ Thread 3: {token_name} failed investment filters")
                return None
            
            # Calculate investment score (0-100)
            investment_score = self.calculate_investment_score(
                volume_24h, liquidity_usd, market_cap, fdv, price_change_24h, chain_id
            )
            
            print(f"🎯 Thread 3: {token_name} scored {investment_score}/100")
            
            # Create analysis result
            analysis_result = {
                'Timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'Token_Name': token_name,
                'Token_Symbol': token_symbol,
                'Chain_ID': chain_id,
                'Price_USD': price_usd,
                'Volume_24h': volume_24h,
                'Liquidity_USD': liquidity_usd,
                'Market_Cap': market_cap,
                'FDV': fdv,
                'Price_Change_24h': price_change_24h,
                'Investment_Score': round(investment_score, 2),
                'Risk_Level': self.calculate_risk_level(investment_score),
                'Investment_Recommendation': self.get_investment_recommendation(investment_score),
                'Analysis_Notes': self.generate_analysis_notes(volume_24h, liquidity_usd, market_cap, fdv, price_change_24h)
            }
            
            return analysis_result
            
        except Exception as e:
            print(f"⚠️ Thread 3: Error analyzing single coin: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def parse_numeric_value(self, value):
        """Parse numeric value from string, handling various formats"""
        try:
            if not value or value == 'Unknown':
                return 0
            
            # Remove common currency symbols and formatting
            clean_value = str(value).replace('$', '').replace(',', '').replace('K', '000').replace('M', '000000').replace('B', '000000000')
            
            # Handle scientific notation
            if 'e' in clean_value.lower():
                return float(clean_value)
            
            return float(clean_value)
        except:
            return 0
    
    def parse_percentage(self, value):
        """Parse percentage value from string"""
        try:
            if not value or value == 'Unknown':
                return 0
            
            clean_value = str(value).replace('%', '').replace(',', '')
            return float(clean_value)
        except:
            return 0
    
    def passes_investment_filters(self, volume_24h, liquidity_usd, market_cap, fdv, price_change_24h):
        """Check if coin passes basic investment filters"""
        try:
            # Liquidity filter
            if liquidity_usd < self.min_liquidity_usd:
                return False
            
            # Market cap filter
            if market_cap < self.min_market_cap:
                return False
            
            # Volume filter
            if volume_24h < self.min_volume_24h:
                return False
            
            # FDV ratio filter
            if market_cap > 0 and fdv > 0:
                fdv_ratio = fdv / market_cap
                if fdv_ratio > self.max_fdv_ratio:
                    return False
            
            # Price change filter
            if price_change_24h < self.min_price_change_24h or price_change_24h > self.max_price_change_24h:
                return False
            
            return True
            
        except Exception as e:
            print(f"⚠️ Error in investment filters: {e}")
            return False
    
    def calculate_investment_score(self, volume_24h, liquidity_usd, market_cap, fdv, price_change_24h, chain_id):
        """Calculate investment potential score (0-100)"""
        try:
            score = 0
            
            # Volume score (0-25 points)
            if volume_24h >= 100000:  # $100K+
                score += 25
            elif volume_24h >= 50000:  # $50K+
                score += 20
            elif volume_24h >= 25000:  # $25K+
                score += 15
            elif volume_24h >= 10000:  # $10K+
                score += 10
            elif volume_24h >= 5000:   # $5K+
                score += 5
            
            # Liquidity score (0-25 points)
            if liquidity_usd >= 100000:  # $100K+
                score += 25
            elif liquidity_usd >= 50000:  # $50K+
                score += 20
            elif liquidity_usd >= 25000:  # $25K+
                score += 15
            elif liquidity_usd >= 10000:  # $10K+
                score += 10
            
            # Market cap score (0-20 points)
            if market_cap >= 1000000:  # $1M+
                score += 20
            elif market_cap >= 500000:  # $500K+
                score += 15
            elif market_cap >= 250000:  # $250K+
                score += 10
            elif market_cap >= 100000:  # $100K+
                score += 5
            
            # FDV ratio score (0-15 points)
            if market_cap > 0 and fdv > 0:
                fdv_ratio = fdv / market_cap
                if fdv_ratio <= 10:      # Excellent ratio
                    score += 15
                elif fdv_ratio <= 25:    # Good ratio
                    score += 10
                elif fdv_ratio <= 50:    # Acceptable ratio
                    score += 5
            
            # Price change score (0-15 points)
            if price_change_24h >= 0 and price_change_24h <= 50:  # Stable to moderate growth
                score += 15
            elif price_change_24h >= -20 and price_change_24h < 0:  # Slight dip
                score += 10
            elif price_change_24h >= -50 and price_change_24h < -20:  # Moderate dip
                score += 5
            
            # Chain bonus (0-5 points)
            if chain_id.lower() in ['solana', 'ethereum', 'bsc']:
                score += 5  # Bonus for major chains
            
            return min(score, 100)  # Cap at 100
            
        except Exception as e:
            print(f"⚠️ Error calculating investment score: {e}")
            return 0
    
    def calculate_risk_level(self, investment_score):
        """Calculate risk level based on investment score"""
        if investment_score >= 80:
            return "Low Risk"
        elif investment_score >= 60:
            return "Medium-Low Risk"
        elif investment_score >= 40:
            return "Medium Risk"
        elif investment_score >= 20:
            return "High Risk"
        else:
            return "Very High Risk"
    
    def get_investment_recommendation(self, investment_score):
        """Get investment recommendation based on score"""
        if investment_score >= 80:
            return "Strong Buy"
        elif investment_score >= 60:
            return "Buy"
        elif investment_score >= 40:
            return "Hold"
        elif investment_score >= 20:
            return "Sell"
        else:
            return "Avoid"
    
    def generate_analysis_notes(self, volume_24h, liquidity_usd, market_cap, fdv, price_change_24h):
        """Generate analysis notes for the coin"""
        notes = []
        
        if volume_24h >= 100000:
            notes.append("High trading volume - good liquidity")
        elif volume_24h < 10000:
            notes.append("Low trading volume - limited liquidity")
        
        if liquidity_usd >= 100000:
            notes.append("Strong liquidity pool")
        elif liquidity_usd < 25000:
            notes.append("Limited liquidity - higher risk")
        
        if market_cap >= 1000000:
            notes.append("Established market cap")
        elif market_cap < 100000:
            notes.append("Very small market cap - high volatility")
        
        if market_cap > 0 and fdv > 0:
            fdv_ratio = fdv / market_cap
            if fdv_ratio <= 10:
                notes.append("Excellent FDV to Market Cap ratio")
            elif fdv_ratio >= 50:
                notes.append("High FDV ratio - potential overvaluation")
        
        if price_change_24h >= 50:
            notes.append("Strong upward momentum")
        elif price_change_24h <= -30:
            notes.append("Significant price decline - monitor closely")
        
        return "; ".join(notes) if notes else "Standard analysis completed"
    
    def scrape_dexscreener(self, url):
        """Main scraping method"""
        driver = None
        try:
            print(f"🔍 Creating browser for Thread 1...")
            driver = self.create_browser()
            
            if not driver:
                return None
            
            delay = random.uniform(1, 3)
            print(f"⏳ Quick delay: {delay:.1f}s before navigation")
            time.sleep(delay)
            
            print(f"🌐 Navigating to: {url}")
            driver.get(url)
            
            print("⏳ Quick page load wait...")
            time.sleep(3)
            
            if "just a moment" in driver.title.lower():
                print("🚫 Cloudflare detected, quick wait...")
                
                if not self.wait_for_cloudflare(driver):
                    print("❌ Cloudflare timeout, proceeding anyway...")
                
                print("⏳ Quick wait after Cloudflare...")
                time.sleep(2)
            
            data = self.scrape_basic_data(driver)
            
            if data:
                print(f"🎯 Thread 1: Scraping successful! Found {len(data)} records")
                return data
            else:
                print("⚠️ Thread 1: No data found")
                return None
            
        except Exception as e:
            print(f"❌ Thread 1: Scraping failed: {e}")
            return None
        finally:
            if driver:
                print("🔧 Closing browser...")
                try:
                    driver.quit()
                    print("✅ Browser closed successfully")
                except Exception as e:
                    print(f"⚠️ Error closing browser: {e}")
    
    def upload_basic_data_to_sheet(self, data):
        """Upload basic scraped data to Google Sheets - APPEND to existing data"""
        if not data:
            print("⚠️ No basic data to upload")
            return False
        
        try:
            print(f"📤 Appending {len(data)} basic records to existing Basic_Data worksheet...")
            
            # Get the existing Basic_Data worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Basic_Data')
                print("✅ Found existing Basic_Data worksheet")
            except:
                print("⚠️ Basic_Data worksheet not found, creating it...")
                worksheet = self.spreadsheet.add_worksheet(title='Basic_Data', rows=10000, cols=7)
            
            # Convert data to DataFrame
            df = pd.DataFrame(data)
            
            # Prepare headers
            headers = [
                'Timestamp', 'Rank', 'Token_Name', 'Pair', 'Chain_ID', 'Token_Address', 'DexScreener_URL'
            ]
            
            # Ensure all columns exist
            for col in headers:
                if col not in df.columns:
                    df[col] = ''
            
            # Reorder columns
            df = df[headers]
            
            # Convert DataFrame to list of lists for Google Sheets
            data_to_upload = df.values.tolist()
            
            # Get the next empty row to append data
            try:
                # Get all values to find the next empty row
                all_values = worksheet.get_all_values()
                next_row = len(all_values) + 1
                print(f"📝 Appending data starting from row {next_row}")
                
                # Append new data (without headers since they already exist)
                worksheet.update(f'A{next_row}', data_to_upload)
                
            except Exception as e:
                print(f"⚠️ Error appending data: {e}, trying to update from A1...")
                # Fallback: update from A1
                worksheet.update('A1', [headers] + data_to_upload)
            
            print(f"✅ Successfully appended {len(data)} basic records to Basic_Data worksheet!")
            return True
            
        except Exception as e:
            print(f"❌ Error uploading basic data: {e}")
            return False
    
    def upload_detailed_data_to_sheet(self, data):
        """Upload detailed API data to Google Sheets - APPEND to existing data"""
        if not data:
            print("⚠️ No detailed data to upload")
            return False
        
        try:
            print(f"📤 Appending {len(data)} detailed API records to existing Detailed_API_Data worksheet...")
            
            # Get the existing Detailed_API_Data worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Detailed_API_Data')
                print("✅ Found existing Detailed_API_Data worksheet")
            except:
                print("⚠️ Detailed_API_Data worksheet not found, creating it...")
                worksheet = self.spreadsheet.add_worksheet(title='Detailed_API_Data', rows=10000, cols=21)  # Increased columns
            
            # Convert data to DataFrame
            df = pd.DataFrame(data)
            
            # Prepare headers with new column structure
            headers = [
                'Chain_ID', 'Pair_Address', 'Token_Name', 'Token_Symbol', 'Token_Address', 
                'Quote_Token', 'Price_USD', 'Price_Native', 'Price_Change_24h', 'Volume_24h',
                'Liquidity_USD', 'Market_Cap', 'FDV', 'Pair_Created_Relative', 'Pair_Created_Exact',
                'DEX_ID', 'Pair_Address_API', 'API_Response_Time'
            ]
            
            # Ensure all columns exist
            for col in headers:
                if col not in df.columns:
                    df[col] = ''
            
            # Reorder columns
            df = df[headers]
            
            # Convert DataFrame to list of lists for Google Sheets
            data_to_upload = df.values.tolist()
            
            # Get the next empty row to append data
            try:
                # Get all values to find the next empty row
                all_values = worksheet.get_all_values()
                next_row = len(all_values) + 1
                print(f"📝 Appending data starting from row {next_row}")
                
                # Append new data (without headers since they already exist)
                worksheet.update(f'A{next_row}', data_to_upload)
                
            except Exception as e:
                print(f"⚠️ Error appending data: {e}, trying to update from A1...")
                # Fallback: update from A1
                worksheet.update('A1', [headers] + data_to_upload)
            
            print(f"✅ Successfully appended {len(data)} detailed API records to Detailed_API_Data worksheet!")
            return True
            
        except Exception as e:
            print(f"❌ Error uploading detailed data: {e}")
            return False
    
    def upload_potential_meme_coins_to_sheet(self, data):
        """Upload potential meme coins analysis to Google Sheets - APPEND to existing data"""
        if not data:
            print("⚠️ No potential meme coins data to upload")
            return False
        
        try:
            print(f"📤 Uploading {len(data)} potential meme coins to Google Sheets...")
            print(f"🔍 First record sample: {data[0] if data else 'No data'}")
            
            # Try to get existing worksheet first
            try:
                worksheet = self.spreadsheet.worksheet('Potential_Meme_Coins')
                print("✅ Found existing Potential_Meme_Coins worksheet")
            except Exception as e:
                print(f"⚠️ Potential_Meme_Coins worksheet not found, creating it... Error: {e}")
                try:
                    worksheet = self.spreadsheet.add_worksheet(title='Potential_Meme_Coins', rows=10000, cols=20)
                    print("✅ Successfully created Potential_Meme_Coins worksheet")
                except Exception as create_error:
                    print(f"❌ Failed to create worksheet: {create_error}")
                    return False
            
            # Convert data to DataFrame
            df = pd.DataFrame(data)
            print(f"📊 DataFrame created with {len(df)} rows and columns: {list(df.columns)}")
            
            # Prepare headers for potential meme coins
            headers = [
                'Timestamp', 'Token_Name', 'Token_Symbol', 'Chain_ID', 'Price_USD', 
                'Volume_24h', 'Liquidity_USD', 'Market_Cap', 'FDV', 'Price_Change_24h',
                'Investment_Score', 'Risk_Level', 'Investment_Recommendation', 'Analysis_Notes'
            ]
            
            # Ensure all columns exist
            for col in headers:
                if col not in df.columns:
                    df[col] = ''
                    print(f"⚠️ Added missing column: {col}")
            
            # Reorder columns
            df = df[headers]
            print(f"📋 Final column order: {list(df.columns)}")
            
            # Convert DataFrame to list of lists for Google Sheets
            data_to_upload = df.values.tolist()
            print(f"📝 Data prepared for upload: {len(data_to_upload)} rows")
            
            # Check if worksheet is empty (first time)
            try:
                all_values = worksheet.get_all_values()
                if not all_values:
                    print("📝 Worksheet is empty, adding headers first...")
                    # Add headers first
                    worksheet.update('A1', [headers])
                    next_row = 2
                else:
                    print(f"📝 Worksheet has {len(all_values)} existing rows")
                    next_row = len(all_values) + 1
                
                print(f"📝 Uploading data starting from row {next_row}")
                
                # Upload data
                worksheet.update(f'A{next_row}', data_to_upload)
                
                print(f"✅ Successfully uploaded {len(data)} potential meme coins to Potential_Meme_Coins worksheet!")
                print(f"📊 Total rows in worksheet: {len(worksheet.get_all_values())}")
                return True
                
            except Exception as e:
                print(f"❌ Error during data upload: {e}")
                return False
            
        except Exception as e:
            print(f"❌ Error uploading potential meme coins: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def trading_thread(self):
        """Thread 4: Auto-trading thread for Solana"""
        if not self.enable_trading:
            print("⚠️ Thread 4: Trading is disabled")
            return
        
        try:
            print("💰 Thread 4: Starting Solana auto-trading agent...")
            
            # Load wallet configuration
            wallet_file = Path('testnet_wallets.json')
            if not wallet_file.exists():
                print("❌ Thread 4: testnet_wallets.json not found!")
                print("📝 Please run: python generate_testnet_wallets.py")
                return
            
            with open('testnet_wallets.json', 'r') as f:
                wallets = json.load(f)
            
            # Initialize trader
            self.trader = SolanaTestnetTrader(
                wallet_config=wallets['solana_devnet'],
                total_budget=100,  # $100 USDT total
                investment_per_coin=2,  # $2 per coin
                target_profit_percent=10  # 10% profit target
            )
            
            # Connect to Solana
            if not self.trader.connect_to_solana():
                print("❌ Thread 4: Failed to connect to Solana")
                return
            
            # Check wallet balance
            sol_balance = self.trader.get_wallet_balance()
            print(f"💰 Thread 4: Wallet balance: {sol_balance:.4f} SOL")
            
            if sol_balance < 0.5:
                print("⚠️ Thread 4: Low SOL balance. Visit: https://faucet.solana.com/")
            
            self.trading_active = True
            
            # Wait for analysis to complete
            while not self.analysis_complete:
                time.sleep(1)
            
            print("✅ Thread 4: Analysis complete, starting trading monitoring...")
            
            # Main trading loop
            cycle_count = 0
            while self.trading_active:
                cycle_count += 1
                print(f"\n💰 Thread 4: Trading cycle #{cycle_count}")
                
                # Get potential coins from Potential_Meme_Coins sheet
                try:
                    worksheet = self.spreadsheet.worksheet('Potential_Meme_Coins')
                    potential_coins = worksheet.get_all_records()
                    
                    # Filter for Solana coins only
                    solana_coins = [c for c in potential_coins if c.get('Chain_ID', '').lower() == 'solana']
                    
                    print(f"📊 Thread 4: Found {len(solana_coins)} Solana tokens to evaluate")
                    
                    # Evaluate and buy tokens
                    for coin in solana_coins:
                        if self.trader.should_invest_in_token(coin):
                            self.trader.simulate_buy_token(coin)
                            time.sleep(1)  # Delay between trades
                    
                except Exception as e:
                    print(f"⚠️ Thread 4: Error reading potential coins: {e}")
                
                # Monitor existing positions
                self.trader.monitor_positions()
                
                # Display portfolio
                self.trader.display_portfolio_dashboard()
                
                # Save positions to sheet
                self.trader.save_positions_to_sheet(self.spreadsheet)
                
                # Wait before next cycle (30 seconds)
                print(f"\n⏳ Thread 4: Waiting 30 seconds before next cycle...")
                time.sleep(30)
            
        except Exception as e:
            print(f"❌ Thread 4: Critical error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.trading_active = False
            print("🛑 Thread 4: Trading stopped")
    
    def run_multithreaded_system(self, url):
        """Run the complete multithreaded system"""
        print("🚀 Starting Multithreaded DexScreener System (4 Threads)")
        print("=" * 60)
        print(f"🎯 Target URL: {url}")
        print(f"📊 Target Spreadsheet: {self.spreadsheet.title}")
        print(f"💰 Trading: {'ENABLED (Solana Testnet)' if self.enable_trading else 'DISABLED'}")
        print("=" * 60)
        
        # Start API processing thread (Thread 2)
        api_thread = threading.Thread(target=self.api_processing_thread)
        api_thread.start()
        print("✅ Started API processing thread (Thread 2)")
        
        # Start analysis thread (Thread 3)
        analysis_thread = threading.Thread(target=self.analyze_potential_meme_coins)
        analysis_thread.start()
        print("✅ Started analysis thread (Thread 3)")
        
        # Start trading thread (Thread 4)
        if self.enable_trading:
            trading_thread = threading.Thread(target=self.trading_thread)
            trading_thread.daemon = True  # Daemon thread will stop when main ends
            trading_thread.start()
            print("✅ Started trading thread (Thread 4) - Solana Auto-Trader")
        
        # Run scraping in main thread (Thread 1)
        print("🔍 Starting scraping in main thread (Thread 1)...")
        basic_data = self.scrape_dexscreener(url)
        
        if basic_data:
            print(f"🎉 Successfully scraped {len(basic_data)} basic records!")
            
            # Mark scraping as complete
            self.scraping_complete = True
            
            # Upload basic data to sheet (APPEND mode)
            if self.upload_basic_data_to_sheet(basic_data):
                print("✅ Basic data appended to Google Sheets!")
            else:
                print("❌ Failed to upload basic data")
            
            # Wait for API processing to complete
            print("⏳ Waiting for API processing to complete...")
            api_thread.join()
            
            # Collect all detailed data
            detailed_records = []
            while not self.api_data_queue.empty():
                detailed_records.append(self.api_data_queue.get())
            
            if detailed_records:
                print(f"🎉 Got {len(detailed_records)} detailed API records!")
                
                # Upload detailed data to sheet (APPEND mode)
                if self.upload_detailed_data_to_sheet(detailed_records):
                    print("✅ Detailed API data appended to Google Sheets!")
                else:
                    print("❌ Failed to upload detailed API data")
            else:
                print("⚠️ No detailed API data received")
            
            # Wait for analysis to complete
            print("⏳ Waiting for analysis to complete...")
            analysis_thread.join()
            
            # Collect potential coins
            potential_coins = []
            while not self.potential_coins_queue.empty():
                coin = self.potential_coins_queue.get()
                potential_coins.append(coin)
                print(f"🎯 Collected potential coin: {coin.get('Token_Name', 'Unknown')} (Score: {coin.get('Investment_Score', 'Unknown')})")
            
            print(f"🎉 Collected {len(potential_coins)} potential meme coins from analysis!")
            
            if potential_coins:
                print(f"🎉 Got {len(potential_coins)} potential meme coins!")
                print(f"🔍 Sample coin data: {potential_coins[0] if potential_coins else 'No data'}")
                
                # Upload potential coins to sheet (APPEND mode)
                print("📤 Attempting to upload potential meme coins...")
                upload_result = self.upload_potential_meme_coins_to_sheet(potential_coins)
                if upload_result:
                    print("✅ Potential meme coins uploaded to Google Sheets!")
                else:
                    print("❌ Failed to upload potential meme coins")
            else:
                print("⚠️ No potential meme coins found")
                print("🔍 Checking analysis status...")
                print(f"   Analysis complete: {self.analysis_complete}")
                print(f"   Potential coins queue size: {self.potential_coins_queue.qsize()}")
            
            print("🎯 Multithreaded system completed successfully!")
            
        else:
            print("❌ No basic data scraped")
            self.scraping_complete = True
            api_thread.join()
            analysis_thread.join()
    
    def run_continuous_scraping(self, url, interval_minutes=0.5):
        """Run the multithreaded system continuously"""
        print("🔄 Starting CONTINUOUS Multithreaded DexScreener System")
        print("=" * 70)
        print(f"🎯 Target URL: {url}")
        print(f"📊 Target Spreadsheet: {self.spreadsheet.title}")
        print(f"⏰ Scraping interval: {interval_minutes} minutes ({int(interval_minutes * 60)} seconds)")
        print("🔄 System will run continuously - Press Ctrl+C to stop")
        print("=" * 70)
        
        run_count = 0
        
        try:
            while True:
                run_count += 1
                print(f"\n🔄 RUN #{run_count} - Starting at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 50)
                
                # Reset thread control for new run
                self.scraping_complete = False
                self.api_processing_complete = False
                self.analysis_complete = False
                
                # Clear queues for new run
                while not self.scraped_data_queue.empty():
                    self.scraped_data_queue.get()
                while not self.api_data_queue.empty():
                    self.api_data_queue.get()
                while not self.potential_coins_queue.empty():
                    self.potential_coins_queue.get()
                
                # Run one complete cycle
                self.run_multithreaded_system(url)
                
                print(f"\n✅ RUN #{run_count} completed successfully!")
                print(f"⏰ Next run in {interval_minutes} minutes ({int(interval_minutes * 60)} seconds)...")
                
                # Calculate next run time
                next_run_time = datetime.now().timestamp() + (interval_minutes * 60)
                next_run_datetime = datetime.fromtimestamp(next_run_time)
                print(f"🕐 Next run at: {next_run_datetime.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Wait for next run - show countdown in seconds for sub-minute intervals
                total_seconds = int(interval_minutes * 60)
                for remaining in range(total_seconds, 0, -1):
                    if interval_minutes < 1:  # For sub-minute intervals, show seconds
                        print(f"\r⏳ Next run in: {remaining} seconds", end="", flush=True)
                    else:  # For minute+ intervals, show minutes:seconds
                        minutes = remaining // 60
                        seconds = remaining % 60
                        print(f"\r⏳ Next run in: {minutes:02d}:{seconds:02d}", end="", flush=True)
                    time.sleep(1)
                
                print(f"\n🔄 Starting RUN #{run_count + 1}...")
                
        except KeyboardInterrupt:
            print(f"\n\n🛑 Continuous scraping stopped by user after {run_count} runs")
            print("✅ All data has been saved to your Google Sheets")
        except Exception as e:
            print(f"\n❌ Continuous scraping error: {e}")
            print("🔄 Restarting in 30 seconds...")
            time.sleep(30)
            self.run_continuous_scraping(url, interval_minutes)

def main():
    print("🚀 Multithreaded DexScreener System - 4 Thread System")
    print("=" * 70)
    print("📋 Thread 1: Web Scraping (Basic Data)")
    print("📋 Thread 2: API Processing (Detailed Data)")
    print("📋 Thread 3: Investment Analysis (Filtering)")
    print("💰 Thread 4: Auto-Trading (Solana Testnet) - NEW!")
    print("=" * 70)
    
    # Create multithreaded system
    system = MultithreadedDexScreenerSystem()
    
    # Ask if user wants to enable trading
    print("\n🎯 Choose mode:")
    print("1. Run with AUTO-TRADING enabled (Thread 4 active)")
    print("2. Run WITHOUT trading (Threads 1-3 only)")
    
    try:
        choice = input("\nEnter your choice (1 or 2): ").strip()
        
        if choice == "1":
            # Check if wallet file exists
            wallet_file = Path('testnet_wallets.json')
            if not wallet_file.exists():
                print("\n❌ Wallet file not found!")
                print("📝 Please run first: python generate_testnet_wallets.py")
                return
            
            system.enable_trading = True
            print("\n✅ Auto-trading ENABLED (Solana testnet)")
            print("💰 Budget: $100 USDT | Per Coin: $2 | Target: +10% profit")
        elif choice == "2":
            system.enable_trading = False
            print("\n📊 Running in ANALYSIS ONLY mode (no trading)")
        else:
            print("\n⚠️ Invalid choice, defaulting to analysis only")
            system.enable_trading = False
    except KeyboardInterrupt:
        print("\n🛑 Exiting...")
        return
    except:
        print("\n⚠️ Invalid input, defaulting to analysis only")
        system.enable_trading = False
    
    # Authenticate with Google Sheets
    if not system.authenticate_google_sheets():
        print("❌ Google Sheets authentication failed")
        return
    
    # Use the target URL
    target_url = "https://dexscreener.com/?rankBy=pairAge&order=asc"
    
    # Configure scraping interval (in minutes) - Changed to 0.5 minutes (30 seconds)
    scraping_interval = 0.5  # 30 seconds - much more frequent scraping
    
    print(f"\n⏰ Scraping interval set to: {scraping_interval} minutes ({int(scraping_interval * 60)} seconds)")
    print("🔄 System will run continuously and append data to existing sheets")
    if system.enable_trading:
        print("💰 Thread 4 will auto-trade Solana tokens with 10% profit target")
    print("🛑 Press Ctrl+C to stop the system")
    print("=" * 70)
    
    # Run continuous multithreaded system
    system.run_continuous_scraping(target_url, scraping_interval)

if __name__ == "__main__":
    main()
