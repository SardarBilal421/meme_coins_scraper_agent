#!/usr/bin/env python3
"""
Portfolio Status Checker
Quick way to check your current investment portfolio status and P&L
"""

from multithreaded_dexscreener_system import MultithreadedDexScreenerSystem

def main():
    print("💰 PORTFOLIO STATUS CHECKER")
    print("=" * 50)
    print("🔍 Checking your current investment portfolio...")
    print("📊 This will show real-time P&L and investment status")
    print("=" * 50)
    
    try:
        # Create system instance
        system = MultithreadedDexScreenerSystem()
        
        # Check portfolio status
        success = system.check_portfolio_status()
        
        if success:
            print("\n✅ Portfolio status check completed successfully!")
            print("📊 Check your Google Sheet for the Portfolio_Summary worksheet")
        else:
            print("\n❌ Portfolio status check failed")
            
    except KeyboardInterrupt:
        print("\n🛑 Portfolio check interrupted by user")
    except Exception as e:
        print(f"\n❌ Error during portfolio check: {e}")
    
    print("\n" + "=" * 50)
    print("💡 TIP: Run this script anytime to check your portfolio!")
    print("🚀 For continuous monitoring, run the main system instead")

if __name__ == "__main__":
    main() 