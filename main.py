import cv2
import time
import threading
import keyboard
import mouse
import platform
import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import ctypes
import subprocess

class AutoLockSystem:
    def __init__(self):
        # Load face and eye detection models
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        
        # Initialize variables
        self.is_running = False
        self.user_present = False
        self.eyes_on_screen = False
        self.last_activity_time = time.time()
        self.inactivity_timer = 60  # Default: 60 seconds
        self.warning_timer = 60  # Default: 60 seconds
        self.lock_method = "lock"  # Default: "lock" or "minimize"
        self.warning_active = False
        self.warning_start_time = 0
        
        # Create threads
        self.detection_thread = None
        self.activity_thread = None
        self.warning_thread = None
        
        # Create GUI
        self.setup_gui()
    
    def setup_gui(self):
        """Set up the GUI interface for the application"""
        self.root = tk.Tk()
        self.root.title("Laptop Auto-Lock System")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        # Create main frame
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(expand=True, fill="both")
        
        # Title
        title_label = ttk.Label(main_frame, text="Laptop Auto-Lock System", font=("Arial", 18, "bold"))
        title_label.pack(pady=10)
        
        # Status indicators
        status_frame = ttk.LabelFrame(main_frame, text="Status")
        status_frame.pack(fill="x", pady=10)
        
        self.status_label = ttk.Label(status_frame, text="System Inactive", font=("Arial", 12))
        self.status_label.pack(pady=5)
        
        self.user_status_label = ttk.Label(status_frame, text="User Detection: Not monitoring", font=("Arial", 10))
        self.user_status_label.pack(pady=2)
        
        self.eyes_status_label = ttk.Label(status_frame, text="Eye Direction: Not monitoring", font=("Arial", 10))
        self.eyes_status_label.pack(pady=2)
        
        # Settings
        settings_frame = ttk.LabelFrame(main_frame, text="Settings")
        settings_frame.pack(fill="x", pady=10)
        
        # Inactivity timer setting
        timer_frame = ttk.Frame(settings_frame)
        timer_frame.pack(fill="x", pady=5)
        
        ttk.Label(timer_frame, text="Inactivity Timer (seconds):").pack(side="left", padx=5)
        self.inactivity_var = tk.StringVar(value=str(self.inactivity_timer))
        inactivity_entry = ttk.Entry(timer_frame, textvariable=self.inactivity_var, width=10)
        inactivity_entry.pack(side="left", padx=5)
        
        # Warning timer setting
        warning_frame = ttk.Frame(settings_frame)
        warning_frame.pack(fill="x", pady=5)
        
        ttk.Label(warning_frame, text="Warning Timer (seconds):").pack(side="left", padx=5)
        self.warning_var = tk.StringVar(value=str(self.warning_timer))
        warning_entry = ttk.Entry(warning_frame, textvariable=self.warning_var, width=10)
        warning_entry.pack(side="left", padx=5)
        
        # Lock method setting
        lock_frame = ttk.Frame(settings_frame)
        lock_frame.pack(fill="x", pady=5)
        
        ttk.Label(lock_frame, text="Action on Inactivity:").pack(side="left", padx=5)
        self.lock_var = tk.StringVar(value=self.lock_method)
        lock_option = ttk.OptionMenu(lock_frame, self.lock_var, self.lock_method, "lock", "minimize")
        lock_option.pack(side="left", padx=5)
        
        # Start/Stop button
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(pady=20)
        
        self.toggle_button = ttk.Button(button_frame, text="Start Monitoring", command=self.toggle_system)
        self.toggle_button.pack(side="left", padx=10)
        
        apply_button = ttk.Button(button_frame, text="Apply Settings", command=self.apply_settings)
        apply_button.pack(side="left", padx=10)
        
        # Camera preview
        preview_frame = ttk.LabelFrame(main_frame, text="Camera Preview")
        preview_frame.pack(fill="both", expand=True, pady=10)
        
        self.preview_label = ttk.Label(preview_frame)
        self.preview_label.pack(padx=10, pady=10, expand=True)
        
        # Configure closing behavior
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def toggle_system(self):
        """Toggle the system between running and stopped states"""
        if not self.is_running:
            # Start the system
            self.is_running = True
            self.toggle_button.config(text="Stop Monitoring")
            self.status_label.config(text="System Active")
            
            # Start threads
            self.detection_thread = threading.Thread(target=self.detection_loop)
            self.activity_thread = threading.Thread(target=self.activity_monitor)
            
            self.detection_thread.daemon = True
            self.activity_thread.daemon = True
            
            self.detection_thread.start()
            self.activity_thread.start()
        else:
            # Stop the system
            self.is_running = False
            self.toggle_button.config(text="Start Monitoring")
            self.status_label.config(text="System Inactive")
            self.user_status_label.config(text="User Detection: Not monitoring")
            self.eyes_status_label.config(text="Eye Direction: Not monitoring")
            
            # Reset preview
            self.preview_label.config(image='')
    
    def apply_settings(self):
        """Apply the current settings"""
        try:
            self.inactivity_timer = int(self.inactivity_var.get())
            self.warning_timer = int(self.warning_var.get())
            self.lock_method = self.lock_var.get()
            messagebox.showinfo("Settings Applied", "Your settings have been applied successfully.")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid numbers for timer values.")
    
    def detection_loop(self):
        """Main loop for face and eye detection"""
        # Initialize video capture
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            messagebox.showerror("Error", "Could not access webcam.")
            self.toggle_system()
            return
        
        while self.is_running:
            # Read frame from camera
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Convert to grayscale for detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30)
            )
            
            # Update user present status
            self.user_present = len(faces) > 0
            
            # Update UI
            if self.user_present:
                self.user_status_label.config(text="User Detection: User Present")
                self.eyes_on_screen = False
                
                # Process each face for eye detection
                for (x, y, w, h) in faces:
                    # Draw rectangle around face
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                    
                    # Region of interest for eyes
                    roi_gray = gray[y:y+h, x:x+w]
                    roi_color = frame[y:y+h, x:x+w]
                    
                    # Detect eyes
                    eyes = self.eye_cascade.detectMultiScale(roi_gray)
                    
                    if len(eyes) >= 2:
                        # Eyes detected, check if looking at screen
                        # Note: This is a simplified assumption that if two eyes are detected,
                        # the user is looking at the screen. Advanced gaze detection would require
                        # more sophisticated algorithms.
                        self.eyes_on_screen = True
                        self.eyes_status_label.config(text="Eye Direction: Looking at Screen")
                        
                        # Draw rectangle around eyes
                        for (ex, ey, ew, eh) in eyes:
                            cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 2)
                    else:
                        self.eyes_on_screen = False
                        self.eyes_status_label.config(text="Eye Direction: Not Looking at Screen")
                
                # Check if warning should be shown
                if not self.eyes_on_screen and not self.warning_active:
                    self.start_warning()
                elif self.eyes_on_screen and self.warning_active:
                    self.cancel_warning()
            else:
                self.user_status_label.config(text="User Detection: No User")
                self.eyes_status_label.config(text="Eye Direction: No User")
                if self.warning_active:
                    self.cancel_warning()
            
            # Display the frame in the GUI
            self.update_preview(frame)
            
            # Short sleep to prevent high CPU usage
            time.sleep(0.1)
        
        # Release resources
        cap.release()
    
    def update_preview(self, frame):
        """Update the preview image in the GUI"""
        # Resize frame for display
        frame = cv2.resize(frame, (320, 240))
        
        # Convert to format suitable for tkinter
        cv2image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
        img = tk.PhotoImage(data=cv2.imencode('.png', cv2image)[1].tobytes())
        
        # Keep a reference to prevent garbage collection
        self.current_image = img
        
        # Update label
        self.preview_label.config(image=self.current_image)
    
    def activity_monitor(self):
        """Monitor user activity (keyboard and mouse)"""
        # Set up activity detection
        keyboard.on_press(self.activity_detected)
        mouse.on_click(self.activity_detected)
        mouse.on_move(self.activity_detected)
        
        while self.is_running:
            current_time = time.time()
            
            # Check if user is not present and inactivity threshold exceeded
            if not self.user_present and (current_time - self.last_activity_time) > self.inactivity_timer:
                self.perform_action()
                # Reset timer after action
                self.last_activity_time = time.time()
            
            time.sleep(1)
    
    def activity_detected(self, *args):
        """Called when keyboard or mouse activity is detected"""
        self.last_activity_time = time.time()
        
        # Cancel warning if active
        if self.warning_active:
            self.cancel_warning()
    
    def start_warning(self):
        """Start the warning countdown"""
        self.warning_active = True
        self.warning_start_time = time.time()
        
        # Create warning window
        self.warning_window = tk.Toplevel(self.root)
        self.warning_window.title("Security Warning")
        self.warning_window.geometry("400x150")
        self.warning_window.attributes('-topmost', True)
        
        # Warning message
        ttk.Label(
            self.warning_window, 
            text="Kindly secure your device.",
            font=("Arial", 14, "bold")
        ).pack(pady=20)
        
        # Countdown label
        self.countdown_label = ttk.Label(
            self.warning_window, 
            text=f"Auto-lock in {self.warning_timer} seconds",
            font=("Arial", 12)
        )
        self.countdown_label.pack(pady=10)
        
        # Cancel button
        ttk.Button(
            self.warning_window, 
            text="Cancel", 
            command=self.cancel_warning
        ).pack(pady=10)
        
        # Start countdown thread
        self.warning_thread = threading.Thread(target=self.warning_countdown)
        self.warning_thread.daemon = True
        self.warning_thread.start()
    
    def warning_countdown(self):
        """Countdown for the warning window"""
        while self.warning_active and self.is_running:
            elapsed = time.time() - self.warning_start_time
            remaining = max(0, int(self.warning_timer - elapsed))
            
            try:
                self.countdown_label.config(text=f"Auto-lock in {remaining} seconds")
            except tk.TclError:
                # Window might have been destroyed
                break
            
            if remaining <= 0:
                self.perform_action()
                self.cancel_warning()
                break
            
            time.sleep(1)
    
    def cancel_warning(self):
        """Cancel the active warning"""
        if self.warning_active:
            self.warning_active = False
            try:
                self.warning_window.destroy()
            except:
                pass
    
    def perform_action(self):
        """Perform the configured action (lock or minimize)"""
        if self.lock_method == "lock":
            self.lock_computer()
        else:
            self.minimize_windows()
    
    def lock_computer(self):
        """Lock the computer based on the operating system"""
        os_name = platform.system()
        
        if os_name == "Windows":
            ctypes.windll.user32.LockWorkStation()
        elif os_name == "Darwin":  # macOS
            subprocess.call(['pmset', 'displaysleepnow'])
        elif os_name == "Linux":
            # Try various Linux lock commands
            try:
                subprocess.call(['gnome-screensaver-command', '-l'])
            except:
                try:
                    subprocess.call(['xdg-screensaver', 'lock'])
                except:
                    try:
                        subprocess.call(['i3lock'])
                    except:
                        messagebox.showerror("Error", "Could not lock screen on this Linux system.")
        else:
            messagebox.showerror("Error", f"Locking not supported on {os_name}")
    
    def minimize_windows(self):
        """Minimize all windows based on the operating system"""
        os_name = platform.system()
        
        if os_name == "Windows":
            # Windows: Show desktop (minimize all)
            ctypes.windll.user32.keybd_event(0x5B, 0, 0, 0)  # Win key
            ctypes.windll.user32.keybd_event(0x44, 0, 0, 0)  # D key
            ctypes.windll.user32.keybd_event(0x44, 0, 0x0002, 0)  # D key up
            ctypes.windll.user32.keybd_event(0x5B, 0, 0x0002, 0)  # Win key up
        elif os_name == "Darwin":  # macOS
            # macOS: Command+F3 or Command+Mission Control
            subprocess.call(['osascript', '-e', 'tell application "System Events" to key code 103 using command down'])
        elif os_name == "Linux":
            # Try various Linux commands
            try:
                subprocess.call(['wmctrl', '-k', 'on'])
            except:
                try:
                    subprocess.call(['xdotool', 'key', 'super+d'])
                except:
                    messagebox.showerror("Error", "Could not minimize all windows on this Linux system.")
        else:
            messagebox.showerror("Error", f"Minimize all not supported on {os_name}")
    
    def on_closing(self):
        """Cleanup when closing the application"""
        self.is_running = False
        time.sleep(0.5)  # Wait for threads to clean up
        self.root.destroy()
    
    def run(self):
        """Run the application main loop"""
        self.root.mainloop()

if __name__ == "__main__":
    app = AutoLockSystem()
    app.run()
