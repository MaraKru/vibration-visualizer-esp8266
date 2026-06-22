# Vibration Visualizer: Mechanical Oscillation Monitoring System

## Project Overview

A hands-on electronics learning project where I built a real-time vibration monitoring system using ESP8266 with built-in WiFi (ESP-12E module) and MPU-9250 accelerometer. The firmware is written in Arduino C++, and data is visualized using Python.

**Personal goal** - start learning electronics through practical application.


### Technical Stack

* Hardware: ESP8266 (ESP-12E), MPU-9250 sensor
* Firmware: C++, Arduino IDE
* Communication: MQTT protocol
* Visualization: Python 3, matplotlib, paho-mqtt
* Protocol Libraries: PubSubClient (Arduino), paho-mqtt (Python)
* 3D Design: Fusion 360, Bambu Lab 3D printer, PLA filament


### My Development Journey

1. Hardware Integration

I started with basic electronics - connecting the MPU-9250 sensor to ESP8266 via I2C protocol.
What learned: datasheets, understanding pinouts, basic circuit design


![Hardware Connection](docs/esp12E.jpg)


2. Wired Communication (USB)

I Initially worked with USB-serial connection to test sensor readings and basic visualization. The program worked really well, but it wasn't enough for me.
What learned: Serial communication, debugging embedded systems


3. First Wireless Attempt: TCP Sockets

I wanted to transition to wireless using direct TCP sockets. Despite well-written firmware, the visualization lagged and crashed within minutes due to buffer overflows and unreliable connections.


![TCP Attempt](docs/tcp.jpg)

*Struggling with TCP limitations*


4. Protocol Switch: Discovering MQTT

My mentor suggested trying MQTT, a lightweight IoT protocol. After research, I realized MQTT was designed exactly for this use case. I Implemented MQTT using Mosquitto local broker, but faced Windows firewall and permission issues that prevented reliable local connections. So, I decided to find other possibilities: I discovered public brokers and implemented a robust multi-broker system with automatic failover (broker.hivemq.com, test.mosquitto.org, broker.emqx.io)

The Python client automatically rotates through brokers if one becomes unresponsive.

![MQTT works](docs/mqtt_works.jpg)

*Successful real-time monitoring*

![MQTT video](docs/mqtt_gif.gif)


5. Enclosure Design & 3D Printing

To make the device portable, I designed a custom 3D enclosure. The case has two compartments: one side for the ESP8266 + MPU-9250 sensor, the other side houses a battery compartment for standalone operation. This was my first experience with 3D modeling for functional electronics

![looks](docs/enclosure.jpg)
![details](docs/top.jpg)
![we](docs/we.jpg)



### How It Works

Data Flow:

- Sensor Reading: MPU-9250 captures X, Y, Z acceleration
- Data Processing: ESP8266 applies low-pass filtering to reduce noise
- Wireless Transmission: Data sent via MQTT to selected broker
- Visualization: Python script subscribes to topic and updates plots in real-time
- Fault Tolerance: Automatic broker switching on connection loss


### What I learned

* IoT Protocols: Practical experience with MQTT vs TCP for sensor data streaming
* Wireless Communication: Implementing reliable WiFi data transmission
* Embedded C++: Writing firmware for resource-constrained devices
* Python Data Visualization: Real-time plotting with matplotlib
* Debugging: Solving hardware-software integration issues
* 3D Design for Electronics: Modeling enclosures with Fusion 360
* 3D Printing: Slicer settings, PLA material properties, print orientation



### My Engineering Insights

First off, project revealed unexpected difficulties. "Simple" wireless implementation turned into a major protocol research task. Moreover, I faced new operating system limitations (that significantly impact IoT development). The most challenging yet rewarding part was transitioning from wired to reliable wireless communication. This experience really confirmed my interest in robotics and embedded systems, and I'm excited to continue learning in the robotics lab :)


### Acknowledgments

Special thanks to my mentor at the robotics lab who provided guidance through the most challenging phases of this project!