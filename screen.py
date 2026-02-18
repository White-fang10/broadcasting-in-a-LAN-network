from flask import Flask, Response
import mss
import time

app = Flask(__name__)

# This function captures your screen continuously
def generate_frames():
    with mss.mss() as sct:
        # Define the monitor to capture (1 is usually the main screen)
        monitor = sct.monitors[1]
        
        while True:
            # Capture the screen
            img = sct.grab(monitor)
            
            # Convert to raw bytes (MSS returns raw pixels, we need to wrap them in PNG/JPEG)
            # We use the built-in to_png method for simplicity, 
            # or for faster speed, you can just send raw bytes if using OpenCV, 
            # but this is the simplest "no-opencv" version:
            frame = mss.tools.to_png(img.rgb, img.size)
            
            # Yield the frame in MJPEG format (Motion JPEG)
            yield (b'--frame\r\n'
                   b'Content-Type: image/png\r\n\r\n' + frame + b'\r\n')
            
            # Control framerate (add small sleep if it uses too much CPU)
            # time.sleep(0.01) 

@app.route('/')
def index():
    # When students visit the IP, they see the stream
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # '0.0.0.0' allows external connections from the LAN
    # Port 5000 is standard for Flask
    app.run(host='0.0.0.0', port=5000, threaded=True)