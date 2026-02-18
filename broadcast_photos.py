from flask import Flask, render_template, send_from_directory, request
from flask_socketio import SocketIO, emit
import os
import socket
import threading
import time

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
# Use threading for better Windows compatibility
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins='*')

# Configuration
PHOTO_FOLDER = os.path.join(os.getcwd(), 'photos')
app.config['PHOTO_FOLDER'] = PHOTO_FOLDER

# Global State
class SlideshowState:
    def __init__(self):
        self.images = []
        self.current_index = 0
        self.is_playing = False
        self.lock = threading.Lock()
        self.update_image_list()

    def update_image_list(self):
        # Scan folder for images
        if not os.path.exists(PHOTO_FOLDER):
            os.makedirs(PHOTO_FOLDER)
        
        new_images = [f for f in os.listdir(PHOTO_FOLDER) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]
        new_images.sort() # Ensure consistent order
        
        with self.lock:
            self.images = new_images
            # Adjust index if out of bounds
            if self.current_index >= len(self.images):
                self.current_index = 0
        return self.images

    def get_current_image(self):
        with self.lock:
            if not self.images:
                return None
            return self.images[self.current_index]

    def next_slide(self):
        self.update_image_list() # Check for new photos
        with self.lock:
            if not self.images: return
            self.current_index = (self.current_index + 1) % len(self.images)
        return self.get_current_image()

    def prev_slide(self):
        self.update_image_list()
        with self.lock:
            if not self.images: return
            self.current_index = (self.current_index - 1 + len(self.images)) % len(self.images)
        return self.get_current_image()

state = SlideshowState()

def background_slideshow():
    """Thread to handle automatic slideshow progression"""
    while True:
        if state.is_playing:
            img = state.next_slide()
            socketio.emit('update_image', {'image': img, 'index': state.current_index})
        time.sleep(3) # Slide duration

# Start background thread
bg_thread = threading.Thread(target=background_slideshow, daemon=True)
bg_thread.start()

def get_ip_address():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

@app.route('/')
def index():
    host_ip = get_ip_address()
    return render_template('index.html', host_ip=host_ip, port=5000)

@app.route('/photos/<path:filename>')
def serve_photo(filename):
    return send_from_directory(app.config['PHOTO_FOLDER'], filename)

# WebSocket Events
@socketio.on('connect')
def handle_connect():
    # Send current state to new connector
    img = state.get_current_image()
    emit('update_image', {'image': img, 'index': state.current_index})

@socketio.on('admin_command')
def handle_admin_command(data):
    # Process commands from host
    cmd = data.get('command')
    print(f"Received command: {cmd}")
    
    if cmd == 'start':
        state.is_playing = True
    elif cmd == 'stop':
        state.is_playing = False
    elif cmd == 'next':
        state.is_playing = False # Manual nav stops auto
        state.next_slide()
    elif cmd == 'prev':
        state.is_playing = False
        state.prev_slide()
    
    # Broadcast new state to ALL clients
    img = state.get_current_image()
    emit('update_image', {'image': img, 'index': state.current_index}, broadcast=True)

if __name__ == '__main__':
    host_ip = get_ip_address()
    print(f" -> Broadcasting on http://{host_ip}:5000")
    # Must use socketio.run instead of app.run
    socketio.run(app, host='0.0.0.0', port=5000)
