# judah-autolock-laptop-security-sys-old-writeup


Use face detection through the webcam to check if the user is present. Implement an inactivity timer that starts counting when the user is not detected. If any keystrokes or mouse movement occur, the timer resets to prevent false triggers. Introduce an instant mode where the system detects if the user’s eyes are not looking directly at the screen. Take action based on inactivity: Lock the device for security. Minimize all windows instead of locking, as an alternative option. Implement a warning system: If eyes are detected looking away, a message appears: "Kindly secure your device." A countdown timer starts, and after 1 minute, the system locks automatically.
