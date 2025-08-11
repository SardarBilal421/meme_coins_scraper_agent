#!/usr/bin/env python3
"""
Portfolio Data Generator for HTML Dashboard
Generates real-time portfolio data from Google Sheets
"""

import gspread
from google.oauth2.service_account import Credentials
import json
import os
from datetime import datetime
import time

class PortfolioDataGenerator:
    def __init__(self):
        self.spreadsheet_id = "1wGFda15JUnerXc_9Zg5OT2Mz2lzyR7CafxFoFI3di1g"
        self.client = None
        self.spreadsheet = None
        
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
    
    def get_portfolio_data(self):
        """Get current portfolio data from Investment_Monitoring worksheet"""
        try:
            # Get the Investment_Monitoring worksheet
            worksheet = self.spreadsheet.worksheet('Investment_Monitoring')
            
            # Get all records
            all_data = worksheet.get_all_records()
            
            if not all_data:
                print("⚠️ No investment data found")
                return []
            
            portfolio_data = []
            
            for record in all_data:
                try:
                    # Skip header row
                    if record.get('Token_Name') == 'Token_Name':
                        continue
                    
                    # Parse numeric values
                    investment_amount = float(record.get('Investment_Amount', 0))
                    initial_price = float(record.get('Initial_Price', 0))
                    current_price = float(record.get('Current_Price', 0))
                    current_gain_percentage = float(record.get('Current_Gain_Percentage', 0))
                    
                    if investment_amount > 0 and initial_price > 0:
                        # Calculate current value
                        tokens_owned = investment_amount / initial_price
                        current_value = tokens_owned * current_price
                        
                        portfolio_item = {
                            'tokenName': record.get('Token_Name', 'Unknown'),
                            'symbol': record.get('Token_Symbol', 'Unknown'),
                            'chain': record.get('Chain_ID', 'Unknown'),
                            'investment': investment_amount,
                            'initialPrice': initial_price,
                            'currentPrice': current_price,
                            'currentGain': current_gain_percentage,
                            'currentValue': current_value,
                            'status': record.get('Status', 'Unknown'),
                            'investmentDate': record.get('Investment_Date', 'Unknown'),
                            'score': record.get('Investment_Score', 'Unknown'),
                            'risk': record.get('Risk_Level', 'Unknown')
                        }
                        
                        portfolio_data.append(portfolio_item)
                        
                except Exception as e:
                    print(f"⚠️ Error processing record: {e}")
                    continue
            
            return portfolio_data
            
        except Exception as e:
            print(f"❌ Error getting portfolio data: {e}")
            return []
    
    def generate_portfolio_summary(self, portfolio_data):
        """Generate portfolio summary statistics"""
        if not portfolio_data:
            return {
                'totalInvested': 0,
                'currentValue': 0,
                'totalPnl': 0,
                'totalPnlPercent': 0,
                'activeInvestments': 0,
                'exitedInvestments': 0,
                'profitableInvestments': 0,
                'losingInvestments': 0
            }
        
        total_invested = sum(item['investment'] for item in portfolio_data)
        total_current_value = sum(item['currentValue'] for item in portfolio_data)
        total_pnl = total_current_value - total_invested
        total_pnl_percent = (total_pnl / total_invested * 100) if total_invested > 0 else 0
        
        active_investments = len([item for item in portfolio_data if item['status'] == 'Active'])
        exited_investments = len([item for item in portfolio_data if item['status'] == 'Exited'])
        profitable_investments = len([item for item in portfolio_data if item['currentGain'] > 0])
        losing_investments = len([item for item in portfolio_data if item['currentGain'] < 0])
        
        return {
            'totalInvested': total_invested,
            'currentValue': total_current_value,
            'totalPnl': total_pnl,
            'totalPnlPercent': total_pnl_percent,
            'activeInvestments': active_investments,
            'exitedInvestments': exited_investments,
            'profitableInvestments': profitable_investments,
            'losingInvestments': losing_investments
        }
    
    def generate_json_data(self):
        """Generate JSON data for the HTML dashboard"""
        try:
            portfolio_data = self.get_portfolio_data()
            portfolio_summary = self.generate_portfolio_summary(portfolio_data)
            
            dashboard_data = {
                'timestamp': datetime.now().isoformat(),
                'portfolioSummary': portfolio_summary,
                'investments': portfolio_data
            }
            
            return dashboard_data
            
        except Exception as e:
            print(f"❌ Error generating JSON data: {e}")
            return None
    
    def save_json_file(self, data, filename='portfolio_data.json'):
        """Save portfolio data to JSON file for the dashboard"""
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"✅ Portfolio data saved to {filename}")
            return True
        except Exception as e:
            print(f"❌ Error saving JSON file: {e}")
            return False
    
    def generate_html_with_real_data(self):
        """Generate HTML dashboard with real data embedded"""
        try:
            dashboard_data = self.generate_json_data()
            
            if not dashboard_data:
                print("❌ No dashboard data generated")
                return False
            
            # Read the HTML template
            with open('portfolio_dashboard.html', 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # Replace the sample data with real data
            real_data_json = json.dumps(dashboard_data, indent=2)
            
            # Create a new HTML file with embedded data
            new_html_content = html_content.replace(
                '// Sample data structure - replace with real data from your system',
                f'// Real-time data from Google Sheets\n                    return {real_data_json};'
            )
            
            # Save the new HTML file
            with open('portfolio_dashboard_live.html', 'w', encoding='utf-8') as f:
                f.write(new_html_content)
            
            print("✅ Live HTML dashboard generated: portfolio_dashboard_live.html")
            return True
            
        except Exception as e:
            print(f"❌ Error generating HTML dashboard: {e}")
            return False

def main():
    print("💰 Portfolio Data Generator for HTML Dashboard")
    print("=" * 50)
    
    generator = PortfolioDataGenerator()
    
    if not generator.authenticate_google_sheets():
        print("❌ Authentication failed")
        return
    
    print("\n🔍 Generating portfolio data...")
    
    # Generate JSON data
    json_data = generator.generate_json_data()
    if json_data:
        print(f"✅ Generated data for {len(json_data['investments'])} investments")
        
        # Save JSON file
        generator.save_json_file(json_data)
        
        # Generate live HTML dashboard
        generator.generate_html_with_real_data()
        
        print("\n🎉 Portfolio data generation completed!")
        print("📁 Files created:")
        print("   - portfolio_data.json (raw data)")
        print("   - portfolio_dashboard_live.html (live dashboard)")
        
    else:
        print("❌ Failed to generate portfolio data")

if __name__ == "__main__":
    main() 