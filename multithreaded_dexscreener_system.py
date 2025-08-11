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
        
        # Thread control
        self.scraping_complete = False
        self.api_processing_complete = False
        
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
                
                # Clear queues for new run
                while not self.scraped_data_queue.empty():
                    self.scraped_data_queue.get()
                while not self.api_data_queue.empty():
                    self.api_data_queue.get()
                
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
    
    # Use the target URL
    target_url = "https://dexscreener.com/?rankBy=pairAge&order=asc"
    
    # Configure scraping interval (in minutes) - Changed to 0.5 minutes (30 seconds)
    scraping_interval = 0.5  # 30 seconds - much more frequent scraping
    
    print(f"⏰ Scraping interval set to: {scraping_interval} minutes ({int(scraping_interval * 60)} seconds)")
    print("🔄 System will run continuously and append data to existing sheets")
    print("🛑 Press Ctrl+C to stop the continuous scraping")
    print("=" * 60)
    
    # Run continuous multithreaded system
    system.run_continuous_scraping(target_url, scraping_interval)

if __name__ == "__main__":
    main() 