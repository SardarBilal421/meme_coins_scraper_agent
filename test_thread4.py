#!/usr/bin/env python3
"""
Test Thread 4 Investment Monitoring
"""

import gspread
from google.oauth2.service_account import Credentials
import os

def test_thread4_monitoring():
    """Test if Thread 4 can create the Investment_Monitoring worksheet"""
    
    try:
        # Authenticate with Google Sheets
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
        
        client = gspread.authorize(credentials)
        print("✅ Successfully authenticated with Google Sheets API")
        
        # Open the spreadsheet
        spreadsheet_id = "1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g"
        spreadsheet = client.open_by_key(spreadsheet_id)
        print(f"✅ Opened your Google Sheet: {spreadsheet.title}")
        
        # Test creating Investment_Monitoring worksheet
        try:
            # Try to get existing worksheet first
            worksheet = spreadsheet.worksheet('Investment_Monitoring')
            print("✅ Found existing Investment_Monitoring worksheet")
        except Exception as e:
            print(f"⚠️ Investment_Monitoring worksheet not found, creating it... Error: {e}")
            try:
                worksheet = spreadsheet.add_worksheet(title='Investment_Monitoring', rows=10000, cols=15)
                print("✅ Successfully created Investment_Monitoring worksheet")
            except Exception as create_error:
                print(f"❌ Failed to create worksheet: {create_error}")
                return False
        
        # Test adding sample investment data
        sample_data = [
            ['Token_Name', 'Token_Symbol', 'Chain_ID', 'Initial_Price', 'Investment_Amount',
             'Investment_Score', 'Risk_Level', 'Investment_Date', 'Current_Price', 
             'Current_Gain_Percentage', 'Status', 'Exit_Date', 'Exit_Price', 'Total_Return', 'Notes'],
            ['Test Token', 'TEST', 'solana', '0.001', '10.00',
             '85.00', 'Low Risk', '2025-08-11 18:00:00', '0.0011', 
             '10.00', 'Exited', '2025-08-11 18:30:00', '0.0011', '11.00', 'Target gain of 10% reached - automatic exit']
        ]
        
        try:
            worksheet.update('A1', sample_data)
            print("✅ Successfully added sample investment data to Investment_Monitoring worksheet")
            print(f"📊 Total rows in worksheet: {len(worksheet.get_all_values())}")
            return True
        except Exception as e:
            print(f"❌ Error adding sample data: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Thread 4 Investment Monitoring...")
    success = test_thread4_monitoring()
    if success:
        print("🎉 Thread 4 investment monitoring test PASSED!")
    else:
        print("❌ Thread 4 investment monitoring test FAILED!") 