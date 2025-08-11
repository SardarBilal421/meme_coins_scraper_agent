#!/usr/bin/env python3
"""
Thread Controller for HTML Dashboard
Controls the multithreaded system via HTTP API
"""

import json
import subprocess
import os
import signal
import psutil
import time
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the dashboard

class ThreadController:
    def __init__(self):
        self.system_process = None
        self.system_running = False
        self.thread_status = {
            1: 'stopped',  # Scraping
            2: 'stopped',  # API Processing
            3: 'stopped',  # Investment Analysis
            4: 'stopped'   # Investment Monitoring
        }
        self.last_activity = None
        
    def start_system(self):
        """Start the complete multithreaded system"""
        try:
            if self.system_process and self.system_process.poll() is None:
                return {"success": False, "message": "System already running"}
            
            # Start the system
            script_path = os.path.join(os.getcwd(), "multithreaded_dexscreener_system.py")
            self.system_process = subprocess.Popen(
                ["python", script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.system_running = True
            self.last_activity = datetime.now()
            
            # Update thread status
            for i in range(1, 5):
                self.thread_status[i] = 'running'
            
            print(f"✅ System started with PID: {self.system_process.pid}")
            return {"success": True, "message": "System started successfully"}
            
        except Exception as e:
            print(f"❌ Error starting system: {e}")
            return {"success": False, "message": str(e)}
    
    def stop_system(self):
        """Stop the complete multithreaded system"""
        try:
            if not self.system_process or self.system_process.poll() is not None:
                return {"success": False, "message": "System not running"}
            
            # Stop the system gracefully
            self.system_process.terminate()
            
            # Wait for graceful shutdown
            try:
                self.system_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                # Force kill if graceful shutdown fails
                self.system_process.kill()
                self.system_process.wait()
            
            self.system_running = False
            self.last_activity = datetime.now()
            
            # Update thread status
            for i in range(1, 5):
                self.thread_status[i] = 'stopped'
            
            print("✅ System stopped successfully")
            return {"success": True, "message": "System stopped successfully"}
            
        except Exception as e:
            print(f"❌ Error stopping system: {e}")
            return {"success": False, "message": str(e)}
    
    def start_thread(self, thread_id):
        """Start a specific thread (if system is running)"""
        try:
            if not self.system_running:
                return {"success": False, "message": "System not running. Start the system first."}
            
            # In a real implementation, you might send signals to specific threads
            # For now, we'll just update the status
            self.thread_status[thread_id] = 'running'
            self.last_activity = datetime.now()
            
            print(f"✅ Thread {thread_id} started")
            return {"success": True, "message": f"Thread {thread_id} started"}
            
        except Exception as e:
            print(f"❌ Error starting thread {thread_id}: {e}")
            return {"success": False, "message": str(e)}
    
    def stop_thread(self, thread_id):
        """Stop a specific thread (if system is running)"""
        try:
            if not self.system_running:
                return {"success": False, "message": "System not running"}
            
            # In a real implementation, you might send signals to specific threads
            # For now, we'll just update the status
            self.thread_status[thread_id] = 'stopped'
            self.last_activity = datetime.now()
            
            print(f"✅ Thread {thread_id} stopped")
            return {"success": True, "message": f"Thread {thread_id} stopped"}
            
        except Exception as e:
            print(f"❌ Error stopping thread {thread_id}: {e}")
            return {"success": False, "message": str(e)}
    
    def get_system_status(self):
        """Get current system and thread status"""
        try:
            # Check if process is actually running
            if self.system_process:
                if self.system_process.poll() is None:
                    self.system_running = True
                else:
                    self.system_running = False
                    self.system_process = None
            
            return {
                "system_running": self.system_running,
                "thread_status": self.thread_status,
                "last_activity": self.last_activity.isoformat() if self.last_activity else None,
                "active_threads": sum(1 for status in self.thread_status.values() if status == 'running'),
                "total_threads": len(self.thread_status)
            }
            
        except Exception as e:
            print(f"❌ Error getting system status: {e}")
            return {
                "system_running": False,
                "thread_status": {i: 'error' for i in range(1, 5)},
                "last_activity": None,
                "active_threads": 0,
                "total_threads": 4,
                "error": str(e)
            }
    
    def kill_all_python_processes(self):
        """Emergency stop - kill all Python processes"""
        try:
            killed_count = 0
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] == 'python.exe' and 'multithreaded_dexscreener_system.py' in ' '.join(proc.info['cmdline'] or []):
                        proc.terminate()
                        killed_count += 1
                        print(f"✅ Killed process {proc.info['pid']}")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            self.system_running = False
            self.system_process = None
            
            for i in range(1, 5):
                self.thread_status[i] = 'stopped'
            
            return {"success": True, "message": f"Killed {killed_count} processes"}
            
        except Exception as e:
            print(f"❌ Error killing processes: {e}")
            return {"success": False, "message": str(e)}

# Global controller instance
controller = ThreadController()

@app.route('/api/status', methods=['GET'])
def get_status():
    """Get current system status"""
    return jsonify(controller.get_system_status())

@app.route('/api/start-system', methods=['POST'])
def start_system():
    """Start the complete system"""
    result = controller.start_system()
    return jsonify(result)

@app.route('/api/stop-system', methods=['POST'])
def stop_system():
    """Stop the complete system"""
    result = controller.stop_system()
    return jsonify(result)

@app.route('/api/start-thread/<int:thread_id>', methods=['POST'])
def start_thread(thread_id):
    """Start a specific thread"""
    if thread_id not in [1, 2, 3, 4]:
        return jsonify({"success": False, "message": "Invalid thread ID"})
    
    result = controller.start_thread(thread_id)
    return jsonify(result)

@app.route('/api/stop-thread/<int:thread_id>', methods=['POST'])
def stop_thread(thread_id):
    """Stop a specific thread"""
    if thread_id not in [1, 2, 3, 4]:
        return jsonify({"success": False, "message": "Invalid thread ID"})
    
    result = controller.stop_thread(thread_id)
    return jsonify(result)

@app.route('/api/emergency-stop', methods=['POST'])
def emergency_stop():
    """Emergency stop - kill all processes"""
    result = controller.kill_all_python_processes()
    return jsonify(result)

@app.route('/api/refresh-status', methods=['POST'])
def refresh_status():
    """Refresh system status"""
    result = controller.get_system_status()
    return jsonify(result)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

if __name__ == '__main__':
    print("🧵 Thread Controller API Server")
    print("=" * 40)
    print("🚀 Starting Flask server on http://localhost:5000")
    print("📱 Dashboard can control threads via HTTP API")
    print("🛑 Press Ctrl+C to stop the server")
    print("=" * 40)
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        # Clean up any running processes
        if controller.system_running:
            controller.stop_system() 