import paho.mqtt.client as mqtt
import matplotlib.pyplot as plt
from collections import deque
import time
import threading
import numpy as np

MQTT_BROKERS = ["broker.hivemq.com", "test.mosquitto.org", "broker.emqx.io"]
MQTT_PORT = 1883
MQTT_TOPIC = "vibration/Markrar"
MAX_POINTS = 200
NO_DATA_TIMEOUT = 5
PLOT_UPDATE_INTERVAL = 0.1  # Update plot every 100ms


data = {
    'times': deque(maxlen=MAX_POINTS),
    'x_vals': deque(maxlen=MAX_POINTS),
    'y_vals': deque(maxlen=MAX_POINTS),
    'z_vals': deque(maxlen=MAX_POINTS),
    'current_broker': 0,
    'is_running': True,
    'last_message_time': time.time(),
    'message_count': 0,
    'connected': False,
    'new_data_arrived': False 
}


fig = None
axes = None
lines = None
client = None
last_plot_update = 0


def setup_plots():
    global fig, axes, lines
    
    fig, (ax_x, ax_y, ax_z) = plt.subplots(3, 1, figsize=(10, 7))
    fig.suptitle('Vibration Visualizer - MQTT Data')
    
    axes = [ax_x, ax_y, ax_z]
    
    for ax in axes:
        ax.grid(True, alpha=0.3)
        ax.set_ylim(-3, 3)
        ax.set_xlim(0, MAX_POINTS)
    
    ax_x.set_title('X-axis (red)')
    ax_y.set_title('Y-axis (green)')
    ax_z.set_title('Z-axis (blue)')
    ax_z.set_xlabel('Measurement number (0-199)')
    
    line_x, = ax_x.plot([], [], 'r-', linewidth=1)
    line_y, = ax_y.plot([], [], 'g-', linewidth=1)
    line_z, = ax_z.plot([], [], 'b-', linewidth=1)
    
    lines = [line_x, line_y, line_z]
    
    plt.tight_layout()
    plt.ion()
    plt.show(block=False)
    print("Graphs ready")


def update_plots():
    global last_plot_update
    
    current_time = time.time()
    if current_time - last_plot_update < PLOT_UPDATE_INTERVAL:
        return
    
    last_plot_update = current_time
    
    try:
        if len(data['times']) > 0:
            times_list = list(data['times'])
            x_list = list(data['x_vals'])
            y_list = list(data['y_vals'])
            z_list = list(data['z_vals'])
            
            if len(times_list) == len(x_list) == len(y_list) == len(z_list):
                lines[0].set_data(times_list, x_list)
                lines[1].set_data(times_list, y_list)
                lines[2].set_data(times_list, z_list)
                
                if len(times_list) > 1:
                    current_max = max(times_list)
                    window_start = max(0, current_max - MAX_POINTS + 20)
                    
                    for ax in axes:
                        ax.set_xlim(window_start, window_start + MAX_POINTS)
                
                for i, (ax, vals) in enumerate(zip(axes, [x_list, y_list, z_list])):
                    if vals:
                        y_min = min(vals)
                        y_max = max(vals)
                        
                        if abs(y_max - y_min) < 0.1:
                            center = (y_max + y_min) / 2
                            y_min = center - 0.5
                            y_max = center + 0.5
                        
                        y_min = max(-10, y_min)
                        y_max = min(10, y_max)
                        
                        margin = max(0.1, (y_max - y_min) * 0.1)
                        ax.set_ylim(y_min - margin, y_max + margin)
                
                fig.canvas.draw_idle()
                fig.canvas.flush_events()
                
        data['new_data_arrived'] = False
        
    except Exception as e:
        print(f"Graph update error: {e}")


def on_message(client, userdata, msg):
    try:
        data_str = msg.payload.decode('utf-8')
        data['message_count'] += 1
        data['last_message_time'] = time.time()
        
        if data_str == "START":
            print("ESP started working")
            return
        
        parts = data_str.split(',')
        if len(parts) == 3:
            try:
                x = float(parts[0])
                y = float(parts[1])
                z = float(parts[2])
                
                if data['message_count'] <= 3 or data['message_count'] % 20 == 0:
                    print(f"Data: X={x:7.3f}, Y={y:7.3f}, Z={z:7.3f}")
                
                data['times'].append(data['message_count']) 
                data['x_vals'].append(x)
                data['y_vals'].append(y)
                data['z_vals'].append(z)
                
                data['new_data_arrived'] = True
                
            except ValueError:
                pass
                
    except Exception:
        pass


def on_connect(client, userdata, flags, rc):
    data['connected'] = (rc == 0)
    
    if rc == 0:
        print(f"Connected to: {MQTT_BROKERS[data['current_broker']]}")
        client.subscribe(MQTT_TOPIC)
        print(f"Subscribed to: {MQTT_TOPIC}")
        
        data['times'].clear()
        data['x_vals'].clear()
        data['y_vals'].clear()
        data['z_vals'].clear()
        data['message_count'] = 0
        data['last_message_time'] = time.time()
        
    else:
        print(f"Failed to connect to {MQTT_BROKERS[data['current_broker']]} (code: {rc})")


def on_disconnect(client, userdata, rc):
    data['connected'] = False
    if rc != 0 and data['is_running']:
        print(f"Connection lost")


def check_data_timeout():
    if not data['is_running']:
        return
    
    time_since_last = time.time() - data['last_message_time']
    
    if data['connected'] and time_since_last > NO_DATA_TIMEOUT and data['message_count'] == 0:
        print(f"No data for {NO_DATA_TIMEOUT} sec, switching broker...")
        switch_to_next_broker()
    
    threading.Timer(1.0, check_data_timeout).start()

def switch_to_next_broker():
    old_broker_idx = data['current_broker']
    data['current_broker'] = (data['current_broker'] + 1) % len(MQTT_BROKERS)
    
    if data['current_broker'] == 0:
        print("Checked all brokers, starting over...")
    
    print(f"Switching: {MQTT_BROKERS[old_broker_idx]} - {MQTT_BROKERS[data['current_broker']]}")
    
    global client
    if client:
        try:
            client.loop_stop()
            client.disconnect()
        except:
            pass
    
    time.sleep(1)
    connect_mqtt()


def connect_mqtt():
    global client
    
    try:
        broker = MQTT_BROKERS[data['current_broker']]
        print(f"Connecting to {broker}...")
        
        client = mqtt.Client()
        client.on_connect = on_connect
        client.on_message = on_message
        client.on_disconnect = on_disconnect
        
        client.connect(broker, MQTT_PORT, 60)
        client.loop_start()
        
        time.sleep(2)
        return True
        
    except Exception as e:
        print(f"Connection error: {e}")
        time.sleep(1)
        switch_to_next_broker()
        return False


def main():
    print("Vibration Visualizer")
  
    print(f"Brokers: {', '.join(MQTT_BROKERS)}")
    print(f"Timeout: {NO_DATA_TIMEOUT} sec | Plot update: {PLOT_UPDATE_INTERVAL*1000:.0f} ms")
    
    setup_plots()
    
    connect_mqtt()
    
    check_data_timeout()
    
    print("System started")
    
    print("Waiting for data...")
    print("Graphs update every 100ms for stability")
    
    try:
        while data['is_running']:
            if data['new_data_arrived']:
                update_plots()
            
            if time.time() - last_plot_update > PLOT_UPDATE_INTERVAL * 2:
                update_plots()
            
            time.sleep(0.01)
            
    except KeyboardInterrupt:
        print("Stopping...")
    except Exception as e:
        print(f"Critical error: {e}")
    finally:
        print("Shutting down...")
        data['is_running'] = False
        
        if client:
            try:
                client.loop_stop()
                client.disconnect()
            except:
                pass
        
        plt.close('all')
        print("Program finished")

if __name__ == "__main__":
    main()