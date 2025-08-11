#!/usr/bin/env python3
"""
All-in-One Meme Coin System
Runs all 4 threads AND shows live portfolio updates in one terminal
"""
import threading
import time
import os
from datetime import datetime
from multithreaded_dexscreener_system import MultithreadedDexScreenerSystem

class AllInOneSystem:
    def __init__(self):
        self.system = MultithreadedDexScreenerSystem()
        self.running = False
        self.portfolio_update_thread = None
        
        # Initialize Google Sheets connection
        try:
            scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
            from google.oauth2.service_account import Credentials
            self.creds = Credentials.from_service_account_file('credentials.json', scopes=scope)
            import gspread
            self.client = gspread.authorize(self.creds)
        except Exception as e:
            print(f"⚠️ Warning: Could not initialize Google Sheets: {e}")
            self.creds = None
            self.client = None
        
    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_header(self):
        print("🚀 ALL-IN-ONE MEME COIN SYSTEM")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("🧵 Running: Thread 1 (Scraping) + Thread 2 (API) + Thread 3 (Analysis) + Thread 4 (Monitoring)")
        print("=" * 80)
    
    def display_portfolio_section(self):
        try:
            if not self.client:
                print("❌ Could not connect to Google Sheets")
                return
            
            spreadsheet = self.client.open_by_key('1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g')
            
            try:
                worksheet = spreadsheet.worksheet('Investment_Monitoring')
                all_data = worksheet.get_all_records()
                
                if not all_data:
                    print("📭 No investment data found yet")
                    return
                
                # Active investments
                active = [inv for inv in all_data if inv.get('Status') == 'Active']
                completed = [inv for inv in all_data if inv.get('Status') == 'Exited']
                
                print(f"🟢 ACTIVE INVESTMENTS: {len(active)} coins")
                print("-" * 80)
                
                if active:
                    # Sort by gain percentage
                    active.sort(key=lambda x: float(x.get('Current_Gain_Percentage', 0)), reverse=True)
                    
                    print(f"{'Token Name':<25} {'Investment':<12} {'Entry Price':<15} {'Current Price':<15} {'Gain/Loss':<12} {'Date':<20}")
                    print("-" * 80)
                    
                    for inv in active[:15]:  # Show top 15
                        name = inv.get('Token_Name', 'Unknown')[:24]
                        amount = f"${float(inv.get('Investment_Amount', 0)):.2f}"
                        entry = f"${float(inv.get('Entry_Price', 0)):.6f}"
                        current = f"${float(inv.get('Current_Price', 0)):.6f}"
                        gain = f"{float(inv.get('Current_Gain_Percentage', 0)):.2f}%"
                        date = inv.get('Investment_Date', 'Unknown')[:19]
                        
                        # Color coding for gains
                        if float(inv.get('Current_Gain_Percentage', 0)) > 0:
                            gain = f"🟢 {gain}"
                        else:
                            gain = f"🔴 {gain}"
                        
                        print(f"{name:<25} {amount:<12} {entry:<15} {current:<15} {gain:<12} {date:<20}")
                    
                    if len(active) > 15:
                        print(f"... and {len(active) - 15} more active investments")
                
                # Portfolio summary
                print("\n" + "=" * 80)
                print("📊 PORTFOLIO SUMMARY")
                print("=" * 80)
                
                total_invested = sum(float(inv.get('Investment_Amount', 0)) for inv in all_data)
                total_gain = 0
                
                for inv in all_data:
                    if inv.get('Status') == 'Active':
                        gain_pct = float(inv.get('Current_Gain_Percentage', 0))
                        amount = float(inv.get('Investment_Amount', 0))
                        total_gain += amount * (gain_pct / 100)
                    else:  # Completed
                        gain_pct = float(inv.get('Final_Gain_Percentage', 0))
                        amount = float(inv.get('Investment_Amount', 0))
                        total_gain += amount * (gain_pct / 100)
                
                current_value = total_invested + total_gain
                gain_percentage = (total_gain / total_invested * 100) if total_invested > 0 else 0
                
                print(f"💰 Total Invested: ${total_invested:.2f}")
                print(f"📊 Current Value: ${current_value:.2f}")
                print(f"📈 Total Gain/Loss: ${total_gain:.2f}")
                print(f"📊 Gain/Loss %: {gain_percentage:.2f}%")
                print(f"🪙 Total Coins: {len(all_data)}")
                print(f"🟢 Active: {len(active)}")
                print(f"🔴 Completed: {len(completed)}")
                
            except Exception as e:
                print(f"❌ Error reading portfolio: {e}")
                
        except Exception as e:
            print(f"❌ Error connecting to portfolio: {e}")
    
    def display_system_status(self):
        print("\n" + "=" * 80)
        print("🧵 SYSTEM STATUS")
        print("=" * 80)
        print(f"🕐 Last Update: {datetime.now().strftime('%H:%M:%S')}")
        print(f"🔄 Next scraping cycle: Every 30 seconds")
        print(f"💰 Investment budget: ${self.system.total_investment_budget}")
        print(f"🎯 Target gain: {self.system.target_gain_percentage}%")
        print(f"📊 Max per coin: ${self.system.max_investment_per_coin}")
    
    def display_recent_activity(self):
        print("\n" + "=" * 80)
        print("🕐 RECENT SYSTEM ACTIVITY")
        print("=" * 80)
        print("💡 Check the main system logs above for detailed activity")
        print("📊 Portfolio updates every 10 seconds")
        print("🧵 All 4 threads running continuously")
    
    def update_display(self):
        while self.running:
            try:
                self.clear_screen()
                self.display_header()
                self.display_portfolio_section()
                self.display_system_status()
                self.display_recent_activity()
                
                print("\n" + "=" * 80)
                print("💡 Press Ctrl+C to stop the system")
                print("🔄 Portfolio auto-refreshing every 10 seconds...")
                print("=" * 80)
                
                time.sleep(10)  # Refresh every 10 seconds
                
            except Exception as e:
                print(f"❌ Display error: {e}")
                time.sleep(5)
    
    def start_system(self):
        print("🚀 Starting All-in-One Meme Coin System...")
        print("🧵 This will run all 4 threads AND show live portfolio updates")
        print("⏳ Initializing...")
        
        # Initialize Google Sheets connection for the main system
        try:
            if not self.system.authenticate_google_sheets():
                print("❌ Google Sheets authentication failed")
                return
            print("✅ Google Sheets authenticated successfully")
        except Exception as e:
            print(f"❌ Error authenticating Google Sheets: {e}")
            return
        
        # Start portfolio display thread
        self.running = True
        self.portfolio_update_thread = threading.Thread(target=self.update_display)
        self.portfolio_update_thread.start()
        
        # Start main system with the correct URL using continuous scraping
        try:
            target_url = "https://dexscreener.com/?rankBy=pairAge&order=asc"
            # Use the continuous scraping method instead
            self.system.run_continuous_scraping(target_url, interval_minutes=0.5)
        except KeyboardInterrupt:
            print("\n\n🛑 System stopped by user")
        finally:
            self.running = False
            if self.portfolio_update_thread:
                self.portfolio_update_thread.join()
            print("👋 System shutdown complete")

def main():
    print("🎯 ALL-IN-ONE MEME COIN SYSTEM")
    print("=" * 60)
    print("This will:")
    print("✅ Run all 4 threads (Scraping + API + Analysis + Monitoring)")
    print("✅ Show live portfolio updates every 10 seconds")
    print("✅ Display all investments in real-time")
    print("✅ Keep everything in one terminal window")
    print("=" * 60)
    
    input("Press Enter to start the complete system...")
    
    system = AllInOneSystem()
    system.start_system()

if __name__ == "__main__":
    main() 