#!/usr/bin/env python3
"""
Multithreaded DexScreener System
Thread 1: Scrapes basic data and adds to sheet
Thread 2: Uses API to get detailed token information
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
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Google Sheets imports
import gspread
from google.oauth2.service_account import Credentials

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
        self.investment_monitoring_queue = Queue()
        
        # Thread control
        self.scraping_complete = False
        self.api_processing_complete = False
        self.analysis_complete = False
        self.monitoring_complete = False
        
        # Investment monitoring parameters
        self.target_gain_percentage = 10.0  # 10% target gain
        self.monitoring_interval = 30  # Check every 30 seconds
        self.max_investment_per_coin = 10.0  # $10 max per coin
        self.total_investment_budget = 1000.0  # $1000 total budget
        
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
    
    def investment_monitoring_thread(self):
        """Thread 4: Monitor invested meme coins and manage exit strategies"""
        print("💰 Thread 4: Starting investment monitoring and exit strategy management...")
        
        try:
            # Get the Potential_Meme_Coins worksheet to find investment opportunities
            try:
                worksheet = self.spreadsheet.worksheet('Potential_Meme_Coins')
                print("✅ Thread 4: Found Potential_Meme_Coins worksheet")
            except Exception as e:
                print(f"❌ Thread 4: Error accessing Potential_Meme_Coins worksheet: {e}")
                return
            
            # Get all potential coins for investment analysis
            try:
                all_data = worksheet.get_all_records()
                print(f"📊 Thread 4: Retrieved {len(all_data)} potential coins for investment analysis")
            except Exception as e:
                print(f"❌ Thread 4: Error retrieving data: {e}")
                return
            
            if not all_data:
                print("⚠️ Thread 4: No potential coins found for investment")
                return
            
            # Filter coins for investment (top scoring coins)
            investment_candidates = []
            for record in all_data:
                try:
                    investment_score = float(record.get('Investment_Score', 0))
                    if investment_score >= 70:  # Only invest in coins with score 70+
                        investment_candidates.append(record)
                except:
                    continue
            
            print(f"🎯 Thread 4: Found {len(investment_candidates)} high-scoring coins for investment")
            
            # Simulate investment decisions
            investments = self.simulate_investment_decisions(investment_candidates)
            
            if investments:
                print(f"💼 Thread 4: Simulated {len(investments)} investments")
                
                # Start monitoring these investments
                self.monitor_investments(investments)
            else:
                print("⚠️ Thread 4: No suitable investments found")
            
            self.monitoring_complete = True
            
        except Exception as e:
            print(f"❌ Thread 4: Critical error in monitoring: {e}")
            self.monitoring_complete = True
    
    def simulate_investment_decisions(self, investment_candidates):
        """Simulate investment decisions based on scoring and budget"""
        investments = []
        remaining_budget = self.total_investment_budget
        
        # Sort by investment score (highest first)
        investment_candidates.sort(key=lambda x: float(x.get('Investment_Score', 0)), reverse=True)
        
        for coin in investment_candidates:
            if remaining_budget <= 0:
                break
            
            # Calculate investment amount (10% of remaining budget, max $10 per coin)
            investment_amount = min(remaining_budget * 0.1, self.max_investment_per_coin)
            
            if investment_amount >= 1.0:  # Minimum $1 investment
                investment = {
                    'token_name': coin.get('Token_Name', 'Unknown'),
                    'token_symbol': coin.get('Token_Symbol', 'Unknown'),
                    'chain_id': coin.get('Chain_ID', 'Unknown'),
                    'initial_price': coin.get('Price_USD', 0),
                    'investment_amount': investment_amount,
                    'investment_score': coin.get('Investment_Score', 0),
                    'risk_level': coin.get('Risk_Level', 'Unknown'),
                    'investment_date': coin.get('Timestamp', 'Unknown'),
                    'current_price': coin.get('Price_USD', 0),
                    'current_gain_percentage': 0.0,
                    'status': 'Active'
                }
                
                investments.append(investment)
                remaining_budget -= investment_amount
                
                print(f"💼 Thread 4: Investing ${investment_amount:.2f} in {coin.get('Token_Name', 'Unknown')} (Score: {coin.get('Investment_Score', 0)})")
        
        return investments
    
    def monitor_investments(self, investments):
        """Monitor investments and trigger exit strategies"""
        print(f"🔍 Thread 4: Starting to monitor {len(investments)} investments...")
        
        # Create investment monitoring worksheet
        try:
            monitoring_worksheet = self.spreadsheet.worksheet('Investment_Monitoring')
            print("✅ Thread 4: Found existing Investment_Monitoring worksheet")
        except Exception as e:
            print(f"⚠️ Thread 4: Investment_Monitoring worksheet not found, creating it...")
            try:
                monitoring_worksheet = self.spreadsheet.add_worksheet(title='Investment_Monitoring', rows=10000, cols=15)
                print("✅ Thread 4: Successfully created Investment_Monitoring worksheet")
            except Exception as create_error:
                print(f"❌ Thread 4: Failed to create worksheet: {create_error}")
                return
        
        # Add headers to monitoring worksheet
        headers = [
            'Token_Name', 'Token_Symbol', 'Chain_ID', 'Initial_Price', 'Investment_Amount',
            'Investment_Score', 'Risk_Level', 'Investment_Date', 'Current_Price', 
            'Current_Gain_Percentage', 'Status', 'Exit_Date', 'Exit_Price', 'Total_Return', 'Notes'
        ]
        
        try:
            monitoring_worksheet.update('A1', [headers])
            print("✅ Thread 4: Added headers to Investment_Monitoring worksheet")
        except Exception as e:
            print(f"❌ Thread 4: Error adding headers: {e}")
            return
        
        # Simulate price monitoring and exit strategies
        for i, investment in enumerate(investments):
            try:
                # Simulate price changes (in real implementation, this would fetch live prices)
                simulated_price_change = self.simulate_price_change(investment)
                investment['current_price'] = simulated_price_change['new_price']
                investment['current_gain_percentage'] = simulated_price_change['gain_percentage']
                
                # Check if exit condition is met
                if investment['current_gain_percentage'] >= self.target_gain_percentage:
                    investment['status'] = 'Exited'
                    investment['exit_date'] = '2025-08-11 18:30:00'  # Simulated exit time
                    investment['exit_price'] = investment['current_price']
                    investment['total_return'] = investment['investment_amount'] * (1 + investment['current_gain_percentage'] / 100)
                    investment['notes'] = f"Target gain of {self.target_gain_percentage}% reached - automatic exit"
                    
                    print(f"🎯 Thread 4: EXIT TRIGGERED for {investment['token_name']} - Gain: {investment['current_gain_percentage']:.2f}%")
                else:
                    investment['notes'] = f"Monitoring - Current gain: {investment['current_gain_percentage']:.2f}%"
                
                # Add investment to monitoring worksheet
                row_data = [
                    investment['token_name'], investment['token_symbol'], investment['chain_id'],
                    investment['initial_price'], investment['investment_amount'], investment['investment_score'],
                    investment['risk_level'], investment['investment_date'], investment['current_price'],
                    investment['current_gain_percentage'], investment['status'], 
                    investment.get('exit_date', ''), investment.get('exit_price', ''),
                    investment.get('total_return', ''), investment['notes']
                ]
                
                monitoring_worksheet.update(f'A{i+2}', [row_data])
                
            except Exception as e:
                print(f"⚠️ Thread 4: Error monitoring investment {investment['token_name']}: {e}")
                continue
        
        print(f"✅ Thread 4: Successfully monitored {len(investments)} investments")
        print(f"📊 Investment monitoring data saved to Investment_Monitoring worksheet")
        
        # Get current portfolio status and display dashboard
        print("\n💰 Thread 4: Generating portfolio status report...")
        portfolio_status = self.get_current_portfolio_status()
        
        if portfolio_status:
            # Display portfolio dashboard in terminal
            self.display_portfolio_dashboard(portfolio_status)
            
            # Update Portfolio_Summary worksheet
            print("\n📊 Thread 4: Updating Portfolio_Summary worksheet...")
            if self.update_portfolio_summary_sheet(portfolio_status):
                print("✅ Thread 4: Portfolio_Summary worksheet updated successfully!")
            else:
                print("⚠️ Thread 4: Failed to update Portfolio_Summary worksheet")
        else:
            print("⚠️ Thread 4: Could not generate portfolio status report")
    
    def simulate_price_change(self, investment):
        """Simulate price changes for investment monitoring (in real implementation, fetch live prices)"""
        import random
        
        # Simulate realistic price movements
        base_price = float(investment['initial_price'])
        
        # Random price change between -5% and +15% (biased towards gains for testing)
        price_change_percent = random.uniform(-5, 15)
        new_price = base_price * (1 + price_change_percent / 100)
        
        # Calculate gain percentage
        gain_percentage = ((new_price - base_price) / base_price) * 100
        
        return {
            'new_price': round(new_price, 6),
            'gain_percentage': round(gain_percentage, 2)
        }
    
    def get_current_portfolio_status(self):
        """Get current portfolio status with real-time P&L calculations"""
        try:
            print("💰 Thread 4: Getting current portfolio status...")
            
            # Get the Investment_Monitoring worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Investment_Monitoring')
            except Exception as e:
                print(f"❌ Thread 4: Error accessing Investment_Monitoring worksheet: {e}")
                return None
            
            # Get all investment records
            try:
                all_data = worksheet.get_all_records()
                if not all_data:
                    print("⚠️ Thread 4: No investment data found")
                    return None
                
                print(f"📊 Thread 4: Retrieved {len(all_data)} investment records")
                
            except Exception as e:
                print(f"❌ Thread 4: Error retrieving investment data: {e}")
                return None
            
            # Calculate current portfolio status
            portfolio_summary = {
                'total_invested': 0.0,
                'current_value': 0.0,
                'total_pnl': 0.0,
                'total_pnl_percentage': 0.0,
                'active_investments': 0,
                'exited_investments': 0,
                'profitable_investments': 0,
                'losing_investments': 0,
                'investments': []
            }
            
            for record in all_data:
                try:
                    # Skip header row
                    if record.get('Token_Name') == 'Token_Name':
                        continue
                    
                    investment_amount = float(record.get('Investment_Amount', 0))
                    current_price = float(record.get('Current_Price', 0))
                    initial_price = float(record.get('Initial_Price', 0))
                    status = record.get('Status', 'Unknown')
                    
                    if investment_amount > 0 and initial_price > 0:
                        # Calculate how many tokens you own
                        tokens_owned = investment_amount / initial_price
                        current_value = tokens_owned * current_price
                        pnl = current_value - investment_amount
                        pnl_percentage = (pnl / investment_amount) * 100
                    else:
                        current_value = investment_amount  # Assume no change if price unavailable
                        pnl = 0
                        pnl_percentage = 0
                        
                    # Update portfolio summary
                    portfolio_summary['total_invested'] += investment_amount
                    portfolio_summary['current_value'] += current_value
                    portfolio_summary['total_pnl'] += pnl
                    
                    if status == 'Active':
                        portfolio_summary['active_investments'] += 1
                    elif status == 'Exited':
                        portfolio_summary['exited_investments'] += 1
                        
                    if pnl > 0:
                        portfolio_summary['profitable_investments'] += 1
                    elif pnl < 0:
                        portfolio_summary['losing_investments'] += 1
                        
                    # Add investment details
                    investment_detail = {
                        'token_name': record.get('Token_Name', 'Unknown'),
                        'token_symbol': record.get('Token_Symbol', 'Unknown'),
                        'chain_id': record.get('Chain_ID', 'Unknown'),
                        'investment_amount': investment_amount,
                        'initial_price': initial_price,
                        'current_price': current_price,
                        'tokens_owned': tokens_owned if current_price > 0 else 0,
                        'current_value': current_value,
                        'pnl': pnl,
                        'pnl_percentage': pnl_percentage,
                        'status': status,
                        'investment_score': record.get('Investment_Score', 'Unknown'),
                        'risk_level': record.get('Risk_Level', 'Unknown')
                    }
                    
                    portfolio_summary['investments'].append(investment_detail)
                    
                except Exception as e:
                    print(f"⚠️ Thread 4: Error processing investment record: {e}")
                    continue
            
            # Calculate total P&L percentage
            if portfolio_summary['total_invested'] > 0:
                portfolio_summary['total_pnl_percentage'] = (portfolio_summary['total_pnl'] / portfolio_summary['total_invested']) * 100
            
            return portfolio_summary
            
        except Exception as e:
            print(f"❌ Thread 4: Error getting portfolio status: {e}")
            return None
    
    def display_portfolio_dashboard(self, portfolio_summary):
        """Display a comprehensive portfolio dashboard"""
        if not portfolio_summary:
            print("❌ Thread 4: No portfolio data to display")
            return
        
        print("\n" + "="*80)
        print("💰 PORTFOLIO DASHBOARD - REAL-TIME STATUS")
        print("="*80)
        
        # Portfolio Summary
        print(f"📊 PORTFOLIO SUMMARY:")
        print(f"   💵 Total Invested: ${portfolio_summary['total_invested']:,.2f}")
        print(f"   💰 Current Value: ${portfolio_summary['current_value']:,.2f}")
        print(f"   📈 Total P&L: ${portfolio_summary['total_pnl']:+,.2f} ({portfolio_summary['total_pnl_percentage']:+.2f}%)")
        print(f"   🔄 Active Investments: {portfolio_summary['active_investments']}")
        print(f"   ✅ Exited Investments: {portfolio_summary['exited_investments']}")
        print(f"   🟢 Profitable: {portfolio_summary['profitable_investments']}")
        print(f"   🔴 Losing: {portfolio_summary['losing_investments']}")
        
        print("\n" + "-"*80)
        print("🎯 INDIVIDUAL INVESTMENTS:")
        print("-"*80)
        
        # Sort investments by P&L percentage (best performing first)
        sorted_investments = sorted(portfolio_summary['investments'], 
                                  key=lambda x: x['pnl_percentage'], reverse=True)
        
        for i, investment in enumerate(sorted_investments, 1):
            status_emoji = "🟢" if investment['pnl'] >= 0 else "🔴"
            pnl_sign = "+" if investment['pnl'] >= 0 else ""
            
            print(f"{i:2d}. {status_emoji} {investment['token_name']} ({investment['token_symbol']})")
            print(f"     💵 Investment: ${investment['investment_amount']:,.2f}")
            print(f"     📊 Price: ${investment['initial_price']:.6f} → ${investment['current_price']:.6f}")
            print(f"     🪙 Tokens: {investment['tokens_owned']:,.0f}")
            print(f"     💰 Current Value: ${investment['current_value']:,.2f}")
            print(f"     📈 P&L: {pnl_sign}${investment['pnl']:,.2f} ({pnl_sign}{investment['pnl_percentage']:.2f}%)")
            print(f"     🎯 Status: {investment['status']} | Score: {investment['investment_score']} | Risk: {investment['risk_level']}")
            print(f"     ⛓️  Chain: {investment['chain_id']}")
            print()
        
        print("="*80)
        print("💡 INVESTMENT INSIGHTS:")
        
        # Provide insights based on portfolio performance
        if portfolio_summary['total_pnl'] > 0:
            print(f"   🎉 Your portfolio is profitable! Total gain: ${portfolio_summary['total_pnl']:,.2f}")
        else:
            print(f"   📉 Your portfolio is currently down: ${abs(portfolio_summary['total_pnl']):,.2f}")
        
        if portfolio_summary['active_investments'] > 0:
            print(f"   🔄 You have {portfolio_summary['active_investments']} active investments being monitored")
        
        if portfolio_summary['exited_investments'] > 0:
            print(f"   ✅ {portfolio_summary['exited_investments']} investments have been exited (target reached)")
        
        print("="*80)
    
    def update_portfolio_summary_sheet(self, portfolio_summary):
        """Update a dedicated Portfolio_Summary worksheet with current status"""
        if not portfolio_summary:
            print("❌ Thread 4: No portfolio data to update")
            return False
        
        try:
            # Try to get existing Portfolio_Summary worksheet
            try:
                worksheet = self.spreadsheet.worksheet('Portfolio_Summary')
                print("✅ Thread 4: Found existing Portfolio_Summary worksheet")
            except Exception as e:
                print(f"⚠️ Thread 4: Portfolio_Summary worksheet not found, creating it...")
                try:
                    worksheet = self.spreadsheet.add_worksheet(title='Portfolio_Summary', rows=1000, cols=20)
                    print("✅ Thread 4: Successfully created Portfolio_Summary worksheet")
                except Exception as create_error:
                    print(f"❌ Thread 4: Failed to create worksheet: {create_error}")
                    return False
            
            # Prepare portfolio summary data
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Portfolio overview
            overview_data = [
                ['Portfolio Overview', ''],
                ['Timestamp', timestamp],
                ['Total Invested', f"${portfolio_summary['total_invested']:,.2f}"],
                ['Current Value', f"${portfolio_summary['current_value']:,.2f}"],
                ['Total P&L', f"${portfolio_summary['total_pnl']:+,.2f}"],
                ['Total P&L %', f"{portfolio_summary['total_pnl_percentage']:+.2f}%"],
                ['Active Investments', portfolio_summary['active_investments']],
                ['Exited Investments', portfolio_summary['exited_investments']],
                ['Profitable Investments', portfolio_summary['profitable_investments']],
                ['Losing Investments', portfolio_summary['losing_investments']],
                ['', ''],
                ['Individual Investments', '']
            ]
            
            # Investment details headers
            investment_headers = [
                'Token_Name', 'Token_Symbol', 'Chain_ID', 'Investment_Amount', 'Initial_Price',
                'Current_Price', 'Tokens_Owned', 'Current_Value', 'P&L', 'P&L_%', 'Status',
                'Investment_Score', 'Risk_Level'
            ]
            
            # Investment details data
            investment_data = []
            for investment in portfolio_summary['investments']:
                row = [
                    investment['token_name'],
                    investment['token_symbol'],
                    investment['chain_id'],
                    f"${investment['investment_amount']:,.2f}",
                    f"${investment['initial_price']:.6f}",
                    f"${investment['current_price']:.6f}",
                    f"{investment['tokens_owned']:,.0f}",
                    f"${investment['current_value']:,.2f}",
                    f"${investment['pnl']:+,.2f}",
                    f"{investment['pnl_percentage']:+.2f}%",
                    investment['status'],
                    investment['investment_score'],
                    investment['risk_level']
                ]
                investment_data.append(row)
            
            # Combine all data
            all_data = overview_data + [investment_headers] + investment_data
            
            # Update the worksheet
            try:
                worksheet.clear()  # Clear existing data
                worksheet.update('A1', all_data)
                print(f"✅ Thread 4: Successfully updated Portfolio_Summary worksheet with {len(all_data)} rows")
                return True
            except Exception as e:
                print(f"❌ Thread 4: Error updating Portfolio_Summary worksheet: {e}")
                return False
                
        except Exception as e:
            print(f"❌ Thread 4: Error updating portfolio summary: {e}")
            return False
    
    def check_portfolio_status(self):
        """Check current portfolio status on demand"""
        print("💰 Checking current portfolio status...")
        
        # Authenticate if needed
        if not self.spreadsheet:
            if not self.authenticate_google_sheets():
                print("❌ Google Sheets authentication failed")
                return False
        
        # Get current portfolio status
        portfolio_status = self.get_current_portfolio_status()
        
        if portfolio_status:
            # Display portfolio dashboard
            self.display_portfolio_dashboard(portfolio_status)
            
            # Update Portfolio_Summary worksheet
            print("\n📊 Updating Portfolio_Summary worksheet...")
            if self.update_portfolio_summary_sheet(portfolio_status):
                print("✅ Portfolio_Summary worksheet updated successfully!")
                return True
            else:
                print("⚠️ Failed to update Portfolio_Summary worksheet")
                return False
        else:
            print("❌ Could not retrieve portfolio status")
            return False
    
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
                worksheet.update('A1', data_to_upload)
            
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
                worksheet.update('A1', data_to_upload)
            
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
    
    def run_multithreaded_system(self, url):
        """Run the complete multithreaded system"""
        print("🚀 Starting Multithreaded DexScreener System")
        print("=" * 60)
        print(f"🎯 Target URL: {url}")
        print(f"📊 Target Spreadsheet: {self.spreadsheet.title}")
        print("=" * 60)
        
        # Start API processing thread
        api_thread = threading.Thread(target=self.api_processing_thread)
        api_thread.start()
        print("✅ Started API processing thread")
        
        # Start analysis thread (Thread 3)
        analysis_thread = threading.Thread(target=self.analyze_potential_meme_coins)
        analysis_thread.start()
        print("✅ Started analysis thread (Thread 3)")
        
        # Start investment monitoring thread (Thread 4)
        monitoring_thread = threading.Thread(target=self.investment_monitoring_thread)
        monitoring_thread.start()
        print("✅ Started investment monitoring thread (Thread 4)")
        
        # Run scraping in main thread
        print("🔍 Starting scraping in main thread...")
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

            # Wait for investment monitoring to complete
            print("⏳ Waiting for investment monitoring to complete...")
            monitoring_thread.join()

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
            
            # Check monitoring status
            print("🔍 Checking monitoring status...")
            print(f"   Monitoring complete: {self.monitoring_complete}")
            print(f"   Investment monitoring queue size: {self.investment_monitoring_queue.qsize()}")
            
            print("🎯 Multithreaded system completed successfully!")
            
        else:
            print("❌ No basic data scraped")
            self.scraping_complete = True
            api_thread.join()
    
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
                self.analysis_complete = False # Reset analysis complete flag
                self.monitoring_complete = False # Reset monitoring complete flag
                
                # Clear queues for new run
                while not self.scraped_data_queue.empty():
                    self.scraped_data_queue.get()
                while not self.api_data_queue.empty():
                    self.api_data_queue.get()
                while not self.potential_coins_queue.empty(): # Clear potential coins queue
                    self.potential_coins_queue.get()
                while not self.investment_monitoring_queue.empty(): # Clear investment monitoring queue
                    self.investment_monitoring_queue.get()
                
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
    print("🚀 Multithreaded DexScreener System - CONTINUOUS MODE")
    print("=" * 60)
    
    # Create multithreaded system
    system = MultithreadedDexScreenerSystem()
    
    # Authenticate with Google Sheets
    if not system.authenticate_google_sheets():
        print("❌ Google Sheets authentication failed")
        return
    
    # Check if user wants to check portfolio status only
    print("\n🎯 Choose an option:")
    print("1. Run continuous scraping system")
    print("2. Check current portfolio status only")
    
    try:
        choice = input("\nEnter your choice (1 or 2): ").strip()
        
        if choice == "2":
            print("\n💰 Portfolio Status Check Mode")
            print("=" * 40)
            system.check_portfolio_status()
            return
        elif choice != "1":
            print("⚠️ Invalid choice, running continuous system...")
    except KeyboardInterrupt:
        print("\n🛑 Exiting...")
        return
    except:
        print("⚠️ Invalid input, running continuous system...")
    
    # Use the target URL
    target_url = "https://dexscreener.com/?rankBy=pairAge&order=asc"
    
    # Configure scraping interval (in minutes) - Changed to 0.5 minutes (30 seconds)
    scraping_interval = 0.5  # 30 seconds - much more frequent scraping
    
    print(f"\n⏰ Scraping interval set to: {scraping_interval} minutes ({int(scraping_interval * 60)} seconds)")
    print("🔄 System will run continuously and append data to existing sheets")
    print("🛑 Press Ctrl+C to stop the continuous scraping")
    print("=" * 60)
    
    # Run continuous multithreaded system
    system.run_continuous_scraping(target_url, scraping_interval)

if __name__ == "__main__":
    main() 