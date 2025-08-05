#!/usr/bin/env python3
"""
Modern DexScreener Scraper
Targets the actual React/JavaScript structure of DexScreener
"""

import json
import re
import os
import pandas as pd
from datetime import datetime
import time
import random
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup

class ModernScraper:
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.excel_filename = f"dexscreener_data_{self.timestamp}.xlsx"
        self.existing_data = []
        self.user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0'
        ]
        
    def create_browser(self):
        """Create a browser instance optimized for modern web apps"""
        chrome_options = Options()
        
        # Random user agent
        user_agent = random.choice(self.user_agents)
        chrome_options.add_argument(f"--user-agent={user_agent}")
        
        # Visible browser for debugging
        # chrome_options.add_argument("--headless")
        
        # Window size
        chrome_options.add_argument("--window-size=1400,900")
        chrome_options.add_argument("--start-maximized")
        
        # Anti-detection options
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--disable-extensions")
        chrome_options.add_argument("--disable-plugins")
        chrome_options.add_argument("--disable-logging")
        chrome_options.add_argument("--log-level=3")
        
        # Hide automation
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_experimental_option("prefs", {
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_settings.popups": 0
        })
        
        try:
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Execute stealth scripts
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
            driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
            driver.execute_script("Object.defineProperty(navigator, 'platform', {get: () => 'Win32'})")
            
            return driver
        except Exception as e:
            print(f"❌ Browser creation failed: {e}")
            return None
    
    def wait_for_verification(self, driver):
        """Wait for human verification if needed"""
        try:
            # Check for verification elements
            verification_texts = [
                "verify you are human",
                "captcha",
                "cloudflare",
                "checking your browser",
                "please wait",
                "security check"
            ]
            
            page_text = driver.page_source.lower()
            
            for text in verification_texts:
                if text in page_text:
                    print("\n" + "="*60)
                    print("🔍 HUMAN VERIFICATION REQUIRED!")
                    print("="*60)
                    print("📋 Please complete the verification in the browser:")
                    print("   1. Look for any 'Verify you are human' buttons")
                    print("   2. Complete any CAPTCHA if present")
                    print("   3. Click 'I'm not a robot' if available")
                    print("   4. Wait for the page to load completely")
                    print("   5. Press ENTER here when done")
                    print("="*60)
                    
                    input("Press ENTER when verification is complete...")
                    time.sleep(5)
                    print("✅ Verification completed, continuing...")
                    return True
            
            return False
            
        except Exception as e:
            print(f"⚠️ Error checking verification: {e}")
            return False
    
    def scrape_dexscreener(self, url):
        """Scrape DexScreener with modern web app targeting"""
        driver = None
        try:
            print(f"🔍 Creating browser for modern web app scraping...")
            driver = self.create_browser()
            
            if not driver:
                return None
            
            print(f"🌐 Navigating to: {url}")
            driver.get(url)
            
            # Wait for initial page load
            time.sleep(8)
            
            # Check for verification
            if self.wait_for_verification(driver):
                time.sleep(5)
            
            # Wait for React app to load
            print("⏳ Waiting for React app to load...")
            time.sleep(10)
            
            # Scroll to trigger data loading
            print("📜 Scrolling to load data...")
            for i in range(3):
                driver.execute_script(f"window.scrollBy(0, {500 + i*200});")
                time.sleep(2)
            
            # Wait for data to appear
            time.sleep(5)
            
            # Try multiple extraction methods
            data = None
            
            # Method 1: Extract from React components
            data = self.extract_from_react_components(driver)
            if data:
                print(f"✅ Found {len(data)} pairs using React component extraction")
                return data
            
            # Method 2: Extract from any elements with crypto data
            data = self.extract_from_any_elements(driver)
            if data:
                print(f"✅ Found {len(data)} pairs using general element extraction")
                return data
            
            # Method 3: Extract from page source
            data = self.extract_from_page_source(driver)
            if data:
                print(f"✅ Found {len(data)} pairs using page source extraction")
                return data
            
            print("⚠️ No data found with any extraction method")
            return None
            
        except Exception as e:
            print(f"❌ Scraping failed: {e}")
            return None
        finally:
            if driver:
                print("🔧 Closing browser...")
                try:
                    driver.quit()
                except:
                    pass
    
    def extract_from_react_components(self, driver):
        """Extract data from React components"""
        try:
            crypto_data = []
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Look for React components that might contain crypto data
            # DexScreener likely uses divs with specific classes or data attributes
            
            # Method 1: Look for elements with crypto-like content
            elements = driver.find_elements(By.XPATH, 
                "//*[contains(text(), '/') and contains(text(), '$')]")
            
            for element in elements:
                try:
                    element_text = element.text.strip()
                    
                    if not element_text or len(element_text) < 20:
                        continue
                    
                    # Look for rank number
                    rank_match = re.search(r'#(\d+)', element_text)
                    if not rank_match:
                        continue
                    
                    rank = rank_match.group(1)
                    
                    # Look for token pair
                    pair_match = re.search(r'([A-Za-z0-9]{2,})\s*/\s*([A-Za-z0-9]{2,})', element_text)
                    if not pair_match:
                        continue
                    
                    token1 = pair_match.group(1)
                    token2 = pair_match.group(2)
                    pair_name = f"{token1}/{token2}"
                    
                    # Extract other data
                    data = self.extract_common_data(element_text, rank, pair_name, token1, token2, timestamp)
                    if data:
                        crypto_data.append(data)
                
                except Exception as e:
                    continue
            
            return crypto_data if crypto_data else None
            
        except Exception as e:
            print(f"❌ Error extracting from React components: {e}")
            return None
    
    def extract_from_any_elements(self, driver):
        """Extract from any elements that might contain crypto data"""
        try:
            crypto_data = []
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Get all elements and check their text
            elements = driver.find_elements(By.XPATH, "//*")
            
            for element in elements:
                try:
                    element_text = element.text.strip()
                    
                    if not element_text or len(element_text) < 25:
                        continue
                    
                    # Look for rank number
                    rank_match = re.search(r'#(\d+)', element_text)
                    if not rank_match:
                        continue
                    
                    rank = rank_match.group(1)
                    
                    # Look for token pair
                    pair_match = re.search(r'([A-Za-z0-9]{2,})\s*/\s*([A-Za-z0-9]{2,})', element_text)
                    if not pair_match:
                        continue
                    
                    token1 = pair_match.group(1)
                    token2 = pair_match.group(2)
                    pair_name = f"{token1}/{token2}"
                    
                    # Extract other data
                    data = self.extract_common_data(element_text, rank, pair_name, token1, token2, timestamp)
                    if data:
                        crypto_data.append(data)
                
                except Exception as e:
                    continue
            
            return crypto_data if crypto_data else None
            
        except Exception as e:
            print(f"❌ Error extracting from any elements: {e}")
            return None
    
    def extract_from_page_source(self, driver):
        """Extract from page source using BeautifulSoup"""
        try:
            html = driver.page_source
            soup = BeautifulSoup(html, 'html.parser')
            crypto_data = []
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            # Look for any elements with crypto-like content
            elements = soup.find_all(['div', 'span', 'p', 'td', 'tr', 'a'])
            
            for element in elements:
                try:
                    element_text = element.get_text(separator=' ', strip=True)
                    
                    if not element_text or len(element_text) < 25:
                        continue
                    
                    # Look for rank number
                    rank_match = re.search(r'#(\d+)', element_text)
                    if not rank_match:
                        continue
                    
                    rank = rank_match.group(1)
                    
                    # Look for token pair
                    pair_match = re.search(r'([A-Za-z0-9]{2,})\s*/\s*([A-Za-z0-9]{2,})', element_text)
                    if not pair_match:
                        continue
                    
                    token1 = pair_match.group(1)
                    token2 = pair_match.group(2)
                    pair_name = f"{token1}/{token2}"
                    
                    # Extract other data
                    data = self.extract_common_data(element_text, rank, pair_name, token1, token2, timestamp)
                    if data:
                        crypto_data.append(data)
                
                except Exception as e:
                    continue
            
            return crypto_data if crypto_data else None
            
        except Exception as e:
            print(f"❌ Error extracting from page source: {e}")
            return None
    
    def extract_common_data(self, text, rank, pair_name, token1, token2, timestamp):
        """Extract common data fields from text"""
        try:
            # Look for token name
            token_name = ""
            name_patterns = [
                r'([A-Za-z0-9\s]+?)\s+(?:Token|Coin|Official|Grok|Pepe|The|King|Prav|Companions|Random|things)',
                r'([A-Za-z0-9\s]+?)\s+(?:Token|Coin)',
                r'([A-Za-z0-9\s]+?)\s+(?:Official)',
                r'([A-Za-z0-9\s]+?)\s+(?:Grok|Pepe|The|King|Prav)'
            ]
            
            for pattern in name_patterns:
                name_match = re.search(pattern, text)
                if name_match:
                    token_name = name_match.group(1).strip()
                    break
            
            # Extract price
            price = None
            price_match = re.search(r'\$([\d,]+\.?\d*)', text)
            if price_match:
                price = f"${price_match.group(1)}"
            
            # Extract age
            age = None
            age_match = re.search(r'(\d+[smhd])', text)
            if age_match:
                age = age_match.group(1)
            
            # Extract volume
            volume = None
            volume_match = re.search(r'\$([\d,]+\.?\d*[KMB]?)', text)
            if volume_match:
                volume = f"${volume_match.group(1)}"
            
            # Extract percentage changes
            percentages = re.findall(r'([+-]?\d+\.?\d*)%', text)
            price_change = percentages[0] + "%" if percentages else None
            
            # Extract liquidity and market cap
            liquidity = None
            mcap = None
            dollar_amounts = re.findall(r'\$([\d,]+\.?\d*[KMB]?)', text)
            if len(dollar_amounts) > 1:
                liquidity = f"${dollar_amounts[1]}"
            if len(dollar_amounts) > 2:
                mcap = f"${dollar_amounts[2]}"
            
            # Only return if we have meaningful data
            if pair_name and (price or age or volume or price_change):
                return {
                    'Timestamp': timestamp,
                    'Rank': rank,
                    'Pair': pair_name,
                    'Token1': token1,
                    'Token2': token2,
                    'Token_Name': token_name,
                    'Price_Change_24h': price_change,
                    'Price': price,
                    'Volume': volume,
                    'Age': age,
                    'Liquidity': liquidity,
                    'Market_Cap': mcap,
                    'Raw_Line': text[:150] + "..." if len(text) > 150 else text
                }
            
            return None
            
        except Exception as e:
            return None
    
    def save_to_excel(self, new_data):
        """Save data to Excel file"""
        if not new_data:
            return
        
        # Combine existing and new data
        all_data = self.existing_data + new_data
        
        # Remove duplicates based on Pair, Rank, and Timestamp
        df = pd.DataFrame(all_data)
        df = df.drop_duplicates(subset=['Pair', 'Rank', 'Timestamp'], keep='last')
        
        try:
            # Save to Excel with multiple sheets
            with pd.ExcelWriter(self.excel_filename, engine='openpyxl') as writer:
                # All data sheet
                df.to_excel(writer, sheet_name='All_Data', index=False)
                
                # Summary sheet (latest data only)
                latest_data = df.groupby('Pair').last().reset_index()
                summary_df = latest_data[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']]
                summary_df.to_excel(writer, sheet_name='Latest_Data', index=False)
                
                # Top performers sheet
                top_performers = latest_data.copy()
                top_performers['Change_Numeric'] = top_performers['Price_Change_24h'].fillna('0%').str.replace('%', '').str.replace('+', '').astype(float)
                top_performers = top_performers.sort_values('Change_Numeric', ascending=False)
                top_performers = top_performers[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']].head(20)
                top_performers.to_excel(writer, sheet_name='Top_Performers', index=False)
                
                # New pairs sheet (pairs with age < 5 minutes)
                new_pairs = latest_data.copy()
                new_pairs['Age_Seconds'] = new_pairs['Age'].str.extract(r'(\d+)').astype(float)
                new_pairs.loc[new_pairs['Age'].str.contains('m', na=False), 'Age_Seconds'] *= 60
                new_pairs.loc[new_pairs['Age'].str.contains('h', na=False), 'Age_Seconds'] *= 3600
                new_pairs = new_pairs[new_pairs['Age_Seconds'] <= 300]  # 5 minutes
                new_pairs = new_pairs[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']].head(50)
                new_pairs.to_excel(writer, sheet_name='New_Pairs', index=False)
            
            # Update existing data
            self.existing_data = df.to_dict('records')
            
            print(f"✅ Saved {len(new_data)} new records to {self.excel_filename}")
            print(f"📊 Total records: {len(self.existing_data)}")
            
        except PermissionError:
            print(f"⚠️ Permission denied for {self.excel_filename}")
            print("🔄 Creating new Excel file with timestamp...")
            
            # Create new filename with timestamp
            new_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.excel_filename = f"dexscreener_data_{new_timestamp}.xlsx"
            
            try:
                # Save to new Excel file
                with pd.ExcelWriter(self.excel_filename, engine='openpyxl') as writer:
                    # All data sheet
                    df.to_excel(writer, sheet_name='All_Data', index=False)
                    
                    # Summary sheet (latest data only)
                    latest_data = df.groupby('Pair').last().reset_index()
                    summary_df = latest_data[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']]
                    summary_df.to_excel(writer, sheet_name='Latest_Data', index=False)
                    
                    # Top performers sheet
                    top_performers = latest_data.copy()
                    top_performers['Change_Numeric'] = top_performers['Price_Change_24h'].fillna('0%').str.replace('%', '').str.replace('+', '').astype(float)
                    top_performers = top_performers.sort_values('Change_Numeric', ascending=False)
                    top_performers = top_performers[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']].head(20)
                    top_performers.to_excel(writer, sheet_name='Top_Performers', index=False)
                    
                    # New pairs sheet (pairs with age < 5 minutes)
                    new_pairs = latest_data.copy()
                    new_pairs['Age_Seconds'] = new_pairs['Age'].str.extract(r'(\d+)').astype(float)
                    new_pairs.loc[new_pairs['Age'].str.contains('m', na=False), 'Age_Seconds'] *= 60
                    new_pairs.loc[new_pairs['Age'].str.contains('h', na=False), 'Age_Seconds'] *= 3600
                    new_pairs = new_pairs[new_pairs['Age_Seconds'] <= 300]  # 5 minutes
                    new_pairs = new_pairs[['Rank', 'Pair', 'Token_Name', 'Price_Change_24h', 'Price', 'Volume', 'Age', 'Liquidity', 'Market_Cap', 'Timestamp']].head(50)
                    new_pairs.to_excel(writer, sheet_name='New_Pairs', index=False)
                
                # Update existing data
                self.existing_data = df.to_dict('records')
                
                print(f"✅ Saved {len(new_data)} new records to {self.excel_filename}")
                print(f"📊 Total records: {len(self.existing_data)}")
                
            except Exception as e2:
                print(f"❌ Error saving to new Excel file: {e2}")
                
        except Exception as e:
            print(f"❌ Error saving to Excel: {e}")
    
    def run_realtime_scraping(self, interval=60):
        """Run real-time scraping"""
        print(f"🚀 Starting MODERN real-time scraping...")
        print(f"⏱️  Scraping interval: {interval} seconds")
        print(f"📁 Excel file: {self.excel_filename}")
        print("🎯 Targeting modern React/JavaScript structure")
        print("="*60)
        
        # Target URL with New Pairs filter
        url = "https://dexscreener.com/?rankBy=pairAge&order=asc"
        
        try:
            while True:
                # Scrape with modern targeting
                new_data = self.scrape_dexscreener(url)
                
                if new_data:
                    print(f"📈 Found {len(new_data)} cryptocurrency pairs")
                    
                    # Save to Excel
                    self.save_to_excel(new_data)
                    
                    # Show new pairs
                    print(f"🏆 Latest pairs:")
                    for i, item in enumerate(new_data[:10], 1):
                        print(f"  {i}. #{item['Rank']} {item['Pair']} - Age: {item['Age']} - Change: {item['Price_Change_24h']} - Price: {item['Price']}")
                        if item['Token_Name']:
                            print(f"     Name: {item['Token_Name']}")
                        if item['Volume']:
                            print(f"     Volume: {item['Volume']}")
                        print()
                else:
                    print("⚠️ No data found")
                
                # Random delay between scrapes
                delay = random.uniform(interval * 0.8, interval * 1.2)
                print(f"⏳ Waiting {delay:.1f} seconds before next scrape...")
                time.sleep(delay)
                
        except KeyboardInterrupt:
            print("\n🛑 Real-time scraping stopped by user")
        except Exception as e:
            print(f"❌ Error in real-time scraping: {e}")

def main():
    scraper = ModernScraper()
    
    # Get scraping interval from user
    try:
        interval = int(input("Enter scraping interval in seconds (default 60): ") or "60")
    except ValueError:
        interval = 60
    
    # Start real-time scraping
    scraper.run_realtime_scraping(interval)

if __name__ == "__main__":
    main() 