#!/usr/bin/env python3
"""
Test Thread 3 Worksheet Creation
"""

import gspread
from google.oauth2.service_account import Credentials
import os

def test_thread3_worksheet():
    """Test if Thread 3 can create the Potential_Meme_Coins worksheet"""
    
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
        
        # Test creating Potential_Meme_Coins worksheet
        try:
            # Try to get existing worksheet first
            worksheet = spreadsheet.worksheet('Potential_Meme_Coins')
            print("✅ Found existing Potential_Meme_Coins worksheet")
        except Exception as e:
            print(f"⚠️ Potential_Meme_Coins worksheet not found, creating it... Error: {e}")
            try:
                worksheet = spreadsheet.add_worksheet(title='Potential_Meme_Coins', rows=10000, cols=20)
                print("✅ Successfully created Potential_Meme_Coins worksheet")
            except Exception as create_error:
                print(f"❌ Failed to create worksheet: {create_error}")
                return False
        
        # Test adding sample data
        sample_data = [
            ['Timestamp', 'Token_Name', 'Token_Symbol', 'Chain_ID', 'Price_USD', 
             'Volume_24h', 'Liquidity_USD', 'Market_Cap', 'FDV', 'Price_Change_24h',
             'Investment_Score', 'Risk_Level', 'Investment_Recommendation', 'Analysis_Notes'],
            ['2025-08-11 18:00:00', 'Test Token', 'TEST', 'solana', '0.001', 
             '10000', '50000', '100000', '200000', '5.2',
             '75.00', 'Medium-Low Risk', 'Buy', 'Good liquidity and volume']
        ]
        
        try:
            worksheet.update('A1', sample_data)
            print("✅ Successfully added sample data to Potential_Meme_Coins worksheet")
            print(f"📊 Total rows in worksheet: {len(worksheet.get_all_values())}")
            return True
        except Exception as e:
            print(f"❌ Error adding sample data: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Thread 3 Worksheet Creation...")
    success = test_thread3_worksheet()
    if success:
        print("🎉 Thread 3 worksheet creation test PASSED!")
    else:
        print("❌ Thread 3 worksheet creation test FAILED!") 