#!/usr/bin/env python3
"""
Investment Portfolio Checker
Shows your current investments and portfolio status from Google Sheets
"""
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import pandas as pd

def check_investments():
    print("💰 INVESTMENT PORTFOLIO CHECKER")
    print("=" * 60)
    
    try:
        # Authenticate with Google Sheets
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = Credentials.from_service_account_file('credentials.json', scopes=scope)
        client = gspread.authorize(creds)
        
        # Open your spreadsheet
        spreadsheet = client.open_by_key('1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g')
        
        # Get Investment_Monitoring worksheet
        try:
            worksheet = spreadsheet.worksheet('Investment_Monitoring')
            print("✅ Found Investment_Monitoring worksheet")
        except:
            print("❌ Investment_Monitoring worksheet not found")
            return
        
        # Get all data
        all_data = worksheet.get_all_records()
        
        if not all_data:
            print("📭 No investment data found yet")
            return
        
        print(f"📊 Found {len(all_data)} investment records")
        print("=" * 60)
        
        # Convert to DataFrame for better display
        df = pd.DataFrame(all_data)
        
        # Show current active investments
        active_investments = df[df['Status'] == 'Active']
        if not active_investments.empty:
            print(f"🟢 ACTIVE INVESTMENTS ({len(active_investments)} coins):")
            print("-" * 60)
            for idx, investment in active_investments.iterrows():
                print(f"💰 {investment.get('Token_Name', 'Unknown')}")
                print(f"   Investment: ${investment.get('Investment_Amount', 0):.2f}")
                print(f"   Entry Price: ${investment.get('Entry_Price', 0):.6f}")
                print(f"   Current Price: ${investment.get('Current_Price', 0):.6f}")
                print(f"   Gain/Loss: {investment.get('Current_Gain_Percentage', 0):.2f}%")
                print(f"   Investment Date: {investment.get('Investment_Date', 'Unknown')}")
                print("-" * 40)
        else:
            print("🟢 No active investments currently")
        
        # Show completed investments
        completed_investments = df[df['Status'] == 'Exited']
        if not completed_investments.empty:
            print(f"\n🔴 COMPLETED INVESTMENTS ({len(completed_investments)} coins):")
            print("-" * 60)
            for idx, investment in completed_investments.iterrows():
                print(f"✅ {investment.get('Token_Name', 'Unknown')}")
                print(f"   Investment: ${investment.get('Investment_Amount', 0):.2f}")
                print(f"   Entry Price: ${investment.get('Entry_Price', 0):.6f}")
                print(f"   Exit Price: ${investment.get('Exit_Price', 0):.6f}")
                print(f"   Final Gain: {investment.get('Final_Gain_Percentage', 0):.2f}%")
                print(f"   Exit Reason: {investment.get('Exit_Reason', 'Unknown')}")
                print("-" * 40)
        
        # Portfolio Summary
        print(f"\n📈 PORTFOLIO SUMMARY:")
        print("=" * 60)
        
        total_invested = df['Investment_Amount'].sum()
        total_current_value = 0
        total_gain_loss = 0
        
        for idx, investment in df.iterrows():
            if investment.get('Status') == 'Active':
                current_value = investment.get('Investment_Amount', 0) * (1 + investment.get('Current_Gain_Percentage', 0) / 100)
                total_current_value += current_value
                total_gain_loss += current_value - investment.get('Investment_Amount', 0)
            else:  # Exited
                total_current_value += investment.get('Investment_Amount', 0) * (1 + investment.get('Final_Gain_Percentage', 0) / 100)
                total_gain_loss += investment.get('Investment_Amount', 0) * (investment.get('Final_Gain_Percentage', 0) / 100)
        
        print(f"💰 Total Invested: ${total_invested:.2f}")
        print(f"📊 Current Portfolio Value: ${total_current_value:.2f}")
        print(f"📈 Total Gain/Loss: ${total_gain_loss:.2f}")
        print(f"📊 Gain/Loss Percentage: {(total_gain_loss/total_invested*100):.2f}%")
        print(f"🪙 Total Coins: {len(df)}")
        print(f"🟢 Active: {len(active_investments)}")
        print(f"🔴 Completed: {len(completed_investments)}")
        
        # Show recent activity
        print(f"\n🕐 RECENT ACTIVITY (Last 5 records):")
        print("-" * 60)
        recent_records = df.tail(5)
        for idx, record in recent_records.iterrows():
            status_emoji = "🟢" if record.get('Status') == 'Active' else "🔴"
            print(f"{status_emoji} {record.get('Token_Name', 'Unknown')} - {record.get('Status', 'Unknown')} - {record.get('Investment_Date', 'Unknown')}")
        
    except Exception as e:
        print(f"❌ Error checking investments: {e}")
        print("💡 Make sure your system is running and has created investments")

if __name__ == "__main__":
    check_investments()
    print("\n" + "=" * 60)
    print("💡 TIP: Run this script anytime to check your portfolio!")
    print("🚀 Your system is actively managing investments every 30 seconds") 