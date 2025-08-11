#!/usr/bin/env python3
"""
Live Portfolio Tracker
Shows real-time updates of your investments in a simple terminal interface
"""
import gspread
from google.oauth2.service_account import Credentials
import time
import os
from datetime import datetime

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_portfolio_data():
    try:
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = Credentials.from_service_account_file('credentials.json', scopes=scope)
        client = gspread.authorize(creds)
        
        spreadsheet = client.open_by_key('1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g')
        worksheet = spreadsheet.worksheet('Investment_Monitoring')
        
        return worksheet.get_all_records()
    except Exception as e:
        return None

def display_portfolio(data):
    if not data:
        print("❌ Could not fetch portfolio data")
        return
    
    clear_screen()
    
    print("💰 LIVE PORTFOLIO TRACKER")
    print("=" * 80)
    print(f"🕐 Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Convert to list for easier handling
    investments = list(data)
    
    # Active investments
    active = [inv for inv in investments if inv.get('Status') == 'Active']
    completed = [inv for inv in investments if inv.get('Status') == 'Exited']
    
    print(f"🟢 ACTIVE INVESTMENTS: {len(active)} coins")
    print("=" * 80)
    
    if active:
        # Sort by gain percentage
        active.sort(key=lambda x: float(x.get('Current_Gain_Percentage', 0)), reverse=True)
        
        print(f"{'Token Name':<25} {'Investment':<12} {'Entry Price':<15} {'Current Price':<15} {'Gain/Loss':<12} {'Date':<20}")
        print("-" * 80)
        
        for inv in active[:20]:  # Show top 20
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
        
        if len(active) > 20:
            print(f"... and {len(active) - 20} more active investments")
    else:
        print("No active investments")
    
    # Portfolio summary
    print("\n" + "=" * 80)
    print("📊 PORTFOLIO SUMMARY")
    print("=" * 80)
    
    total_invested = sum(float(inv.get('Investment_Amount', 0)) for inv in investments)
    total_gain = 0
    
    for inv in investments:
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
    print(f"🪙 Total Coins: {len(investments)}")
    print(f"🟢 Active: {len(active)}")
    print(f"🔴 Completed: {len(completed)}")
    
    # Recent activity
    print("\n" + "=" * 80)
    print("🕐 RECENT ACTIVITY")
    print("=" * 80)
    
    recent = investments[-5:]  # Last 5 records
    for inv in recent:
        status = "🟢" if inv.get('Status') == 'Active' else "🔴"
        name = inv.get('Token_Name', 'Unknown')
        date = inv.get('Investment_Date', 'Unknown')[:19]
        print(f"{status} {name} - {inv.get('Status', 'Unknown')} - {date}")
    
    print("\n" + "=" * 80)
    print("💡 Press Ctrl+C to stop tracking")
    print("🔄 Auto-refreshing every 10 seconds...")

def main():
    print("🚀 Starting Live Portfolio Tracker...")
    print("📊 This will show real-time updates of your investments")
    print("⏳ Initializing...")
    
    try:
        while True:
            data = get_portfolio_data()
            display_portfolio(data)
            time.sleep(10)  # Refresh every 10 seconds
            
    except KeyboardInterrupt:
        print("\n\n🛑 Portfolio tracking stopped by user")
        print("👋 Goodbye!")

if __name__ == "__main__":
    main() 